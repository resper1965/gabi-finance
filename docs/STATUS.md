# Status

Última atualização: 01/12/2026.

## Situação

- Em produção desde 17/11/2026, com banco, usuário e portas próprios. O código instalado em `/opt/gabi-finance` é o da `main`.
- Esquema do banco na migração **0094**; o Hermes usa o MCP `gabi_finance` (33 ferramentas) para tudo o que é dinheiro.
- Convive com o `gabi-brain` (agenda, e-mail, Teams, contatos, documentos, atividades, avisos não financeiros) e o `esper-brain` (contexto da vida em markdown). Cada assunto tem um dono só.

## Unidades

Ligados: `api`, `mcp` e os timers de saldos, extratos, avisos, Telegram e backup. **Desligado:** o timer de exportação semanal. Quadro completo em [`operacao.md`](operacao.md).

## Pendências

- **Exportação semanal para fora da VPS desligada:** falta `/etc/gabi-finance/backup.pub`. Enquanto isso o backup diário (03:30, com teste de restauração) fica só na própria máquina. Religar: pôr a chave pública e `sudo systemctl enable --now gabi-finance-exportacao.timer`.
- **Agenda financeira sem fonte de eventos:** `agenda_evento` e `agenda_fonte` não são alimentadas por este serviço. Ver [`operacao.md`](operacao.md#limitação-conhecida-agenda-financeira).
- **MCP para agentes externos (porta 8447):** opcional e não publicado; o painel está em `https://gabi-brain.tail985643.ts.net:8446`.
