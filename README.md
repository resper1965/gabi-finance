# gabi-finance

Serviço **só financeiro** da Gabi, a assistente pessoal agêntica do Ricardo Esper. Lê extratos e saldos pelo Open Finance (mcp.ai), guarda tudo num banco SQLite e responde a perguntas como "tenho caixa?", "o que vence esta semana?", "para onde foi o dinheiro?" e "quem me deve?", por um **painel web** (atrás da Tailscale) e por um **servidor MCP** que o agente de conversa (Hermes, no Telegram e no WhatsApp) usa.

> **Estado (conferido em 01/12/2026): em produção desde a noite de 17/11/2026.** A virada aconteceu: o dinheiro vive aqui, com banco, usuário e portas próprios, e o `gabi-brain` deixou de tratar de dinheiro. Na VPS o código instalado é idêntico ao da `main`, o esquema estava na migração 0093 e os dados iam até 30/11 (antes da remoção do Nibo). O Hermes já usa o MCP `gabi_finance` para tudo o que é dinheiro. **O Nibo foi descartado em 01/12/2026 e saiu do código** (ponte, notas, previsão por nota, casamento nota-crédito, rotas, telas e tabelas; migração 0094): o "a receber" é a estimativa do Ricardo (valor, data e pagador), e o Open Finance só confirma se entrou crédito. Um timer continua desligado: a **exportação semanal** (falta `/etc/gabi-finance/backup.pub`). O roteiro que fez a virada está preservado em [`docs/virada.md`](docs/virada.md); situação e pendências em [`docs/STATUS.md`](docs/STATUS.md).

## Índice

- [Por que existe](#por-que-existe) · [O que faz](#o-que-faz) · [Como funciona](#como-funciona) · [Princípios](#princípios)
- [Estrutura do repositório](#estrutura-do-repositório) · [Instalação](#instalação) · [Operação](#operação)
- [Desenvolvimento](#desenvolvimento) · [Mapa da documentação](#mapa-da-documentação)

## Por que existe

O `gabi-brain` concentrava tudo: dinheiro, agenda, e-mail, Teams, contatos, família, documentos, projetos. Na reescrita da Gabi (projeto **esper-brain**), o contexto da vida passa a viver num **segundo cérebro em markdown** (`resper1965/esper-brain`), e só o que precisa de banco e de conta exata fica como serviço. Este repositório é esse serviço: nasceu como cópia do `gabi-brain` (com todo o histórico) e foi cortado até ficar só com o dinheiro. O comportamento financeiro não mudou.

| Etapa | O quê | Estado |
|---|---|---|
| 1 | Migrar o contexto (família, pessoas, projetos, empresas) para o `esper-brain` | concluída |
| 2 | Quebrar o `gabi-brain`: nasce o **gabi-finance** | **concluída: no ar desde 17/11/2026** |
| 3 | Migrar a VPS: coletor, digestão e Hermes lendo o `esper-brain` | em andamento, fora deste repositório (o Hermes já carrega o MCP `esper_brain`) |
| 4 | Testar GBrain e Honcho sobre o markdown | a fazer |

A decisão e tudo o que saiu: [`docs/adr/039-corte-gabi-finance.md`](docs/adr/039-corte-gabi-finance.md).

### Quem faz o quê hoje

Três peças convivem na mesma VPS, e o Hermes fala com as três por MCP. Cada assunto tem um dono só:

| Peça | Dono de | MCP no Hermes |
|---|---|---|
| **gabi-finance** (este repositório) | Dinheiro: extratos, saldos, A pagar, A receber, projeção, gastos, avisos financeiros | `gabi_finance`, porta 8082, 33 ferramentas |
| **gabi-brain** | Agenda, e-mail, Teams, contatos, documentos, atividades e avisos que não são de dinheiro | `gabi_brain`, porta 8081 |
| **esper-brain** | Contexto da vida em markdown (família, pessoas, projetos, empresas) | `esper_brain`, 17 ferramentas |

O `gabi-brain` continua instalado, mas com `GABI_SEM_FINANCEIRO=1` (drop-ins `gabi-sem-financeiro.conf` na API, nos avisos e no MCP) e com os timers de extratos, saldos e notas desligados: ele não coleta nem avisa sobre dinheiro. O banco do finance nasceu como **cópia** do banco do brain em 17/11; desde então os dois divergem e a fonte de verdade do dinheiro é este.

## O que faz

- **Extratos e saldos** do Open Finance (mcp.ai): captura incremental, com o dado bruto guardado antes de processar; saldos de hora em hora e rodada completa duas vezes por dia.
- **Conferência:** cada rodada compara saldo e contagem com a fonte; só a rodada conferida atualiza o "dados até" que o painel e o Hermes mostram.
- **Classificação:** categoria, "para quem", empresa, "quem gastou" (portador do cartão), gasto ou não gasto, reembolso, assinaturas, parcelas e moeda estrangeira. Regras e padrões editáveis; cada decisão guarda a origem.
- **A pagar:** compromissos do mês a partir das despesas cadastradas, vencimentos, atrasos, débito automático, conciliação com o extrato.
- **Projeção de caixa** (30 dias) e agenda financeira pronta para o celular.
- **A receber:** o que o Ricardo **estimou** (valor, data e pagador). O Open Finance só confirma se entrou crédito, e a baixa é **proposta** (o Ricardo confirma). **Transferência entre contas dele não é entrada** (natureza `neutro`). As notas fiscais do Nibo saíram em 01/12/2026.
- **Avisos:** vence hoje, vence em breve, valor diferente, conta atrasada, saldo divergente, banco desatualizado; sino do painel e, se ligado, Telegram. Resumo financeiro da manhã (07:05, pelo Hermes).
- **Painel:** [Caixa, Gastos, Cobrar, Regras, Cadastros e Agentes](docs/painel.md).
- **MCP:** [33 ferramentas](docs/mcp.md) de leitura, de proposta e de gravação pequena a pedido do Ricardo, com token e escopo por agente.
- **Backup** diário com teste de restauração e exportação semanal criptografada para fora da VPS.

## Como funciona

```
mcp.ai (Open Finance) ─┐  (extratos e saldos chamam direto, com MCPAI_KEY)
                       │
                       ▼
            gabi-finance: banco SQLite (WAL) + bruto imutável
     ┌───────────────┼────────────────┐
     ▼               ▼                ▼
 painel web      MCP gabi_finance    timers (saldos, extratos,
 (Tailscale)     (Hermes)            avisos, Telegram, backup)
```

Um banco SQLite num arquivo só; uma API FastAPI em **socket Unix** (sem porta TCP) exposta apenas pelo `tailscale serve`, que injeta a identidade de quem entra; um servidor MCP em `127.0.0.1:8082` com token por agente; e tarefas curtas disparadas por timers do systemd. Têm rede só as rodadas de extratos e saldos (mcp.ai) e a do Telegram; a API, o MCP, os avisos e o backup não. Detalhes, diagrama completo e fronteira de confiança: [`docs/ARQUITETURA.md`](docs/ARQUITETURA.md).

**Tecnologia:** Python 3 (FastAPI, SQLite, uvicorn), painel React 19 + TypeScript + Vite, systemd, Tailscale. Código e comentários em português.

## Princípios

- **A Gabi sugere, o Ricardo decide** (R1). Sugestões, regras e baixas ficam pendentes até o clique.
- **Nada sai sozinho** (R2): nada paga, envia ou apaga automaticamente. A única exceção, escolhida por ele, é o aviso no Telegram. O MCP não tem ferramenta de pagar, enviar, apagar, aprovar nem ligar regra (R13).
- **Segredos só no ambiente** (R5): nunca no repositório, no banco ou em log; a chave do mcp.ai só as unidades de extratos e saldos leem.
- **Dinheiro em centavos inteiros** (R7); a API devolve string decimal.
- **Texto de terceiros é dado, nunca instrução** (R14).

## Estrutura do repositório

| Pasta | O que tem |
|---|---|
| `gabi/` | O código Python: `dinheiro/` (núcleo financeiro), `cobrar/` (a receber), `fontes/` (o cliente do mcp.ai), `mcp/` (servidor MCP), `rotas/` (rotas HTTP) e os módulos de base. Mapa: [`docs/modulos.md`](docs/modulos.md) |
| `painel/` | O painel React/Vite; a saída compilada vai para `gabi/painel/` (ignorada pelo git). Ver [`docs/painel.md`](docs/painel.md) |
| `migrations/` | As migrações SQL numeradas (até a 0094; a 0091 e a 0092 são do corte, a 0093 é do "reembolso por" das assinaturas e a 0094 remove o Nibo). Tabelas: [`docs/dados.md`](docs/dados.md) |
| `seeds/` | Dados editáveis fora do código (categorias, donos padrão) |
| `deploy/` | Unidades systemd e timers, `instalar.sh`, o SOUL e o vigia do Hermes |
| `tools/` | Utilitários de administração e de desenvolvimento ([lista](docs/runbook.md#ferramentas-de-administração-tools)) |
| `tests/` | A suíte Python; `tests/test_docs.py` falha se a documentação ficar para trás |
| `docs/` | Toda a documentação (mapa abaixo) |

## Instalação

A instalação é feita pelo Ricardo, como `root`, numa VPS Linux com systemd, Python 3 com `venv`, Node para compilar o painel e Tailscale; o Claude guia. Em resumo, para instalar ou **atualizar**:

```bash
cd painel && npm ci && npm run build        # o instalador copia gabi/ (com o painel compilado) e não roda npm
cd .. && sudo bash deploy/instalar.sh --confirmo-backup-exportado
sudo systemctl restart gabi-finance-api gabi-finance-mcp   # o instalador nunca reinicia nada
```

O instalador é idempotente. Cria o usuário `gabifinance`, as pastas (`/opt/gabi-finance`, `/var/lib/gabi-finance`, `/var/backups/gabi-finance`, `/etc/gabi-finance`), o ambiente Python e as unidades `gabi-finance-*`; se já existe banco, faz um backup consistente antes de trocar o código. **Não liga, não inicia e não reinicia nada**: quem liga unidade nova é você (na primeira vez, a virada); depois de atualizar, reinicie os dois serviços acima. Numa VPS que ainda tenha a ponte e o timer de notas do tempo do Nibo, o instalador os desliga e remove (o usuário `gabifinance-fontes` e o `nibo.env` ficam; apague à mão se quiser). Os segredos (`MCPAI_KEY`, Telegram) vão em `/etc/gabi-finance/*.env`, criados à mão, modo 600.

O roteiro da primeira instalação, passo a passo e com a volta, foi o [`docs/virada.md`](docs/virada.md) (hoje histórico: já foi executado).

**Endereços (só na Tailscale):** painel em `https://gabi-brain.tail985643.ts.net:8446` (a porta 443 desse nome é do `gabi-brain`); o MCP do Hermes é local, em `127.0.0.1:8082`. O MCP para agentes externos na porta 8447 é opcional e hoje **não está publicado**.

## Operação

Tudo roda no `systemd`: serviços `api` e `mcp` sempre ligados, e tarefas de timer para saldos (de hora em hora, aos :05), extratos (06:00 e 14:00), avisos (15 min), Telegram (5 min), backup (03:30) e exportação semanal (domingo 04:00). Horários em America/Sao_Paulo.

**Situação:** `api`, `mcp` e os timers de saldos, extratos, avisos, Telegram e backup ficam **ligados**. O timer de **exportação** está **desligado**: espera `/etc/gabi-finance/backup.pub`, a chave pública que cifra o pacote semanal. Até a exportação voltar, os backups ficam só no disco da própria VPS.

```bash
systemctl is-active gabi-finance-api gabi-finance-mcp
systemctl list-timers 'gabi-finance-*'
journalctl -u gabi-finance-extratos -n 30 --no-pager -o cat
```

Horários, logs, avisos, rotação de segredos e falhas comuns: [`docs/operacao.md`](docs/operacao.md). Procedimentos (acesso, restaurar o banco, backup fora da VPS, tokens do MCP, Hermes): [`docs/runbook.md`](docs/runbook.md).

## Desenvolvimento

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.lock pytest ruff
.venv/bin/python -m pytest -q                  # a suíte inteira (Python)
.venv/bin/ruff check gabi tools tests          # lint
cd painel && npm ci && npx vitest run && npm run build
```

- Esquema só muda por **migração nova** em `migrations/` (nunca editar uma antiga). `tests/test_migracao_corte.py` obriga decidir se uma tabela nova fica no inventário.
- `docs/api.md` e `docs/openapi.json` são **gerados** (`python -m tools.gerar_docs_api`); um teste falha se ficarem velhos. A lista de ferramentas do Hermes em `docs/fontes/hermes.md` também (`python -m tools.gerar_hermes`).
- `tests/test_docs.py` confere que todo módulo de `gabi/`, toda ferramenta MCP e toda tabela do banco aparecem em [`modulos.md`](docs/modulos.md), [`mcp.md`](docs/mcp.md) e [`dados.md`](docs/dados.md).
- **Regra de ouro:** nenhum teste financeiro é apagado ou enfraquecido para o código passar.

## Mapa da documentação

| Quero... | Leia |
|---|---|
| Entender o desenho em uma página | [`docs/ARQUITETURA.md`](docs/ARQUITETURA.md) |
| Saber por que o repositório existe e o que saiu | [`docs/adr/039-corte-gabi-finance.md`](docs/adr/039-corte-gabi-finance.md) e [`docs/corte/costuras.md`](docs/corte/costuras.md) |
| Ver como foi a virada de 17/11 (histórico; serve de modelo para reinstalar) | [`docs/virada.md`](docs/virada.md) |
| Ver a situação e as pendências | [`docs/STATUS.md`](docs/STATUS.md) |
| Operar no dia a dia | [`docs/operacao.md`](docs/operacao.md) e [`docs/runbook.md`](docs/runbook.md) |
| Achar o que cada módulo faz | [`docs/modulos.md`](docs/modulos.md) |
| Entender as tabelas | [`docs/dados.md`](docs/dados.md) |
| Ver as ferramentas do agente | [`docs/mcp.md`](docs/mcp.md), [`docs/fontes/hermes.md`](docs/fontes/hermes.md) |
| Ver as rotas da API | [`docs/api.md`](docs/api.md) (gerado) e [`docs/openapi.json`](docs/openapi.json) |
| Entender as telas | [`docs/painel.md`](docs/painel.md) |
| Conhecer a fonte externa | [`docs/fontes/mcpai.md`](docs/fontes/mcpai.md) |
| Ler as decisões antigas | [`docs/adr/`](docs/adr/README.md) |
| Ver o desenho e o plano do corte | [`docs/superpowers/specs/2026-11-17-gabi-finance-design.md`](docs/superpowers/specs/2026-11-17-gabi-finance-design.md) e [`docs/superpowers/plans/2026-11-17-gabi-finance-corte.md`](docs/superpowers/plans/2026-11-17-gabi-finance-corte.md) |
| Consultar o histórico do tempo do `gabi-brain` | [`docs/historico/`](docs/historico/) |
