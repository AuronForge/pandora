# Referência da API REST & MCP HTTP — Pandora *by AuronForge*

> **Base URL padrão:** `http://127.0.0.1:4305`  
> **Content-Type:** `application/json; charset=utf-8` (exceto `/api/bundle/export`, que retorna `application/zip`)

---

## 1. Saúde, Diagnóstico & Hub SSO

| Método | Rota | Descrição |
| :---: | :--- | :--- |
| `GET` | `/api/health` | Status do serviço, versão, caminho do Vault e contadores (`total`, `skills`, `agents`, `quarantine`, `packs`). |
| `GET` | `/api/analytics` | Telemetria local: `totalEvents`, `topItems[]`, `byChannel` e `byEvent`. |
| `GET` | `/api/hub/manifest` | Manifesto de descoberta do módulo Pandora para o **AuronForge AI Hub**. |
| `POST` | `/api/hub/handoff` | Emite token curto `hub.<payload>.<hmac>` para SSO cross-module (`{ email, role?, ttlSeconds? }`). |
| `GET` | `/api/hub/identity` | Valida token Hub SSO via `Authorization: Bearer hub...` ou `?token=...`. |

---

## 2. Skills & Agentes (CRUD, Revisões & Upstream Upgrade)

| Método | Rota | Descrição |
| :---: | :--- | :--- |
| `GET` | `/api/items` | Lista ou executa Busca Híbrida RRF. Query params: `q`, `type` (`skill`/`agent`), `status`, `tag`. |
| `POST` | `/api/items` | Cria Skill ou Agente (passa pelo Security Scanner). Retorna `201` com `{ item, scanReport }`. |
| `GET` | `/api/items/{id}` | Retorna item completo (`body`, `extraFileContents`, `quarantineReport`) e registra telemetria. |
| `PUT` | `/api/items/{id}` | Atualiza item, salva snapshot em `item_revisions` e incrementa versão SemVer. |
| `DELETE` | `/api/items/{id}` | Remove permanentemente o item do disco e do índice. |
| `GET` | `/api/items/{id}/compile` | Preview compilado para um provedor. Query params: `provider`, `scope` (`global`/`project`). |
| `GET` | `/api/items/{id}/revisions` | Lista histórico de revisões SemVer do item. |
| `POST` | `/api/items/{id}/rollback` | Restaura revisão anterior (`{ revisionId }`), gravando nova versão SemVer. |
| `POST` | `/api/items/{id}/approve` | Promove item da Quarentena (`quarantine → active`). |
| `GET` | `/api/items/{id}/check-update` | Consulta `origin.source_url` e retorna `{ hasUpdate, diff, scanReport }`. |
| `POST` | `/api/items/{id}/upgrade` | Aplica atualização upstream (move para `quarantine` se `scanReport.safe == false`). |
| `POST` | `/api/reindex` | Reconstrói 100% do índice SQLite FTS5 a partir dos arquivos em disco. |

---

## 3. Clonagem, Adaptadores, Sync, Drift & Adopt

| Método | Rota | Descrição |
| :---: | :--- | :--- |
| `POST` | `/api/clone` | Clona de GitHub/Gist/URL/pasta para Quarentena (`{ source, type?, id?, overwrite? }`). |
| `GET` | `/api/providers` | Lista os 9 provedores suportados e quais foram detectados na máquina. |
| `POST` | `/api/sync` | Sincroniza para provedores (`{ providers[], itemIds?, scope, projectDir?, useSymlink?, dryRun? }`). |
| `GET` | `/api/sync/status` | Retorna status de sincronização e *drift* (`synced`, `drifted`, `missing`). Query param opcional: `provider`. |
| `GET` | `/api/sync/diff` | Diff unificado entre Pandora e provedor. Query params obrigatórios: `itemId`, `provider`. |
| `POST` | `/api/sync/pull` | Puxa edição manual do provedor de volta para a Pandora (`{ itemId, provider }`). |
| `GET` | `/api/adopt/discover` | Lista Skills/Agentes descobertos nos Vaults locais. Query param opcional: `projectDir`. |
| `POST` | `/api/adopt` | Importa Skills/Agentes dos Vaults locais (`{ projectDir?, dryRun?, overwrite? }`). |

---

## 4. Packs (Collections)

| Método | Rota | Descrição |
| :---: | :--- | :--- |
| `GET` | `/api/packs` | Lista todos os Packs cadastrados. |
| `POST` | `/api/packs` | Cria ou atualiza um Pack (`{ id?, name, description?, skills[], agents[], providers[], tags[] }`). |
| `POST` | `/api/packs/{id}/apply` | Aplica um Pack sincronizando seus itens (`{ providers?, scope, projectDir?, useSymlink?, dryRun? }`). |
| `DELETE` | `/api/packs/{id}` | Remove um Pack. |

---

## 5. Portabilidade, Team Git Sync, Tokens & MCP Streamable HTTP

| Método | Rota | Descrição |
| :---: | :--- | :--- |
| `GET` | `/api/bundle/export` | Faz download do Vault completo em `.zip` com manifesto de checksums SHA-256. |
| `POST` | `/api/git/sync` | Executa commit + `pull --rebase` + `push` + reindexação no Vault Git (`{ remote?, branch?, message? }`). |
| `GET` | `/api/mcp/config` | Retorna snippets prontos para MCP `stdio` e `Streamable HTTP`. |
| `GET` | `/api/tokens` | Lista tokens Bearer `pnd_...` cadastrados (sem expor o segredo). |
| `POST` | `/api/tokens` | Gera novo token Bearer (`{ name, scope: "read"|"write"|"admin", role?, team?, allowedTags? }`). |
| `DELETE` | `/api/tokens/{id}` | Revoga instantaneamente um token Bearer. |
| `POST` | `/mcp` | **Endpoint MCP Streamable HTTP (JSON-RPC 2.0)**. Aceita header `Authorization: Bearer pnd_...` e retorna `Mcp-Session-Id`. |
