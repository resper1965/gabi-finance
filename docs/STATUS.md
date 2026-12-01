# Status

Última atualização: 01/12/2026 (a remoção do Nibo e dos recorrentes está instalada e conferida na VPS).

## Onde estamos

| Etapa | Estado |
|---|---|
| Corte do `gabi-brain` em `gabi-finance` (código, banco, painel, MCP, deploy, documentação) | **Concluído** (merge 649c03a em 17/11/2026) |
| Instalação na VPS (usuários, pastas, código, unidades) | **Concluída em 17/11/2026**; reinstalado por cima em 18/11 e 24/11. O código de `/opt/gabi-finance` é idêntico ao da `main` |
| Virada (cópia do banco, conferência lado a lado, ligar, Hermes) | **Concluída na noite de 17/11/2026** ([`virada.md`](virada.md), hoje histórico). O Hermes usa o MCP `gabi_finance`; o `gabi-brain` roda com `GABI_SEM_FINANCEIRO=1` e sem os timers de extratos, saldos e notas |
| Esquema do banco | Migração **0093** aplicada (24/11/2026); dados até 30/11/2026 (5.795 lançamentos e 119 compromissos em 01/12) |
| Etapa 3 do `esper-brain` (coletor, digestão, Hermes lendo o markdown) | Fora deste repositório; o Hermes já carrega o MCP `esper_brain` |

## Unidades

Ligados: `api`, `mcp` e os timers de saldos, extratos, avisos, Telegram e backup. **Desligado:** o timer de exportação (falta `/etc/gabi-finance/backup.pub`). A ponte `fontes` e o timer de notas foram removidos pelo instalador.

## Pendências conhecidas

- **Nibo removido (decisão do Ricardo, 01/12/2026): INSTALADO em 01/12/2026 (commit e3dd32a, merge 1e1d901 na `main`, sem push).** Saíram a ponte `fontes` (serviço), o timer e o importador de notas, a previsão por NFS-e, o casamento nota-crédito, as rotas `/cobrar/notas`, `/cobrar/previsao`, `/cobrar/recebimentos` e `/cadastros/nibo`, a tela Notas a receber, os campos `nibo_*` e as tabelas `nota_fiscal` e `recebimento_nota` (migração 0094, aplicada). O "a receber" é a **estimativa do Ricardo** (`receber_manual`: valor, data e pagador); o Open Finance só confirma se entrou crédito, e **transferência entre contas dele não é entrada** (o casamento agora ignora crédito `neutro`). A projeção de caixa usa essas estimativas como entradas, o alerta de atraso e a linha "A receber atrasado" da agenda olham as estimativas vencidas, e o KPI "A receber" do Resumo mostra o que falta. Verificado na VPS: esquema 0094, dados intactos (5.795 lançamentos, 119 compromissos), integridade `ok`, zero erros nos logs, chamada real `financeiro_a_receber` pelo Hermes.
- **Backup da volta:** `/var/backups/gabi-finance/gabi.db.antes-remove-nibo-2026-12-01-1444` (consistente, integridade `ok`, com as 248 notas e 236 recebimentos que a migração apagou) e o backup que o instalador faz antes de trocar o código. Os dois ficam só na VPS (a exportação para fora está desligada).
- **Resíduos na VPS (não apagados):** `/etc/gabi-finance/nibo.env` e `nibo.env.bak-2026-11-18` (token do Nibo, segredo: só o Ricardo apaga) e o usuário de sistema `gabifinance-fontes` (sem uso).
- **Recorrentes do a receber removidos (decisão do Ricardo, 01/12/2026):** o bloco "Quem costuma pagar todo mês" (o módulo `esperados`, que deduzia pagadores regulares do histórico do extrato) saiu da tela, da API e da agenda financeira. A linha "A receber atrasado" da agenda da manhã agora vem das estimativas vencidas. **Ficou** a análise `analise.recorrentes` (ferramenta MCP `financeiro_recorrentes`, assinaturas, desvios e a previsão): é outra coisa e é protegida por testes de referência.
- **Exportação semanal para fora da VPS desligada:** falta `/etc/gabi-finance/backup.pub`. Enquanto isso o backup diário (03:30, com teste de restauração) fica só na própria máquina. Religar: pôr a chave pública e `sudo systemctl enable --now gabi-finance-exportacao.timer`.
- **MCP para agentes externos (porta 8447):** opcional e hoje não publicado; o painel está em `https://gabi-brain.tail985643.ts.net:8446`.
- **Agenda financeira degradada** desde a virada: as tabelas `agenda_evento` e `agenda_fonte` ficam, mas nada as alimenta. Decisão da etapa 3. Ver [`operacao.md`](operacao.md#limitação-conhecida-agenda-financeira).
- **Dinheiro duplicado no `gabi-brain`:** o brain ainda carrega o código financeiro de quando era um só (`gabi/dinheiro/`), embora desligado por `GABI_SEM_FINANCEIRO`. Remover esse código do brain é uma decisão futura; até lá, a fonte de verdade do dinheiro é este repositório e este banco.

## Histórico

O status e o backlog do tempo do `gabi-brain` estão preservados em [`historico/gabi-brain/`](historico/gabi-brain/) (`STATUS-ate-2026-11-17.md`, `BACKLOG.md`, `HANDOFF.md`, `PLANO-DEFINITIVO.md`). Nada daquilo é backlog deste repositório.
