# Guia MCP & Tokens (`pnd_...`) — Pandora *by AuronForge*

> A **Pandora** é **MCP-First** com transporte híbrido: **`stdio` local** (zero dependências Python) e **`Streamable HTTP` (`POST /mcp` na porta `4305`)** autenticado por tokens Bearer `pnd_...`.

---

## 1. Por que usar a Pandora via MCP?

1. **Zero Bloat de Contexto:** em vez de carregar dezenas de skills estaticamente no system prompt, o agente consulta `pandora_search` e carrega sob demanda (`pandora_get`) apenas a skill necessária para a tarefa atual.
2. **Criação Assistida pelo Chat:** peça ao seu agente *"salve esse checklist como uma skill na Pandora"* e ele usa `pandora_create` (passando pelo Security Scanner).
3. **Integração Nativa com Ultron e Jarvis:** os demais módulos do **AuronForge AI Hub** consomem o mesmo catálogo central sem duplicar arquivos.

---

## 2. Configuração Rápida (`stdio` Local)

Gere o snippet exato com os caminhos da sua máquina:
```powershell
node --experimental-strip-types packages\pandora-cli\src\cli.ts mcp-config --vault .\.pandora-demo
```

### Antigravity / Cursor / VS Code (`.mcp.json`)
```json
{
  "mcpServers": {
    "pandora": {
      "command": "python",
      "args": [
        "C:/Users/seu-usuario/.gemini/antigravity/scratch/pandora/services/pandora-core/run_mcp.py",
        "--vault",
        "C:/Users/seu-usuario/.pandora"
      ]
    }
  }
}
```

### Claude CLI (`claude mcp add`)
```bash
claude mcp add --scope user pandora -- \
  python /caminho/absoluto/pandora/services/pandora-core/run_mcp.py --vault /caminho/para/.pandora
```

### ChatGPT / Codex CLI (`codex mcp add`)
```bash
codex mcp add pandora -- \
  python /caminho/absoluto/pandora/services/pandora-core/run_mcp.py --vault /caminho/para/.pandora
```

---

## 3. Configuração Remota (`Streamable HTTP` · `POST /mcp`) & Tokens `pnd_...`

Com o servidor HTTP rodando (`http://127.0.0.1:4305`), gere um token Bearer com escopo controlado:

```powershell
# Token somente leitura (bloqueia qualquer tool de escrita/sync/delete)
node --experimental-strip-types packages\pandora-cli\src\cli.ts token create --name "Colega ReadOnly" --scope read

# Token de leitura e escrita
node --experimental-strip-types packages\pandora-cli\src\cli.ts token create --name "Claude HTTP" --scope write

# Listar e revogar tokens
node --experimental-strip-types packages\pandora-cli\src\cli.ts token list
node --experimental-strip-types packages\pandora-cli\src\cli.ts token revoke <tokenId>
```

Conecte via HTTP:
```bash
claude mcp add --transport http pandora http://127.0.0.1:4305/mcp \
  --header "Authorization: Bearer pnd_seu_token_gerado"
```
*(Se nenhum token estiver cadastrado no Vault, o acesso local em `127.0.0.1:4305/mcp` funciona sem header para facilitar testes; assim que o primeiro token é criado, o header `Authorization: Bearer pnd_...` passa a ser obrigatório.)*

---

## 4. Catálogo Completo MCP (19 Tools · 3 Resources · 2 Prompts)

### Tools de Leitura & Descoberta (Escopo `read`)
| Tool | Descrição |
| :--- | :--- |
| `pandora_search` | Busca Híbrida RRF (BM25 + vetores locais) com `detail: "summary" \| "full"`. |
| `pandora_list` | Lista Skills e Agentes com filtros de `type`, `status` e `tag`. |
| `pandora_get` | Retorna item completo e opcionalmente já compilado para um dos 9 provedores. |
| `pandora_status` | Provedores detectados, status de sync, contagem de drift e quarentena. |
| `pandora_diff` | Diff unificado entre a Pandora e o arquivo no Vault de um provedor. |
| `pandora_pack_list` | Lista todos os Packs cadastrados. |
| `pandora_history` | Histórico de revisões SemVer de uma Skill ou Agente. |
| `pandora_check_update` | Verifica atualizações upstream (GitHub/URL) com diff e Security Scanner. |
| `pandora_analytics` | Telemetria local de Top Skills/Agentes e acessos por canal. |

### Tools de Escrita & Operação (Escopo `write` / `admin`)
| Tool | Descrição |
| :--- | :--- |
| `pandora_create` | Cria nova Skill ou Agente (bloqueado se o Security Scanner detectar risco alto). |
| `pandora_update` | Atualiza metadados/corpo salvando snapshot de revisão SemVer. |
| `pandora_delete` | Remove permanentemente uma Skill ou Agente. |
| `pandora_clone` | Clona de GitHub/Gist/URL/pasta diretamente para `quarantine/`. |
| `pandora_approve` | Promove item da Quarentena (`quarantine → active`). |
| `pandora_sync` | Compila e sincroniza para 1 ou mais dos 9 provedores (suporta `dry_run` e `use_symlink`). |
| `pandora_pull` | Puxa edição manual do Vault do provedor de volta para a Pandora. |
| `pandora_pack_create` | Cria ou atualiza um Pack. |
| `pandora_pack_apply` | Aplica um Pack sincronizando todas as suas Skills e Agentes. |
| `pandora_upgrade` | Aplica atualização upstream (envia para Quarentena se o scanner detectar risco). |

### Resources & Prompts
- **Resources:** `pandora://catalog`, `pandora://skill/{id}`, `pandora://agent/{id}`
- **Prompts:** `pandora_author_skill`, `pandora_author_agent`
