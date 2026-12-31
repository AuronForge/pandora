<p align="left">
  <img src="./brand/logos/pandora-horizontal-dark.svg" alt="Pandora by AuronForge" height="68" />
</p>

# Pandora *by AuronForge*

![Python](https://img.shields.io/badge/Python-3.11+-3776ab?logo=python&logoColor=white)
![TypeScript](https://img.shields.io/badge/TypeScript-5.8-3178c6?logo=typescript&logoColor=white)
![React](https://img.shields.io/badge/React-19.x-149eca?logo=react&logoColor=white)
![Vite](https://img.shields.io/badge/Vite-6.x-646cff?logo=vite&logoColor=white)
![MCP](https://img.shields.io/badge/MCP-stdio%20%2B%20HTTP-00a6e2)
![Version](https://img.shields.io/badge/Version-v0.0.1--beta-ffc400)
[![License](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](LICENSE)

> **Crie uma vez. Equipe todas as IAs.**

Biblioteca centralizada, **Local-First** e **MCP-First** para **Skills e Agentes** do **AuronForge AI Hub**, com **9 adaptadores multi-provedor**, **clonagem da internet em Quarentena com Security Scanner**, **Packs por projeto**, **Drift Bidirecional (Diff + Pull)**, **Busca Híbrida RRF**, **CLI TypeScript** e **Interface Web React + Vite** na porta `4305`.

[Documentação](docs/README.md) · [Guia de Uso](docs/usage/guia-de-uso.md) · [Guia MCP](docs/usage/guia-mcp.md) · [Arquitetura](docs/solution/arquitetura.md) · [API REST](docs/solution/referencia-api.md) · [ADRs](docs/adrs/README.md) · [Changelog](CHANGELOG.md) · [Contribuição](CONTRIBUTING.md) · [Licença](LICENSE)

---

## 🎯 Sobre o Projeto

Cada provedor de IA hoje exige seu próprio Vault e formato proprietário (`.claude/skills` + `.claude/agents`, `~/.agents/skills`, `~/.codex/skills` + `AGENTS.md`, `.cursor/rules/*.mdc`, `.github/agents/*.agent.md`, etc.), gerando duplicação, *drift*, risco de segurança ao clonar skills da internet e inchaço de contexto.

A **Pandora** resolve essa dor atuando como **Fonte Única de Verdade (SSOT)** para suas **Skills** e **Agentes**:

- 🏛️ **Vault Canônico Local-First** — arquivos legíveis em Markdown + YAML frontmatter (`SKILL.md` / `AGENT.md`) versionáveis em Git, indexados por **SQLite FTS5** + **Busca Híbrida RRF** (100% reconstruível, lock-in zero)
- 🔌 **MCP-First Híbrido (19 Tools)** — transporte local **`stdio`** e remoto **`Streamable HTTP` (`POST /mcp`)** com tokens Bearer `pnd_...` (`read` / `write` / `admin`), permitindo carga sob demanda sem inflar o system prompt
- 🔄 **9 Adaptadores Multi-Provedor + Drift Bidirecional** — compila e sincroniza via **Cópia Gerenciada por hash SHA-256** (padrão seguro no Windows) ou `--symlink` opcional, com **Diff visual** e **Pull** de edições manuais de volta para a Pandora
- 🛡️ **Clonagem Segura, Quarentena & Upstream Upgrade** — importa de repositórios/subpastas GitHub, Gists e URLs raw para `quarantine/`, audita com **Security Scanner** (secrets, comandos destrutivos, prompt injection e executáveis) e suporta `pandora upgrade` com diff
- 📦 **Packs, SemVer & Portabilidade** — agrupa Skills/Agentes em Packs reutilizáveis, mantém histórico de revisões com **Rollback**, exporta/importa `.zip` verificado por SHA-256, sincroniza via Git (`git-sync`) e integra **SSO do Hub AuronForge**

### Posicionamento no Ecossistema AuronForge AI Hub

| Módulo         | Pergunta que Responde      | Papel Principal                                                                          |
| -------------- | -------------------------- | ---------------------------------------------------------------------------------------- |
| **Alexandria** | *"O que sabemos?"*         | Conhecimento declarativo: Playbooks, ADRs, bugfixes, Vault Obsidian e FAQs.              |
| **Pandora**    | *"Como nossas IAs agem?"*  | Vault centralizado de **Skills e Agentes**, clonagem segura e **9 Adaptadores**.         |
| **Jarvis**     | *"Como fazemos Discovery?"* | Squad híbrida de 16 papéis e pipeline de 8 etapas até o handoff dev-ready.              |
| **Ultron**     | *"Como orquestramos?"*     | Roteamento multi-provedor, RAG de código, memória de sessão e Quota Guard.               |
| **Minerva**    | *"O que entregamos?"*      | Publicação, curadoria SemVer e compartilhamento de artefatos para humanos e clientes.    |

### Adaptadores Multi-Provedor Suportados (9)

| Provedor                    | Escopo Global                     | Escopo Projeto                                   | Formato Compilado                              |
| --------------------------- | --------------------------------- | ------------------------------------------------ | ---------------------------------------------- |
| **Claude CLI (Claude Code)** | `~/.claude/skills` & `agents`     | `.claude/skills` & `.claude/agents`              | `SKILL.md` + Agent MD (`model`, `tools`)       |
| **ChatGPT / Codex CLI**     | `~/.codex/skills`                 | `.agents/skills` + `AGENTS.md`                   | `SKILL.md` + bloco gerenciado `<!-- pandora -->` |
| **Antigravity (`agy`)**     | `~/.agents/skills` & `agents`     | `.agents/skills` & `.agents/agents`              | `SKILL.md` + Agent MD canônico                 |
| **Gemini CLI**              | `~/.gemini/skills`                | `.gemini/skills` + `GEMINI.md`                   | `SKILL.md` + bloco gerenciado `<!-- pandora -->` |
| **Jarvis (AuronForge)**     | —                                 | `skills/<area>/<id>/SKILL.md` + `pandora-roles/` | Frontmatter Jarvis (`kind`, `stages`)          |
| **Ultron (AuronForge)**     | `~/.ultron/pandora`               | `.ultron/pandora`                                | `manifest.json` + `prompt.md` + MCP Runtime    |
| **Cursor IDE**              | —                                 | `.cursor/skills` + `.cursor/rules/<id>.mdc`      | `SKILL.md` + Rule `.mdc`                       |
| **GitHub Copilot (VS Code)** | —                                | `.github/skills` + `.github/agents/<id>.agent.md` | `SKILL.md` + `.agent.md`                      |
| **Windsurf (Cascade)**      | —                                 | `.windsurf/rules/<id>.md`                        | Markdown com `trigger: model_decision`         |

---

## 🚀 Tecnologias

- **Python 3.11+**: Core de domínio (`services/pandora-core`) com **zero dependências externas obrigatórias** (`sqlite3` FTS5, `difflib`, `zipfile`, `http.server`, JSON-RPC 2.0 MCP)
- **TypeScript 5.8 + Node.js 22+**: SDK tipado (`packages/pandora-sdk`) e CLI ANSI (`packages/pandora-cli`) com execução nativa via `--experimental-strip-types`
- **React 19 + Vite 6**: Interface Web local (`apps/pandora-web`) com **Pandora Vault Design Tokens** (Dual Theme Claro/Escuro)
- **Model Context Protocol (MCP)**: 19 Tools, 3 Resources e 2 Prompts expostos via `stdio` e `Streamable HTTP` (`POST /mcp`)
- **Docker & Docker Compose**: Empacotamento multi-stage Self-Hosted pronto para produção na porta `4305`

---

## ⚙️ Instalação e Execução

### Pré-requisitos

- **Python**: `3.11+`
- **Node.js**: `22.x+` e **npm**: `10+`
- **Git**: `2.30+`
- **Docker**: `24+` *(opcional — para deploy Self-Hosted)*

### Execução Local (Desenvolvimento / Uso Diário)

1. Clone o repositório (branch beta `develop`):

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

### Execução Self-Hosted com Docker Compose

```bash
cp .env.example .env
docker compose up -d --build
```

Verifique em `http://127.0.0.1:4305/api/health`.

### Conectando o Servidor MCP (`stdio` ou `Streamable HTTP`)

Gere o snippet JSON com os caminhos exatos da sua máquina:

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

**Modo Remoto (`Streamable HTTP` · `POST /mcp`):**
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

## 📖 Comandos e Scripts Úteis

### CLI `pandora` (`packages/pandora-cli/src/cli.ts`)

- `pandora init [--vault <dir>] [--seed-demo]` → inicializa o Vault local e o índice SQLite FTS5.
- `pandora list [--type skill|agent] [--status active|quarantine]` → lista Skills e Agentes com badges ANSI.
- `pandora search <termo>` → executa Busca Híbrida RRF (BM25 + vetores locais).
- `pandora create / edit / show / rm` → CRUD completo de Skills e Agentes.
- `pandora clone <url>` → clona de GitHub/Gist/URL/pasta para Quarentena + Security Scanner.
- `pandora approve <id>` → aprova item da Quarentena (`quarantine → active`).
- `pandora upgrade <id> [--check]` → verifica diff e aplica atualização upstream com re-scan.
- `pandora adopt [--project <dir>]` → importa Skills/Agentes de Vaults locais existentes.
- `pandora compile <id> --provider <p>` → visualiza o output compilado para qualquer um dos 9 provedores.
- `pandora sync --providers claude,codex,antigravity --scope project --project <dir> [--symlink] [--dry-run]` → sincroniza para os provedores.
- `pandora pack list | create | apply | rm` → gerencia e aplica coleções de Skills e Agentes.
- `pandora diff <id> --provider <p>` / `pandora pull <id> --provider <p>` → inspeciona drift e puxa edições manuais de volta para a Pandora.
- `pandora history <id>` / `pandora rollback <id> --rev <n>` → consulta histórico SemVer e restaura revisões.
- `pandora token list | create | revoke` → gerencia tokens Bearer `pnd_...` (`read` / `write` / `admin`).
- `pandora export --out pandora-vault.zip` / `pandora import <zip>` → portabilidade verificada por SHA-256.
- `pandora git-sync` → sincroniza o Vault em equipe via Git.
- `pandora analytics` / `pandora status` / `pandora doctor` / `pandora mcp-config` / `pandora ui` → telemetria, diagnóstico e servidor web (`:4305`).

### 🧪 Testes Automatizados

```powershell
# Suíte Python Core (9 testes: CRUD, FTS5, 9 Adaptadores, Drift/Diff/Pull, Packs, Quarentena, Upgrade, MCP, Tokens, ZIP, Hub SSO)
$env:PYTHONPATH="services\pandora-core\src"
python -m unittest discover -s services\pandora-core\tests -v

# Suíte SDK TypeScript (Node 22+)
node --experimental-strip-types --test packages\pandora-sdk\tests\client.test.ts

# Build & Typecheck da Web UI React + Vite
cd apps\pandora-web && npm.cmd run build
```

---

## 📄 Convenção de Commits

Este projeto segue estritamente o padrão **[Conventional Commits](https://www.conventionalcommits.org/)**. Exemplos:

- `feat(adapters): adicionar suporte ao adaptador Windsurf`
- `fix(scanner): evitar falso positivo em exemplos de documentação`
- `docs(readme): padronizar documentação e guia de contribuição`
- `test(mcp): cobrir bloqueio de escopo read em tools de escrita`

---

## 🛠 Estrutura do Projeto

```text
pandora/
 ├── apps/
 │   └── pandora-web/                 # Interface Web React 19 + Vite + TypeScript (:4305 / dev :5175)
 │       ├── public/brand/            # Logos SVG oficiais e favicon
 │       └── src/
 │           ├── styles/              # pandora-tokens.css (Pandora Vault Dual Theme)
 │           ├── api.ts               # Client REST tipado
 │           └── App.tsx              # Catálogo, Editor, Packs, Sync/Diff/Pull, Quarentena e MCP/Telemetria
 ├── brand/                           # Brand Kit oficial (logos SVG, design tokens CSS/JSON/Tailwind e banner CLI)
 ├── contracts/
 │   └── schemas/                     # JSON Schemas canônicos (skill.schema.json, agent.schema.json)
 ├── docs/
 │   ├── README.md                    # Índice geral da documentação
 │   ├── discovery.md                 # Discovery, Fronteiras no Hub, Plano de MVP, Roadmap e Backlog
 │   ├── solution/                    # Arquitetura da Solução e Referência da API REST
 │   ├── usage/                       # Guia de Uso Completo e Guia MCP & Tokens
 │   └── adrs/                        # Registros de Decisão Arquitetural (ADR-001 a ADR-005)
 ├── packages/
 │   ├── pandora-sdk/                 # SDK TypeScript tipado (Node 22+) + testes
 │   └── pandora-cli/                 # CLI `pandora` TypeScript + banner ANSI oficial
 ├── services/
 │   └── pandora-core/                # Core Python 3.11+ (zero dependências externas)
 │       ├── run_http.py              # Entrypoint HTTP + Web UI + MCP Streamable HTTP (:4305)
 │       ├── run_mcp.py               # Entrypoint MCP stdio
 │       ├── src/pandora_core/
 │       │   ├── domain/              # Models (PandoraItem, PandoraPack, ScanReport, CompiledFile)
 │       │   ├── parser/              # Parser/Serializer YAML frontmatter + Markdown
 │       │   ├── storage/             # PandoraVault (SQLite FTS5, Revisões SemVer, Packs, Export/Import ZIP, Git Sync)
 │       │   ├── search/              # Busca Híbrida RRF (BM25 + LocalTfidfEmbedder / EmbeddingProvider)
 │       │   ├── adapters/            # 9 Adaptadores Multi-Provedor, Adopt, Drift Diff & Pull
 │       │   ├── cloner/              # Clonador GitHub/Gist/URL + Upstream Check/Upgrade
 │       │   ├── security/            # Security Scanner, Tokens Bearer pnd_... (RBAC) e AuronForge Hub SSO
 │       │   ├── mcp_server/          # Servidor MCP JSON-RPC 2.0 (19 Tools, Resources e Prompts)
 │       │   ├── http_server/         # API REST + POST /mcp (Streamable HTTP) + Static Web UI
 │       │   └── bridge.py            # Ponte JSON para SDK e CLI TypeScript
 │       └── tests/                   # Suíte unittest completa
 ├── .env.example                     # Variáveis de ambiente para execução local ou Docker
 ├── CHANGELOG.md                     # Histórico de versões
 ├── CONTRIBUTING.md                  # Guia completo de contribuição e padrões de engenharia
 ├── docker-compose.yml               # Deploy Self-Hosted (:4305) com volume persistente
 ├── Dockerfile                       # Build multi-stage (Node 22 + Python 3.12)
 ├── LICENSE                          # Licença Apache 2.0
 └── README.md                        # Documentação principal
```

---

## 📜 Licença

Este projeto está licenciado sob a [Licença Apache 2.0](LICENSE).

---

## 🤝 Contribuições

Para contribuir com a **Pandora *by AuronForge***:

1. Sincronize a branch `develop` (`git checkout develop && git pull origin develop`)
2. Crie uma branch para sua entrega (`git checkout -b feature/nova-funcionalidade`)
3. Realize seus commits seguindo **Conventional Commits**
4. Valide localmente todas as suítes de teste (Python `unittest`, SDK TypeScript `node --test` e build da Web UI)
5. Envie a branch (`git push -u origin feature/nova-funcionalidade`) e abra o Pull Request para `develop`

### 📋 Diretrizes Detalhadas

Para informações completas sobre arquitetura, padrões de código e governança, consulte nosso **[Guia de Contribuição](CONTRIBUTING.md)**, que inclui:

- 🚀 **Configuração de ambiente** com Python 3.11+ e Node.js 22+
- 🔄 **Fluxo de trabalho GitFlow** e nomenclatura de branches
- 📝 **Padrões de código** Python (Core zero-deps), TypeScript (SDK/CLI) e React 19 (Web UI)
- 🧪 **Estratégias de teste** para Core, Adaptadores, Security Scanner, MCP e SDK
- 📄 **Convenções de commit e PR** com Conventional Commits e SemVer
- 🎨 **Padrões de UI/UX** com Pandora Vault Design Tokens (`data-theme="dark" | "light"`)
- 🔍 **Processo de code review** e checklist de segurança e governança

### Resumo dos Padrões

- ✅ Manter o Core Python livre de dependências externas obrigatórias (stdlib-first)
- ✅ Garantir conexões SQLite fechadas explicitamente no Windows (`@contextmanager` com `finally: conn.close()`)
- ✅ Todo item clonado da internet deve passar pelo Security Scanner e entrar em Quarentena
- ✅ Todos os estilos Web consomem tokens `--pandora-*` sem cores hardcoded indevidas
- ✅ Conventional Commits e suíte de testes 100% verde antes do merge

---

## 👨‍💻 Equipe de Desenvolvimento

**José Eduardo Trindade E Marques**  
_Arquiteto de Software & Tech Lead_  
Empresa: **AuronForge** 🚀  
Email: <edu.temarques@gmail.com>  
LinkedIn: [linkedin.com/in/edu-marques29](https://www.linkedin.com/in/edu-marques29/)

---
