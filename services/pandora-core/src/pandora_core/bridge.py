from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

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
from pandora_core.security.tokens import create_token, list_tokens, revoke_token
from pandora_core.storage.portability import export_bundle_file, git_sync_vault, import_bundle_bytes
from pandora_core.storage.vault import PandoraVault


def dispatch(action: str, payload: dict[str, Any]) -> Any:
    vault = PandoraVault(payload.get("vault"))

    if action == "init":
        return vault.init(seed_demo=bool(payload.get("seedDemo", False)))
    if action == "list":
        items = vault.list_items(
            item_type=payload.get("type"),
            status=payload.get("status"),
            tag=payload.get("tag"),
            limit=int(payload.get("limit", 100)),
        )
        return {"count": len(items), "items": [i.to_dict(include_body=False) for i in items]}
    if action == "search":
        ranked = vault.hybrid_search(
            str(payload.get("query", "")),
            item_type=payload.get("type"),
            status=payload.get("status"),
            limit=int(payload.get("limit", 20)),
        )
        include_body = bool(payload.get("full", False))
        return {
            "count": len(ranked),
            "results": [
                {**r["item"].to_dict(include_body=include_body), "score": r["score"], "matchedVia": r["matchedVia"]}
                for r in ranked
            ],
        }
    if action == "get":
        item = vault.get_item(str(payload["id"]))
        if not item:
            raise KeyError(f"Item '{payload['id']}' não encontrado.")
        res = item.to_dict(include_body=True)
        res["quarantineReport"] = vault.get_quarantine_report(item.id)
        return res
    if action == "create":
        item = vault.create_item(
            item_id=payload.get("id"),
            name=str(payload["name"]),
            item_type=str(payload["type"]),
            description=str(payload.get("description", "")),
            body=str(payload.get("body", "")),
            status=str(payload.get("status") or "active"),
            tags=payload.get("tags") or [],
            triggers=payload.get("triggers") or [],
            model_tier=str(payload.get("modelTier") or "balanced"),
            readonly=bool(payload.get("readonly", False)),
            tools=payload.get("tools") or [],
            skills=payload.get("skills") or [],
            overwrite=bool(payload.get("overwrite", False)),
        )
        return item.to_dict(include_body=True)
    if action == "update":
        item = vault.update_item(str(payload["id"]), payload.get("updates") or {})
        return item.to_dict(include_body=True)
    if action == "delete":
        return vault.delete_item(str(payload["id"]))
    if action == "clone":
        return clone_into_quarantine(
            vault,
            str(payload["source"]),
            item_type=payload.get("type"),
            item_id=payload.get("id"),
            overwrite=bool(payload.get("overwrite", False)),
        )
    if action == "approve":
        item = vault.approve_quarantine(str(payload["id"]))
        return {"approved": True, "item": item.to_dict(include_body=False)}
    if action == "sync":
        return sync_items(
            vault,
            providers=[str(p) for p in payload["providers"]],
            item_ids=payload.get("itemIds"),
            scope=str(payload.get("scope") or "global"),
            project_dir=payload.get("projectDir"),
            use_symlink=bool(payload.get("useSymlink", False)),
            dry_run=bool(payload.get("dryRun", False)),
        )
    if action == "compile":
        return compile_preview(
            vault,
            str(payload["id"]),
            str(payload["provider"]),
            scope=str(payload.get("scope") or "global"),
        )
    if action == "adopt":
        return adopt_local_vaults(
            vault,
            project_dir=payload.get("projectDir"),
            dry_run=bool(payload.get("dryRun", False)),
            overwrite=bool(payload.get("overwrite", False)),
        )
    if action == "status":
        vault.ensure_initialized()
        return {
            "vault": str(vault.root),
            "providers": list_providers(),
            "sync": check_sync_status(vault, provider=payload.get("provider")),
            "itemsCount": len(vault.list_items(limit=500)),
            "quarantineCount": len(vault.list_items(status="quarantine", limit=500)),
        }
    if action == "doctor":
        vault.ensure_initialized()
        items = vault.list_items(limit=500)
        return {
            "ok": True,
            "vault": str(vault.root),
            "dbExists": vault.db_path.exists(),
            "skills": sum(1 for i in items if i.type == "skill"),
            "agents": sum(1 for i in items if i.type == "agent"),
            "quarantine": sum(1 for i in items if i.status == "quarantine"),
            "providers": list_providers(),
            "sync": check_sync_status(vault),
        }
    if action == "mcp-config":
        vault.ensure_initialized()
        repo_root = Path(__file__).resolve().parents[4]
        run_mcp = (repo_root / "services" / "pandora-core" / "run_mcp.py").as_posix()
        return {
            "mcpServers": {
                "pandora": {
                    "command": "python",
                    "args": [run_mcp, "--vault", vault.root.as_posix()],
                }
            }
        }
    if action == "pack-list":
        packs = vault.list_packs()
        return {"count": len(packs), "packs": [p.to_dict() for p in packs]}
    if action == "pack-create":
        pack = vault.create_pack(
            pack_id=payload.get("id"),
            name=str(payload["name"]),
            description=str(payload.get("description") or ""),
            skills=payload.get("skills") or [],
            agents=payload.get("agents") or [],
            providers=payload.get("providers") or ["claude", "codex", "antigravity"],
            tags=payload.get("tags") or [],
            overwrite=bool(payload.get("overwrite", True)),
        )
        return pack.to_dict()
    if action == "pack-apply":
        return apply_pack(
            vault,
            str(payload["packId"]),
            providers=payload.get("providers"),
            scope=str(payload.get("scope") or "project"),
            project_dir=payload.get("projectDir"),
            use_symlink=bool(payload.get("useSymlink", False)),
            dry_run=bool(payload.get("dryRun", False)),
        )
    if action == "pack-delete":
        return vault.delete_pack(str(payload["packId"]))
    if action == "diff":
        return compute_sync_diff(vault, str(payload["id"]), str(payload["provider"]))
    if action == "pull":
        return pull_drifted_item(vault, str(payload["id"]), str(payload["provider"]))
    if action == "history":
        revs = vault.list_revisions(str(payload["id"]), limit=int(payload.get("limit", 25)))
        return {"itemId": payload["id"], "count": len(revs), "revisions": revs}
    if action == "rollback":
        item = vault.rollback_revision(str(payload["id"]), int(payload["revisionId"]))
        return item.to_dict(include_body=True)
    if action == "check-update":
        return check_upstream_update(vault, str(payload["id"]))
    if action == "upgrade":
        return apply_upstream_update(vault, str(payload["id"]))
    if action == "analytics":
        return vault.get_analytics(limit=int(payload.get("limit", 15)))
    if action == "token-list":
        return {"tokens": list_tokens(vault)}
    if action == "token-create":
        return create_token(vault, str(payload.get("name") or "cli-token"), str(payload.get("scope") or "write"))
    if action == "token-revoke":
        return revoke_token(vault, str(payload["tokenId"]))
    if action == "export":
        return export_bundle_file(
            vault,
            str(payload["outPath"]),
            item_ids=payload.get("itemIds"),
            include_packs=bool(payload.get("includePacks", True)),
        )
    if action == "import":
        src = Path(str(payload["inPath"])).expanduser().resolve()
        return import_bundle_bytes(
            vault,
            src.read_bytes(),
            overwrite=bool(payload.get("overwrite", False)),
            allow_unsafe=bool(payload.get("allowUnsafe", False)),
        )
    if action == "git-sync":
        return git_sync_vault(
            vault,
            remote=str(payload.get("remote") or "origin"),
            branch=str(payload.get("branch") or "main"),
            message=str(payload.get("message") or "chore(pandora): sync vault"),
        )
    raise ValueError(f"Ação bridge desconhecida: {action}")


def main() -> None:
    raw = sys.stdin.read().strip()
    try:
        req = json.loads(raw) if raw else {}
        action = str(req.get("action") or "")
        payload = req.get("payload") or {}
        result = dispatch(action, payload)
        sys.stdout.write(json.dumps({"ok": True, "data": result}, ensure_ascii=False) + "\n")
    except Exception as exc:
        sys.stdout.write(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False) + "\n")
        sys.exit(1)


if __name__ == "__main__":
    main()
