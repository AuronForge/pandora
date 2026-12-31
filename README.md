# Pandora *by AuronForge*

> **Crie uma vez. Equipe todas as IAs.**  
> **VersÃ£o atual:** `v0.0.1-beta` (branch `develop`)  
> Biblioteca centralizada, **Local-First** e **MCP-First** para **Skills e Agentes** do **AuronForge AI Hub**.

---

## O que a Pandora resolve

Cada provedor e ferramenta de IA hoje exige seu prÃ³prio Vault e formato proprietÃ¡rio (`.claude/skills` + `.claude/agents`, `~/.agents/skills`, `~/.codex/skills` + `AGENTS.md`, `~/.gemini/skills` + `GEMINI.md`, etc.). Isso gera duplicaÃ§Ã£o, *drift* entre ferramentas, risco ao clonar skills da internet e inchaÃ§o de contexto.

A **Pandora** atua como **Fonte Ãšnica de Verdade (SSOT)** para suas **Skills** e **Agentes**:
- **Armazenamento CanÃ´nico Local-First:** arquivos legÃ­veis em Markdown + YAML frontmatter (`SKILL.md` / `AGENT.md`) indexados por **SQLite FTS5** (100% reconstruÃ­vel, lock-in zero).
- **MCP-First (`stdio`):** qualquer agente ou mÃ³dulo do AuronForge busca e carrega Skills/Agentes **sob demanda** (economizando tokens), cria rascunhos assistidos pelo chat e dispara sincronizaÃ§Ãµes.
- **Adaptadores Multi-Provedor:** compila e sincroniza (via **CÃ³pia Gerenciada por hash SHA-256** com detecÃ§Ã£o de *drift*, ou `--symlink` opcional) para:
  - **Claude CLI (Claude Code)** (`skills/` e `agents/` com traduÃ§Ã£o de `model_tier` e `tools`)
  - **ChatGPT / Codex CLI** (`skills/` + blocos gerenciados em `AGENTS.md`)
  - **Antigravity (`agy`) & Gemini CLI** (`skills/`, `agents/` + blocos gerenciados em `GEMINI.md`)
  - **Jarvis (AuronForge)** (`skills/<area>/<slug>/SKILL.md` + `pandora-roles/`)
  - **Ultron (AuronForge)** (`manifest.json` + `prompt.md` + consumo via MCP)
- **Adopt de Vaults Locais:** escaneia e importa Skills/Agentes jÃ¡ existentes na sua mÃ¡quina sem duplicaÃ§Ã£o.
- **Clonagem da Internet com Quarentena & Security Scanner:** baixa de repositÃ³rios/subpastas/arquivos GitHub, Gists ou URLs raw, passa pelo scanner de secrets, comandos destrutivos, prompt injection e arquivos executÃ¡veis, e sÃ³ libera para MCP/Sync apÃ³s aprovaÃ§Ã£o explÃ­cita.
- **TrÃªs superfÃ­cies integradas:** Servidor **MCP (`stdio`)**, **CLI TypeScript (`pandora`)** e **Interface Web Local (React + Vite)** com suporte a tema Claro/Escuro.

---

## Posicionamento no AuronForge AI Hub

| MÃ³dulo | Pergunta que Responde | Papel |
| :--- | :--- | :--- |
| **Alexandria** | *"O que sabemos?"* | Conhecimento declarativo: Playbooks, ADRs, bugfixes, Vault Obsidian e FAQs. |
| **Minerva** | *"O que entregamos?"* | PublicaÃ§Ã£o, curadoria SemVer e compartilhamento de artefatos para humanos/clientes. |
| **Ultron** | *"Como orquestramos?"* | Roteamento multi-provedor, RAG de cÃ³digo, memÃ³ria de sessÃ£o e Quota Guard. |
| **Jarvis** | *"Como fazemos Discovery?"* | Squad hÃ­brida de 16 papÃ©is e pipeline de 8 etapas atÃ© o handoff dev-ready. |
| **Pandora** | *"Como nossas IAs agem?"* | Vault centralizado de **Skills e Agentes**, clonagem segura e **Adaptadores Multi-Provedor**. |

---

## Topologia Modular (branch `develop` â€” `v0.0.1-beta`)

| MÃ³dulo | Stack | Responsabilidade |
| :--- | :---: | :--- |
| `contracts/` | JSON Schema | Contratos canÃ´nicos de `Skill` e `Agent`. |
| `services/pandora-core/` | Python 3.11+ | DomÃ­nio, Storage Markdown+YAML + SQLite FTS5, Adaptadores, Security Scanner, Clonador, **MCP Server (`stdio`)**, API REST local (`:4305`) e JSON Bridge. |
| `packages/pandora-sdk/` | TypeScript (Node 22+) | SDK tipado para consumir a Pandora via Bridge. |
| `packages/pandora-cli/` | TypeScript (Node 22+) | CLI `pandora` (`init`, `list`, `search`, `show`, `create`, `edit`, `rm`, `clone`, `approve`, `adopt`, `compile`, `sync`, `status`, `mcp-config`, `doctor`, `ui`). |
| `apps/pandora-web/` | React + Vite + TS | Interface Web local com catÃ¡logo, editor, preview compilado por provedor, Sync/Adopt, Quarentena e MCP Setup. |

---

## PrÃ©-requisitos

- **Python 3.11+** (Core + MCP rodam em Python puro, sem dependÃªncias externas obrigatÃ³rias)
- **Node.js 22+** e **npm 10+** (CLI, SDK e Web UI React + Vite)
- **Git 2.30+**

---

## InÃ­cio RÃ¡pido (branch `develop`)

### 1. Clonar a branch beta (`develop`)
```bash
git clone -b develop https://github.com/AuronForge/pandora.git
cd pandora
```

### 2. Inicializar o Vault local com exemplos
```powershell
node --experimental-strip-types packages\pandora-cli\src\cli.ts init --vault .\.pandora-demo --seed-demo
```

### 3. Compilar e abrir a Interface Web + API local (`:4305`)
```powershell
cd apps\pandora-web
npm.cmd install
npm.cmd run build
cd ..\..
python services\pandora-core\run_http.py --vault .\.pandora-demo --host 127.0.0.1 --port 4305
```
Acesse **`http://127.0.0.1:4305`** no navegador.

### 4. Conectar o Servidor MCP (`stdio`)
Gere o snippet pronto com os caminhos exatos da sua mÃ¡quina:
```powershell
node --experimental-strip-types packages\pandora-cli\src\cli.ts mcp-config --vault .\.pandora-demo
```

### 5. Executar Testes
```powershell
# Core Python (CRUD, FTS5, 6 Adaptadores, Drift, Clone/Quarentena, Scanner, MCP)
$env:PYTHONPATH="services\pandora-core\src"
python -m unittest discover -s services\pandora-core\tests -v

# SDK TypeScript
node --experimental-strip-types --test packages\pandora-sdk\tests\client.test.ts
```

---

## Roadmap

- **`v0.0.1` (Beta â€” Onda 1 / `develop`):** Vault Local-First + FTS5, CRUD completo, MCP `stdio` (10 tools), CLI TS, Web UI React+Vite, 6 Adaptadores (Claude CLI, Codex, Antigravity, Gemini CLI, Jarvis, Ultron), Adopt local, Clone com Quarentena + Security Scanner.
- **Onda 2:** Packs/Perfis por projeto (`pandora.project.yaml`), Drift bidirecional com diff visual, adaptadores Cursor/Copilot/Windsurf e histÃ³rico SemVer.
- **Onda 3:** `pandora upgrade` upstream com diff, busca hÃ­brida (BM25 + embeddings locais) e MCP `Streamable HTTP`.
- **Onda 4:** Pandora Cloud / Team Registry com SSO do Hub AuronForge e RBAC.

---

*Pandora by AuronForge â€” parte do ecossistema **AuronForge AI Hub**.*
