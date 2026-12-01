# Fechamento das pendências da VPS Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Fechar o que sobrou depois da remoção do Nibo: publicar o código, tirar da VPS o que não serve a nada, religar o Google do brain e ligar a exportação de backup para fora da VPS.

**Architecture:** Tarefas independentes, as que não dependem do Ricardo primeiro (1 a 4); as duas que precisam das mãos dele (5 e 6) usam uma página de uso único só na Tailscale, porque ele não consegue colar no terminal. Nada toca em segredo: tokens só são gravados pela ferramenta do próprio projeto, e o `nibo.env` fica.

**Tech Stack:** git, systemd, SQLite, gpg 2.4.4, Python 3 (`http.server`), Tailscale, `tools.obter_token_google` do gabi-brain.

**Spec:** `docs/STATUS.md` (pendências), `/home/ricardo/PASSO-A-PASSO-REAUTORIZAR-GOOGLE.md`, `docs/runbook.md` (exportação, passo 1 a 3).

## Global Constraints

- Segredos: o Ricardo coloca; nada de ler, imprimir, rotacionar ou apagar (inclui `/etc/gabi-finance/nibo.env` e `.bak`).
- Nada apaga dado sem backup verificado; nada envia para fora sem ele.
- Páginas de recebimento: só no IP da Tailscale (`100.68.180.57`), caminho com token aleatório, validação estrita do formato, uma vez só, 15 minutos no máximo.
- A página nunca roda como root; quem instala em `/etc` é `sudo install` depois, por mim.
- Resumos curtos; o que já foi decidido não se reabre.

## Review Focus

- Push recusado (histórico divergente no `origin`): parar e relatar, nunca `--force`.
- Desligar o nginx quebraria algo que escuta 80 ou 443: conferir `ss` antes e depois.
- Página de recebimento aceitando lixo ou exposta: só aceita o formato esperado; testar com entrada inválida.
- Chave pública sem poder ser verificada ponta a ponta (a privada é dele): verificar o destinatário do pacote com `gpg --list-packets`, não a decifragem.
- Google em modo *Testing*: o token novo morre em 7 dias; sem publicar o app, o problema volta.

---

### Task 1: Publicar o gabi-finance

**Files:** `docs/superpowers/plans/2026-12-01-fechamento-pendencias-vps.md` (este plano)

- [ ] **Step 1: Commit do plano** em `~/gabi-finance` (`git add` só este arquivo; autor `Claude <noreply@anthropic.com>`).
- [ ] **Step 2: Conferir o remoto**: `git fetch origin && git status -sb`; esperado `ahead 4`, sem `behind`.
- [ ] **Step 3: Push**: `git push origin main`; esperado: `main -> main` sem `rejected`. Se rejeitar, parar.
- [ ] **Step 4: Verificar**: `git ls-remote origin main` igual a `git rev-parse main`.

### Task 2: Desligar o nginx morto

**Files:** nenhum no repositório; unidade `nginx.service`.

**Interfaces:** Consumes: `/etc/nginx/sites-enabled` e `conf.d` vazios (conferido).

- [ ] **Step 1: Provar que ninguém depende dele**: `ss -tlnp | grep -E ':(80|443) '` mostra só o `tailscaled` em `100.68.180.57:443`; nada escuta `0.0.0.0:80`.
- [ ] **Step 2: Desabilitar**: `sudo systemctl disable nginx` (não `mask`: reversível com `enable`).
- [ ] **Step 3: Verificar**: `systemctl is-enabled nginx` = `disabled`; `systemctl reset-failed nginx`; `systemctl --failed` não lista mais o nginx.

### Task 3: Remover o usuário `gabifinance-fontes`

**Files:** nenhum; usuário e grupo de sistema.

- [ ] **Step 1: Provar que não é dono de nada**: `sudo find / -xdev \( -user gabifinance-fontes -o -group gabifinance-fontes \)` vazio (conferido) e nenhuma unidade o cita: `grep -rl gabifinance-fontes /etc/systemd`.
- [ ] **Step 2: Remover**: `sudo userdel gabifinance-fontes` (leva o grupo do mesmo nome se vazio; senão `sudo groupdel`).
- [ ] **Step 3: Verificar**: `id gabifinance-fontes` falha; `systemctl is-active gabi-finance-api gabi-finance-mcp` = `active active`.

### Task 4: Marcar o Nibo como descartado no gabi-brain

**Files:**
- Modify: `/home/ricardo/gabi-brain/docs/BACKLOG.md` (linhas A7 e C3), `/home/ricardo/gabi-brain/docs/STATUS.md`
- Test: suíte de docs do gabi-brain

- [ ] **Step 1: Editar** A7 e C3 para status `✅ descartado em 01/12/2026 (o Nibo não vai mais ser usado; a fonte vive só no gabi-finance, já removida)` e mover para "Obsoleto (não fazer)" a nota sobre `NIBO_TOKEN`; uma linha no STATUS.
- [ ] **Step 2: Testar**: `cd ~/gabi-brain && .venv/bin/python -m pytest -q tests -k docs` passa.
- [ ] **Step 3: Commit** em `main` do gabi-brain (autor `Claude <noreply@anthropic.com>`), sem push (o brain não foi pedido).

### Task 5: Religar o Google (`resper@gmail.com`)

**Files:** nenhum; `/etc/gabi/google.env` é gravado só por `tools.obter_token_google --gravar`.

**Interfaces:** Produces: `GOOGLE_REFRESH_RESPER_GMAIL_COM` renovado.

- [ ] **Step 1 (Ricardo): publicar o app OAuth** em Google Cloud Console > Tela de consentimento > **Publicar app** (sai do modo *Testing*). Sem isto o token morre em 7 dias.
- [ ] **Step 2: Subir a página de recebimento** (`recebe_texto.py`, porta 8766) com validador: texto começa com `http://localhost:8765` e contém `code=`; grava em `~/google-url-recebida.txt` (0600).
- [ ] **Step 3: Rodar a ferramenta em segundo plano** com `stdin` de um FIFO: `sudo -n /opt/gabi-brain/venv/bin/python -m tools.obter_token_google resper@gmail.com --env /etc/gabi/google.env --gravar < fifo > saida.log`; ler **só** o link de consentimento do `saida.log` e entregá-lo ao Ricardo.
- [ ] **Step 4 (Ricardo): autorizar** no navegador, copiar a URL da página de erro em `localhost:8765` e colar na página de recebimento.
- [ ] **Step 5: Alimentar o FIFO** com a URL recebida e apagar o arquivo; esperado no `saida.log`: `Pronto. ... gravado em /etc/gabi/google.env`.
- [ ] **Step 6: Aplicar e testar**: `sudo systemctl restart gabi-brain-fontes && sudo systemctl start gabi-brain-contatos`; `journalctl -u gabi-brain-contatos --since -3min -o cat` sem `token recusado`; `systemctl is-failed gabi-brain-contatos` = `active`/`inactive`, não `failed`.

### Task 6: Ligar a exportação de backup (finance e brain)

**Files:** `/etc/gabi-finance/backup.pub`, `/etc/gabi/backup.pub` (644, `root:root`); timers `gabi-finance-exportacao.timer`, `gabi-brain-exportacao.timer`.

**Interfaces:** Consumes: `gabi.exportacao.exportar(con, destino_dir, chave_publica, hoje)`; gera `*.sqlite.gpg` em `/var/backups/<app>/exportacao`.

- [ ] **Step 1 (Ricardo, no PowerShell com Gpg4win):** `gpg --quick-generate-key ricardo-gabi-backup` e `gpg --armor --export ricardo-gabi-backup | clip` (a privada fica na máquina dele).
- [ ] **Step 2: Subir a página** (porta 8767): aceita só um bloco `-----BEGIN PGP PUBLIC KEY BLOCK-----` até 16 KB; grava em `~/backup.pub-recebida`.
- [ ] **Step 3: Validar o que chegou**: `gpg --show-keys ~/backup.pub-recebida` lista exatamente uma chave pública, sem parte secreta.
- [ ] **Step 4: Instalar nos dois lugares**: `sudo install -m 644 -o root -g root ~/backup.pub-recebida /etc/gabi-finance/backup.pub` e o mesmo para `/etc/gabi/backup.pub`.
- [ ] **Step 5: Ligar e exercitar**: `sudo systemctl enable --now gabi-finance-exportacao.timer gabi-brain-exportacao.timer`; `sudo systemctl start gabi-finance-exportacao gabi-brain-exportacao`; esperado: um `.sqlite.gpg` (0600) em cada pasta, rodada `exportacao` `ok`.
- [ ] **Step 6: Verificar sem a privada**: `gpg --list-packets <pacote>` mostra o `keyid` da chave dele como destinatário; nenhum arquivo em claro na pasta de saída.
- [ ] **Step 7: Atualizar docs**: `STATUS.md` do finance (exportação ligada) e `docs/BACKLOG.md` do brain (H7).

### Task 7: Fechamento

- [ ] **Step 1: Estado final**: `systemctl --failed` sem `nginx` e sem `gabi-brain-contatos`; só pode restar `systemd-networkd-wait-online` (benigno: a rede sobe pelo cloud-init).
- [ ] **Step 2: Memória**: atualizar `gabi-finance-e-o-novo-desenho.md` com o que ficou feito e o que ficou com o Ricardo.
- [ ] **Step 3: Relato curto**: o que foi feito, o que depende dele (`/new` no Telegram e no WhatsApp) e o que ficou de propósito (`nibo.env`).

## Auto-revisão

- **Cobertura:** cada pendência apontada na conversa tem tarefa: push (1), nginx (2), usuário (3), docs do brain (4), Google (5), exportação (6), `/new` e `nibo.env` ficam no relato (7).
- **Fora do escopo, de propósito:** `systemd-networkd-wait-online` (mexer pode atrasar o boot da VPS), regras 80/443 do `ufw` (nada escuta lá; fechar é decisão de segurança dele) e o código de Nibo dentro do gabi-brain (módulo grande, sem pedido).
