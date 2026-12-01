# Status

Última atualização: 01/12/2026 (conferido na VPS; a remoção do Nibo está pronta na branch `remove-nibo`, ainda não instalada).

## Onde estamos

| Etapa | Estado |
|---|---|
| Corte do `gabi-brain` em `gabi-finance` (código, banco, painel, MCP, deploy, documentação) | **Concluído** (merge 649c03a em 17/11/2026) |
| Instalação na VPS (usuários, pastas, código, unidades) | **Concluída em 17/11/2026**; reinstalado por cima em 18/11 e 24/11. O código de `/opt/gabi-finance` é idêntico ao da `main` |
| Virada (cópia do banco, conferência lado a lado, ligar, Hermes) | **Concluída na noite de 17/11/2026** ([`virada.md`](virada.md), hoje histórico). O Hermes usa o MCP `gabi_finance`; o `gabi-brain` roda com `GABI_SEM_FINANCEIRO=1` e sem os timers de extratos, saldos e notas |
| Esquema do banco | Migração **0093** aplicada (24/11/2026); dados até 30/11/2026 (5.795 lançamentos e 119 compromissos em 01/12) |
| Etapa 3 do `esper-brain` (coletor, digestão, Hermes lendo o markdown) | Fora deste repositório; o Hermes já carrega o MCP `esper_brain` |

## Unidades

Na VPS hoje (antes de instalar a remoção do Nibo): ligados `fontes`, `api`, `mcp` e os timers de saldos, extratos, avisos, Telegram e backup; **desligados** os timers de notas e de exportação (falta `backup.pub`). **Depois de instalar a branch `remove-nibo`:** `fontes` e o timer de notas deixam de existir (o instalador os desliga e remove); ficam `api`, `mcp` e os timers de saldos, extratos, avisos, Telegram e backup, e a exportação segue desligada.

## Pendências conhecidas

- **Nibo removido do código (decisão do Ricardo, 01/12/2026), na branch `remove-nibo`, NÃO mergeada nem instalada.** Saíram a ponte `fontes` (serviço e usuário `gabifinance-fontes`), o timer e o importador de notas, a previsão por NFS-e, o casamento nota-crédito, as rotas `/cobrar/notas`, `/cobrar/previsao`, `/cobrar/recebimentos` e `/cadastros/nibo`, a tela Notas a receber, os campos `nibo_*` e as tabelas `nota_fiscal` e `recebimento_nota` (migração 0094). O "a receber" é a **estimativa do Ricardo** (`receber_manual`: valor, data e pagador); o Open Finance só confirma se entrou crédito, e **transferência entre contas dele não é entrada** (corrigido: o casamento agora ignora crédito `neutro`). A projeção de caixa passou a usar essas estimativas como entradas, o alerta de atraso olha as estimativas vencidas e o KPI "A receber" do Resumo mostra o que falta (antes era sempre `null`). Verificado: 1441 testes Python, 118 do painel, lint e build.
- **Instalar a remoção (passos do dono, só com ok):** (1) merge de `remove-nibo` na `main`; (2) `cd painel && npm ci && npm run build`; (3) `sudo bash deploy/instalar.sh --confirmo-backup-exportado` (faz backup do banco antes, desliga e remove a ponte e o timer de notas); (4) `sudo systemctl restart gabi-finance-api gabi-finance-mcp` **logo em seguida** ao passo 3: a migração 0094 **apaga** as tabelas de notas e roda na subida de qualquer processo, inclusive de um timer (Telegram a cada 5 min, avisos a cada 15) que dispare entre o passo 3 e este; até o restart, a API antiga pode errar nas telas de notas, que já não existem. O backup do passo 3 é a volta; (5) `sudo systemctl restart hermes-gateway` (as descrições das ferramentas mudaram; depois `/new`); (6) conferir `systemctl --failed`. Resíduos que o instalador não apaga: `/etc/gabi-finance/nibo.env` (+ `.bak`), o usuário `gabifinance-fontes` e `/var/lib/gabi-finance/notas` (PDF e XML das notas).
- **Recorrentes do a receber removidos (decisão do Ricardo, 01/12/2026):** o bloco "Quem costuma pagar todo mês" (o módulo `esperados`, que deduzia pagadores regulares do histórico do extrato) saiu da tela, da API e da agenda financeira. A linha "A receber atrasado" da agenda da manhã agora vem das estimativas vencidas. **Ficou** a análise `analise.recorrentes` (ferramenta MCP `financeiro_recorrentes`, assinaturas, desvios e a previsão): é outra coisa e é protegida por testes de referência.
- **Exportação semanal para fora da VPS desligada:** falta `/etc/gabi-finance/backup.pub`. Enquanto isso o backup diário (03:30, com teste de restauração) fica só na própria máquina. Religar: pôr a chave pública e `sudo systemctl enable --now gabi-finance-exportacao.timer`.
- **MCP para agentes externos (porta 8447):** opcional e hoje não publicado; o painel está em `https://gabi-brain.tail985643.ts.net:8446`.
- **Agenda financeira degradada** desde a virada: as tabelas `agenda_evento` e `agenda_fonte` ficam, mas nada as alimenta. Decisão da etapa 3. Ver [`operacao.md`](operacao.md#limitação-conhecida-agenda-financeira).
- **Dinheiro duplicado no `gabi-brain`:** o brain ainda carrega o código financeiro de quando era um só (`gabi/dinheiro/`), embora desligado por `GABI_SEM_FINANCEIRO`. Remover esse código do brain é uma decisão futura; até lá, a fonte de verdade do dinheiro é este repositório e este banco.

## Histórico

O status e o backlog do tempo do `gabi-brain` estão preservados em [`historico/gabi-brain/`](historico/gabi-brain/) (`STATUS-ate-2026-11-17.md`, `BACKLOG.md`, `HANDOFF.md`, `PLANO-DEFINITIVO.md`). Nada daquilo é backlog deste repositório.
