import { Bloco } from "../../componentes/Bloco";
import { Etiqueta, type TipoEtiqueta } from "../../componentes/Etiqueta";
import { Vazio } from "../../componentes/Estados";
import { Painel } from "../../componentes/Painel";
import { Valor } from "../../componentes/Valor";
import { api } from "../../lib/api";
import { dataCurta } from "../../lib/formato";
import { useToast } from "../../lib/toast";
import { useApi } from "../../lib/useApi";

interface PropostaManual { id: number; confianca: number; motivo: string; data: string; descricao: string | null; valor: string }
interface Item { pagador: string; situacao: string; esperado: string; recebido: string | null; recebido_em: string | null; vencimento?: string; extrato?: { descricao: string | null; conta?: string } | null; id?: number; conta?: string | null; observacao?: string | null; proposta?: PropostaManual | null }
interface Totais { esperado: string; recebido: string; falta: string; atrasado: string }
interface Dados { mes: string; manuais: Item[]; totais: { manuais: Totais } }

const SITUACAO: Record<string, [TipoEtiqueta, string]> = {
  recebido: ["ok", "Já entrou"], a_receber: ["parado", "Ainda não venceu"], atrasado: ["erro", "Atrasado"], credito_provavel: ["conferir", "Crédito provável no extrato: confirme aqui"],
};

function TabelaManuais({ itens, recarregar }: { itens: Item[]; recarregar: () => void }) {
  const avisar = useToast();
  const enviar = async (req: () => Promise<unknown>, msg: string) => {
    try { await req(); avisar(msg); recarregar(); } catch (e) { avisar((e as Error).message); }
  };
  return (
    <div className="tabela-rolagem"><table className="tabela">
      <thead><tr><th>Quem</th><th>Vence</th><th className="num">Esperado</th><th>Entrou no extrato</th><th>Situação</th><th className="direita">Ação</th></tr></thead>
      <tbody>
        {itens.map((i) => {
          const [tipo, texto] = i.situacao === "credito_provavel" ? ["conferir", "Crédito provável: confirme aqui"] as [TipoEtiqueta, string] : SITUACAO[i.situacao] ?? ["conferir", i.situacao];
          const p = i.proposta;
          return (
            <tr key={i.id}>
              <td><span className="forte">{i.pagador}</span>{i.conta && <span className="celula-sub">{i.conta}</span>}{i.observacao && <span className="celula-sub">{i.observacao}</span>}</td>
              <td className="mono">{i.vencimento ? dataCurta(i.vencimento) : "—"}</td><td className="num forte"><Valor valor={i.esperado} /></td>
              <td>{i.recebido ? <><Valor valor={i.recebido} />{i.recebido_em ? <> em <span className="mono">{dataCurta(i.recebido_em)}</span></> : ""}
                {(i.extrato?.descricao ?? p?.descricao) && <span className="celula-sub">{i.extrato?.descricao ?? p?.descricao}{i.extrato?.conta ? ` · ${i.extrato.conta}` : ""}</span>}
                {p && <span className="celula-sub">{p.motivo} · confiança {Math.round(p.confianca * 100)}%</span>}</> : <span className="suave">—</span>}</td>
              <td><Etiqueta tipo={tipo} texto={texto} /></td>
              <td className="direita"><span className="fila" style={{ justifyContent: "flex-end", flexWrap: "nowrap" }}>
                {p && <>
                  <button className="btn btn-primary btn-sm" aria-label={`Confirmar crédito de ${i.pagador}`} onClick={() => enviar(() => api.post(`/api/v1/cobrar/a-receber-manual/propostas/${p.id}/confirmar`, {}), `Crédito de ${i.pagador} confirmado por você.`)}>Confirmar</button>
                  <button className="btn btn-sm" aria-label={`Rejeitar crédito de ${i.pagador}`} onClick={() => enviar(() => api.post(`/api/v1/cobrar/a-receber-manual/propostas/${p.id}/rejeitar`, {}), `Proposta de ${i.pagador} rejeitada.`)}>Rejeitar</button>
                </>}
                {i.situacao !== "recebido" && <button className="btn btn-ghost btn-sm" aria-label={`Cancelar a receber de ${i.pagador}`} onClick={() => enviar(() => api.post(`/api/v1/cobrar/a-receber-manual/${i.id}/cancelar`, {}), `A receber de ${i.pagador} cancelado.`)}>Cancelar</button>}
              </span></td>
            </tr>
          );
        })}
      </tbody>
    </table></div>
  );
}

const resumo = (t: Totais) => <>esperado <Valor valor={t.esperado} /> · entrou <Valor valor={t.recebido} /> · falta <Valor valor={t.falta} /></>;

/** Cobrar › A receber: o que você estimou receber no mês (valor, data e pagador) e se já entrou. O extrato só propõe o crédito; quem confirma é você. */
export function AReceber() {
  const leitura = useApi<Dados>("/api/v1/cobrar/a-receber");
  return (
    <Painel leitura={leitura} arquivo="a receber">
      {(d) => (
        <div className="pilha" style={{ gap: 32, maxWidth: 1120 }}>
          <Bloco titulo="Lançados por você" nota={resumo(d.totais.manuais)}>
            <section role="region" aria-label="Lançados por você">
              {d.manuais.length ? <TabelaManuais itens={d.manuais} recarregar={leitura.recarregar} /> : <Vazio frase="Nada lançado por você para este mês." />}
            </section>
          </Bloco>
          <p className="miudo" style={{ maxWidth: "75ch" }}>Valor negativo nos lançados por você é desconto ou adiantamento: abate o esperado. </p>
          <p className="miudo" style={{ maxWidth: "75ch" }}>"Já entrou" = crédito do extrato que você confirmou. Transferência entre as suas contas não é entrada.</p>
        </div>
      )}
    </Painel>
  );
}
