# Pandora *by AuronForge* — Discovery, Plano de MVP, Roadmap & Backlog

> **Módulo:** Pandora — Biblioteca Centralizada, Registry e Adaptador Multi-Provedor de **Skills e Agentes**  
> **Ecossistema:** AuronForge AI Hub (ao lado de **Ultron**, **Jarvis**, **Minerva** e **Alexandria**)  
> **Princípios:** Local-First · MCP-First · Provider-Agnostic · Security-by-Default  
> **Status:** Em Discovery — Aguardando aprovação para implantação

---

## 1. Problema & Tese do Produto

### A Dor Real
Hoje, quem trabalha com múltiplos provedores e ferramentas de IA (**Antigravity, Claude Code, Cursor, OpenAI Codex, Gemini CLI, GitHub Copilot, Windsurf**) sofre com a **fragmentação de Vaults**:
1. **Cada provedor exige seu próprio diretório e formato:** `.claude/skills` + `.claude/agents`, `~/.agents/skills`, `.cursor/rules/*.mdc`, `.codex/skills` + `AGENTS.md`, `.github/instructions`, `GEMINI.md`, etc.
2. **Duplicação e Drift constante:** melhorar uma skill ou agente no Claude não atualiza o Antigravity nem o Cursor.
3. **Atrito para reaproveitar a comunidade:** clonar uma skill ou agente útil do GitHub/internet exige baixar manualmente, adaptar frontmatter/estrutura para cada ferramenta e auditar riscos de segurança no olho.
4. **Inchaço de contexto (Context Bloat):** instalar dezenas de skills estaticamente em cada IDE consome tokens do system prompt mesmo quando não são necessárias.

### A Tese da Pandora
Ser a **Fonte Única de Verdade (SSOT) local-first e MCP-first para Skills e Agentes** no AuronForge AI Hub: você **cria, edita, versiona ou clona da internet uma única vez** em formato canônico, e a Pandora **entrega para qualquer provedor ou módulo** — seja **materializando nos Vaults nativos via Adaptadores**, seja **servindo sob demanda via MCP**.

---

## 2. Mapeamento Completo: Alexandria vs. Minerva vs. Pandora (Zero Sobreposição)

Para garantir fronteiras arquiteturais limpas no **AuronForge AI Hub**, todas as capacidades existentes em **Alexandria** e **Minerva** (além de **Ultron** e **Jarvis**) foram levantadas diretamente dos seus repositórios:

### 2.1 Todas as Capacidades da Alexandria (*Conhecimento & Memória*)
- **4 Pilares de Conhecimento Declarativo:**
  1. `Playbooks`: procedimentos vivos, checklists e receitas arquiteturais para humanos e agentes.
  2. `Learnings`: ADRs, bugs resolvidos, padrões, antipadrões e *gotchas*.
  3. `Bases de Contexto (Reference)`: glossários, regras de negócio, documentação técnica.
  4. `FAQs (Q&A)`: perguntas frequentes com respostas canônicas e detecção de lacunas (*zero-result queries*).
- **Obsidian-Native:** parser de `[[wikilinks]]`, backlinks, `#tags`, auto-descoberta de Vaults, modo `readOnly` e `_alexandria-inbox`.
- **Anti-Entropia & Curadoria:** ciclo `draft → validated → canonical → deprecated` (`superseded_by`), `report_outcome` (`helpful`/`outdated`/`failed`), promoção de learning para playbook, propostas de atualização com diff.
- **Busca & Segurança:** SQLite FTS5 (BM25), ranqueamento contextual por projeto (`get_project_briefing`), deduplicação, Secret Scanner, `.alexandriaignore`, MCP `stdio` + `Streamable HTTP` (tokens Bearer por KB), CLI, SDK TS e Web UI local (6 abas).

### 2.2 Todas as Capacidades da Minerva (*Publicação & Entrega de Artefatos*)
- **Publicação Multi-Formato para Consumo Humano:** upload de arquivo, pasta ou `.zip` (ou via MCP) de **HTML/CSS/JS interativos** (iframe sandbox com origem opaca + token HMAC), **Markdown GFM + Slides (`---`)**, **Mermaid (`.mmd`)** e **Tabelas (`CSV/TSV/JSON`)**.
- **Curadoria SemVer & Quality Gate:** ciclo de 2 estados (`Rascunho → Publicado`), versionamento `1.0.0 → 1.0.1`, Diff Visual, Quality Gate (0–100: segredos, viewport mobile, seções, assets).
- **Experiência de Reunião & Compartilhamento:** links limpos (`/a/<slug>`), subdomínios, Open Graph (WhatsApp), âncoras `#secao`, Modo Apresentação (`F`), Comentários por seção, PDF executivo, Analytics pré-reunião (quem leu e tempo por seção).
- **Governança & Hub:** Projetos/Coleções (`/p/<slug>`) com Co-branding, Galeria de Templates, acesso `Público / Não-listado / Restrito` por e-mail/`@domínio`, OTP 6 dígitos + OAuth Google/Microsoft, SSO do Hub AuronForge, chaves MCP individuais (`mnv_...`), leitura MCP opt-in (`allowMcpRead`).

### 2.3 Fronteira Clara no Ecossistema AuronForge

| Módulo | Pergunta que Responde | Objeto Central | O que **NÃO** faz (Fronteira) |
| :--- | :--- | :--- | :--- |
| **Alexandria** | *"O que sabemos?"* | Conhecimento declarativo (Playbooks, ADRs, Bugfixes, Contexto Obsidian, FAQs) | Não gerencia vaults de provedores de IA, não compila skills/agentes executáveis nem clona repos de skills. |
| **Minerva** | *"O que entregamos?"* | Artefatos publicados para humanos/clientes (Dashboards HTML, Propostas, Slides, Relatórios) | Não é repositório de prompts/skills de agentes nem biblioteca operacional de IDEs. |
| **Ultron** | *"Como orquestramos a execução?"* | Roteamento multi-provedor, RAG de código, memória de sessão, Quota Guard, terminais ConPTY | Não é biblioteca/editor/registry de skills e agentes (consome da Pandora). |
| **Jarvis** | *"Como conduzimos o Discovery?"* | Squad híbrida de 16 papéis e pipeline de 8 etapas para gerar specs dev-ready | Pode exportar/consumir suas skills e papéis via adaptador Pandora, sem ser o Vault universal do usuário. |
| **Pandora** | *"Como nossas IAs agem e quais habilidades têm?"* | **Skills** (instruções + scripts/templates/assets) e **Agentes** (persona, system prompt, modelo, tools, permissões, skills vinculadas) + **Adaptadores de Provedor** | **NÃO** guarda notas Obsidian, ADRs, FAQs ou playbooks organizacionais (isso é **Alexandria**). **NÃO** publica dashboards/propostas para clientes nem faz comentários/PDF de reunião (isso é **Minerva**). |

```mermaid
flowchart TB
    subgraph Hub["AuronForge AI Hub"]
        ALX["Alexandria<br/>(O que sabemos: Playbooks, ADRs, Obsidian, FAQs)"]
        PAN["PANDORA<br/>(Como agimos: Vault Canônico de Skills & Agentes)"]
        ULT["Ultron<br/>(Orquestração, Roteamento & Memória de Sessão)"]
        JAR["Jarvis<br/>(Squad Híbrida de Discovery)"]
        MIN["Minerva<br/>(O que entregamos: Artefatos & Curadoria p/ Clientes)"]
    end

    subgraph Sources["Origens Externas"]
        GH["GitHub / Gist / URLs / .zip"]
        LOCAL["Vaults Locais Existentes (Adopt)"]
    end

    subgraph Targets["Provedores de IA (Adaptadores + MCP)"]
        AGY["Antigravity (~/.agents/skills)"]
        CLD["Claude Code (.claude/skills & agents)"]
        CUR["Cursor (.cursor/rules & skills)"]
        CDX["Codex / Gemini CLI / Copilot / Windsurf"]
    end

    GH -->|"Clone + Quarentena"| PAN
    LOCAL -->|"Adopt / Import"| PAN
    PAN -->|"Adaptadores (Sync/Compile)"| AGY & CLD & CUR & CDX
    PAN -->|"MCP (Descoberta & Carga sob Demanda)"| ULT & JAR & AGY & CLD & CUR & CDX
    ALX -.->|"Contexto & Playbooks via MCP"| ULT & JAR
    JAR -.->|"Publica entregas"| MIN
```

> [!TIP]
> **Regra de Ouro entre Alexandria e Pandora:**  
> Um **Playbook na Alexandria** diz *"Nosso padrão de deploy na AWS exige backup prévio e aprovação no canal X"* (conhecimento institucional).  
> Uma **Skill na Pandora** diz *"Como executar uma auditoria de Dockerfile, com checklist operacional, script auxiliar e triggers específicos para Claude/Cursor/Antigravity"* (capacidade executável/reutilizável empacotada para provedores de IA).

---

## 3. Decisão Arquitetural: Precisamos de MCP? **Sim — Modelo Dual (MCP-First + Adaptadores)**

**Recomendação: SIM, a Pandora deve nascer MCP-First**, combinando **dois mecanismos complementares** que resolvem dores diferentes:

| Mecanismo | Quando Brilha | O que Resolve |
| :--- | :--- | :--- |
| **1. MCP-First (Runtime / Sob Demanda)** | Durante o uso diário nos chats/agentes e na integração com **Ultron** e **Jarvis**. | • **Economia de tokens (Zero Bloat):** em vez de carregar 80 skills no system prompt, o agente busca (`pandora_search`) e carrega (`pandora_get_skill`) apenas a skill relevante na hora.<br>• **Criação/Edição assistida:** o usuário pede no chat *"transforme esse fluxo que acabamos de fazer em uma skill na Pandora"* e a IA grava como `draft`.<br>• **Acesso universal:** funciona inclusive em clientes sem Vault local (ex.: ChatGPT via HTTP na Onda 3) e nos módulos AuronForge. |
| **2. Adaptadores de Provedor (Sync / Materialização)** | Quando o provedor precisa de arquivos físicos no seu Vault nativo para ativação automática, slash commands, subagentes nativos ou rules. | • Compila e sincroniza Skills e Agentes da Pandora para `.claude/`, `~/.agents/skills/`, `.cursor/rules/`, `.codex/skills/`, `.github/agents/`, etc.<br>• Suporta escopo **Global (User)** e **Projeto (Workspace)**.<br>• Detecta **Drift** (alterações feitas direto no Vault do provedor). |

### Catálogo Inicial do Servidor MCP da Pandora (`stdio` no MVP)

| Tipo | Nome | Responsabilidade |
| :--- | :--- | :--- |
| **Tool** | `pandora_search` | Busca full-text (BM25) em Skills e Agentes por termo, tags, tipo (`skill`/`agent`), categoria ou compatibilidade. |
| **Tool** | `pandora_list` | Lista Skills, Agentes e Packs com filtros e modo `summary` (baixo custo de tokens). |
| **Tool** | `pandora_get` | Retorna o conteúdo completo de uma Skill (incluindo arquivos auxiliares) ou Agente, opcionalmente já adaptado para um provedor-alvo. |
| **Tool** | `pandora_create` | Cria uma nova Skill ou Agente no Vault canônico (passando pelo Security Scanner; itens criados por IA podem entrar como `draft` ou `active`). |
| **Tool** | `pandora_update` | Atualiza metadados, instruções ou arquivos auxiliares de uma Skill/Agente (incrementando versão). |
| **Tool** | `pandora_delete` | Remove (ou arquiva) uma Skill ou Agente e opcionalmente limpa seus arquivos sincronizados nos provedores. |
| **Tool** | `pandora_clone` | Clona uma Skill ou Agente de URL (GitHub repo/subpasta, Gist, raw URL) colocando em **Quarentena** com relatório do Security Scanner. |
| **Tool** | `pandora_sync` | Compila e sincroniza uma Skill, Agente ou Pack para um ou mais provedores (Global ou Projeto), com suporte a `dry_run`. |
| **Tool** | `pandora_status` | Verifica status de sincronização e *drift* entre a Pandora e os Vaults locais dos provedores. |
| **Resource** | `pandora://catalog` | Índice compacto de todas as Skills e Agentes ativos (ideal para descoberta rápida). |
| **Resource** | `pandora://skill/{slug}` / `pandora://agent/{slug}` | Leitura direta do artefato canônico. |
| **Prompt** | `pandora_author_skill` / `pandora_author_agent` | Prompts guiados para ajudar o usuário a criar novas Skills ou Agentes bem estruturados seguindo o padrão canônico. |

---

## 4. Arquitetura Conceitual & Modelo Canônico (Local-First)

### 4.1 Formato Canônico Aberto (Zero Lock-in)
Inspirado no padrão aberto **Agent Skills (`SKILL.md`)** e na filosofia Local-First da Alexandria, tudo vive em arquivos legíveis em disco (versionáveis em Git) dentro de um Vault Pandora (padrão `~/.pandora/` ou workspace escolhido):

```text
~/.pandora/
├── pandora.json                 # Configuração global, provedores ativos, sync targets
├── .pandora/
│   └── index.db                 # Índice SQLite FTS5 + sync lock/hashes + quarentena (100% reconstruível)
├── skills/
│   └── <skill-slug>/
│       ├── SKILL.md             # Frontmatter YAML canônico + instruções Markdown
│       ├── scripts/             # (Opcional) scripts auxiliares (py, sh, ts)
│       ├── references/          # (Opcional) docs de referência / exemplos
│       └── overrides/           # (Opcional) ajustes finos específicos por provedor (ex: claude.yaml)
├── agents/
│   └── <agent-slug>/
│       ├── AGENT.md             # Frontmatter YAML (role, model_tier, tools, skills[], permissions) + system prompt
│       └── overrides/           # (Opcional) ajustes finos por provedor
├── packs/
│   └── <pack-slug>.yaml         # Coleção nomeada de skills[] + agents[] para aplicar em projetos
└── quarantine/                  # Itens clonados da internet aguardando auditoria/aprovação humana
```

**Metadados Canônicos (Exemplo de `SKILL.md`):**
```yaml
---
id: code-review-security
name: Code Review com Foco em AppSec
version: 1.0.0
type: skill
status: active                  # draft | quarantine | active | archived
description: Revisa PRs e diffs buscando falhas OWASP Top 10 e segredos vazados.
tags: [security, review, owasp]
triggers: ["revisar segurança", "audit pr", "owasp"]
compatible_providers: [all]     # ou lista específica: [claude, antigravity, cursor, codex]
origin:
  kind: local                   # local | github | gist | url | adopted
  source_url: null
  source_ref: null
  cloned_at: null
---
# Instruções da Skill...
```

**Metadados Canônicos (Exemplo de `AGENT.md`):**
```yaml
---
id: backend-architect
name: Arquiteto Backend Sênior
version: 1.0.0
type: agent
status: active
description: Especialista em design de APIs, modelagem de dados e resiliência.
model_tier: reasoning           # fast | balanced | reasoning (traduzido pelo adaptador para cada provedor!)
readonly: false
tools: [read, search, edit, terminal]
skills: [code-review-security]  # Referência a skills da própria Pandora!
tags: [architecture, backend]
---
# System Prompt do Agente...
```
> [!IMPORTANT]
> **Tradução Semântica de `model_tier` e `tools`:** Cada adaptador traduz automaticamente `model_tier: fast | balanced | reasoning` para o modelo correspondente daquele provedor (ex.: `haiku/sonnet/opus` no Claude, `flash/pro` no Antigravity/Gemini, etc.) e adapta campos proprietários de frontmatter sem que o usuário precise reescrever o agente!

### 4.2 Matriz de Adaptadores de Provedor

| Provedor | Escopo Global (User) | Escopo Projeto | Formato Alvo | Onda |
| :--- | :--- | :--- | :--- | :---: |
| **Claude CLI (Claude Code)** | `~/.claude/skills/<slug>/SKILL.md` & `~/.claude/agents/<slug>.md` | `.claude/skills/` & `.claude/agents/` | `SKILL.md` + Agent Markdown com frontmatter (`name`, `description`, `tools`, `model`) | **MVP (Onda 1)** |
| **ChatGPT / Codex CLI** | `~/.codex/skills/<slug>/SKILL.md` | `.agents/skills/<slug>/` + bloco gerenciado em `AGENTS.md` | `SKILL.md` (Agent Skills) + seção gerenciada (`<!-- pandora:start -->`) | **MVP (Onda 1)** |
| **Antigravity (`agy`) / Gemini CLI** | `~/.agents/skills/<slug>/SKILL.md` & `~/.gemini/skills/` | `.agents/skills/` + bloco gerenciado em `GEMINI.md` | `SKILL.md` (Agent Skills) + assets/scripts + seção gerenciada | **MVP (Onda 1)** |
| **Jarvis (AuronForge)** | — | `skills/<area>/<slug>/SKILL.md` + referência em `skills/roles.yaml` | `SKILL.md` com frontmatter Jarvis (`id`, `kind`, `stages`) + script opcional | **MVP (Onda 1)** |
| **Ultron (AuronForge)** | `~/.ultron/pandora-agents/` | `.ultron/agents/` + consumo dinâmico via MCP `pandora` | Manifesto JSON/Markdown de subagentes e prompts de delegação + MCP Runtime | **MVP (Onda 1)** |
| **Cursor / GitHub Copilot / Windsurf** | — | `.cursor/rules/*.mdc`, `.github/agents/*.agent.md`, `.windsurf/rules/` | Formatos proprietários adicionais de IDEs | Onda 2 |

### 4.3 Clonagem da Internet & Quarentena de Segurança (Security-by-Default)
Clonar skills e agentes da internet traz riscos reais (prompt injection oculto, scripts maliciosos, vazamento de `.env`). Por isso, toda clonagem segue um pipeline seguro:
1. **Fetch Inteligente:** suporta URL de repositório GitHub (`https://github.com/owner/repo/tree/main/skills/foo`), arquivo raw, Gist ou `.zip`/pasta local (via GitHub API / git sparse / HTTP).
2. **Normalização Automática:** detecta se a origem é formato Claude, Cursor `.mdc`, Agent Skills `SKILL.md` ou Markdown livre e converte para o formato canônico Pandora, preservando `origin.source_url` e `origin.source_ref` (commit/tag) para atualizações futuras.
3. **Security Scanner & Quarentena:**
   - Todo item clonado entra inicialmente em **`quarantine/`** (nunca é sincronizado automaticamente para provedores antes da aprovação!).
   - O Scanner analisa e pontua alertas:
     - **Secrets vazados** (API keys, tokens, senhas).
     - **Comandos destrutivos ou exfiltração** (`rm -rf`, `curl ... | bash`, leitura de `~/.ssh` ou `.env`, envio para URLs externas suspeitas).
     - **Padrões de Prompt Injection** (ex.: *"ignore previous instructions"*, instruções ocultas em comentários HTML/base64).
     - **Presença de código executável** (`.py`, `.sh`, `.js`, `.ps1`) destacado explicitamente para revisão humana.
4. **Aprovação Explícita:** o usuário revisa o relatório na CLI ou Web UI e clica em **Aprovar** (`quarantine → active`) para liberar o uso via MCP e Sync.

### 4.4 Stack Técnica Aprovada (Poliglota Multi-Repo Ready — Padrão Alexandria)

Seguindo a arquitetura consolidada do ecossistema AuronForge (mesma separação limpa da **Alexandria**):

```text
pandora/
├── contracts/                   # JSON Schemas canônicos (Skill, Agent, Pack, SyncManifest)
├── services/
│   └── pandora-core/            # Python 3.11+ (Domínio, Storage Markdown+YAML, SQLite FTS5,
│                                # IA/RAG futuro, Security Scanner, Clonador GitHub/URL,
│                                # Motor de Adaptadores, MCP Server stdio + HTTP API local)
├── packages/
│   ├── pandora-sdk/             # TypeScript (Node 22+) — Client tipado sobre Bridge/HTTP
│   └── pandora-cli/             # TypeScript (Node 22+) — CLI `pandora` (ANSI + comandos completos)
└── apps/
    └── pandora-web/             # React + Vite + TypeScript — Interface Web Local (consome API do Core)
```

- **`services/pandora-core` (Python 3.11+):** Dono único do domínio, pronto para IA, RAG/Embeddings (Onda 3), MCP `stdio` (zero dependências obrigatórias para o MVP), API REST local (`127.0.0.1:4320`) e ponte JSON (`bridge.py`) para a CLI/SDK.
- **`packages/pandora-cli` & `packages/pandora-sdk` (TypeScript / Node 22+):** CLI moderna e tipada com suporte completo a PowerShell, CMD e Bash.
- **`apps/pandora-web` (React + Vite + TypeScript):** SPA rápida e moderna conectada à API local do `pandora-core` (com design system próprio da Pandora alinhado ao AuronForge AI Hub).

---

## 5. Requisitos Funcionais (RF) e Não Funcionais (RNF)

### Requisitos Funcionais
- **RF01 — CRUD Completo de Skills e Agentes:** criar, ler, editar (metadados, corpo Markdown e arquivos auxiliares), listar, buscar e remover Skills e Agentes.
- **RF02 — Formato Canônico + Storage Local-First:** persistência em arquivos `.md`/`.yaml` legíveis + índice SQLite FTS5 100% reconstruível.
- **RF03 — Motor de Adaptadores Multi-Provedor:** compilar e sincronizar Skills e Agentes para Antigravity, Claude Code, Cursor, Codex e Gemini CLI (escopo Global e Projeto) com `dry-run` e modo `copy` ou `symlink`.
- **RF04 — Adopt (Importação de Vaults Existentes):** escanear os diretórios de provedores já instalados na máquina e importar Skills/Agentes existentes para a Pandora sem duplicação.
- **RF05 — Clonagem da Internet com Quarentena:** importar Skills/Agentes de repos/subpastas GitHub, Gists e URLs raw, normalizando para o formato canônico e passando pelo Security Scanner antes da ativação.
- **RF06 — MCP-First (`stdio`):** expor Tools, Resources e Prompts MCP para busca, leitura sob demanda, criação/edição assistida, clonagem em quarentena e sync.
- **RF07 — CLI Completa (`pandora`):** operar 100% dos fluxos via terminal, incluindo diagnóstico (`doctor`) e gerador de snippet MCP (`mcp-config`).
- **RF08 — Interface Web Local (`pandora ui`):** catálogo pesquisável, editor Markdown/YAML com preview, visualização do output compilado por provedor, painel de Sync/Drift, tela de Clone + Quarentena e tela de Configuração MCP.
- **RF09 — Collections / Packs:** agrupar Skills e Agentes em perfis reutilizáveis para aplicar em projetos com 1 comando.
- **RF10 — Detecção de Drift & Gestão de Conflitos:** identificar quando um arquivo no Vault de um provedor divergiu da Pandora (com opção de sobrescrever ou puxar de volta para a Pandora).

### Requisitos Não Funcionais
- **RNF01 — Performance:** busca local MCP/CLI `< 150ms (p95)`.
- **RNF02 — Segurança:** nenhum item clonado da internet é sincronizado sem sair da quarentena; bloqueio de *path traversal* e alerta de secrets/scripts.
- **RNF03 — Não-destrutivo:** o sync nunca apaga skills/agentes do provedor que não pertençam à Pandora (controle via manifesto `.pandora-sync.json` / marcadores gerenciados).
- **RNF04 — Compatibilidade Windows/macOS/Linux:** caminhos normalizados, fallback automático de `symlink` para `copy` no Windows sem privilégios de admin.
- **RNF05 — Lock-in Zero:** remover a Pandora deixa todos os arquivos Markdown e os Vaults sincronizados intactos e legíveis.

---

## 6. Roadmap de Produto (4 Ondas)

| Onda | Nome | Objetivo Principal | Entregas-Chave |
| :---: | :--- | :--- | :--- |
| **Onda 1 (MVP)** | **Vault Local, MCP-First & Adaptadores Core** | Resolver a dor central imediatamente na máquina local. | Core Python (`pandora-core`) + SQLite FTS5; CRUD completo (Skills & Agentes); MCP `stdio`; CLI TS (`pandora-cli`); Web UI React+Vite (`pandora-web`); 5 Adaptadores (Claude CLI, ChatGPT/Codex, Antigravity/Gemini CLI, **Jarvis** e **Ultron**); `adopt` de vaults locais; `clone` GitHub/URL com Quarentena + Security Scanner. |
| **Onda 2** | **Packs, Drift Bidirecional & Novas IDEs** | Produtividade em múltiplos projetos e expansão de IDEs. | Collections/Packs por projeto (`pandora.project.yaml`); Drift bidirecional (pull de volta para Pandora + diff visual); Adaptadores Cursor, GitHub Copilot e Windsurf; versionamento SemVer e histórico de revisões. |
| **Onda 3** | **Updates Upstream, Busca Semântica & MCP Remoto** | Manter skills clonadas sempre atualizadas e inteligentes. | `pandora upgrade` (checar atualizações no GitHub de origem com diff + re-scan); catálogo/registries comunitários; busca híbrida (BM25 + embeddings locais); MCP `Streamable HTTP` com tokens por escopo; telemetria de skills mais usadas. |
| **Onda 4** | **Pandora Cloud & Team Registry** | Compartilhamento em equipes e empresas no AuronForge Hub. | Sync via Git remoto ou servidor PostgreSQL; SSO do Hub AuronForge (mesmo padrão da Minerva); RBAC (packs corporativos obrigatórios vs. pessoais); marketplace interno de skills verificadas. |

---

## 7. Backlog Factível do MVP (Onda 1)

O backlog do MVP está fatiado em **6 Épicos e 20 Histórias de Usuário** independentes, testáveis e com sequência clara de entrega:

### Épico 1 — Fundação & Core Canônico (`pandora-core`)
| ID | História | Critério de Aceite Resumido | Prio |
| :--- | :--- | :--- | :---: |
| **US-01** | Inicializar Vault Pandora (`init`) e estrutura em disco | Cria `~/.pandora/` (ou `--vault`), `pandora.json`, pastas `skills/`, `agents/`, `packs/`, `quarantine/` e `.pandora/index.db`. | P0 |
| **US-02** | Contratos e Parser Canônico de `SKILL.md` e `AGENT.md` | Validação com Zod de frontmatter YAML + corpo Markdown + arquivos auxiliares (`scripts/`, `references/`). | P0 |
| **US-03** | CRUD Completo de Skills e Agentes no Core | Criar, ler, editar, listar, buscar e remover itens com escrita atômica em disco e reindexação imediata. | P0 |
| **US-04** | Índice SQLite FTS5 (BM25) Reconstruível | Busca rápida por nome, descrição, tags, triggers e corpo; comando `reindex` reconstrói 100% do disco. | P0 |

### Épico 2 — Motor de Adaptadores & Adopt
| ID | História | Critério de Aceite Resumido | Prio |
| :--- | :--- | :--- | :---: |
| **US-05** | Interface de Adaptador + Manifesto de Sync Não-Destrutivo | Contrato `ProviderAdapter` em Python com `compile()`, `sync()`, `unsync()`, `diff()`; rastreia hashes SHA-256 em manifesto sem apagar arquivos terceiros. | P0 |
| **US-06** | Adaptador **Antigravity (`agy`) / Gemini CLI** | Compila e sincroniza Skills para `~/.agents/skills/<slug>/` / `~/.gemini/skills/` ou `.agents/skills/` + bloco gerenciado em `GEMINI.md`. | P0 |
| **US-07** | Adaptador **Claude CLI (Claude Code)** | Compila Skills para `.claude/skills/<slug>/SKILL.md` e Agentes para `.claude/agents/<slug>.md` com mapeamento de `model_tier` e `tools`. | P0 |
| **US-08** | Adaptador **ChatGPT / Codex CLI** | Compila Skills para `~/.codex/skills/<slug>/` ou `.agents/skills/` e injeta bloco gerenciado (`<!-- pandora:start -->`) em `AGENTS.md`. | P0 |
| **US-09** | Adaptadores **AuronForge AI Hub (Jarvis & Ultron)** | Exporta/sincroniza Skills no formato `skills/<area>/<slug>/SKILL.md` (+ `roles.yaml`) para o **Jarvis** e definições de agentes/subagentes para o **Ultron** (`.ultron/agents/` + consumo via MCP). | P0 |
| **US-10** | Auto-descoberta e Importação de Vaults Locais (`adopt`) | Escaneia `~/.agents`, `~/.claude`, `~/.codex`, `~/.gemini` e projetos Jarvis/Ultron, lista itens encontrados e importa para a Pandora sem duplicar. | P1 |

### Épico 3 — Clonagem da Internet & Segurança
| ID | História | Critério de Aceite Resumido | Prio |
| :--- | :--- | :--- | :---: |
| **US-11** | Security Scanner de Skills e Agentes | Detecta secrets, comandos destrutivos/exfiltração, padrões de prompt injection e lista todos os arquivos executáveis com severidade (`low`/`medium`/`high`). | P0 |
| **US-12** | Clonagem de GitHub (Repo/Subpasta), Gist e URL Raw | Baixa Skill/Agente de URL externa, normaliza para formato canônico, grava metadados `origin` e coloca em `quarantine/`. | P0 |
| **US-13** | Fluxo de Revisão e Aprovação da Quarentena | Permite inspecionar diff/arquivos/alertas do Scanner e aprovar (`quarantine → active`) ou rejeitar/excluir. | P0 |

### Épico 4 — Servidor MCP-First (`pandora-mcp`)
| ID | História | Critério de Aceite Resumido | Prio |
| :--- | :--- | :--- | :---: |
| **US-14** | Servidor MCP `stdio` (Leitura e Descoberta) | Expõe `pandora_search`, `pandora_list`, `pandora_get` (com adaptação opcional por provedor) e Resources `pandora://catalog`, `pandora://skill/{slug}`, `pandora://agent/{slug}`. | P0 |
| **US-15** | Tools MCP de Gestão, Clone e Sync | Expõe `pandora_create`, `pandora_update`, `pandora_delete`, `pandora_clone` (sempre em quarentena), `pandora_sync` (com `dry_run`), `pandora_status` e Prompts de autoria. | P0 |

### Épico 5 — CLI (`pandora-cli`)
| ID | História | Critério de Aceite Resumido | Prio |
| :--- | :--- | :--- | :---: |
| **US-16** | Comandos Core da CLI (`init`, `list`, `search`, `show`, `create`, `edit`, `rm`) | Operação completa no terminal com saída formatada (tabela/JSON) e suporte a Windows PowerShell/CMD/Bash. | P0 |
| **US-17** | Comandos de Ecossistema (`clone`, `approve`, `adopt`, `sync`, `status`, `mcp-config`, `doctor`, `ui`) | Permite sincronizar provedores, clonar URLs, aprovar quarentena, gerar snippet MCP pronto e abrir a Web UI. | P0 |

### Épico 6 — Interface Web Local (`pandora-web`)
| ID | História | Critério de Aceite Resumido | Prio |
| :--- | :--- | :--- | :---: |
| **US-18** | Catálogo Web & Editor Visual de Skills/Agentes | Busca instantânea, filtros (Skill/Agente/Status/Tags), criação/edição com formulário de frontmatter + editor Markdown + visualização de arquivos auxiliares. | P0 |
| **US-19** | Painel de Provedores, Preview Compilado & Sync | Mostra provedores detectados, preview lado a lado de como a Skill/Agente fica compilada para cada provedor e botão de Sync (Global/Projeto) + `Adopt`. | P0 |
| **US-20** | Central de Clone, Quarentena & Setup MCP | Modal para colar URL do GitHub/Gist, visualização do relatório do Security Scanner com botão Aprovar/Rejeitar e aba `/mcp` com snippets prontos para Antigravity, Claude, Cursor e Codex. | P1 |

---

## 8. Status das Decisões de Alinhamento

1. **Stack Técnica:** **Aprovado** — `pandora-core` em **Python 3.11+** (Domínio, Storage, IA/RAG, Security Scanner, Adaptadores, MCP `stdio` + API HTTP), `pandora-cli` / `pandora-sdk` em **TypeScript (Node 22+)** e `pandora-web` em **React + Vite + TypeScript**.
2. **Adaptadores do MVP (Onda 1):** **Aprovado** — **Claude CLI**, **ChatGPT / Codex CLI**, **Antigravity / Gemini CLI**, **Jarvis** e **Ultron** (AuronForge AI Hub).
3. **Estratégia de Sync (Cópia Gerenciada vs. Symlink):** *Em alinhamento (explicação detalhada enviada no chat).*
4. **Repositório:** **Aprovado** — Implantar em `C:\Users\dudu_\.gemini\antigravity\scratch\pandora` (com repositório GitHub remoto criado pelo usuário).
