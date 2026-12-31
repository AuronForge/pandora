# Changelog — Pandora *by AuronForge*

## [0.0.1] - 2026-12-31 (Beta — Ondas 1 a 4)

### Added (Onda 4 — Cloud / Self-Hosted & Team Ready)
- **Portabilidade `.zip` verificada por SHA-256 (`storage/portability.py`):** exportação e importação completa de Skills, Agentes e Packs com validação de integridade, bloqueio de *path traversal* e Security Scanner automático (`pandora export`, `pandora import`, `GET /api/bundle/export` e botão na Web UI).
- **Team Git Sync (`pandora git-sync` / `POST /api/git/sync`):** sincronização de equipe baseada em Git (`commit + pull --rebase + push` + reindexação automática).
- **SSO do Hub AuronForge & RBAC (`security/hub_sso.py`):** endpoints `/api/hub/manifest`, `/api/hub/handoff` e `/api/hub/identity` assinados com HMAC-SHA256 + suporte a escopo `admin`, `role`, `team` e `allowedTags` nos tokens `pnd_...`.
- **Self-Hosted Deploy:** `Dockerfile` multi-stage (Node 22 + Python 3.12), `docker-compose.yml` com volume `pandora_data` e `.env.example` na porta `4305`.

### Added (Onda 3)
- **Busca Híbrida RRF (`search/hybrid.py`):** fusão Reciprocal Rank Fusion combinando **SQLite FTS5 (BM25)** + vetores locais TF-IDF/n-gramas (interface plugável `EmbeddingProvider`, zero dependências externas).
- **Upstream Upgrade (`pandora upgrade` / `pandora_check_update` / `pandora_upgrade`):** verifica atualizações na origem (GitHub/Gist/URL/pasta), exibe diff unificado, executa o Security Scanner e envia automaticamente para quarentena caso detecte risco.
- **MCP `Streamable HTTP` (`POST /mcp`) & Tokens `pnd_...`:** transporte HTTP remoto com `Mcp-Session-Id` e autenticação Bearer por escopo (`read` vs `write`) gerenciável via API, CLI (`pandora token`) e Web UI.
- **Telemetria Local (`usage_logs`):** painel de Top Skills/Agentes e acessos por canal (`mcp`, `web`, `cli`) via `pandora analytics`, `pandora_analytics` e aba **MCP Setup** da Web UI (total: **19 tools MCP**).

### Added (Onda 2)
- **Collections / Packs por Projeto:** CRUD de Packs (`packs/*.json`) agrupando `skills[]`, `agents[]` e `providers[]`, pack demo `auronforge-starter`, aba **Packs** na Web UI, comandos `pandora pack` na CLI e tools MCP (`pandora_pack_list`, `pandora_pack_create`, `pandora_pack_apply`).
- **Novos Adaptadores de IDE (total de 9 provedores):** **Cursor IDE** (`.cursor/skills/` + `.cursor/rules/*.mdc`), **GitHub Copilot (VS Code)** (`.github/skills/` + `.github/agents/*.agent.md`) e **Windsurf** (`.windsurf/rules/*.md`).
- **Drift Bidirecional (Diff & Pull):** diff unificado linha a linha (`pandora diff`, `pandora_diff`) e importação de edições manuais do provedor de volta para a Pandora (`pandora pull`, `pandora_pull`, botões **Diff** e **Pull** na Web UI).
- **Versionamento SemVer & Histórico com Rollback:** snapshots automáticos em `item_revisions`, incremento patch SemVer, visualização de histórico e restauração em 1 clique (`pandora history`, `pandora rollback`, `pandora_history`).

### Changed
- **Porta padrão oficial:** alterada de `4320` para **`4305`** no servidor HTTP (`run_http.py`), CLI (`pandora ui`), proxy Vite e documentação.

### Added (Onda 1 — MVP)
- **Core Python (`services/pandora-core`):** Vault Local-First em Markdown + YAML frontmatter (`SKILL.md` / `AGENT.md`), índice SQLite FTS5 reconstruível e CRUD completo.
- **Motor de Adaptadores (6 provedores):** **Claude CLI**, **ChatGPT/Codex**, **Antigravity (`agy`)**, **Gemini CLI**, **Jarvis** e **Ultron** com Cópia Gerenciada (SHA-256), detecção de *drift*, flag opcional `--symlink` e `adopt` de vaults locais.
- **Clonagem & Quarentena de Segurança:** importação de GitHub (repo/tree/blob), Gist, URL raw e diretórios locais com **Security Scanner** (secrets, comandos destrutivos, prompt injection e arquivos executáveis) e fluxo de aprovação explícita.
- **MCP-First (`stdio`):** servidor JSON-RPC 2.0 com 10 tools (`pandora_search`, `pandora_list`, `pandora_get`, `pandora_create`, `pandora_update`, `pandora_delete`, `pandora_clone`, `pandora_approve`, `pandora_sync`, `pandora_status`), resources e prompts.
- **SDK & CLI TypeScript (`packages/pandora-sdk`, `packages/pandora-cli`):** cliente tipado + CLI completa com banner ANSI oficial.
- **Web UI React + Vite (`apps/pandora-web`):** catálogo, editor, preview compilado por provedor, Sync/Adopt/Drift, Clone/Quarentena, MCP Setup e tema Claro/Escuro com design tokens oficiais **Pandora Vault**.
- **Brand Kit & Contratos:** `brand/` (logos SVG, tokens CSS/JSON/Tailwind, banner CLI) e `contracts/schemas/`.
