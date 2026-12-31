# Guia de Uso Completo — Pandora *by AuronForge*

> **Crie uma vez. Equipe todas as IAs.**  
> Passo a passo prático para usar a **Web UI (`:4305`)**, a **CLI `pandora`**, os **9 Adaptadores**, **Packs**, **Quarentena**, **Drift Bidirecional**, **Rollback SemVer**, **Export/Import `.zip`** e **Docker Compose**.

---

## 1. Primeiro Setup (Local em 2 minutos)

### 1.1 Inicializar o Vault
```powershell
cd C:\caminho\para\pandora
node --experimental-strip-types packages\pandora-cli\src\cli.ts init --vault .\.pandora-demo --seed-demo
```
Isso cria o Vault com 2 Skills (`appsec-pr-review`, `clean-api-designer`), 1 Agente (`auronforge-architect`) e 1 Starter Pack (`auronforge-starter`).

### 1.2 Subir a Web UI + API + MCP HTTP na porta `4305`
```powershell
cd apps\pandora-web
npm.cmd install
npm.cmd run build
cd ..\..
python services\pandora-core\run_http.py --vault .\.pandora-demo --host 127.0.0.1 --port 4305
```
Abra **`http://127.0.0.1:4305`** no navegador.

---

## 2. Criando, Editando e Versionando Skills e Agentes

### Pela Web UI (`Catálogo & Editor`)
1. Clique em **Nova Skill** ou **Novo Agente**.
2. Preencha Nome, Descrição, Tags, Triggers e o corpo em Markdown. Para Agentes, defina `Model Tier` (`fast`, `balanced` ou `reasoning`) e `Tools` (`read`, `search`, `edit`, `terminal`).
3. Salve. Abaixo do editor, use **Preview Compilado por Provedor** para ver exatamente como a Pandora traduz o item para `claude`, `codex`, `antigravity`, `gemini`, `jarvis`, `ultron`, `cursor`, `copilot` ou `windsurf`.
4. Cada edição cria automaticamente um snapshot na seção **Histórico de Revisões SemVer** (`v1.0.0 → v1.0.1`). Clique em **Restaurar** em qualquer revisão para fazer rollback.

### Pela CLI
```powershell
# Criar uma Skill
node --experimental-strip-types packages\pandora-cli\src\cli.ts create `
  --vault .\.pandora-demo `
  --type skill `
  --name "SQL Tuning Expert" `
  --desc "Analisa planos EXPLAIN e índices compostos" `
  --tags "sql,postgres" `
  --body "# SQL Tuning`nSempre valide EXPLAIN ANALYZE antes de criar índices."

# Buscar (Busca Híbrida RRF: BM25 + vetores locais)
node --experimental-strip-types packages\pandora-cli\src\cli.ts search "explain sql" --vault .\.pandora-demo

# Histórico e Rollback
node --experimental-strip-types packages\pandora-cli\src\cli.ts history sql-tuning-expert --vault .\.pandora-demo
node --experimental-strip-types packages\pandora-cli\src\cli.ts rollback sql-tuning-expert --rev 1 --vault .\.pandora-demo
```

---

## 3. Sincronizando com os 9 Provedores & Drift Bidirecional

### Cópia Gerenciada (Padrão) vs. `--symlink`
- **Cópia Gerenciada (Padrão):** compila o conteúdo exato do provedor, grava no destino e registra o hash SHA-256 em `.pandora/index.db`. Funciona no Windows sem privilégios de Administrador, nunca apaga skills instaladas manualmente fora da Pandora e permite detectar alterações (*drift*).
- **`--symlink` (Opcional):** cria symlink para skills compatíveis com `SKILL.md` quando o SO permite (faz fallback automático para cópia se o Windows retornar `EPERM`).

### Sincronizar via CLI
```powershell
# Simular (Dry-Run) sem gravar nada
node --experimental-strip-types packages\pandora-cli\src\cli.ts sync `
  --vault .\.pandora-demo `
  --providers claude,codex,antigravity,cursor,copilot,windsurf `
  --scope project `
  --project C:\projetos\meu-app `
  --dry-run

# Aplicar sincronização
node --experimental-strip-types packages\pandora-cli\src\cli.ts sync `
  --vault .\.pandora-demo `
  --providers claude,codex,antigravity,jarvis,ultron `
  --scope project `
  --project C:\projetos\meu-app
```

### Detectar Drift, Ver Diff e Puxar de Volta (`Pull`)
Se você editou uma skill diretamente em `.claude/skills/...`:
```powershell
# Verificar status e drift
node --experimental-strip-types packages\pandora-cli\src\cli.ts status --vault .\.pandora-demo

# Ver diff linha a linha
node --experimental-strip-types packages\pandora-cli\src\cli.ts diff appsec-pr-review --provider claude --vault .\.pandora-demo

# Puxar a alteração do Claude de volta para a Pandora (gera nova revisão SemVer)
node --experimental-strip-types packages\pandora-cli\src\cli.ts pull appsec-pr-review --provider claude --vault .\.pandora-demo
```
Na Web UI, tudo isso está na aba **Provedores & Sync** com os botões **Diff** e **Pull**.

---

## 4. Importando Vaults Existentes (`Adopt`)

Para consolidar skills e agentes que você já possui em `~/.claude`, `~/.agents`, `~/.codex`, `~/.gemini` ou no projeto atual:
```powershell
node --experimental-strip-types packages\pandora-cli\src\cli.ts adopt --vault .\.pandora-demo --project C:\projetos\meu-app
```

---

## 5. Packs por Projeto (Coleções)

Agrupe Skills + Agentes + Provedores para equipar qualquer repositório novo em 1 comando:
```powershell
node --experimental-strip-types packages\pandora-cli\src\cli.ts pack create `
  --vault .\.pandora-demo `
  --name "Backend AppSec" `
  --skills appsec-pr-review,clean-api-designer `
  --agents auronforge-architect `
  --providers claude,codex,antigravity

node --experimental-strip-types packages\pandora-cli\src\cli.ts pack apply backend-appsec `
  --vault .\.pandora-demo `
  --scope project `
  --project C:\projetos\novo-servico
```

---

## 6. Clonando da Internet, Quarentena & Upstream Upgrade

Todo item clonado da internet entra em **`quarantine/`** com relatório do **Security Scanner** e fica bloqueado para sincronização até aprovação explícita:

```powershell
# Clonar de GitHub (repo, subpasta /tree/... ou arquivo /blob/...), Gist ou URL raw
node --experimental-strip-types packages\pandora-cli\src\cli.ts clone `
  https://github.com/owner/repo/tree/main/skills/minha-skill `
  --vault .\.pandora-demo

# Revisar e aprovar (quarantine -> active)
node --experimental-strip-types packages\pandora-cli\src\cli.ts show minha-skill --vault .\.pandora-demo
node --experimental-strip-types packages\pandora-cli\src\cli.ts approve minha-skill --vault .\.pandora-demo

# Verificar e aplicar atualizações futuras da origem
node --experimental-strip-types packages\pandora-cli\src\cli.ts upgrade minha-skill --check --vault .\.pandora-demo
node --experimental-strip-types packages\pandora-cli\src\cli.ts upgrade minha-skill --vault .\.pandora-demo
```

---

## 7. Portabilidade `.zip`, Team Git Sync & Docker Self-Hosted

```powershell
# Exportar Vault inteiro com checksums SHA-256
node --experimental-strip-types packages\pandora-cli\src\cli.ts export --vault .\.pandora-demo --out backup-pandora.zip

# Importar em outra máquina (verifica SHA-256 e passa pelo Security Scanner)
node --experimental-strip-types packages\pandora-cli\src\cli.ts import backup-pandora.zip --vault C:\meu-novo-vault

# Team Git Sync (quando o Vault for um repositório Git)
node --experimental-strip-types packages\pandora-cli\src\cli.ts git-sync --vault C:\meu-vault-git

# Deploy Self-Hosted com Docker Compose na porta 4305
Copy-Item .env.example .env
docker compose up -d --build
```
