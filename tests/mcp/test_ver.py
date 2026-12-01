"""Ferramentas de leitura da Onda 2 (a receber, avisos, regras, decisões, empresas). Consome: gabi.mcp.ferramentas_ver, fixtures de tests/mcp/test_servidor.py."""
import datetime as dt
import json

import pytest
from starlette.testclient import TestClient

from gabi.db import conectar
from gabi.mcp import ferramentas_ver
from gabi.mcp.ferramentas_ver import a_receber, avisos, decisoes, empresas, regras
from gabi.mcp.servidor import ESCOPOS_FERRAMENTAS, FONTES_DA_FERRAMENTA, criar_mcp
from gabi.rotas.avisos import descrever
from gabi.mcp.tokens import emitir
from tests.mcp.test_servidor import AGORA, HOST, banco, chamar  # noqa: F401  (fixtures e helpers)

@pytest.fixture
def con(banco):
    c = conectar(banco)
    yield c
    c.close()


# ---------------- as leituras financeiras ----------------
def _a_receber(con, venc="2026-10-20", valor=123456):
    """A estimativa do Ricardo (valor, data e pagador): a única fonte do a receber além dos recorrentes do extrato."""
    con.execute("insert into receber_manual(pagador, valor_centavos, vencimento, estado, quem, criado_em, atualizado_em) values ('FGV', ?, ?, 'aberto', 'ricardo', '2026-10-01', '2026-10-01')", (valor, venc))


@pytest.mark.parametrize("mes", ["2026-13", "out", "2026-00", "2026-1"])
def test_a_receber_mes_invalido(con, mes):
    with pytest.raises(ValueError):
        a_receber(con, AGORA, mes)


def _sem_centavos(v):
    if isinstance(v, dict):
        return all(not k.endswith("_centavos") and _sem_centavos(x) for k, x in v.items())
    if isinstance(v, list):
        return all(_sem_centavos(x) for x in v)
    return True


def test_a_receber_em_reais(con):
    _a_receber(con)
    r = a_receber(con, AGORA)
    assert r["mes"] == "2026-10" and r["manuais"][0]["esperado"] == "1234.56" and r["totais"]["manuais"]["esperado"] == "1234.56"
    assert "notas" not in r and "notas" not in r["totais"]
    assert _sem_centavos(r)


@pytest.mark.parametrize("mes, hoje", [("2026-09", dt.date(2026, 9, 30)), ("2026-12", dt.date(2026, 12, 1)), ("2026-10", dt.date(2026, 10, 8)), ("", dt.date(2026, 10, 8))])
def test_a_receber_qual_hoje(con, monkeypatch, mes, hoje):
    vistos = []
    monkeypatch.setattr(ferramentas_ver, "a_receber_do_mes", lambda c, h: vistos.append(h) or {"mes": h.strftime("%Y-%m")})
    a_receber(con, AGORA, mes)
    assert vistos == [hoje]


def test_avisos_abertos(con):
    def aviso(tipo, payload, criado, entregue=None):
        con.execute("insert into aviso(tipo, payload, criado_em, entregue_em) values (?,?,?,?)", (tipo, payload, criado, entregue))
    p = {"banco": "C6", "desde": "2026-10-07T10:00:00+00:00"}
    aviso("banco_desatualizado", json.dumps(p), "2026-10-07T12:00:00+00:00", "2026-10-07T13:00:00+00:00")
    aviso("rodada_parada", json.dumps({"motivo": "caiu"}), "2026-10-08T12:00:00+00:00")
    aviso("rodada_parada", json.dumps({"motivo": "velho"}), "2026-09-01T12:00:00+00:00")
    r = avisos(con, AGORA)
    assert r["dias"] == 7 and [i["tipo"] for i in r["itens"]] == ["rodada_parada", "banco_desatualizado"]
    assert r["itens"][0]["entregue"] is False and r["itens"][0]["entregue_em"] is None
    assert r["itens"][1]["entregue"] is True and (r["itens"][1]["titulo"], r["itens"][1]["texto"]) == descrever("banco_desatualizado", p)


def test_aviso_ilegivel_vira_titulo_do_tipo(con):
    con.execute("insert into aviso(tipo, payload, criado_em) values ('rodada_parada','{nao é json','2026-10-08T12:00:00+00:00')")
    assert avisos(con, AGORA)["itens"][0]["titulo"] == "rodada_parada" and avisos(con, AGORA)["itens"][0]["texto"] == ""
    with pytest.raises(ValueError):
        avisos(con, AGORA, dias=91)


def test_regras_listar_filtra(con):
    for pad in ("IFOOD*", "UBER"):
        con.execute("insert into regra(padrao, acao, ativa, criado_em, criada_por) values (?,?,1,'2026-10-01','r')", (pad, json.dumps({"categoria": "x"})))
    r = regras(con, AGORA, "ifood")["itens"]
    assert len(r) == 1 and r[0]["padrao"] == "IFOOD*" and r[0]["ativa"] is True and r[0]["casam"] == 0
    assert len(regras(con, AGORA)["itens"]) == 2


def test_decisoes_recentes(con):
    for q, o in (("2026-10-07T12:00:00+00:00", "Aprovou a regra do iFood"), ("2026-10-08T12:00:00+00:00", "Recusou UBER"), ("2026-06-01T12:00:00+00:00", "iFood velho")):
        con.execute("insert into decisao(quando, quem, o_que, origem) values (?,'r',?,'api')", (q, o))
    r = decisoes(con, AGORA, 30)
    assert [i["o_que"] for i in r["itens"]] == ["Recusou UBER", "Aprovou a regra do iFood"]
    assert [i["o_que"] for i in decisoes(con, AGORA, 30, "IFOOD")["itens"]] == ["Aprovou a regra do iFood"]
    for d in (0, 366):
        with pytest.raises(ValueError):
            decisoes(con, AGORA, d)


def test_empresas_listar(con):
    con.execute("insert into empresa(id, nome, cnpj, dados) values ('e2','Zeta','12.345.678/0001-90','{\"cidade\":\"SP\"}')")
    con.execute("insert into empresa(id, nome, cnpj, dados) values ('e1','Alfa','98765432000110','{quebrado')")
    r = empresas(con, AGORA)["itens"]
    assert [i["nome"] for i in r] == ["Alfa", "Zeta"] and r[0]["dados"] == {} and r[0]["cnpj"] == "98765432000110"
    assert r[1]["dados"] == {"cidade": "SP"} and r[1]["cnpj"] == "12.345.678/0001-90"


def test_ver_pelo_servidor_e_fontes(banco):
    c = conectar(banco)
    _a_receber(c)
    tok = emitir(c, "x", ["trabalho", "fin"])
    c.close()
    with TestClient(criar_mcp(banco, hosts=[HOST], relogio=lambda: AGORA), base_url=f"http://{HOST}") as cli:
        assert chamar(cli, tok, "avisos_abertos")["desatualizado"] is False
        assert chamar(cli, tok, "financeiro_a_receber", mes="2026-10")["dados"]["manuais"][0]["esperado"] == "1234.56"
        assert chamar(cli, tok, "financeiro_a_receber", mes="2026-13")["erro"] == "requisicao_invalida"
    assert FONTES_DA_FERRAMENTA["financeiro_a_receber"] is None
    assert FONTES_DA_FERRAMENTA["financeiro_registrar_a_receber"] == () and FONTES_DA_FERRAMENTA["financeiro_cancelar_a_receber"] == ()
    assert set(FONTES_DA_FERRAMENTA) == set(ESCOPOS_FERRAMENTAS)


def test_financeiro_a_receber_traz_manuais_em_reais(con):
    from gabi.cobrar import receber_manual
    receber_manual.registrar(con, pagador="NESS", valor="1500,00", quem="t", origem="cobrar", agora=AGORA)
    receber_manual.registrar(con, pagador="NESS", valor="-300,00", quem="t", origem="cobrar", agora=AGORA)
    r = a_receber(con, AGORA)
    assert [m["esperado"] for m in r["manuais"]] == ["1500.00", "-300.00"] and r["totais"]["manuais"]["esperado"] == "1200.00"
    assert _sem_centavos(r)
