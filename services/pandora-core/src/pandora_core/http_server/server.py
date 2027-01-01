from __future__ import annotations

import argparse
import json
import mimetypes
import secrets
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

from pandora_core import __version__
from pandora_core.adapters.registry import (
    adopt_local_vaults,
    apply_pack,
    check_sync_status,
    compile_preview,
    compute_sync_diff,
    discover_adopt_candidates,
    list_providers,
    pull_drifted_item,
    sync_items,
)
from pandora_core.cloner.fetcher import (
    apply_upstream_update,
    check_upstream_update,
    clone_into_quarantine,
)
from pandora_core.mcp_server.server import PandoraMCPServer
from pandora_core.security.hub_sso import (
    create_hub_handoff_token,
    get_hub_manifest,
    verify_hub_handoff_token,
)
from pandora_core.security.scanner import scan_content
from pandora_core.security.tokens import create_token, list_tokens, revoke_token, verify_bearer
from pandora_core.storage.portability import export_bundle_bytes, git_sync_vault, import_bundle_bytes
from pandora_core.storage.vault import PandoraVault


def create_handler(vault: PandoraVault, web_dist: Path | None = None):
    mcp_server = PandoraMCPServer(vault)

    class PandoraHTTPHandler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
            return

        def _cors_headers(self) -> None:
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Access-Control-Allow-Methods", "GET, POST, PUT, PATCH, DELETE, OPTIONS")
            self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization, Mcp-Session-Id")
            self.send_header("Access-Control-Expose-Headers", "Mcp-Session-Id")

        def _send_json(self, data: Any, status: int = 200) -> None:
            body = json.dumps(data, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self._cors_headers()
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Connection", "close")
            self.end_headers()
            self.wfile.write(body)

        def _read_json(self) -> dict[str, Any]:
            length = int(self.headers.get("Content-Length", "0") or "0")
            if length <= 0:
                return {}
            raw = self.rfile.read(length).decode("utf-8", errors="replace")
            return json.loads(raw) if raw.strip() else {}

        def do_OPTIONS(self) -> None:  # noqa: N802
            self.send_response(204)
            self._cors_headers()
            self.end_headers()

        def do_GET(self) -> None:  # noqa: N802
            parsed = urlparse(self.path)
            path = parsed.path
            qs = parse_qs(parsed.query)

            try:
                if path == "/api/health":
                    items = vault.list_items(limit=500)
                    return self._send_json(
                        {
                            "status": "ok",
                            "service": "pandora-core",
                            "version": __version__,
                            "vault": str(vault.root),
                            "counts": {
                                "total": len(items),
                                "skills": sum(1 for i in items if i.type == "skill"),
                                "agents": sum(1 for i in items if i.type == "agent"),
                                "quarantine": sum(1 for i in items if i.status == "quarantine"),
                                "packs": len(vault.list_packs()),
                            },
                        }
                    )

                if path == "/api/items":
                    q = (qs.get("q") or [""])[0]
                    item_type = (qs.get("type") or [None])[0]
                    status = (qs.get("status") or [None])[0]
                    tag = (qs.get("tag") or [None])[0]
                    if q:
                        ranked = vault.hybrid_search(q, item_type=item_type, status=status, limit=100)
                        items_out = [
                            {**r["item"].to_dict(include_body=False), "score": r["score"], "matchedVia": r["matchedVia"]}
                            for r in ranked
                        ]
                        return self._send_json({"count": len(items_out), "items": items_out})
                    items = vault.list_items(item_type=item_type, status=status, tag=tag, limit=200)
                    return self._send_json({"count": len(items), "items": [i.to_dict(include_body=False) for i in items]})

                if path.startswith("/api/items/"):
                    parts = [p for p in path.split("/") if p]
                    item_id = parts[2]
                    if len(parts) == 3:
                        item = vault.get_item(item_id)
                        if not item:
                            return self._send_json({"error": "Item não encontrado."}, status=404)
                        vault.record_usage(item.id, "get", "web")
                        data = item.to_dict(include_body=True)
                        data["quarantineReport"] = vault.get_quarantine_report(item.id)
                        return self._send_json(data)
                    if len(parts) == 4 and parts[3] == "compile":
                        provider = (qs.get("provider") or ["claude"])[0]
                        scope = (qs.get("scope") or ["global"])[0]
                        return self._send_json(compile_preview(vault, item_id, provider, scope=scope))
                    if len(parts) == 4 and parts[3] == "revisions":
                        revs = vault.list_revisions(item_id)
                        return self._send_json({"itemId": item_id, "count": len(revs), "revisions": revs})
                    if len(parts) == 4 and parts[3] == "check-update":
                        return self._send_json(check_upstream_update(vault, item_id))

                if path == "/api/analytics":
                    return self._send_json(vault.get_analytics(limit=15))

                if path == "/api/tokens":
                    return self._send_json({"tokens": list_tokens(vault)})

                if path == "/api/hub/manifest":
                    return self._send_json(get_hub_manifest())

                if path == "/api/hub/identity":
                    auth = self.headers.get("Authorization") or ""
                    tok = auth[7:].strip() if auth.startswith("Bearer ") else (qs.get("token") or [""])[0]
                    return self._send_json({"authenticated": True, "identity": verify_hub_handoff_token(tok)})

                if path == "/api/bundle/export":
                    raw_zip, _ = export_bundle_bytes(vault)
                    self.send_response(200)
                    self._cors_headers()
                    self.send_header("Content-Type", "application/zip")
                    self.send_header("Content-Disposition", 'attachment; filename="pandora-vault.zip"')
                    self.send_header("Content-Length", str(len(raw_zip)))
                    self.end_headers()
                    self.wfile.write(raw_zip)
                    return

                if path == "/api/packs":
                    packs = vault.list_packs()
                    return self._send_json({"count": len(packs), "packs": [p.to_dict() for p in packs]})

                if path == "/api/providers":
                    return self._send_json({"providers": list_providers()})

                if path == "/api/sync/status":
                    provider = (qs.get("provider") or [None])[0]
                    return self._send_json(check_sync_status(vault, provider=provider))

                if path == "/api/sync/diff":
                    item_id = (qs.get("itemId") or [""])[0]
                    provider = (qs.get("provider") or [""])[0]
                    return self._send_json(compute_sync_diff(vault, item_id, provider))

                if path == "/api/adopt/discover":
                    project_dir = (qs.get("projectDir") or [None])[0]
                    cands = discover_adopt_candidates(project_dir)
                    return self._send_json({"count": len(cands), "candidates": cands})

                if path == "/api/mcp/config":
                    repo_root = Path(__file__).resolve().parents[5]
                    run_mcp = (repo_root / "services" / "pandora-core" / "run_mcp.py").as_posix()
                    vault_posix = vault.root.as_posix()
                    snippet = {
                        "mcpServers": {
                            "pandora": {
                                "command": "python",
                                "args": [run_mcp, "--vault", vault_posix],
                            }
                        }
                    }
                    http_snippet = {
                        "mcpServers": {
                            "pandora-http": {
                                "url": "http://127.0.0.1:4305/mcp",
                                "headers": {"Authorization": "Bearer <seu-token-pnd_...>"},
                            }
                        }
                    }
                    return self._send_json(
                        {"vault": vault_posix, "runMcp": run_mcp, "snippet": snippet, "httpSnippet": http_snippet}
                    )

                # Serve static built web UI if available
                if web_dist and web_dist.exists():
                    rel = path.lstrip("/") or "index.html"
                    candidate = (web_dist / rel).resolve()
                    if not candidate.exists() or candidate.is_dir():
                        candidate = web_dist / "index.html"
                    if candidate.exists():
                        raw = candidate.read_bytes()
                        mime, _ = mimetypes.guess_type(str(candidate))
                        self.send_response(200)
                        self.send_header("Content-Type", mime or "application/octet-stream")
                        self.send_header("Content-Length", str(len(raw)))
                        self.end_headers()
                        self.wfile.write(raw)
                        return

                return self._send_json({"error": f"Rota não encontrada: {path}"}, status=404)
            except KeyError as exc:
                return self._send_json({"error": str(exc)}, status=404)
            except Exception as exc:
                return self._send_json({"error": str(exc)}, status=400)

        def do_POST(self) -> None:  # noqa: N802
            parsed = urlparse(self.path)
            path = parsed.path
            try:
                body = self._read_json()

                # Streamable HTTP MCP Endpoint
                if path == "/mcp":
                    authorized, scope = verify_bearer(vault, self.headers.get("Authorization"))
                    if not authorized:
                        return self._send_json({"error": "Token Bearer inválido ou ausente."}, status=401)
                    session_id = self.headers.get("Mcp-Session-Id") or f"pnd-sess-{secrets.token_hex(8)}"
                    resp = mcp_server.handle_request(body, allowed_scope=scope)
                    if resp is None:
                        self.send_response(202)
                        self._cors_headers()
                        self.send_header("Mcp-Session-Id", session_id)
                        self.end_headers()
                        return
                    raw = json.dumps(resp, ensure_ascii=False).encode("utf-8")
                    self.send_response(200)
                    self._cors_headers()
                    self.send_header("Mcp-Session-Id", session_id)
                    self.send_header("Content-Type", "application/json; charset=utf-8")
                    self.send_header("Content-Length", str(len(raw)))
                    self.send_header("Connection", "close")
                    self.end_headers()
                    self.wfile.write(raw)
                    return

                if path == "/api/tokens":
                    tok = create_token(
                        vault,
                        str(body.get("name") or "mcp-client"),
                        str(body.get("scope") or "write"),
                        role=str(body.get("role") or "editor"),
                        team=str(body.get("team") or "default"),
                        allowed_tags=body.get("allowedTags") or [],
                    )
                    return self._send_json(tok, status=201)

                if path == "/api/hub/handoff":
                    return self._send_json(
                        create_hub_handoff_token(
                            str(body["email"]),
                            role=str(body.get("role") or "editor"),
                            ttl_seconds=int(body.get("ttlSeconds") or 300),
                        )
                    )

                if path == "/api/git/sync":
                    return self._send_json(
                        git_sync_vault(
                            vault,
                            remote=str(body.get("remote") or "origin"),
                            branch=str(body.get("branch") or "main"),
                            message=str(body.get("message") or "chore(pandora): sync vault"),
                        )
                    )

                if path.startswith("/api/items/") and path.endswith("/upgrade"):
                    item_id = path.split("/")[3]
                    return self._send_json(apply_upstream_update(vault, item_id))
                if path == "/api/items":
                    report = scan_content({"ENTRY.md": str(body.get("body", ""))})
                    item = vault.create_item(
                        item_id=body.get("id"),
                        name=str(body["name"]),
                        item_type=str(body["type"]),
                        description=str(body.get("description", "")),
                        body=str(body.get("body", "")),
                        status=str(body.get("status") or "active"),
                        version=str(body.get("version") or "1.0.0"),
                        tags=body.get("tags") or [],
                        triggers=body.get("triggers") or [],
                        compatible_providers=body.get("compatibleProviders") or ["all"],
                        model_tier=str(body.get("modelTier") or "balanced"),
                        readonly=bool(body.get("readonly", False)),
                        tools=body.get("tools") or [],
                        skills=body.get("skills") or [],
                        area=str(body.get("area") or "custom"),
                        stages=body.get("stages") or [],
                        overwrite=bool(body.get("overwrite", False)),
                    )
                    return self._send_json({"item": item.to_dict(include_body=True), "scanReport": report.to_dict()}, status=201)

                if path == "/api/clone":
                    res = clone_into_quarantine(
                        vault,
                        str(body["source"]),
                        item_type=body.get("type"),
                        item_id=body.get("id"),
                        overwrite=bool(body.get("overwrite", False)),
                    )
                    return self._send_json(res, status=201)

                if path.startswith("/api/items/") and path.endswith("/approve"):
                    item_id = path.split("/")[3]
                    item = vault.approve_quarantine(item_id)
                    return self._send_json({"item": item.to_dict(include_body=True), "approved": True})

                if path.startswith("/api/items/") and path.endswith("/rollback"):
                    item_id = path.split("/")[3]
                    rev_id = int(body["revisionId"])
                    item = vault.rollback_revision(item_id, rev_id)
                    return self._send_json({"item": item.to_dict(include_body=True), "rolledBackTo": rev_id})

                if path == "/api/packs":
                    pack = vault.create_pack(
                        pack_id=body.get("id"),
                        name=str(body["name"]),
                        description=str(body.get("description") or ""),
                        skills=body.get("skills") or [],
                        agents=body.get("agents") or [],
                        providers=body.get("providers") or ["claude", "codex", "antigravity"],
                        tags=body.get("tags") or [],
                        overwrite=bool(body.get("overwrite", True)),
                    )
                    return self._send_json({"pack": pack.to_dict()}, status=201)

                if path.startswith("/api/packs/") and path.endswith("/apply"):
                    pack_id = path.split("/")[3]
                    res = apply_pack(
                        vault,
                        pack_id,
                        providers=body.get("providers"),
                        scope=str(body.get("scope") or "project"),
                        project_dir=body.get("projectDir"),
                        use_symlink=bool(body.get("useSymlink", False)),
                        dry_run=bool(body.get("dryRun", False)),
                    )
                    return self._send_json(res)

                if path == "/api/sync/pull":
                    res = pull_drifted_item(vault, str(body["itemId"]), str(body["provider"]))
                    return self._send_json(res)

                if path == "/api/sync":
                    res = sync_items(
                        vault,
                        providers=[str(p) for p in (body.get("providers") or [])],
                        item_ids=body.get("itemIds"),
                        scope=str(body.get("scope") or "global"),
                        project_dir=body.get("projectDir"),
                        use_symlink=bool(body.get("useSymlink", False)),
                        dry_run=bool(body.get("dryRun", False)),
                    )
                    return self._send_json(res)

                if path == "/api/adopt":
                    res = adopt_local_vaults(
                        vault,
                        project_dir=body.get("projectDir"),
                        dry_run=bool(body.get("dryRun", False)),
                        overwrite=bool(body.get("overwrite", False)),
                    )
                    return self._send_json(res)

                if path == "/api/reindex":
                    count = vault.reindex()
                    return self._send_json({"indexedCount": count})

                return self._send_json({"error": f"Rota não encontrada: {path}"}, status=404)
            except FileExistsError as exc:
                return self._send_json({"error": str(exc)}, status=409)
            except PermissionError as exc:
                return self._send_json({"error": str(exc)}, status=403)
            except KeyError as exc:
                return self._send_json({"error": str(exc)}, status=404)
            except Exception as exc:
                return self._send_json({"error": str(exc)}, status=400)

        def do_PUT(self) -> None:  # noqa: N802
            parsed = urlparse(self.path)
            path = parsed.path
            try:
                if path.startswith("/api/items/"):
                    item_id = path.split("/")[3]
                    body = self._read_json()
                    mapped = {
                        "name": body.get("name"),
                        "description": body.get("description"),
                        "body": body.get("body"),
                        "status": body.get("status"),
                        "version": body.get("version"),
                        "tags": body.get("tags"),
                        "triggers": body.get("triggers"),
                        "compatible_providers": body.get("compatibleProviders"),
                        "model_tier": body.get("modelTier"),
                        "readonly": body.get("readonly"),
                        "tools": body.get("tools"),
                        "skills": body.get("skills"),
                        "area": body.get("area"),
                        "stages": body.get("stages"),
                    }
                    item = vault.update_item(item_id, mapped)
                    return self._send_json({"item": item.to_dict(include_body=True)})
                return self._send_json({"error": f"Rota não encontrada: {path}"}, status=404)
            except KeyError as exc:
                return self._send_json({"error": str(exc)}, status=404)
            except Exception as exc:
                return self._send_json({"error": str(exc)}, status=400)

        def do_DELETE(self) -> None:  # noqa: N802
            parsed = urlparse(self.path)
            path = parsed.path
            try:
                if path.startswith("/api/items/"):
                    item_id = path.split("/")[3]
                    return self._send_json(vault.delete_item(item_id))
                if path.startswith("/api/packs/"):
                    pack_id = path.split("/")[3]
                    return self._send_json(vault.delete_pack(pack_id))
                if path.startswith("/api/tokens/"):
                    token_id = path.split("/")[3]
                    return self._send_json(revoke_token(vault, token_id))
                return self._send_json({"error": f"Rota não encontrada: {path}"}, status=404)
            except KeyError as exc:
                return self._send_json({"error": str(exc)}, status=404)
            except Exception as exc:
                return self._send_json({"error": str(exc)}, status=400)

    return PandoraHTTPHandler


def serve_http(vault_dir: str | None = None, host: str = "127.0.0.1", port: int = 4305, seed_demo: bool = False) -> None:
    vault = PandoraVault(vault_dir)
    vault.init(seed_demo=seed_demo)
    repo_root = Path(__file__).resolve().parents[5]
    web_dist = repo_root / "apps" / "pandora-web" / "dist"
    handler = create_handler(vault, web_dist=web_dist if web_dist.exists() else None)
    httpd = ThreadingHTTPServer((host, port), handler)
    print(f"Pandora Core HTTP API rodando em http://{host}:{port} (vault: {vault.root})", flush=True)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        httpd.server_close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Pandora Core HTTP Server")
    parser.add_argument("--vault", default=None)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=4305)
    parser.add_argument("--seed-demo", action="store_true")
    args = parser.parse_args()
    serve_http(args.vault, host=args.host, port=args.port, seed_demo=args.seed_demo)


if __name__ == "__main__":
    main()
