from __future__ import annotations

import hashlib
import io
import json
import subprocess
import zipfile
from pathlib import Path
from typing import Any

from pandora_core import __version__
from pandora_core.domain.models import OriginInfo
from pandora_core.parser.frontmatter import parse_frontmatter, slugify
from pandora_core.security.scanner import scan_content
from pandora_core.storage.vault import PandoraVault, utc_now


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def export_bundle_bytes(
    vault: PandoraVault,
    *,
    item_ids: list[str] | None = None,
    include_packs: bool = True,
) -> tuple[bytes, dict[str, Any]]:
    """Exports active skills, agents and packs into a verified .zip bundle with SHA-256 manifest."""
    vault.ensure_initialized()
    if item_ids:
        items = [it for iid in item_ids if (it := vault.get_item(iid)) is not None]
    else:
        items = [i for i in vault.list_items(limit=500) if i.status != "quarantine"]

    packs = vault.list_packs() if include_packs else []
    checksums: dict[str, str] = {}
    buf = io.BytesIO()

    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for item in items:
            entry = Path(item.file_path)
            if not entry.exists():
                continue
            folder = "skills" if item.type == "skill" else "agents"
            rel_entry = f"{folder}/{item.id}/{entry.name}"
            raw = entry.read_bytes()
            zf.writestr(rel_entry, raw)
            checksums[rel_entry] = _sha256_bytes(raw)

            for rel_extra, extra_content in item.extra_files.items():
                rel_path = f"{folder}/{item.id}/{rel_extra}"
                extra_bytes = extra_content.encode("utf-8")
                zf.writestr(rel_path, extra_bytes)
                checksums[rel_path] = _sha256_bytes(extra_bytes)

        for pack in packs:
            p_path = Path(pack.file_path)
            if p_path.exists():
                rel_p = f"packs/{pack.id}.json"
                raw_p = p_path.read_bytes()
                zf.writestr(rel_p, raw_p)
                checksums[rel_p] = _sha256_bytes(raw_p)

        manifest = {
            "schemaVersion": "1.0.0",
            "pandoraVersion": __version__,
            "exportedAt": utc_now(),
            "vaultName": vault.root.name,
            "itemsCount": len(items),
            "packsCount": len(packs),
            "checksums": checksums,
        }
        zf.writestr("pandora-bundle.json", json.dumps(manifest, indent=2, ensure_ascii=False))

    return buf.getvalue(), manifest


def export_bundle_file(
    vault: PandoraVault,
    out_path: str | Path,
    *,
    item_ids: list[str] | None = None,
    include_packs: bool = True,
) -> dict[str, Any]:
    raw, manifest = export_bundle_bytes(vault, item_ids=item_ids, include_packs=include_packs)
    dest = Path(out_path).expanduser().resolve()
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(raw)
    return {"outputPath": str(dest), "bytes": len(raw), "manifest": manifest}


def import_bundle_bytes(
    vault: PandoraVault,
    raw_zip: bytes,
    *,
    overwrite: bool = False,
    allow_unsafe: bool = False,
) -> dict[str, Any]:
    """Imports a .zip bundle verifying SHA-256 checksums, blocking path traversal and scanning content."""
    vault.ensure_initialized()
    imported_items: list[dict[str, Any]] = []
    imported_packs: list[str] = []
    skipped: list[dict[str, str]] = []

    with zipfile.ZipFile(io.BytesIO(raw_zip), "r") as zf:
        names = zf.namelist()
        for n in names:
            if n.startswith("/") or ".." in Path(n).parts:
                raise ValueError(f"Path traversal bloqueado no pacote: {n}")

        checksums: dict[str, str] = {}
        if "pandora-bundle.json" in names:
            manifest = json.loads(zf.read("pandora-bundle.json").decode("utf-8"))
            checksums = manifest.get("checksums") or {}
            for rel, expected_hash in checksums.items():
                if rel in names:
                    actual_hash = _sha256_bytes(zf.read(rel))
                    if actual_hash != expected_hash:
                        raise ValueError(f"Falha de integridade SHA-256 em '{rel}'.")

        # Group files by (type, slug)
        grouped: dict[tuple[str, str], dict[str, str]] = {}
        for name in names:
            if name.endswith("/") or name == "pandora-bundle.json":
                continue
            parts = Path(name).parts
            if len(parts) >= 3 and parts[0] in ("skills", "agents"):
                item_type = "skill" if parts[0] == "skills" else "agent"
                slug = slugify(parts[1])
                rel = "/".join(parts[2:])
                grouped.setdefault((item_type, slug), {})[rel] = zf.read(name).decode("utf-8", errors="replace")
            elif len(parts) == 2 and parts[0] == "packs" and name.endswith(".json"):
                pdata = json.loads(zf.read(name).decode("utf-8"))
                pid = slugify(str(pdata.get("id") or Path(name).stem))
                if vault.get_pack(pid) is not None and not overwrite:
                    skipped.append({"id": f"pack:{pid}", "reason": "already_exists"})
                else:
                    vault.create_pack(
                        pack_id=pid,
                        name=str(pdata.get("name") or pid),
                        description=str(pdata.get("description") or ""),
                        skills=pdata.get("skills") or [],
                        agents=pdata.get("agents") or [],
                        providers=pdata.get("providers") or ["claude", "codex", "antigravity"],
                        tags=pdata.get("tags") or [],
                        overwrite=overwrite,
                    )
                    imported_packs.append(pid)

        for (item_type, slug), files in sorted(grouped.items()):
            if vault.get_item(slug) is not None and not overwrite:
                skipped.append({"id": slug, "reason": "already_exists"})
                continue

            entry_name = "SKILL.md" if item_type == "skill" else "AGENT.md"
            raw_entry = files.get(entry_name)
            if not raw_entry:
                continue

            report = scan_content(files)
            target_status = "active" if (report.safe or allow_unsafe) else "quarantine"
            meta, body = parse_frontmatter(raw_entry)
            extra_files = {k: v for k, v in files.items() if k != entry_name}

            item = vault.create_item(
                item_id=slug,
                name=str(meta.get("name") or slug),
                item_type=item_type,
                description=str(meta.get("description") or ""),
                body=body,
                status=target_status,
                version=str(meta.get("version") or "1.0.0"),
                tags=[str(t) for t in (meta.get("tags") or [])],
                triggers=[str(t) for t in (meta.get("triggers") or [])],
                model_tier=str(meta.get("model_tier") or "balanced"),
                readonly=bool(meta.get("readonly") or False),
                tools=[str(t) for t in (meta.get("tools") or [])],
                skills=[str(s) for s in (meta.get("skills") or [])],
                origin=OriginInfo(kind="url", source_url="bundle-import", cloned_at=utc_now()),
                extra_files=extra_files,
                overwrite=overwrite,
            )
            if target_status == "quarantine":
                vault.save_quarantine_report(item.id, report.to_dict())
            imported_items.append(
                {
                    "id": item.id,
                    "type": item.type,
                    "status": item.status,
                    "riskLevel": report.risk_level,
                }
            )

    return {
        "importedItems": imported_items,
        "importedPacks": imported_packs,
        "skipped": skipped,
    }


def git_sync_vault(vault: PandoraVault, *, remote: str = "origin", branch: str = "main", message: str = "chore(pandora): sync vault") -> dict[str, Any]:
    """Optional Git-based team sync for the Local-First Vault directory."""
    vault.ensure_initialized()
    if not (vault.root / ".git").exists():
        raise RuntimeError(
            f"O Vault '{vault.root}' ainda não é um repositório Git. Execute 'git init' dentro do Vault para habilitar Team Git Sync."
        )

    def run_git(*args: str) -> str:
        proc = subprocess.run(
            ["git", "-C", str(vault.root), *args],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        if proc.returncode != 0:
            raise RuntimeError(proc.stderr.strip() or proc.stdout.strip() or f"git {' '.join(args)} falhou")
        return proc.stdout.strip()

    status_out = run_git("status", "--porcelain")
    committed = False
    if status_out:
        run_git("add", "skills", "agents", "packs", "pandora.json")
        run_git("commit", "-m", message)
        committed = True

    pull_out = ""
    push_out = ""
    remotes = run_git("remote")
    if remote in remotes.splitlines():
        pull_out = run_git("pull", "--rebase", remote, branch)
        push_out = run_git("push", remote, branch)
        vault.reindex()

    return {
        "vault": str(vault.root),
        "committed": committed,
        "pull": pull_out,
        "push": push_out,
    }
