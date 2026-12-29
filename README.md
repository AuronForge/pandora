<p align="left">
  <img src="./brand/logos/pandora-horizontal-dark.svg" alt="Pandora by AuronForge" height="72" />
</p>

# Pandora *by AuronForge*

> **Crie uma vez. Equipe todas as IAs.**  
> **Versão atual:** `v0.0.1-beta` (branch `develop`)  
> Biblioteca centralizada, **Local-First** e **MCP-First** para **Skills e Agentes** do **AuronForge AI Hub**.

---

## O que a Pandora resolve

Cada provedor e ferramenta de IA hoje exige seu próprio Vault e formato proprietário (`.claude/skills` + `.claude/agents`, `~/.agents/skills`, `~/.codex/skills` + `AGENTS.md`, `~/.gemini/skills` + `GEMINI.md`, etc.). Isso gera duplicação, *drift* entre ferramentas, risco ao clonar skills da internet e inchaço de contexto.

A **Pandora** atua como **Fonte Única de Verdade (SSOT)** para suas **Skills** e **Agentes**:
- **Armazenamento Canônico Local-First:** arquivos legíveis em Markdown + YAML frontmatter (`SKILL.md` / `AGENT.md`) indexados por **SQLite FTS5** (100% reconstruível, lock-in zero).
- **MCP-First (`stdio`):** qualquer agente ou módulo do AuronForge busca e carrega Skills/Agentes **sob demanda** (economizando tokens), cria rascunhos assistidos pelo chat e dispara sincronizações.
- **Adaptadores Multi-Provedor:** compila e sincroniza (via **Cópia Gerenciada por hash SHA-256** com detecção de *drift*, ou `--symlink` opcional) para:
  - **Claude CLI (Claude Code)** (`skills/` e `agents/` com tradução de `model_tier` e `tools`)
  - **ChatGPT / Codex CLI** (`skills/` + blocos gerenciados em `AGENTS.md`)
  - **Antigravity (`agy`) & Gemini CLI** (`skills/`, `agents/` + blocos gerenciados em `GEMINI.md`)
  - **Jarvis (AuronForge)** (`skills/<area>/<slug>/SKILL.md` + `pandora-roles/`)
  - **Ultron (AuronForge)** (`manifest.json` + `prompt.md` + consumo via MCP)
- **Adopt de Vaults Locais:** escaneia e importa Skills/Agentes já existentes na sua máquina sem duplicação.
- **Clonagem da Internet com Quarentena & Security Scanner:** baixa de repositórios/subpastas/arquivos GitHub, Gists ou URLs raw, passa pelo scanner de secrets, comandos destrutivos, prompt injection e arquivos executáveis, e só libera para MCP/Sync após aprovação explícita.
- **Três superfícies integradas:** Servidor **MCP (`stdio`)**, **CLI TypeScript (`pandora`)** e **Interface Web Local (React + Vite)** com suporte a tema Claro/Escuro.

---

## Posicionamento no AuronForge AI Hub

| Módulo | Pergunta que Responde | Papel |
| :--- | :--- | :--- |
| **Alexandria** | *"O que sabemos?"* | Conhecimento declarativo: Playbooks, ADRs, bugfixes, Vault Obsidian e FAQs. |
| **Minerva** | *"O que entregamos?"* | Publicação, curadoria SemVer e compartilhamento de artefatos para humanos/clientes. |
| **Ultron** | *"Como orquestramos?"* | Roteamento multi-provedor, RAG de código, memória de sessão e Quota Guard. |
| **Jarvis** | *"Como fazemos Discovery?"* | Squad híbrida de 16 papéis e pipeline de 8 etapas até o handoff dev-ready. |
| **Pandora** | *"Como nossas IAs agem?"* | Vault centralizado de **Skills e Agentes**, clonagem segura e **Adaptadores Multi-Provedor**. |

---

## Topologia Modular (branch `develop` — `v0.0.1-beta`)

| Módulo | Stack | Responsabilidade |
| :--- | :---: | :--- |
| `contracts/` | JSON Schema | Contratos canônicos de `Skill` e `Agent`. |
| `services/pandora-core/` | Python 3.11+ | Domínio, Storage Markdown+YAML + SQLite FTS5, Adaptadores, Security Scanner, Clonador, **MCP Server (`stdio`)**, API REST local (`:4320`) e JSON Bridge. |
| `packages/pandora-sdk/` | TypeScript (Node 22+) | SDK tipado para consumir a Pandora via Bridge. |
| `packages/pandora-cli/` | TypeScript (Node 22+) | CLI `pandora` (`init`, `list`, `search`, `show`, `create`, `edit`, `rm`, `clone`, `approve`, `adopt`, `compile`, `sync`, `status`, `mcp-config`, `doctor`, `ui`). |
| `apps/pandora-web/` | React + Vite + TS | Interface Web local com catálogo, editor, preview compilado por provedor, Sync/Adopt, Quarentena e MCP Setup. |

---

## Pré-requisitos

- **Python 3.11+** (Core + MCP rodam em Python puro, sem dependências externas obrigatórias)
- **Node.js 22+** e **npm 10+** (CLI, SDK e Web UI React + Vite)
- **Git 2.30+**

---

## Início Rápido (branch `develop`)

### 1. Clonar a branch beta (`develop`)
```bash
git clone -b develop https://github.com/AuronForge/pandora.git
cd pandora
```

### 2. Inicializar o Vault local com exemplos
```powershell
node --experimental-strip-types packages\pandora-cli\src\cli.ts init --vault .\.pandora-demo --seed-demo
```

### 3. Compilar e abrir a Interface Web + API local (`:4320`)
```powershell
cd apps\pandora-web
npm.cmd install
npm.cmd run build
cd ..\..
python services\pandora-core\run_http.py --vault .\.pandora-demo --host 127.0.0.1 --port 4320
```
Acesse **`http://127.0.0.1:4320`** no navegador.

### 4. Conectar o Servidor MCP (`stdio`)
Gere o snippet pronto com os caminhos exatos da sua máquina:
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

- **`v0.0.1` (Beta — Onda 1 / `develop`):** Vault Local-First + FTS5, CRUD completo, MCP `stdio` (10 tools), CLI TS, Web UI React+Vite, 6 Adaptadores (Claude CLI, Codex, Antigravity, Gemini CLI, Jarvis, Ultron), Adopt local, Clone com Quarentena + Security Scanner.
- **Onda 2:** Packs/Perfis por projeto (`pandora.project.yaml`), Drift bidirecional com diff visual, adaptadores Cursor/Copilot/Windsurf e histórico SemVer.
- **Onda 3:** `pandora upgrade` upstream com diff, busca híbrida (BM25 + embeddings locais) e MCP `Streamable HTTP`.
- **Onda 4:** Pandora Cloud / Team Registry com SSO do Hub AuronForge e RBAC.

---

*Pandora by AuronForge — parte do ecossistema **AuronForge AI Hub**.*
