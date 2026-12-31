from __future__ import annotations

import argparse
import json
import sys
from typing import Any

from pandora_core import __version__
from pandora_core.adapters.registry import (
    adopt_local_vaults,
    apply_pack,
    check_sync_status,
    compile_preview,
    compute_sync_diff,
    list_providers,
    pull_drifted_item,
    sync_items,
)
from pandora_core.cloner.fetcher import (
    apply_upstream_update,
    check_upstream_update,
    clone_into_quarantine,
)
from pandora_core.security.scanner import scan_content
from pandora_core.storage.vault import PandoraVault

WRITE_TOOLS = {
    "pandora_create",
    "pandora_update",
    "pandora_delete",
    "pandora_clone",
    "pandora_approve",
    "pandora_sync",
    "pandora_pack_create",
    "pandora_pack_apply",
    "pandora_pull",
    "pandora_upgrade",
}


TOOLS_SPEC: list[dict[str, Any]] = [
    {
        "name": "pandora_search",
        "description": "Busca full-text (BM25) em Skills e Agentes da biblioteca Pandora.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Termo ou pergunta de busca."},
                "type": {"type": "string", "enum": ["skill", "agent"]},
                "status": {"type": "string", "enum": ["draft", "quarantine", "active", "archived"]},
                "limit": {"type": "integer", "default": 10},
                "detail": {"type": "string", "enum": ["summary", "full"], "default": "summary"},
            },
            "required": ["query"],
        },
    },
    {
        "name": "pandora_list",
        "description": "Lista Skills e Agentes cadastrados na Pandora.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "type": {"type": "string", "enum": ["skill", "agent"]},
                "status": {"type": "string", "enum": ["draft", "quarantine", "active", "archived"]},
                "tag": {"type": "string"},
                "limit": {"type": "integer", "default": 50},
            },
        },
    },
    {
        "name": "pandora_get",
        "description": "Obtém o conteúdo completo de uma Skill ou Agente, opcionalmente compilado para um provedor.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "id": {"type": "string"},
                "provider": {
                    "type": "string",
                    "enum": ["claude", "codex", "antigravity", "gemini", "jarvis", "ultron", "cursor", "copilot", "windsurf"],
                },
                "scope": {"type": "string", "enum": ["global", "project"], "default": "global"},
            },
            "required": ["id"],
        },
    },
    {
        "name": "pandora_create",
        "description": "Cria uma nova Skill ou Agente na Pandora (passando pelo Security Scanner).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "id": {"type": "string"},
                "name": {"type": "string"},
                "type": {"type": "string", "enum": ["skill", "agent"]},
                "description": {"type": "string"},
                "body": {"type": "string"},
                "status": {"type": "string", "enum": ["draft", "active"], "default": "draft"},
                "tags": {"type": "array", "items": {"type": "string"}},
                "triggers": {"type": "array", "items": {"type": "string"}},
                "model_tier": {"type": "string", "enum": ["fast", "balanced", "reasoning"]},
                "readonly": {"type": "boolean"},
                "tools": {"type": "array", "items": {"type": "string"}},
                "skills": {"type": "array", "items": {"type": "string"}},
            },
            "required": ["name", "type", "description", "body"],
        },
    },
    {
        "name": "pandora_update",
        "description": "Atualiza metadados ou instruções de uma Skill ou Agente existente.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "id": {"type": "string"},
                "name": {"type": "string"},
                "description": {"type": "string"},
                "body": {"type": "string"},
                "status": {"type": "string", "enum": ["draft", "active", "archived"]},
                "tags": {"type": "array", "items": {"type": "string"}},
                "triggers": {"type": "array", "items": {"type": "string"}},
                "model_tier": {"type": "string", "enum": ["fast", "balanced", "reasoning"]},
                "tools": {"type": "array", "items": {"type": "string"}},
                "skills": {"type": "array", "items": {"type": "string"}},
            },
            "required": ["id"],
        },
    },
    {
        "name": "pandora_delete",
        "description": "Remove permanentemente uma Skill ou Agente da Pandora.",
        "inputSchema": {
            "type": "object",
            "properties": {"id": {"type": "string"}},
            "required": ["id"],
        },
    },
    {
        "name": "pandora_clone",
        "description": "Clona uma Skill ou Agente de URL (GitHub/Gist/raw/local) para a Quarentena com Security Scanner.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "source": {"type": "string", "description": "URL GitHub, Gist, raw ou caminho local."},
                "type": {"type": "string", "enum": ["skill", "agent"]},
                "id": {"type": "string"},
                "overwrite": {"type": "boolean", "default": False},
            },
            "required": ["source"],
        },
    },
    {
        "name": "pandora_approve",
        "description": "Aprova um item em Quarentena (quarantine -> active) após revisão de segurança.",
        "inputSchema": {
            "type": "object",
            "properties": {"id": {"type": "string"}},
            "required": ["id"],
        },
    },
    {
        "name": "pandora_sync",
        "description": "Compila e sincroniza Skills/Agentes da Pandora para os Vaults dos provedores de IA.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "providers": {
                    "type": "array",
                    "items": {
                        "type": "string",
                        "enum": ["claude", "codex", "antigravity", "gemini", "jarvis", "ultron", "cursor", "copilot", "windsurf"],
                    },
                },
                "item_ids": {"type": "array", "items": {"type": "string"}},
                "scope": {"type": "string", "enum": ["global", "project"], "default": "global"},
                "project_dir": {"type": "string"},
                "use_symlink": {"type": "boolean", "default": False},
                "dry_run": {"type": "boolean", "default": False},
            },
            "required": ["providers"],
        },
    },
    {
        "name": "pandora_status",
        "description": "Verifica provedores detectados, status de sincronização e drift nos Vaults.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "provider": {"type": "string"},
            },
        },
    },
    {
        "name": "pandora_pack_list",
        "description": "Lista todos os Packs (coleções de Skills e Agentes) cadastrados na Pandora.",
        "inputSchema": {"type": "object", "properties": {}},
    },
    {
        "name": "pandora_pack_create",
        "description": "Cria ou atualiza um Pack agrupando Skills, Agentes e provedores-alvo.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "id": {"type": "string"},
                "name": {"type": "string"},
                "description": {"type": "string"},
                "skills": {"type": "array", "items": {"type": "string"}},
                "agents": {"type": "array", "items": {"type": "string"}},
                "providers": {"type": "array", "items": {"type": "string"}},
                "overwrite": {"type": "boolean", "default": True},
            },
            "required": ["name"],
        },
    },
    {
        "name": "pandora_pack_apply",
        "description": "Aplica um Pack sincronizando todas as suas Skills e Agentes para os provedores configurados.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "pack_id": {"type": "string"},
                "providers": {"type": "array", "items": {"type": "string"}},
                "scope": {"type": "string", "enum": ["global", "project"], "default": "project"},
                "project_dir": {"type": "string"},
                "dry_run": {"type": "boolean", "default": False},
            },
            "required": ["pack_id"],
        },
    },
    {
        "name": "pandora_diff",
        "description": "Calcula o diff unificado entre a versão canônica na Pandora e o arquivo no Vault do provedor.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "id": {"type": "string"},
                "provider": {"type": "string"},
            },
            "required": ["id", "provider"],
        },
    },
    {
        "name": "pandora_pull",
        "description": "Importa (pull) alterações feitas manualmente no Vault do provedor de volta para a Pandora.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "id": {"type": "string"},
                "provider": {"type": "string"},
            },
            "required": ["id", "provider"],
        },
    },
    {
        "name": "pandora_history",
        "description": "Lista o histórico de revisões SemVer de uma Skill ou Agente.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "id": {"type": "string"},
                "limit": {"type": "integer", "default": 15},
            },
            "required": ["id"],
        },
    },
    {
        "name": "pandora_check_update",
        "description": "Verifica se há atualização upstream (GitHub/URL) para um item clonado, retornando diff e Security Scanner.",
        "inputSchema": {
            "type": "object",
            "properties": {"id": {"type": "string"}},
            "required": ["id"],
        },
    },
    {
        "name": "pandora_upgrade",
        "description": "Aplica atualização upstream em item clonado (vai para quarentena se o scanner detectar risco).",
        "inputSchema": {
            "type": "object",
            "properties": {"id": {"type": "string"}},
            "required": ["id"],
        },
    },
    {
        "name": "pandora_analytics",
        "description": "Retorna telemetria local: Top Skills/Agentes mais usados e acessos por canal.",
        "inputSchema": {
            "type": "object",
            "properties": {"limit": {"type": "integer", "default": 10}},
        },
    },
]


class PandoraMCPServer:
    def __init__(self, vault: PandoraVault) -> None:
        self.vault = vault
        self.vault.ensure_initialized()

    def handle_request(self, req: dict[str, Any], *, allowed_scope: str = "write") -> dict[str, Any] | None:
        req_id = req.get("id")
        method = req.get("method", "")
        params = req.get("params") or {}

        if method == "notifications/initialized":
            return None

        try:
            if method == "initialize":
                result = {
                    "protocolVersion": "2024-11-05",
                    "capabilities": {
                        "tools": {},
                        "resources": {},
                        "prompts": {},
                    },
                    "serverInfo": {"name": "pandora", "version": __version__},
                }
            elif method == "ping":
                result = {}
            elif method == "tools/list":
                result = {"tools": TOOLS_SPEC}
            elif method == "tools/call":
                tool_name = params.get("name", "")
                if allowed_scope != "write" and tool_name in WRITE_TOOLS:
                    raise PermissionError(f"Token com escopo '{allowed_scope}' não tem permissão para executar '{tool_name}'.")
                result = self._call_tool(tool_name, params.get("arguments") or {})
            elif method == "resources/list":
                result = self._list_resources()
            elif method == "resources/read":
                result = self._read_resource(params.get("uri", ""))
            elif method == "prompts/list":
                result = {
                    "prompts": [
                        {
                            "name": "pandora_author_skill",
                            "description": "Guia a criação de uma nova Skill canônica na Pandora.",
                            "arguments": [{"name": "goal", "description": "Objetivo da skill", "required": True}],
                        },
                        {
                            "name": "pandora_author_agent",
                            "description": "Guia a criação de um novo Agente canônico na Pandora.",
                            "arguments": [{"name": "role", "description": "Papel do agente", "required": True}],
                        },
                    ]
                }
            elif method == "prompts/get":
                result = self._get_prompt(params.get("name", ""), params.get("arguments") or {})
            else:
                return {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "error": {"code": -32601, "message": f"Method not found: {method}"},
                }
            return {"jsonrpc": "2.0", "id": req_id, "result": result}
        except Exception as exc:
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "error": {"code": -32000, "message": str(exc)},
            }

    def _call_tool(self, name: str, args: dict[str, Any]) -> dict[str, Any]:
        if name == "pandora_search":
            include_body = args.get("detail", "summary") == "full"
            ranked = self.vault.hybrid_search(
                str(args.get("query", "")),
                item_type=args.get("type"),
                status=args.get("status"),
                limit=int(args.get("limit", 10)),
            )
            payload: Any = {
                "count": len(ranked),
                "results": [
                    {
                        **r["item"].to_dict(include_body=include_body),
                        "score": r["score"],
                        "matchedVia": r["matchedVia"],
                    }
                    for r in ranked
                ],
            }
        elif name == "pandora_list":
            items = self.vault.list_items(
                item_type=args.get("type"),
                status=args.get("status"),
                tag=args.get("tag"),
                limit=int(args.get("limit", 50)),
            )
            payload = {"count": len(items), "items": [i.to_dict(include_body=False) for i in items]}
        elif name == "pandora_get":
            item = self.vault.get_item(str(args["id"]))
            if not item:
                raise KeyError(f"Item '{args['id']}' não encontrado.")
            self.vault.record_usage(item.id, "get", "mcp")
            payload = {"item": item.to_dict(include_body=True)}
            if args.get("provider"):
                payload["compiled"] = compile_preview(
                    self.vault, item.id, str(args["provider"]), scope=str(args.get("scope") or "global")
                )
        elif name == "pandora_create":
            report = scan_content({"ENTRY.md": str(args.get("body", ""))})
            if not report.safe:
                raise ValueError(f"Security Scanner bloqueou a criação (risco={report.risk_level}): {report.findings[0].message}")
            item = self.vault.create_item(
                item_id=args.get("id"),
                name=str(args["name"]),
                item_type=str(args["type"]),
                description=str(args["description"]),
                body=str(args["body"]),
                status=str(args.get("status") or "draft"),
                tags=args.get("tags"),
                triggers=args.get("triggers"),
                model_tier=str(args.get("model_tier") or "balanced"),
                readonly=bool(args.get("readonly", False)),
                tools=args.get("tools"),
                skills=args.get("skills"),
            )
            payload = {"item": item.to_dict(include_body=True), "scanReport": report.to_dict()}
        elif name == "pandora_update":
            item = self.vault.update_item(str(args["id"]), args)
            payload = {"item": item.to_dict(include_body=True)}
        elif name == "pandora_delete":
            payload = self.vault.delete_item(str(args["id"]))
        elif name == "pandora_clone":
            payload = clone_into_quarantine(
                self.vault,
                str(args["source"]),
                item_type=args.get("type"),
                item_id=args.get("id"),
                overwrite=bool(args.get("overwrite", False)),
            )
        elif name == "pandora_approve":
            item = self.vault.approve_quarantine(str(args["id"]))
            payload = {"item": item.to_dict(include_body=False), "approved": True}
        elif name == "pandora_sync":
            payload = sync_items(
                self.vault,
                providers=[str(p) for p in args["providers"]],
                item_ids=args.get("item_ids"),
                scope=str(args.get("scope") or "global"),
                project_dir=args.get("project_dir"),
                use_symlink=bool(args.get("use_symlink", False)),
                dry_run=bool(args.get("dry_run", False)),
            )
        elif name == "pandora_status":
            payload = {
                "vault": str(self.vault.root),
                "providers": list_providers(),
                "sync": check_sync_status(self.vault, provider=args.get("provider")),
                "quarantineCount": len(self.vault.list_items(status="quarantine")),
            }
        elif name == "pandora_pack_list":
            packs = self.vault.list_packs()
            payload = {"count": len(packs), "packs": [p.to_dict() for p in packs]}
        elif name == "pandora_pack_create":
            pack = self.vault.create_pack(
                pack_id=args.get("id"),
                name=str(args["name"]),
                description=str(args.get("description") or ""),
                skills=args.get("skills") or [],
                agents=args.get("agents") or [],
                providers=args.get("providers") or ["claude", "codex", "antigravity"],
                overwrite=bool(args.get("overwrite", True)),
            )
            payload = {"pack": pack.to_dict()}
        elif name == "pandora_pack_apply":
            payload = apply_pack(
                self.vault,
                str(args["pack_id"]),
                providers=args.get("providers"),
                scope=str(args.get("scope") or "project"),
                project_dir=args.get("project_dir"),
                dry_run=bool(args.get("dry_run", False)),
            )
        elif name == "pandora_diff":
            payload = compute_sync_diff(self.vault, str(args["id"]), str(args["provider"]))
        elif name == "pandora_pull":
            payload = pull_drifted_item(self.vault, str(args["id"]), str(args["provider"]))
        elif name == "pandora_history":
            revs = self.vault.list_revisions(str(args["id"]), limit=int(args.get("limit", 15)))
            payload = {"itemId": args["id"], "count": len(revs), "revisions": revs}
        elif name == "pandora_check_update":
            payload = check_upstream_update(self.vault, str(args["id"]))
        elif name == "pandora_upgrade":
            payload = apply_upstream_update(self.vault, str(args["id"]))
        elif name == "pandora_analytics":
            payload = self.vault.get_analytics(limit=int(args.get("limit", 10)))
        else:
            raise ValueError(f"Tool desconhecida: {name}")

        return {
            "content": [{"type": "text", "text": json.dumps(payload, indent=2, ensure_ascii=False)}],
            "isError": False,
        }

    def _list_resources(self) -> dict[str, Any]:
        items = self.vault.list_items(status="active", limit=100)
        resources = [
            {
                "uri": "pandora://catalog",
                "name": "Catálogo Pandora (Skills & Agentes)",
                "mimeType": "application/json",
            }
        ]
        for item in items:
            resources.append(
                {
                    "uri": f"pandora://{item.type}/{item.id}",
                    "name": f"[{item.type}] {item.name}",
                    "description": item.description,
                    "mimeType": "text/markdown",
                }
            )
        return {"resources": resources}

    def _read_resource(self, uri: str) -> dict[str, Any]:
        if uri == "pandora://catalog":
            items = self.vault.list_items(status="active", limit=200)
            return {
                "contents": [
                    {
                        "uri": uri,
                        "mimeType": "application/json",
                        "text": json.dumps([i.to_dict(include_body=False) for i in items], indent=2, ensure_ascii=False),
                    }
                ]
            }
        if uri.startswith(("pandora://skill/", "pandora://agent/")):
            slug = uri.split("/", 3)[-1]
            item = self.vault.get_item(slug)
            if not item:
                raise KeyError(f"Recurso não encontrado: {uri}")
            return {"contents": [{"uri": uri, "mimeType": "text/markdown", "text": item.body}]}
        raise ValueError(f"URI não suportada: {uri}")

    def _get_prompt(self, name: str, args: dict[str, Any]) -> dict[str, Any]:
        if name == "pandora_author_skill":
            goal = args.get("goal", "")
            text = (
                f"Crie uma Skill canônica da Pandora para o objetivo: '{goal}'.\n"
                "Inclua: nome claro, descrição concisa, tags, triggers e instruções passo a passo reutilizáveis.\n"
                "Ao finalizar, salve usando a tool `pandora_create` com `type: 'skill'`."
            )
        elif name == "pandora_author_agent":
            role = args.get("role", "")
            text = (
                f"Crie um Agente canônico da Pandora para o papel: '{role}'.\n"
                "Defina: `model_tier` (fast/balanced/reasoning), `tools`, `skills` vinculadas e System Prompt objetivo.\n"
                "Ao finalizar, salve usando a tool `pandora_create` com `type: 'agent'`."
            )
        else:
            raise ValueError(f"Prompt desconhecido: {name}")
        return {"messages": [{"role": "user", "content": {"type": "text", "text": text}}]}


def serve_stdio(vault_dir: str | None = None) -> None:
    vault = PandoraVault(vault_dir)
    server = PandoraMCPServer(vault)
    for raw_line in sys.stdin:
        line = raw_line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except json.JSONDecodeError:
            continue
        resp = server.handle_request(req)
        if resp is not None:
            sys.stdout.write(json.dumps(resp, ensure_ascii=False) + "\n")
            sys.stdout.flush()


def main() -> None:
    parser = argparse.ArgumentParser(description="Pandora MCP Server (stdio)")
    parser.add_argument("--vault", default=None, help="Diretório do Vault Pandora")
    args = parser.parse_args()
    serve_stdio(args.vault)


if __name__ == "__main__":
    main()
