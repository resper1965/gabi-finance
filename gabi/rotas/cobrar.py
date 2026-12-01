"""Rotas de Cobrar: o que vou receber (a receber: o que o Ricardo estimou, confirmado pelo Open Finance). Só o Ricardo (boss). Nada é enviado (R2).
Reembolso PJ, comprovantes, rascunho de cobrança e pedidos saíram (ADR-023); notas fiscais e o Nibo saíram em 01/12/2026. Consome: cobrar.*."""

from fastapi import APIRouter, Depends, Request

from gabi.cobrar import receber_manual as manual
from gabi.cobrar.a_receber import a_receber_do_mes
from gabi.dinheiro.valor import formatar
from gabi.envelope import envelope
from gabi.identidade import Identidade, exigir
from gabi.rotas.dinheiro import _agora, _con, erro

router = APIRouter(prefix="/api/v1/cobrar", dependencies=[Depends(exigir("boss"))])


@router.get("/a-receber")
def a_receber(request: Request):
    """O que se espera receber neste mês e se já entrou: o que o Ricardo estimou (valor, data e pagador), confirmado pelo extrato quando entra crédito."""
    con = _con(request)
    try:
        d = a_receber_do_mes(con, _agora(request).date())
        fmt = lambda t: {k.removesuffix("_centavos"): formatar(v) for k, v in t.items()}  # noqa: E731
        for i in d["manuais"]:
            i["esperado"], i["recebido"] = formatar(i.pop("esperado_centavos")), (formatar(i["recebido_centavos"]) if i["recebido_centavos"] is not None else None)
            i.pop("recebido_centavos")
            if i.get("proposta"):
                i["proposta"]["valor"] = formatar(i["proposta"].pop("valor_centavos"))
        d["totais"] = {k: fmt(v) for k, v in d["totais"].items()}
        return envelope(con, d, agora=_agora(request))
    finally:
        con.close()


def _decidir_recebimento(request: Request, rid: int, acao, ident: Identidade):
    con = _con(request)
    try:
        try:
            acao(con, rid, ident.login)
        except LookupError as e:
            raise erro(404, "nao_encontrado", str(e))
        except ValueError as e:
            raise erro(409, "conflito", str(e))
        return envelope(con, {"id": rid, "ok": True}, agora=_agora(request))
    finally:
        con.close()


@router.post("/a-receber-manual/{rid}/cancelar")
async def a_receber_manual_cancelar(rid: int, request: Request, ident: Identidade = Depends(exigir("boss"))):
    """Cancela um a receber lançado por você (as propostas de casamento dele caem). Só o que está aberto."""
    con = _con(request)
    try:
        try:
            manual.cancelar(con, rid, quem=ident.login, origem="cobrar", agora=_agora(request))
        except manual.ErroReceber as e:
            raise erro(404 if e.codigo == "nao_encontrado" else 409, e.codigo, e.mensagem)
        return envelope(con, {"id": rid, "ok": True}, agora=_agora(request))
    finally:
        con.close()


@router.post("/a-receber-manual/propostas/{pid}/confirmar")
async def a_receber_manual_confirmar(pid: int, request: Request, ident: Identidade = Depends(exigir("boss"))):
    """Confirma o crédito proposto para um a receber lançado por você (ele vira recebido)."""
    return _decidir_recebimento(request, pid, manual.confirmar, ident)


@router.post("/a-receber-manual/propostas/{pid}/rejeitar")
async def a_receber_manual_rejeitar(pid: int, request: Request, ident: Identidade = Depends(exigir("boss"))):
    """Rejeita o crédito proposto para um a receber lançado por você."""
    return _decidir_recebimento(request, pid, manual.rejeitar, ident)
