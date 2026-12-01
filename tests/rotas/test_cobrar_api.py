import datetime as dt
import json
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest
from fastapi.testclient import TestClient

from gabi.acesso import adicionar
from gabi.api import criar_app
from gabi.db import conectar, migrar

MIGRACOES = Path(__file__).parent.parent.parent / "migrations"
BOSS = {"Tailscale-User-Login": "boss@x.com"}
VIP = {"Tailscale-User-Login": "vip@x.com"}
AGORA = dt.datetime(2026, 10, 9, 15, 0, tzinfo=ZoneInfo("America/Sao_Paulo"))
JSON = {"Content-Type": "application/json"}


@pytest.fixture
def banco(tmp_path):
    p = tmp_path / "g.db"
    c = conectar(p)
    migrar(c, MIGRACOES)
    adicionar(c, "boss@x.com", "p1", "boss", por="t")
    adicionar(c, "vip@x.com", "p2", "familia_vip", por="t")
    c.execute("insert into conta(externo_id, instituicao, tipo, apelido, pj, estado) values ('pf','Itau','BANK','Itaú PF',0,'sim')")   # 1
    c.execute("insert into conta(externo_id, instituicao, tipo, apelido, pj, estado) values ('pj','C6','BANK','C6 PJ',1,'sim')")       # 2
    c.execute("insert into empresa(id, nome, dados) values ('ness','Ness', ?)", (json.dumps({"relacao": "contratante", "email_cobranca": "fin@ness.com.br"}),))
    c.execute("insert into empresa(id, nome, dados) values ('bekaa','Bekaa','{\"relacao\": \"pj_titular\"}')")
    c.execute("insert into categoria(nome) values ('Software')")
    c.execute("insert into pessoa(id, nome, dados) values ('ana','Ana',?)", (json.dumps({"canais": ["whatsapp:+5511911110000"], "pode_pedir": True}),))
    for i, (d, v, emp, desc) in enumerate([("2026-10-01", -10000, "ness", "HOTEL"), ("2026-10-02", -5000, "ness", "TAXI"), ("2026-10-03", -7000, "bekaa", "LICENCA")], 1):
        c.execute("insert into lancamento(conta_id, externo_id, data, valor_centavos, descricao_original, estabelecimento, empresa_id, categoria_id, status) "
                  "values (1,?,?,?,?,?,?,1,'posted')", (f"l{i}", d, v, desc, desc, emp))
    c.execute("insert into rodada(fonte, inicio, fim, status, conferida) values ('open-finance','2026-10-09T17:00:00+00:00','2026-10-09T17:00:30+00:00','ok',1)")
    c.close()
    return p


@pytest.fixture
def cli(banco):
    app = criar_app(banco, permite_tcp_local=True, relogio=lambda: AGORA)
    return TestClient(app, client=("127.0.0.1", 50000))


def get(cli, url, h=BOSS):
    return cli.get(url, headers=h)


def post(cli, url, corpo=None, h=BOSS):
    return cli.post(url, headers={**h, **JSON}, content=json.dumps(corpo if corpo is not None else {}))


def test_so_boss_acessa(cli):
    assert get(cli, "/api/v1/cobrar/a-receber", VIP).status_code == 403


def test_as_rotas_de_notas_previsao_e_recebimentos_do_nibo_nao_existem_mais(cli):
    """O Nibo foi descartado (01/12/2026): não há mais NFS-e, previsão por nota nem casamento nota-crédito."""
    for url in ("/api/v1/cobrar/notas", "/api/v1/cobrar/previsao", "/api/v1/cobrar/recebimentos", "/api/v1/cadastros/nibo"):
        assert get(cli, url).status_code == 404, url
    for url in ("/api/v1/cobrar/recebimentos/1/confirmar", "/api/v1/cobrar/recebimentos/1/rejeitar"):
        assert post(cli, url).status_code in (404, 405), url


def test_a_receber_do_mes_separa_recebido_atrasado_e_a_receber(banco):
    from gabi.cobrar.receber_manual import propor, confirmar, registrar
    c = conectar(banco)
    registrar(c, pagador="IONIC", valor="22261,22", vencimento="2026-10-25", quem="r", origem="hermes", agora=AGORA)     # estimativa: a receber
    registrar(c, pagador="BARRA", valor="3660,15", vencimento="2026-10-03", quem="r", origem="hermes", agora=AGORA)      # venceu e não caiu: atrasada
    registrar(c, pagador="CLIENTE X", valor="10000,00", vencimento="2026-10-07", quem="r", origem="hermes", agora=AGORA)  # caiu no extrato e ele confirmou
    c.execute("insert into lancamento(conta_id, externo_id, data, valor_centavos, descricao_original, status, natureza) values (2,'r10','2026-10-07',1000000,'Pix recebido de CLIENTE X LTDA','posted','caixa')")
    assert propor(c) == 1
    confirmar(c, c.execute("select id from receber_manual_proposta").fetchone()[0], "ricardo")
    c.close()
    cli = TestClient(criar_app(banco, permite_tcp_local=True, relogio=lambda: AGORA), client=("127.0.0.1", 50000))
    r = cli.get("/api/v1/cobrar/a-receber", headers=BOSS)
    assert r.status_code == 200
    d = r.json()["dados"]
    assert set(d) >= {"mes", "manuais", "totais"} and "recorrentes" not in d and "notas" not in d and set(d["totais"]) == {"manuais"}
    sit = {n["pagador"]: n["situacao"] for n in d["manuais"]}
    assert sit == {"IONIC": "a_receber", "BARRA": "atrasado", "CLIENTE X": "recebido"}
    rec = next(n for n in d["manuais"] if n["pagador"] == "CLIENTE X")
    assert rec["recebido_em"] == "2026-10-07" and rec["recebido"] == "10000.00" and rec["extrato"]["conta"] == "C6 PJ" and "CLIENTE X" in rec["extrato"]["descricao"]
    assert d["totais"]["manuais"]["falta"] == "25921.37" and d["totais"]["manuais"]["atrasado"] == "3660.15" and d["totais"]["manuais"]["recebido"] == "10000.00"
    assert cli.get("/api/v1/cobrar/a-receber", headers=VIP).status_code == 403


def test_transferencia_propria_nao_vira_credito_provavel_do_a_receber(banco):
    """Regra do Ricardo: transferência entre contas dele não é recurso novo. O crédito `neutro` não casa com o a receber estimado."""
    from gabi.cobrar.receber_manual import propor, registrar
    c = conectar(banco)
    registrar(c, pagador="ORM Reis", valor="1500,00", vencimento="2026-10-05", quem="r", origem="hermes", agora=AGORA)
    c.execute("insert into lancamento(conta_id, externo_id, data, valor_centavos, descricao_original, status, natureza) values (2,'t1','2026-10-05',150000,'Pix ORM REIS LTDA','posted','neutro')")
    assert propor(c) == 0
    c.close()
    cli = TestClient(criar_app(banco, permite_tcp_local=True, relogio=lambda: AGORA), client=("127.0.0.1", 50000))
    [m] = cli.get("/api/v1/cobrar/a-receber", headers=BOSS).json()["dados"]["manuais"]
    assert m["situacao"] == "atrasado" and m["proposta"] is None and m["recebido"] is None


def test_a_receber_manuais_em_string_e_cancelar_confirmar(banco):
    from gabi.cobrar.receber_manual import propor, registrar
    c = conectar(banco)
    a = registrar(c, pagador="ORM Reis", valor="1500,00", vencimento="2026-10-20", quem="r", origem="hermes", agora=AGORA)["id"]
    b = registrar(c, pagador="Outro Cliente", valor="-300,00", quem="r", origem="hermes", agora=AGORA)["id"]
    c.execute("insert into lancamento(conta_id, externo_id, data, valor_centavos, descricao_original, status) values (2,'m1','2026-10-05',150000,'Pix ORM REIS LTDA','posted')")
    assert propor(c) == 1
    pid = c.execute("select id from receber_manual_proposta").fetchone()[0]
    c.close()
    cli = TestClient(criar_app(banco, permite_tcp_local=True, relogio=lambda: AGORA), client=("127.0.0.1", 50000))
    d = cli.get("/api/v1/cobrar/a-receber", headers=BOSS).json()["dados"]
    por = {i["pagador"]: i for i in d["manuais"]}
    assert por["ORM Reis"]["esperado"] == "1500.00" and por["ORM Reis"]["situacao"] == "credito_provavel" and por["ORM Reis"]["proposta"]["valor"] == "1500.00"
    assert por["Outro Cliente"]["esperado"] == "-300.00" and por["Outro Cliente"]["recebido"] is None
    assert d["totais"]["manuais"]["esperado"] == "1200.00" and d["totais"]["manuais"]["recebido"] == "0.00"
    base = "/api/v1/cobrar/a-receber-manual"
    assert post(cli, f"{base}/propostas/{pid}/confirmar", h=VIP).status_code == 403
    assert post(cli, f"{base}/propostas/{pid}/confirmar").status_code == 200
    assert post(cli, f"{base}/propostas/{pid}/confirmar").status_code == 409
    assert post(cli, f"{base}/propostas/999/rejeitar").status_code == 404
    assert post(cli, f"{base}/{a}/cancelar").status_code == 409       # já recebido
    assert post(cli, f"{base}/999/cancelar").status_code == 404
    assert post(cli, f"{base}/{b}/cancelar").status_code == 200
    assert post(cli, f"{base}/{b}/cancelar").status_code == 409
    d = cli.get("/api/v1/cobrar/a-receber", headers=BOSS).json()["dados"]
    assert [i["situacao"] for i in d["manuais"]] == ["recebido"] and d["totais"]["manuais"]["recebido"] == "1500.00"


def test_cadastros_nao_aceita_mais_campos_do_nibo(cli):
    """Categoria e conta perderam as colunas nibo_*: o campo agora é recusado (400) em vez de gravado."""
    r = cli.post("/api/v1/cadastros/categorias", headers={**BOSS, **JSON}, content=json.dumps({"nome": "Viagem", "nibo_category_id": "x"}))
    assert r.status_code == 400
    r = cli.post("/api/v1/cadastros/categorias", headers={**BOSS, **JSON}, content=json.dumps({"nome": "Viagem"}))
    assert r.status_code == 201 and "nibo_category_id" not in r.json()["dados"]
