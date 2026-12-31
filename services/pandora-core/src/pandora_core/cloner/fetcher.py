from __future__ import annotations

import difflib
import json
import re
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

from pandora_core.domain.models import OriginInfo
from pandora_core.parser.frontmatter import parse_frontmatter, slugify
from pandora_core.security.scanner import scan_content
from pandora_core.storage.vault import PandoraVault, utc_now


GITHUB_TREE_RE = re.compile(r"^https?://github\.com/([^/]+)/([^/]+)/tree/([^/]+)(?:/(.*))?$")
GITHUB_BLOB_RE = re.compile(r"^https?://github\.com/([^/]+)/([^/]+)/blob/([^/]+)/(.+)$")
GITHUB_REPO_RE = re.compile(r"^https?://github\.com/([^/]+)/([^/]+?)(?:\.git)?/?$")
GIST_RE = re.compile(r"^https?://gist\.github\.com/[^/]+/([a-f0-9]+)/?$")


def _http_get_text(url: str, timeout: int = 15) -> str:
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "Pandora-by-AuronForge/0.1", "Accept": "application/vnd.github.v3+json, text/plain, */*"},
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read().decode("utf-8", errors="replace")


def _fetch_github_folder(owner: str, repo: str, ref: str, subpath: str) -> tuple[dict[str, str], str]:
    api_url = f"https://api.github.com/repos/{owner}/{repo}/contents/{subpath.strip('/')}?ref={urllib.parse.quote(ref)}"
    payload = json.loads(_http_get_text(api_url))
    files: dict[str, str] = {}
    if isinstance(payload, dict) and payload.get("type") == "file":
        dl = payload.get("download_url")
        if dl:
            files[payload["name"]] = _http_get_text(dl)
        return files, ref

    if not isinstance(payload, list):
        raise ValueError("Resposta inesperada da API do GitHub.")

    def walk(entries: list[dict[str, Any]], prefix: str = "") -> None:
        for entry in entries:
            etype = entry.get("type")
            name = entry.get("name", "")
            if etype == "file" and entry.get("download_url"):
                rel = f"{prefix}{name}"
                files[rel] = _http_get_text(entry["download_url"])
            elif etype == "dir" and entry.get("url"):
                sub_entries = json.loads(_http_get_text(entry["url"]))
                if isinstance(sub_entries, list):
                    walk(sub_entries, f"{prefix}{name}/")

    walk(payload)
    return files, ref


def _load_source(source: str) -> tuple[dict[str, str], OriginInfo, str]:
    src = source.strip()
    local_candidate = Path(src[7:] if src.startswith("file://") else src)
    if not src.startswith(("http://", "https://")) and local_candidate.exists():
        files: dict[str, str] = {}
        if local_candidate.is_file():
            files[local_candidate.name] = local_candidate.read_text(encoding="utf-8", errors="replace")
            hint = local_candidate.stem
        else:
            for sub in sorted(local_candidate.rglob("*")):
                if sub.is_file():
                    files[sub.relative_to(local_candidate).as_posix()] = sub.read_text(
                        encoding="utf-8", errors="replace"
                    )
            hint = local_candidate.name
        return files, OriginInfo(kind="url", source_url=str(local_candidate.resolve()), cloned_at=utc_now()), hint

    m_blob = GITHUB_BLOB_RE.match(src)
    if m_blob:
        owner, repo, ref, path = m_blob.groups()
        raw_url = f"https://raw.githubusercontent.com/{owner}/{repo}/{ref}/{path}"
        text = _http_get_text(raw_url)
        fname = Path(path).name
        hint = Path(path).parent.name if fname.upper() in ("SKILL.MD", "AGENT.MD") else Path(path).stem
        return (
            {fname: text},
            OriginInfo(kind="github", source_url=src, source_ref=ref, cloned_at=utc_now()),
            hint or repo,
        )

    m_tree = GITHUB_TREE_RE.match(src)
    if m_tree:
        owner, repo, ref, subpath = m_tree.groups()
        files, resolved_ref = _fetch_github_folder(owner, repo, ref, subpath or "")
        hint = Path(subpath).name if subpath else repo
        return (
            files,
            OriginInfo(kind="github", source_url=src, source_ref=resolved_ref, cloned_at=utc_now()),
            hint,
        )

    m_repo = GITHUB_REPO_RE.match(src)
    if m_repo:
        owner, repo = m_repo.groups()
        files, resolved_ref = _fetch_github_folder(owner, repo, "main", "")
        return (
            files,
            OriginInfo(kind="github", source_url=src, source_ref=resolved_ref, cloned_at=utc_now()),
            repo,
        )

    m_gist = GIST_RE.match(src)
    if m_gist:
        gist_id = m_gist.group(1)
        data = json.loads(_http_get_text(f"https://api.github.com/gists/{gist_id}"))
        files = {fname: fobj.get("content", "") for fname, fobj in (data.get("files") or {}).items()}
        hint = slugify(data.get("description") or gist_id)
        return (
            files,
            OriginInfo(kind="gist", source_url=src, source_ref=gist_id, cloned_at=utc_now()),
            hint,
        )

    if src.startswith(("http://", "https://")):
        text = _http_get_text(src)
        parsed = urllib.parse.urlparse(src)
        fname = Path(parsed.path).name or "SKILL.md"
        hint = Path(parsed.path).stem or "cloned-item"
        return (
            {fname: text},
            OriginInfo(kind="url", source_url=src, cloned_at=utc_now()),
            hint,
        )

    raise ValueError(f"Origem não encontrada ou URL inválida: {source}")


def clone_into_quarantine(
    vault: PandoraVault,
    source: str,
    *,
    item_type: str | None = None,
    item_id: str | None = None,
    overwrite: bool = False,
) -> dict[str, Any]:
    vault.ensure_initialized()
    files, origin, hint_name = _load_source(source)
    if not files:
        raise ValueError("Nenhum arquivo encontrado na origem informada.")

    entry_key: str | None = None
    for candidate in ("SKILL.md", "AGENT.md", "skill.md", "agent.md"):
        if candidate in files:
            entry_key = candidate
            break
    if not entry_key:
        md_files = [k for k in sorted(files.keys()) if k.lower().endswith((".md", ".mdc"))]
        entry_key = md_files[0] if md_files else sorted(files.keys())[0]

    raw_entry = files[entry_key]
    meta, body = parse_frontmatter(raw_entry)

    inferred_type = item_type
    if not inferred_type:
        if entry_key.lower() == "agent.md" or meta.get("type") == "agent" or "model_tier" in meta:
            inferred_type = "agent"
        else:
            inferred_type = "skill"

    slug = slugify(item_id or str(meta.get("id") or meta.get("name") or hint_name))
    name = str(meta.get("name") or hint_name or slug)
    description = str(meta.get("description") or f"Clonado de {origin.source_url or source}")
    extra_files = {k: v for k, v in files.items() if k != entry_key}

    report = scan_content(files)
    item = vault.create_item(
        item_id=slug,
        name=name,
        item_type=inferred_type,
        description=description,
        body=body or raw_entry,
        status="quarantine",
        version=str(meta.get("version") or "1.0.0"),
        tags=list(dict.fromkeys([*(str(t) for t in (meta.get("tags") or [])), "cloned"])),
        triggers=[str(t) for t in (meta.get("triggers") or [])],
        model_tier=str(meta.get("model_tier") or "balanced"),
        readonly=bool(meta.get("readonly") or False),
        tools=[str(t) for t in (meta.get("tools") or [])],
        skills=[str(s) for s in (meta.get("skills") or [])],
        origin=origin,
        extra_files=extra_files,
        overwrite=overwrite,
    )
    report_dict = report.to_dict()
    vault.save_quarantine_report(item.id, report_dict)
    return {
        "item": item.to_dict(include_body=True),
        "scanReport": report_dict,
    }


def check_upstream_update(vault: PandoraVault, item_id: str) -> dict[str, Any]:
    item = vault.get_item(item_id)
    if not item:
        raise KeyError(f"Item '{item_id}' não encontrado.")
    src_url = item.origin.source_url
    if not src_url:
        raise ValueError(f"Item '{item.id}' não possui URL de origem (origin.source_url) para verificar updates.")

    files, _, _ = _load_source(src_url)
    entry_key = next((k for k in ("SKILL.md", "AGENT.md", "skill.md", "agent.md") if k in files), None)
    if not entry_key:
        md_files = [k for k in sorted(files.keys()) if k.lower().endswith((".md", ".mdc"))]
        entry_key = md_files[0] if md_files else sorted(files.keys())[0]

    raw_entry = files[entry_key]
    _, remote_body = parse_frontmatter(raw_entry)
    remote_body_clean = (remote_body or raw_entry).strip()
    local_body_clean = (item.body or "").strip()

    diff_lines = list(
        difflib.unified_diff(
            local_body_clean.splitlines(keepends=False),
            remote_body_clean.splitlines(keepends=False),
            fromfile=f"pandora/{item.id} (v{item.version})",
            tofile=f"upstream:{src_url}",
            lineterm="",
        )
    )
    report = scan_content(files)
    extra_files = {k: v for k, v in files.items() if k != entry_key}
    return {
        "itemId": item.id,
        "sourceUrl": src_url,
        "hasUpdate": len(diff_lines) > 0,
        "diff": "\n".join(diff_lines),
        "scanReport": report.to_dict(),
        "remoteBody": remote_body_clean,
        "extraFiles": extra_files,
    }


def apply_upstream_update(vault: PandoraVault, item_id: str) -> dict[str, Any]:
    check = check_upstream_update(vault, item_id)
    if not check["hasUpdate"]:
        item = vault.get_item(item_id)
        return {
            "upgraded": False,
            "reason": "already_up_to_date",
            "item": item.to_dict(include_body=False) if item else None,
            "scanReport": check["scanReport"],
        }

    safe = bool(check["scanReport"]["safe"])
    new_status = "active" if safe else "quarantine"
    updated = vault.update_item(
        item_id,
        {
            "body": check["remoteBody"],
            "status": new_status,
            "extra_files": check["extraFiles"],
        },
        reason="upstream-upgrade",
    )
    if not safe:
        vault.save_quarantine_report(updated.id, check["scanReport"])
    return {
        "upgraded": True,
        "quarantined": not safe,
        "item": updated.to_dict(include_body=True),
        "scanReport": check["scanReport"],
        "diff": check["diff"],
    }
