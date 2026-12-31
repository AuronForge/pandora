# Arquitetura da Solução — Pandora *by AuronForge*

> **Versão:** `0.0.1-beta` (Ondas 1 a 4 entregues)  
> **Direção Arquitetural:** Local-First · MCP-First · Poliglota Multi-Repo Ready · Security-by-Default

---

## 1. Visão Geral & Topologia de Componentes

A **Pandora *by AuronForge*** adota uma arquitetura em camadas com **dono único de domínio** (`services/pandora-core` em Python 3.11+ puro, zero dependências externas obrigatórias) e superfícies clientes em TypeScript (`pandora-sdk`, `pandora-cli`) e React 19 + Vite (`pandora-web`), conectadas por contratos JSON explícitos (`contracts/schemas/`).

```mermaid
flowchart TB
    subgraph Clients["Superfícies de Consumo"]
        AGENTS["Agentes & IDEs (Antigravity, Claude CLI, Codex, Cursor)"]
        HUB["AuronForge AI Hub (Ultron, Jarvis, Hub SSO)"]
        USER["Engenheiro / Curador (Browser :4305 / Terminal)"]
    end

    subgraph WebCLI["Camada TypeScript & React (Node 22+)"]
        CLI["packages/pandora-cli (CLI ANSI)"]
        SDK["packages/pandora-sdk (Client Tipado)"]
        WEB["apps/pandora-web (React 19 + Vite + Pandora Tokens)"]
    end

    subgraph Core["services/pandora-core (Python 3.11+ — Stdlib First)"]
        MCP_STDIO["MCP Server stdio (run_mcp.py)"]
        HTTP["HTTP Server (:4305) + REST API + Streamable HTTP (/mcp)"]
        BRIDGE["JSON Bridge (bridge.py)"]
        AUTH["Tokens Bearer pnd_... (RBAC) + Hub SSO (HMAC-SHA256)"]
        ADAPT["Motor de 9 Adaptadores + Adopt + Drift Diff/Pull"]
        CLONE["Clonador (GitHub/Gist/URL) + Upstream Upgrade"]
        SCAN["Security Scanner (Secrets, Injection, Cmd, Executáveis)"]
        HYBRID["Busca Híbrida RRF (SQLite FTS5 BM25 + LocalTfidfEmbedder)"]
        PORT["Portabilidade (.zip SHA-256) + Team Git Sync"]
        VAULT["PandoraVault (Markdown/YAML SSOT + SQLite Index)"]
    end

    AGENTS -->|"MCP stdio"| MCP_STDIO
    AGENTS & HUB -->|"MCP HTTP /mcp + Bearer"| HTTP
    USER --> CLI --> SDK --> BRIDGE
    USER -->|"http://127.0.0.1:4305"| HTTP
    WEB -.->|"build static dist/ ou dev proxy :5175"| HTTP

    MCP_STDIO --> VAULT
    HTTP --> AUTH --> MCP_STDIO
    HTTP --> VAULT & ADAPT & CLONE & PORT
    BRIDGE --> VAULT & ADAPT & CLONE & PORT
    VAULT --> HYBRID
    CLONE --> SCAN --> VAULT
    ADAPT --> VAULT
```

---

## 2. Modelo de Dados Local-First (Lock-in Zero)

### 2.1 Fonte de Verdade em Disco (`~/.pandora/` ou `--vault <dir>`)
```text
<vault>/
├── pandora.json                 # Config do Vault, provedores ativos e hashes SHA-256 dos tokens pnd_...
├── .pandora/
│   └── index.db                 # Índice SQLite FTS5 + sync_records + revisions + usage_logs (100% reconstruível)
├── skills/<slug>/
│   ├── SKILL.md                 # Frontmatter YAML canônico + instruções Markdown
│   └── <arquivos auxiliares>    # scripts/, references/, templates/
├── agents/<slug>/
│   └── AGENT.md                 # Frontmatter YAML (model_tier, readonly, tools[], skills[]) + System Prompt
├── packs/<pack-slug>.json       # Coleções nomeadas (skills[], agents[], providers[])
└── quarantine/
    ├── skills/<slug>/           # Itens clonados aguardando revisão de segurança
    └── agents/<slug>/
```

### 2.2 Tabelas do Índice SQLite (`.pandora/index.db`)
Todas as conexões SQLite utilizam `@contextmanager` com fechamento explícito (`finally: conn.close()`) para evitar *file locks* (`WinError 32`) no Windows.

| Tabela | Responsabilidade |
| :--- | :--- |
| `items` | Metadados estruturados, corpo normalizado, `origin_json`, `extra_files_json` e caminho em disco. |
| `items_fts` | Tabela virtual **SQLite FTS5** (`tokenize='unicode61'`) para busca lexical BM25. |
| `sync_records` | Manifesto de arquivos sincronizados por provedor (`target_path`, `sync_mode`, `content_hash` SHA-256) usado para detecção de *drift*. |
| `quarantine_reports` | Relatórios do Security Scanner (`riskLevel`, `findings[]`, `executableFiles[]`) vinculados aos itens em Quarentena. |
| `item_revisions` | Snapshots completos de cada edição/pull para histórico SemVer e Rollback em 1 clique. |
| `usage_logs` | Telemetria local de eventos (`get`, `search`, `sync`) por canal (`mcp`, `web`, `cli`). |

---

## 3. Motores Especializados

### 3.1 Busca Híbrida RRF (`search/hybrid.py`)
Combina o ranking lexical do **SQLite FTS5 (BM25)** com um ranker vetorial local **TF-IDF + n-gramas de caracteres** (`LocalTfidfEmbedder`, implementado sobre a interface extensível `EmbeddingProvider`) usando **Reciprocal Rank Fusion (RRF)**:
$$\text{score}_{\text{RRF}}(d) = \sum_{r \in \{\text{BM25}, \text{Vector}\}} \frac{1}{k + \text{rank}_r(d)} \quad (k = 60)$$
Isso garante matching exato para identificadores/tags e tolerância a variações/prefixos/acentuação sem depender de API externa.

### 3.2 Motor de 9 Adaptadores & Drift Bidirecional (`adapters/registry.py`)
Cada provedor implementa `ProviderAdapter` (`resolve_root`, `compile`, `detect_installed`):
- **Tradução semântica:** `model_tier` (`fast` / `balanced` / `reasoning`) e `tools` genéricos (`read`, `search`, `edit`, `terminal`, `web`) são mapeados para o vocabulário nativo de cada destino (ex.: `haiku`/`sonnet`/`opus` + `Read`/`Grep`/`Edit`/`Bash` no Claude CLI; `kind`/`stages` no Jarvis; `manifest.json` no Ultron; `.mdc` no Cursor; `.agent.md` no GitHub Copilot; `trigger: model_decision` no Windsurf).
- **Cópia Gerenciada (padrão) vs. `--symlink`:** grava o conteúdo compilado e armazena o hash SHA-256 em `sync_records`. Para arquivos compartilhados (`AGENTS.md`, `GEMINI.md`), utiliza blocos delimitados (`<!-- pandora:start:agent:<id> --> ... <!-- pandora:end:agent:<id> -->`), nunca sobrescrevendo conteúdo manual do usuário.
- **Drift Bidirecional:** `compute_sync_diff()` gera `unified_diff` linha a linha entre o esperado pela Pandora e o arquivo real no provedor; `pull_drifted_item()` traz a edição manual de volta para o Vault canônico criando uma nova revisão SemVer.

### 3.3 Pipeline de Clonagem, Quarentena & Upgrade (`cloner/fetcher.py` + `security/scanner.py`)
```mermaid
flowchart LR
    Src["GitHub (repo/tree/blob), Gist, URL raw ou Pasta"] --> Fetch["Fetch & Normalização Canônica"]
    Fetch --> Scan["Security Scanner (9 regras + executáveis)"]
    Scan --> Q["quarantine/ + Relatório salvo"]
    Q -->|"Revisão Humana"| App["approve -> active (Liberado p/ MCP & Sync)"]
    App -->|"pandora upgrade"| Up["Check Diff + Re-scan"]
    Up -->|"Limpo"| NewVer["Nova versão SemVer"]
    Up -->|"Risco >= medium"| Q
```

### 3.4 Segurança, RBAC & Hub SSO (`security/tokens.py` + `security/hub_sso.py`)
- **Tokens Bearer `pnd_...`:** armazenados apenas como hash SHA-256 em `pandora.json`, com escopos `read` (bloqueia tools de escrita no MCP HTTP), `write` e `admin`, além de `role`, `team` e `allowedTags`.
- **SSO do Hub AuronForge:** tokens curtos `hub.<payload_b64>.<hmac_sha256>` assinados com `AURONFORGE_HUB_SSO_SECRET`, compatíveis com o contrato cross-module do Hub (mesmo padrão da Minerva).
