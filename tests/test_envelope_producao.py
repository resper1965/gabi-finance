"""A configuração REAL do envelope depois do Nibo (01/12/2026): só o Open Finance fornece dados. Sem a fonte de teste injetada."""
import datetime as dt
import pathlib

import pytest

from gabi.db import conectar, migrar
from gabi.envelope import CORTADAS, ESPERADAS, FONTES, envelope

UTC = dt.timezone.utc
AGORA = dt.datetime(2026, 12, 1, 12, 0, tzinfo=UTC)
MIGR = pathlib.Path(__file__).parent.parent / "migrations"


@pytest.fixture
def con(tmp_path):
    c = conectar(tmp_path / "t.db")
    migrar(c, MIGR)
    return c


def _r(con, fonte, horas, status="ok", conferida=0):
    fim = (AGORA - dt.timedelta(hours=horas)).isoformat()
    con.execute("insert into rodada(fonte, inicio, fim, status, conferida) values (?,?,?,?,?)", (fonte, fim, fim, status, conferida))


def test_so_o_open_finance_e_dado_servido_e_nada_de_nibo_na_configuracao():
    assert "notas-nibo" not in FONTES and "notas-nibo" not in ESPERADAS
    assert "notas-nibo" in CORTADAS  # as rodadas antigas num banco copiado nunca entram na lista nem no dados_ate
    assert [f for f, lim in FONTES.items() if lim is not None] == ["open-finance"]
    assert ESPERADAS == ()


def test_rodadas_velhas_de_notas_do_nibo_nao_desatualizam_nem_aparecem(con):
    _r(con, "open-finance", 2, conferida=1)
    _r(con, "notas-nibo", 24 * 60)  # o timer de notas parou há 60 dias
    e = envelope(con, {}, AGORA)
    assert e["desatualizado"] is False and [f["nome"] for f in e["fontes"]] == ["open-finance"]


def test_sem_nenhuma_rodada_conferida_continua_desatualizado(con):
    e = envelope(con, {}, AGORA)
    assert e["dados_ate"] is None and e["desatualizado"] is True and e["fontes"] == []
