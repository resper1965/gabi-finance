"""A receber no mês e se já entrou: uma só consulta, SEM rede, SÓ leitura (R1/R2). Consome: db (receber_manual).

Uma só fonte: `manuais`, o que o Ricardo estimou (valor, data e pagador) no chat ou no painel (receber_manual). Aberto sem vencimento é `a_receber`;
vencido, `atrasado`; com crédito proposto no extrato, `credito_provavel` (ele confirma); `recebido` só com o crédito confirmado e na data dentro do mês.
Cancelado e vencimento depois do mês ficam fora. Valor negativo (desconto ou adiantamento) entra e abate o esperado só no mês da base.
O Open Finance só confirma se entrou crédito, e transferência entre contas dele (natureza `neutro`) não é entrada. O Nibo (01/12/2026) e os pagadores
recorrentes deduzidos do extrato (`esperados`, 01/12/2026) saíram: o que se espera receber é o que o Ricardo disse."""
import calendar
import datetime as dt


def _soma(itens: list[dict], situacao: str, campo: str) -> int:
    return sum(i[campo] or 0 for i in itens if i["situacao"] == situacao)


def a_receber_do_mes(con, hoje: dt.date) -> dict:
    ult = calendar.monthrange(hoje.year, hoje.month)[1]
    ini, fim = hoje.replace(day=1).isoformat(), hoje.replace(day=ult).isoformat()

    manuais = []
    prop_manual = {}
    for p in con.execute("select p.id, p.receber_id, p.confianca, p.motivo, l.data, l.descricao_original, l.valor_centavos from receber_manual_proposta p "
                         "join lancamento l on l.id=p.lancamento_id where p.estado='proposto' order by p.confianca, p.id desc"):
        prop_manual[p["receber_id"]] = p     # a de maior confiança (e a mais antiga) por último, vence
    for m in con.execute("select m.*, l.data ldata, l.valor_centavos lvalor, l.descricao_original ldesc, c.apelido lconta from receber_manual m "
                         "left join lancamento l on l.id=m.lancamento_id left join conta c on c.id=l.conta_id where m.estado in ('aberto','recebido')"):
        prop = prop_manual.get(m["id"]) if m["estado"] == "aberto" else None
        if m["estado"] == "recebido":
            if not (m["ldata"] and ini <= m["ldata"][:10] <= fim):
                continue
            sit = "recebido"
        else:
            base = m["vencimento"] or m["criado_em"][:10]
            if m["valor_centavos"] < 0:          # desconto ou adiantamento: só no mês da base, nunca atrasado
                if not ini <= base <= fim:
                    continue
                sit = "a_receber"
            else:
                if m["vencimento"] and m["vencimento"] > fim:
                    continue
                sit = "credito_provavel" if prop else "atrasado" if m["vencimento"] and m["vencimento"] < hoje.isoformat() else "a_receber"
        manuais.append({"id": m["id"], "pagador": m["pagador"], "situacao": sit, "esperado_centavos": m["valor_centavos"], "vencimento": m["vencimento"],
                        "conta": m["conta"], "observacao": m["observacao"],
                        "recebido_em": m["ldata"][:10] if sit == "recebido" else prop["data"][:10] if prop else None,
                        "recebido_centavos": m["lvalor"] if sit == "recebido" else prop["valor_centavos"] if prop else None,
                        "extrato": ({"descricao": m["ldesc"], "conta": m["lconta"]} if sit == "recebido" else {"descricao": prop["descricao_original"]} if prop else None),
                        "proposta": {"id": prop["id"], "confianca": prop["confianca"], "motivo": prop["motivo"], "data": prop["data"],
                                     "descricao": prop["descricao_original"], "valor_centavos": prop["valor_centavos"]} if prop else None})
    manuais.sort(key=lambda i: (-abs(i["esperado_centavos"]), i["id"]))

    def totais(itens):
        return {"esperado_centavos": sum(i["esperado_centavos"] for i in itens),
                "recebido_centavos": sum(i["recebido_centavos"] or 0 for i in itens if i["situacao"] == "recebido"),
                "falta_centavos": sum(_soma(itens, x, "esperado_centavos") for x in ("a_receber", "atrasado", "credito_provavel")),
                "atrasado_centavos": _soma(itens, "atrasado", "esperado_centavos")}
    return {"mes": hoje.strftime("%Y-%m"), "manuais": manuais,
            "totais": {"manuais": totais(manuais)}}
