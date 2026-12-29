# Changelog — Pandora *by AuronForge*

## [0.0.1] - 2026-12-29 (Beta — Onda 1 / MVP)

### Added
- **Core Python (`services/pandora-core`):** Vault Local-First em Markdown + YAML frontmatter (`SKILL.md` / `AGENT.md`), índice SQLite FTS5 reconstruível e CRUD completo.
- **Motor de Adaptadores (6 provedores):** **Claude CLI**, **ChatGPT/Codex**, **Antigravity (`agy`)**, **Gemini CLI**, **Jarvis** e **Ultron** com Cópia Gerenciada (SHA-256), detecção de *drift*, flag opcional `--symlink` e `adopt` de vaults locais.
- **Clonagem & Quarentena de Segurança:** importação de GitHub (repo/tree/blob), Gist, URL raw e diretórios locais com **Security Scanner** (secrets, comandos destrutivos, prompt injection e arquivos executáveis) e fluxo de aprovação explícita.
- **MCP-First (`stdio`):** servidor JSON-RPC 2.0 com 10 tools (`pandora_search`, `pandora_list`, `pandora_get`, `pandora_create`, `pandora_update`, `pandora_delete`, `pandora_clone`, `pandora_approve`, `pandora_sync`, `pandora_status`), resources e prompts.
- **SDK & CLI TypeScript (`packages/pandora-sdk`, `packages/pandora-cli`):** cliente tipado + CLI completa com banner ANSI oficial.
- **Web UI React + Vite (`apps/pandora-web`):** catálogo, editor, preview compilado por provedor, Sync/Adopt/Drift, Clone/Quarentena, MCP Setup e tema Claro/Escuro com design tokens oficiais **Pandora Vault**.
- **Brand Kit & Contratos:** `brand/` (logos SVG, tokens CSS/JSON/Tailwind, banner CLI) e `contracts/schemas/`.
