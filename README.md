# Pandora *by AuronForge*

![Python](https://img.shields.io/badge/Python-3.11+-3776ab?logo=python&logoColor=white)
![TypeScript](https://img.shields.io/badge/TypeScript-5.8-3178c6?logo=typescript&logoColor=white)
![React](https://img.shields.io/badge/React-19.x-149eca?logo=react&logoColor=white)
![Vite](https://img.shields.io/badge/Vite-6.x-646cff?logo=vite&logoColor=white)
![MCP](https://img.shields.io/badge/MCP-stdio%20%2B%20HTTP-00a6e2)
![Version](https://img.shields.io/badge/Version-v0.0.1--beta-ffc400)
[![License](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](LICENSE)

> **Crie uma vez. Equipe todas as IAs.**

Biblioteca centralizada, **Local-First** e **MCP-First** para **Skills e Agentes** do **AuronForge AI Hub**, com **9 adaptadores multi-provedor**, **clonagem da internet em Quarentena com Security Scanner**, **Packs por projeto**, **Drift Bidirecional (Diff + Pull)**, **Busca HÃ­brida RRF**, **CLI TypeScript** e **Interface Web React + Vite** na porta `4305`.

[Discovery & Roadmap](docs/discovery.md) Â· [Changelog](CHANGELOG.md) Â· [Guia de ContribuiÃ§Ã£o](CONTRIBUTING.md) Â· [LicenÃ§a](LICENSE)

---

## ðŸŽ¯ Sobre o Projeto

Cada provedor de IA hoje exige seu prÃ³prio Vault e formato proprietÃ¡rio (`.claude/skills` + `.claude/agents`, `~/.agents/skills`, `~/.codex/skills` + `AGENTS.md`, `.cursor/rules/*.mdc`, `.github/agents/*.agent.md`, etc.), gerando duplicaÃ§Ã£o, *drift*, risco de seguranÃ§a ao clonar skills da internet e inchaÃ§o de contexto.

A **Pandora** resolve essa dor atuando como **Fonte Ãšnica de Verdade (SSOT)** para suas **Skills** e **Agentes**:

- ðŸ›ï¸ **Vault CanÃ´nico Local-First** â€” arquivos legÃ­veis em Markdown + YAML frontmatter (`SKILL.md` / `AGENT.md`) versionÃ¡veis em Git, indexados por **SQLite FTS5** + **Busca HÃ­brida RRF** (100% reconstruÃ­vel, lock-in zero)
- ðŸ”Œ **MCP-First HÃ­brido (19 Tools)** â€” transporte local **`stdio`** e remoto **`Streamable HTTP` (`POST /mcp`)** com tokens Bearer `pnd_...` (`read` / `write` / `admin`), permitindo carga sob demanda sem inflar o system prompt
- ðŸ”„ **9 Adaptadores Multi-Provedor + Drift Bidirecional** â€” compila e sincroniza via **CÃ³pia Gerenciada por hash SHA-256** (padrÃ£o seguro no Windows) ou `--symlink` opcional, com **Diff visual** e **Pull** de ediÃ§Ãµes manuais de volta para a Pandora
- ðŸ›¡ï¸ **Clonagem Segura, Quarentena & Upstream Upgrade** â€” importa de repositÃ³rios/subpastas GitHub, Gists e URLs raw para `quarantine/`, audita com **Security Scanner** (secrets, comandos destrutivos, prompt injection e executÃ¡veis) e suporta `pandora upgrade` com diff
- ðŸ“¦ **Packs, SemVer & Portabilidade** â€” agrupa Skills/Agentes em Packs reutilizÃ¡veis, mantÃ©m histÃ³rico de revisÃµes com **Rollback**, exporta/importa `.zip` verificado por SHA-256, sincroniza via Git (`git-sync`) e integra **SSO do Hub AuronForge**

### Posicionamento no Ecossistema AuronForge AI Hub

| MÃ³dulo         | Pergunta que Responde      | Papel Principal                                                                          |
| -------------- | -------------------------- | ---------------------------------------------------------------------------------------- |
| **Alexandria** | *"O que sabemos?"*         | Conhecimento declarativo: Playbooks, ADRs, bugfixes, Vault Obsidian e FAQs.              |
| **Pandora**    | *"Como nossas IAs agem?"*  | Vault centralizado de **Skills e Agentes**, clonagem segura e **9 Adaptadores**.         |
| **Jarvis**     | *"Como fazemos Discovery?"* | Squad hÃ­brida de 16 papÃ©is e pipeline de 8 etapas atÃ© o handoff dev-ready.              |
| **Ultron**     | *"Como orquestramos?"*     | Roteamento multi-provedor, RAG de cÃ³digo, memÃ³ria de sessÃ£o e Quota Guard.               |
| **Minerva**    | *"O que entregamos?"*      | PublicaÃ§Ã£o, curadoria SemVer e compartilhamento de artefatos para humanos e clientes.    |

### Adaptadores Multi-Provedor Suportados (9)

| Provedor                    | Escopo Global                     | Escopo Projeto                                   | Formato Compilado                              |
| --------------------------- | --------------------------------- | ------------------------------------------------ | ---------------------------------------------- |
| **Claude CLI (Claude Code)** | `~/.claude/skills` & `agents`     | `.claude/skills` & `.claude/agents`              | `SKILL.md` + Agent MD (`model`, `tools`)       |
| **ChatGPT / Codex CLI**     | `~/.codex/skills`                 | `.agents/skills` + `AGENTS.md`                   | `SKILL.md` + bloco gerenciado `<!-- pandora -->` |
| **Antigravity (`agy`)**     | `~/.agents/skills` & `agents`     | `.agents/skills` & `.agents/agents`              | `SKILL.md` + Agent MD canÃ´nico                 |
| **Gemini CLI**              | `~/.gemini/skills`                | `.gemini/skills` + `GEMINI.md`                   | `SKILL.md` + bloco gerenciado `<!-- pandora -->` |
| **Jarvis (AuronForge)**     | â€”                                 | `skills/<area>/<id>/SKILL.md` + `pandora-roles/` | Frontmatter Jarvis (`kind`, `stages`)          |
| **Ultron (AuronForge)**     | `~/.ultron/pandora`               | `.ultron/pandora`                                | `manifest.json` + `prompt.md` + MCP Runtime    |
| **Cursor IDE**              | â€”                                 | `.cursor/skills` + `.cursor/rules/<id>.mdc`      | `SKILL.md` + Rule `.mdc`                       |
| **GitHub Copilot (VS Code)** | â€”                                | `.github/skills` + `.github/agents/<id>.agent.md` | `SKILL.md` + `.agent.md`                      |
| **Windsurf (Cascade)**      | â€”                                 | `.windsurf/rules/<id>.md`                        | Markdown com `trigger: model_decision`         |

---

## ðŸš€ Tecnologias

- **Python 3.11+**: Core de domÃ­nio (`services/pandora-core`) com **zero dependÃªncias externas obrigatÃ³rias** (`sqlite3` FTS5, `difflib`, `zipfile`, `http.server`, JSON-RPC 2.0 MCP)
- **TypeScript 5.8 + Node.js 22+**: SDK tipado (`packages/pandora-sdk`) e CLI ANSI (`packages/pandora-cli`) com execuÃ§Ã£o nativa via `--experimental-strip-types`
- **React 19 + Vite 6**: Interface Web local (`apps/pandora-web`) com **Pandora Vault Design Tokens** (Dual Theme Claro/Escuro)
- **Model Context Protocol (MCP)**: 19 Tools, 3 Resources e 2 Prompts expostos via `stdio` e `Streamable HTTP` (`POST /mcp`)
- **Docker & Docker Compose**: Empacotamento multi-stage Self-Hosted pronto para produÃ§Ã£o na porta `4305`

---

## âš™ï¸ InstalaÃ§Ã£o e ExecuÃ§Ã£o

### PrÃ©-requisitos

- **Python**: `3.11+`
- **Node.js**: `22.x+` e **npm**: `10+`
- **Git**: `2.30+`
- **Docker**: `24+` *(opcional â€” para deploy Self-Hosted)*

### ExecuÃ§Ã£o Local (Desenvolvimento / Uso DiÃ¡rio)

1. Clone o repositÃ³rio (branch beta `develop`):

   ```bash
   git clone -b develop https://github.com/AuronForge/pandora.git
   cd pandora
   ```

2. Inicialize o Vault local com exemplos iniciais (2 Skills, 1 Agente e 1 Starter Pack):

   ```powershell
   node --experimental-strip-types packages\pandora-cli\src\cli.ts init --vault .\.pandora-demo --seed-demo
   ```

3. Compile a Web UI React + Vite e suba o servidor unificado (Web UI + API REST + MCP HTTP na porta `4305`):

   ```powershell
   cd apps\pandora-web
   npm.cmd install
   npm.cmd run build
   cd ..\..
   python services\pandora-core\run_http.py --vault .\.pandora-demo --host 127.0.0.1 --port 4305
   ```

   Acesse **`http://127.0.0.1:4305`** no navegador.

### ExecuÃ§Ã£o Self-Hosted com Docker Compose

```bash
cp .env.example .env
docker compose up -d --build
```

Verifique em `http://127.0.0.1:4305/api/health`.

### Conectando o Servidor MCP (`stdio` ou `Streamable HTTP`)

Gere o snippet JSON com os caminhos exatos da sua mÃ¡quina:

```powershell
node --experimental-strip-types packages\pandora-cli\src\cli.ts mcp-config --vault .\.pandora-demo
```

**Modo Local (`stdio`):**
```json
{
  "mcpServers": {
    "pandora": {
      "command": "python",
      "args": [
        "/caminho/absoluto/pandora/services/pandora-core/run_mcp.py",
        "--vault",
        "/caminho/para/.pandora"
      ]
    }
  }
}
```

**Modo Remoto (`Streamable HTTP` Â· `POST /mcp`):**
```json
{
  "mcpServers": {
    "pandora-http": {
      "url": "http://127.0.0.1:4305/mcp",
      "headers": {
        "Authorization": "Bearer pnd_seu_token_gerado"
      }
    }
  }
}
```

---

## ðŸ“– Comandos e Scripts Ãšteis

### CLI `pandora` (`packages/pandora-cli/src/cli.ts`)

- `pandora init [--vault <dir>] [--seed-demo]` â†’ inicializa o Vault local e o Ã­ndice SQLite FTS5.
- `pandora list [--type skill|agent] [--status active|quarantine]` â†’ lista Skills e Agentes com badges ANSI.
- `pandora search <termo>` â†’ executa Busca HÃ­brida RRF (BM25 + vetores locais).
- `pandora create / edit / show / rm` â†’ CRUD completo de Skills e Agentes.
- `pandora clone <url>` â†’ clona de GitHub/Gist/URL/pasta para Quarentena + Security Scanner.
- `pandora approve <id>` â†’ aprova item da Quarentena (`quarantine â†’ active`).
- `pandora upgrade <id> [--check]` â†’ verifica diff e aplica atualizaÃ§Ã£o upstream com re-scan.
- `pandora adopt [--project <dir>]` â†’ importa Skills/Agentes de Vaults locais existentes.
- `pandora compile <id> --provider <p>` â†’ visualiza o output compilado para qualquer um dos 9 provedores.
- `pandora sync --providers claude,codex,antigravity --scope project --project <dir> [--symlink] [--dry-run]` â†’ sincroniza para os provedores.
- `pandora pack list | create | apply | rm` â†’ gerencia e aplica coleÃ§Ãµes de Skills e Agentes.
- `pandora diff <id> --provider <p>` / `pandora pull <id> --provider <p>` â†’ inspeciona drift e puxa ediÃ§Ãµes manuais de volta para a Pandora.
- `pandora history <id>` / `pandora rollback <id> --rev <n>` â†’ consulta histÃ³rico SemVer e restaura revisÃµes.
- `pandora token list | create | revoke` â†’ gerencia tokens Bearer `pnd_...` (`read` / `write` / `admin`).
- `pandora export --out pandora-vault.zip` / `pandora import <zip>` â†’ portabilidade verificada por SHA-256.
- `pandora git-sync` â†’ sincroniza o Vault em equipe via Git.
- `pandora analytics` / `pandora status` / `pandora doctor` / `pandora mcp-config` / `pandora ui` â†’ telemetria, diagnÃ³stico e servidor web (`:4305`).

### ðŸ§ª Testes Automatizados

```powershell
# SuÃ­te Python Core (9 testes: CRUD, FTS5, 9 Adaptadores, Drift/Diff/Pull, Packs, Quarentena, Upgrade, MCP, Tokens, ZIP, Hub SSO)
$env:PYTHONPATH="services\pandora-core\src"
python -m unittest discover -s services\pandora-core\tests -v

# SuÃ­te SDK TypeScript (Node 22+)
node --experimental-strip-types --test packages\pandora-sdk\tests\client.test.ts

# Build & Typecheck da Web UI React + Vite
cd apps\pandora-web && npm.cmd run build
```

---

## ðŸ“„ ConvenÃ§Ã£o de Commits

Este projeto segue estritamente o padrÃ£o **[Conventional Commits](https://www.conventionalcommits.org/)**. Exemplos:

- `feat(adapters): adicionar suporte ao adaptador Windsurf`
- `fix(scanner): evitar falso positivo em exemplos de documentaÃ§Ã£o`
- `docs(readme): padronizar documentaÃ§Ã£o e guia de contribuiÃ§Ã£o`
- `test(mcp): cobrir bloqueio de escopo read em tools de escrita`

---

## ðŸ›  Estrutura do Projeto

```text
pandora/
 â”œâ”€â”€ apps/
 â”‚   â””â”€â”€ pandora-web/                 # Interface Web React 19 + Vite + TypeScript (:4305 / dev :5175)
 â”‚       â”œâ”€â”€ public/brand/            # Logos SVG oficiais e favicon
 â”‚       â””â”€â”€ src/
 â”‚           â”œâ”€â”€ styles/              # pandora-tokens.css (Pandora Vault Dual Theme)
 â”‚           â”œâ”€â”€ api.ts               # Client REST tipado
 â”‚           â””â”€â”€ App.tsx              # CatÃ¡logo, Editor, Packs, Sync/Diff/Pull, Quarentena e MCP/Telemetria
 â”œâ”€â”€ brand/                           # Brand Kit oficial (logos SVG, design tokens CSS/JSON/Tailwind e banner CLI)
 â”œâ”€â”€ contracts/
 â”‚   â””â”€â”€ schemas/                     # JSON Schemas canÃ´nicos (skill.schema.json, agent.schema.json)
 â”œâ”€â”€ docs/
 â”‚   â””â”€â”€ discovery.md                 # Discovery, Fronteiras no Hub, Plano de MVP, Roadmap e Backlog
 â”œâ”€â”€ packages/
 â”‚   â”œâ”€â”€ pandora-sdk/                 # SDK TypeScript tipado (Node 22+) + testes
 â”‚   â””â”€â”€ pandora-cli/                 # CLI `pandora` TypeScript + banner ANSI oficial
 â”œâ”€â”€ services/
 â”‚   â””â”€â”€ pandora-core/                # Core Python 3.11+ (zero dependÃªncias externas)
 â”‚       â”œâ”€â”€ run_http.py              # Entrypoint HTTP + Web UI + MCP Streamable HTTP (:4305)
 â”‚       â”œâ”€â”€ run_mcp.py               # Entrypoint MCP stdio
 â”‚       â”œâ”€â”€ src/pandora_core/
 â”‚       â”‚   â”œâ”€â”€ domain/              # Models (PandoraItem, PandoraPack, ScanReport, CompiledFile)
 â”‚       â”‚   â”œâ”€â”€ parser/              # Parser/Serializer YAML frontmatter + Markdown
 â”‚       â”‚   â”œâ”€â”€ storage/             # PandoraVault (SQLite FTS5, RevisÃµes SemVer, Packs, Export/Import ZIP, Git Sync)
 â”‚       â”‚   â”œâ”€â”€ search/              # Busca HÃ­brida RRF (BM25 + LocalTfidfEmbedder / EmbeddingProvider)
 â”‚       â”‚   â”œâ”€â”€ adapters/            # 9 Adaptadores Multi-Provedor, Adopt, Drift Diff & Pull
 â”‚       â”‚   â”œâ”€â”€ cloner/              # Clonador GitHub/Gist/URL + Upstream Check/Upgrade
 â”‚       â”‚   â”œâ”€â”€ security/            # Security Scanner, Tokens Bearer pnd_... (RBAC) e AuronForge Hub SSO
 â”‚       â”‚   â”œâ”€â”€ mcp_server/          # Servidor MCP JSON-RPC 2.0 (19 Tools, Resources e Prompts)
 â”‚       â”‚   â”œâ”€â”€ http_server/         # API REST + POST /mcp (Streamable HTTP) + Static Web UI
 â”‚       â”‚   â””â”€â”€ bridge.py            # Ponte JSON para SDK e CLI TypeScript
 â”‚       â””â”€â”€ tests/                   # SuÃ­te unittest completa
 â”œâ”€â”€ .env.example                     # VariÃ¡veis de ambiente para execuÃ§Ã£o local ou Docker
 â”œâ”€â”€ CHANGELOG.md                     # HistÃ³rico de versÃµes
 â”œâ”€â”€ CONTRIBUTING.md                  # Guia completo de contribuiÃ§Ã£o e padrÃµes de engenharia
 â”œâ”€â”€ docker-compose.yml               # Deploy Self-Hosted (:4305) com volume persistente
 â”œâ”€â”€ Dockerfile                       # Build multi-stage (Node 22 + Python 3.12)
 â”œâ”€â”€ LICENSE                          # LicenÃ§a Apache 2.0
 â””â”€â”€ README.md                        # DocumentaÃ§Ã£o principal
```

---

## ðŸ“œ LicenÃ§a

Este projeto estÃ¡ licenciado sob a [LicenÃ§a Apache 2.0](LICENSE).

---

## ðŸ¤ ContribuiÃ§Ãµes

Para contribuir com a **Pandora *by AuronForge***:

1. Sincronize a branch `develop` (`git checkout develop && git pull origin develop`)
2. Crie uma branch para sua entrega (`git checkout -b feature/nova-funcionalidade`)
3. Realize seus commits seguindo **Conventional Commits**
4. Valide localmente todas as suÃ­tes de teste (Python `unittest`, SDK TypeScript `node --test` e build da Web UI)
5. Envie a branch (`git push -u origin feature/nova-funcionalidade`) e abra o Pull Request para `develop`

### ðŸ“‹ Diretrizes Detalhadas

Para informaÃ§Ãµes completas sobre arquitetura, padrÃµes de cÃ³digo e governanÃ§a, consulte nosso **[Guia de ContribuiÃ§Ã£o](CONTRIBUTING.md)**, que inclui:

- ðŸš€ **ConfiguraÃ§Ã£o de ambiente** com Python 3.11+ e Node.js 22+
- ðŸ”„ **Fluxo de trabalho GitFlow** e nomenclatura de branches
- ðŸ“ **PadrÃµes de cÃ³digo** Python (Core zero-deps), TypeScript (SDK/CLI) e React 19 (Web UI)
- ðŸ§ª **EstratÃ©gias de teste** para Core, Adaptadores, Security Scanner, MCP e SDK
- ðŸ“„ **ConvenÃ§Ãµes de commit e PR** com Conventional Commits e SemVer
- ðŸŽ¨ **PadrÃµes de UI/UX** com Pandora Vault Design Tokens (`data-theme="dark" | "light"`)
- ðŸ” **Processo de code review** e checklist de seguranÃ§a e governanÃ§a

### Resumo dos PadrÃµes

- âœ… Manter o Core Python livre de dependÃªncias externas obrigatÃ³rias (stdlib-first)
- âœ… Garantir conexÃµes SQLite fechadas explicitamente no Windows (`@contextmanager` com `finally: conn.close()`)
- âœ… Todo item clonado da internet deve passar pelo Security Scanner e entrar em Quarentena
- âœ… Todos os estilos Web consomem tokens `--pandora-*` sem cores hardcoded indevidas
- âœ… Conventional Commits e suÃ­te de testes 100% verde antes do merge

---

## ðŸ‘¨â€ðŸ’» Equipe de Desenvolvimento

**JosÃ© Eduardo Trindade E Marques**  
_Arquiteto de Software & Tech Lead_  
Empresa: **AuronForge** ðŸš€  
Email: <edu.temarques@gmail.com>  
LinkedIn: [linkedin.com/in/edu-marques29](https://www.linkedin.com/in/edu-marques29/)

---
