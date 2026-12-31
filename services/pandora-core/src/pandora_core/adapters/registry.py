from __future__ import annotations

import difflib
import hashlib
import json
import os
import re
from pathlib import Path
from typing import Any

from pandora_core.domain.models import CompiledFile, OriginInfo, PandoraItem
from pandora_core.parser.frontmatter import dump_frontmatter, parse_frontmatter, slugify
from pandora_core.storage.vault import PandoraVault


CLAUDE_MODEL_MAP = {"fast": "haiku", "balanced": "sonnet", "reasoning": "opus"}
CLAUDE_TOOL_MAP = {
    "read": ["Read"],
    "search": ["Grep", "Glob"],
    "edit": ["Edit", "Write"],
    "terminal": ["Bash"],
    "web": ["WebFetch", "WebSearch"],
}
GEMINI_MODEL_MAP = {"fast": "gemini-2.5-flash", "balanced": "gemini-2.5-pro", "reasoning": "gemini-2.5-pro"}


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _upsert_managed_block(existing: str, marker_id: str, block_body: str) -> str:
    start_tag = f"<!-- pandora:start:{marker_id} -->"
    end_tag = f"<!-- pandora:end:{marker_id} -->"
    wrapped = f"{start_tag}\n{block_body.rstrip()}\n{end_tag}"
    pattern = re.compile(rf"{re.escape(start_tag)}[\s\S]*?{re.escape(end_tag)}")
    if pattern.search(existing):
        return pattern.sub(lambda _: wrapped, existing)
    base = existing.rstrip()
    if not base:
        return wrapped + "\n"
    return f"{base}\n\n{wrapped}\n"


class ProviderAdapter:
    name: str = ""
    display_name: str = ""
    supports_global: bool = True
    supports_project: bool = True
    supports_symlink_for_skills: bool = False

    def resolve_root(self, scope: str, project_dir: Path | None = None) -> Path:
        raise NotImplementedError

    def compile(self, item: PandoraItem, scope: str = "global") -> list[CompiledFile]:
        raise NotImplementedError

    def detect_installed(self) -> dict[str, Any]:
        global_root = self.resolve_root("global") if self.supports_global else None
        return {
            "provider": self.name,
            "displayName": self.display_name,
            "supportsGlobal": self.supports_global,
            "supportsProject": self.supports_project,
            "globalRoot": str(global_root) if global_root else None,
            "detected": bool(global_root and global_root.exists()),
        }


class ClaudeAdapter(ProviderAdapter):
    name = "claude"
    display_name = "Claude CLI (Claude Code)"
    supports_symlink_for_skills = True

    def resolve_root(self, scope: str, project_dir: Path | None = None) -> Path:
        if scope == "project":
            base = (project_dir or Path.cwd()).resolve()
            return base / ".claude"
        return (Path.home() / ".claude").resolve()

    def compile(self, item: PandoraItem, scope: str = "global") -> list[CompiledFile]:
        files: list[CompiledFile] = []
        if item.type == "skill":
            meta = {
                "name": item.id,
                "description": item.description or item.name,
            }
            content = dump_frontmatter(meta, item.body)
            files.append(CompiledFile(relative_path=f"skills/{item.id}/SKILL.md", content=content))
            for rel, body in item.extra_files.items():
                files.append(CompiledFile(relative_path=f"skills/{item.id}/{rel}", content=body))
        else:
            mapped_tools: list[str] = []
            for t in item.tools:
                mapped_tools.extend(CLAUDE_TOOL_MAP.get(t.lower(), [t]))
            if item.readonly and not mapped_tools:
                mapped_tools = ["Read", "Grep", "Glob"]
            meta = {
                "name": item.id,
                "description": item.description or item.name,
                "model": CLAUDE_MODEL_MAP.get(item.model_tier, "sonnet"),
            }
            if mapped_tools:
                meta["tools"] = ", ".join(dict.fromkeys(mapped_tools))
            body = item.body
            if item.skills:
                body = f"{body.rstrip()}\n\n## Skills Vinculadas (Pandora)\n" + "\n".join(
                    f"- `{s}`" for s in item.skills
                )
            files.append(CompiledFile(relative_path=f"agents/{item.id}.md", content=dump_frontmatter(meta, body)))
        return files


class AntigravityAdapter(ProviderAdapter):
    name = "antigravity"
    display_name = "Antigravity (agy)"
    supports_symlink_for_skills = True

    def resolve_root(self, scope: str, project_dir: Path | None = None) -> Path:
        if scope == "project":
            base = (project_dir or Path.cwd()).resolve()
            return base / ".agents"
        return (Path.home() / ".agents").resolve()

    def compile(self, item: PandoraItem, scope: str = "global") -> list[CompiledFile]:
        files: list[CompiledFile] = []
        if item.type == "skill":
            meta = {
                "name": item.id,
                "description": item.description or item.name,
            }
            files.append(CompiledFile(relative_path=f"skills/{item.id}/SKILL.md", content=dump_frontmatter(meta, item.body)))
            for rel, body in item.extra_files.items():
                files.append(CompiledFile(relative_path=f"skills/{item.id}/{rel}", content=body))
        else:
            meta = {
                "name": item.id,
                "description": item.description or item.name,
                "model_tier": item.model_tier,
                "readonly": item.readonly,
                "tools": item.tools,
                "skills": item.skills,
            }
            files.append(CompiledFile(relative_path=f"agents/{item.id}.md", content=dump_frontmatter(meta, item.body)))
        return files


class GeminiAdapter(ProviderAdapter):
    name = "gemini"
    display_name = "Gemini CLI"
    supports_symlink_for_skills = True

    def resolve_root(self, scope: str, project_dir: Path | None = None) -> Path:
        if scope == "project":
            return (project_dir or Path.cwd()).resolve()
        return (Path.home() / ".gemini").resolve()

    def compile(self, item: PandoraItem, scope: str = "global") -> list[CompiledFile]:
        files: list[CompiledFile] = []
        prefix = ".gemini/" if scope == "project" else ""
        if item.type == "skill":
            meta = {"name": item.id, "description": item.description or item.name}
            files.append(CompiledFile(relative_path=f"{prefix}skills/{item.id}/SKILL.md", content=dump_frontmatter(meta, item.body)))
            for rel, body in item.extra_files.items():
                files.append(CompiledFile(relative_path=f"{prefix}skills/{item.id}/{rel}", content=body))
        else:
            block = (
                f"## Agente Pandora: {item.name} (`{item.id}`)\n"
                f"- **Modelo sugerido:** `{GEMINI_MODEL_MAP.get(item.model_tier, 'gemini-2.5-pro')}`\n"
                f"- **Descrição:** {item.description}\n\n"
                f"{item.body.rstrip()}"
            )
            files.append(
                CompiledFile(
                    relative_path="GEMINI.md",
                    content=block,
                    mode="managed_block",
                    marker_id=f"agent:{item.id}",
                )
            )
        return files


class CodexAdapter(ProviderAdapter):
    name = "codex"
    display_name = "ChatGPT / Codex CLI"
    supports_symlink_for_skills = True

    def resolve_root(self, scope: str, project_dir: Path | None = None) -> Path:
        if scope == "project":
            return (project_dir or Path.cwd()).resolve()
        return (Path.home() / ".codex").resolve()

    def compile(self, item: PandoraItem, scope: str = "global") -> list[CompiledFile]:
        files: list[CompiledFile] = []
        skill_prefix = ".agents/skills" if scope == "project" else "skills"
        if item.type == "skill":
            meta = {"name": item.id, "description": item.description or item.name}
            files.append(CompiledFile(relative_path=f"{skill_prefix}/{item.id}/SKILL.md", content=dump_frontmatter(meta, item.body)))
            for rel, body in item.extra_files.items():
                files.append(CompiledFile(relative_path=f"{skill_prefix}/{item.id}/{rel}", content=body))
        else:
            block = (
                f"## Agente Pandora: {item.name} (`{item.id}`)\n"
                f"- **Tier:** `{item.model_tier}` | **Readonly:** `{item.readonly}`\n"
                f"- **Descrição:** {item.description}\n\n"
                f"{item.body.rstrip()}"
            )
            files.append(
                CompiledFile(
                    relative_path="AGENTS.md",
                    content=block,
                    mode="managed_block",
                    marker_id=f"agent:{item.id}",
                )
            )
        return files


class JarvisAdapter(ProviderAdapter):
    name = "jarvis"
    display_name = "Jarvis (AuronForge)"
    supports_global = False
    supports_project = True

    def resolve_root(self, scope: str, project_dir: Path | None = None) -> Path:
        if project_dir:
            return project_dir.resolve()
        default_jarvis = Path.home() / ".gemini" / "antigravity" / "scratch" / "jarvis"
        return default_jarvis.resolve() if default_jarvis.exists() else Path.cwd().resolve()

    def detect_installed(self) -> dict[str, Any]:
        default_jarvis = (Path.home() / ".gemini" / "antigravity" / "scratch" / "jarvis").resolve()
        return {
            "provider": self.name,
            "displayName": self.display_name,
            "supportsGlobal": False,
            "supportsProject": True,
            "globalRoot": str(default_jarvis) if default_jarvis.exists() else None,
            "detected": default_jarvis.exists(),
        }

    def compile(self, item: PandoraItem, scope: str = "project") -> list[CompiledFile]:
        files: list[CompiledFile] = []
        area = slugify(item.area or "custom")
        if item.type == "skill":
            has_py = any(p.endswith(".py") for p in item.extra_files)
            kind = "hybrid" if has_py else "ai"
            meta = {
                "id": item.id,
                "name": item.name,
                "kind": kind,
                "stages": item.stages or ["architect"],
                "description": item.description or item.name,
                "source": "pandora",
            }
            files.append(CompiledFile(relative_path=f"skills/{area}/{item.id}/SKILL.md", content=dump_frontmatter(meta, item.body)))
            for rel, body in item.extra_files.items():
                files.append(CompiledFile(relative_path=f"skills/{area}/{item.id}/{rel}", content=body))
        else:
            role_yaml = (
                f"id: {item.id}\n"
                f"name: {json.dumps(item.name, ensure_ascii=False)}\n"
                f"description: {json.dumps(item.description, ensure_ascii=False)}\n"
                f"model_tier: {item.model_tier}\n"
                f"skills: [{', '.join(item.skills)}]\n"
                f"source: pandora\n"
            )
            files.append(CompiledFile(relative_path=f"skills/pandora-roles/{item.id}.yaml", content=role_yaml))
            files.append(CompiledFile(relative_path=f"skills/pandora-roles/{item.id}.md", content=item.body + "\n"))
        return files


class UltronAdapter(ProviderAdapter):
    name = "ultron"
    display_name = "Ultron (AuronForge)"
    supports_global = True
    supports_project = True

    def resolve_root(self, scope: str, project_dir: Path | None = None) -> Path:
        if scope == "project":
            return (project_dir or Path.cwd()).resolve() / ".ultron" / "pandora"
        return (Path.home() / ".ultron" / "pandora").resolve()

    def compile(self, item: PandoraItem, scope: str = "global") -> list[CompiledFile]:
        manifest = {
            "id": item.id,
            "name": item.name,
            "type": item.type,
            "version": item.version,
            "description": item.description,
            "modelTier": item.model_tier,
            "readonly": item.readonly,
            "tools": item.tools,
            "skills": item.skills,
            "tags": item.tags,
            "triggers": item.triggers,
            "managedBy": "pandora",
        }
        folder = "skills" if item.type == "skill" else "agents"
        files = [
            CompiledFile(
                relative_path=f"{folder}/{item.id}/manifest.json",
                content=json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
            ),
            CompiledFile(
                relative_path=f"{folder}/{item.id}/prompt.md",
                content=item.body.rstrip() + "\n",
            ),
        ]
        for rel, body in item.extra_files.items():
            files.append(CompiledFile(relative_path=f"{folder}/{item.id}/{rel}", content=body))
        return files


class CursorAdapter(ProviderAdapter):
    name = "cursor"
    display_name = "Cursor IDE"
    supports_global = False
    supports_project = True

    def resolve_root(self, scope: str, project_dir: Path | None = None) -> Path:
        return (project_dir or Path.cwd()).resolve() / ".cursor"

    def detect_installed(self) -> dict[str, Any]:
        cursor_home = (Path.home() / ".cursor").resolve()
        return {
            "provider": self.name,
            "displayName": self.display_name,
            "supportsGlobal": False,
            "supportsProject": True,
            "globalRoot": str(cursor_home) if cursor_home.exists() else None,
            "detected": cursor_home.exists(),
        }

    def compile(self, item: PandoraItem, scope: str = "project") -> list[CompiledFile]:
        files: list[CompiledFile] = []
        if item.type == "skill":
            meta = {"name": item.id, "description": item.description or item.name}
            files.append(CompiledFile(relative_path=f"skills/{item.id}/SKILL.md", content=dump_frontmatter(meta, item.body)))
            for rel, body in item.extra_files.items():
                files.append(CompiledFile(relative_path=f"skills/{item.id}/{rel}", content=body))
        else:
            meta = {
                "description": item.description or item.name,
                "alwaysApply": False,
            }
            files.append(CompiledFile(relative_path=f"rules/{item.id}.mdc", content=dump_frontmatter(meta, item.body)))
        return files


class CopilotAdapter(ProviderAdapter):
    name = "copilot"
    display_name = "GitHub Copilot (VS Code)"
    supports_global = False
    supports_project = True

    def resolve_root(self, scope: str, project_dir: Path | None = None) -> Path:
        return (project_dir or Path.cwd()).resolve() / ".github"

    def detect_installed(self) -> dict[str, Any]:
        vscode_dir = (Path.home() / ".vscode").resolve()
        return {
            "provider": self.name,
            "displayName": self.display_name,
            "supportsGlobal": False,
            "supportsProject": True,
            "globalRoot": None,
            "detected": vscode_dir.exists(),
        }

    def compile(self, item: PandoraItem, scope: str = "project") -> list[CompiledFile]:
        files: list[CompiledFile] = []
        if item.type == "skill":
            meta = {"name": item.id, "description": item.description or item.name}
            files.append(CompiledFile(relative_path=f"skills/{item.id}/SKILL.md", content=dump_frontmatter(meta, item.body)))
            for rel, body in item.extra_files.items():
                files.append(CompiledFile(relative_path=f"skills/{item.id}/{rel}", content=body))
        else:
            meta = {
                "name": item.id,
                "description": item.description or item.name,
                "tools": item.tools,
            }
            files.append(CompiledFile(relative_path=f"agents/{item.id}.agent.md", content=dump_frontmatter(meta, item.body)))
        return files


class WindsurfAdapter(ProviderAdapter):
    name = "windsurf"
    display_name = "Windsurf (Cascade)"
    supports_global = False
    supports_project = True

    def resolve_root(self, scope: str, project_dir: Path | None = None) -> Path:
        return (project_dir or Path.cwd()).resolve() / ".windsurf"

    def detect_installed(self) -> dict[str, Any]:
        ws_dir = (Path.home() / ".codeium" / "windsurf").resolve()
        return {
            "provider": self.name,
            "displayName": self.display_name,
            "supportsGlobal": False,
            "supportsProject": True,
            "globalRoot": None,
            "detected": ws_dir.exists(),
        }

    def compile(self, item: PandoraItem, scope: str = "project") -> list[CompiledFile]:
        meta = {
            "trigger": "model_decision",
            "description": item.description or item.name,
        }
        return [CompiledFile(relative_path=f"rules/{item.id}.md", content=dump_frontmatter(meta, item.body))]


ADAPTERS: dict[str, ProviderAdapter] = {
    "claude": ClaudeAdapter(),
    "codex": CodexAdapter(),
    "antigravity": AntigravityAdapter(),
    "gemini": GeminiAdapter(),
    "jarvis": JarvisAdapter(),
    "ultron": UltronAdapter(),
    "cursor": CursorAdapter(),
    "copilot": CopilotAdapter(),
    "windsurf": WindsurfAdapter(),
}


def get_adapter(provider: str) -> ProviderAdapter:
    key = provider.strip().lower()
    if key not in ADAPTERS:
        raise ValueError(f"Provedor não suportado: '{provider}'. Disponíveis: {', '.join(ADAPTERS.keys())}")
    return ADAPTERS[key]


def list_providers() -> list[dict[str, Any]]:
    return [adapter.detect_installed() for adapter in ADAPTERS.values()]


def compile_preview(vault: PandoraVault, item_id: str, provider: str, scope: str = "global") -> dict[str, Any]:
    item = vault.get_item(item_id)
    if not item:
        raise KeyError(f"Item '{item_id}' não encontrado.")
    adapter = get_adapter(provider)
    compiled = adapter.compile(item, scope=scope)
    return {
        "itemId": item.id,
        "provider": adapter.name,
        "scope": scope,
        "files": [c.to_dict() for c in compiled],
    }


def sync_items(
    vault: PandoraVault,
    *,
    providers: list[str],
    item_ids: list[str] | None = None,
    scope: str = "global",
    project_dir: str | Path | None = None,
    use_symlink: bool = False,
    dry_run: bool = False,
) -> dict[str, Any]:
    vault.ensure_initialized()
    if item_ids:
        items = []
        for iid in item_ids:
            found = vault.get_item(iid)
            if not found:
                raise KeyError(f"Item '{iid}' não encontrado.")
            if found.status == "quarantine":
                raise PermissionError(
                    f"Item '{found.id}' está em QUARENTENA e não pode ser sincronizado antes de ser aprovado."
                )
            items.append(found)
    else:
        items = vault.list_items(status="active", limit=500)

    proj_path = Path(project_dir).expanduser().resolve() if project_dir else None
    operations: list[dict[str, Any]] = []

    for prov_name in providers:
        adapter = get_adapter(prov_name)
        eff_scope = scope
        if scope == "global" and not adapter.supports_global:
            eff_scope = "project"
        target_root = adapter.resolve_root(eff_scope, proj_path)

        for item in items:
            if "all" not in item.compatible_providers and adapter.name not in item.compatible_providers:
                continue

            compiled_files = adapter.compile(item, scope=eff_scope)
            for cf in compiled_files:
                dest = (target_root / cf.relative_path).resolve()
                actual_mode = "copy"

                if cf.mode == "managed_block":
                    existing = dest.read_text(encoding="utf-8", errors="replace") if dest.exists() else ""
                    final_content = _upsert_managed_block(existing, cf.marker_id or item.id, cf.content)
                    content_hash = sha256_text(cf.content)
                else:
                    final_content = cf.content
                    content_hash = sha256_text(final_content)

                if not dry_run:
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    can_symlink = (
                        use_symlink
                        and adapter.supports_symlink_for_skills
                        and item.type == "skill"
                        and cf.mode == "file"
                        and cf.relative_path.endswith("SKILL.md")
                    )
                    if can_symlink and Path(item.file_path).exists():
                        try:
                            if dest.exists() or dest.is_symlink():
                                dest.unlink()
                            os.symlink(Path(item.file_path).resolve(), dest)
                            actual_mode = "symlink"
                        except OSError:
                            dest.write_text(final_content, encoding="utf-8")
                            actual_mode = "copy"
                    else:
                        if dest.is_symlink():
                            dest.unlink()
                        dest.write_text(final_content, encoding="utf-8")

                    vault.record_sync(
                        item_id=item.id,
                        item_type=item.type,
                        provider=adapter.name,
                        scope=eff_scope,
                        target_root=str(target_root),
                        target_path=str(dest),
                        sync_mode=actual_mode,
                        content_hash=content_hash,
                    )

                operations.append(
                    {
                        "itemId": item.id,
                        "itemType": item.type,
                        "provider": adapter.name,
                        "scope": eff_scope,
                        "targetPath": str(dest),
                        "mode": actual_mode,
                        "dryRun": dry_run,
                        "hash": content_hash[:12],
                    }
                )

    return {
        "dryRun": dry_run,
        "count": len(operations),
        "operations": operations,
    }


def check_sync_status(vault: PandoraVault, provider: str | None = None) -> dict[str, Any]:
    records = vault.list_sync_records(provider=provider)
    entries: list[dict[str, Any]] = []
    drifted = 0
    missing = 0

    for rec in records:
        target = Path(rec["target_path"])
        if not target.exists():
            state = "missing"
            missing += 1
        elif rec["sync_mode"] == "symlink":
            state = "synced"
        else:
            raw = target.read_text(encoding="utf-8", errors="replace")
            if rec["target_path"].endswith(("AGENTS.md", "GEMINI.md")):
                marker_start = f"<!-- pandora:start:agent:{rec['item_id']} -->"
                marker_end = f"<!-- pandora:end:agent:{rec['item_id']} -->"
                m = re.search(rf"{re.escape(marker_start)}\n([\s\S]*?)\n{re.escape(marker_end)}", raw)
                if not m:
                    state = "drifted"
                    drifted += 1
                else:
                    state = "synced" if sha256_text(m.group(1)) == rec["content_hash"] else "drifted"
                    if state == "drifted":
                        drifted += 1
            else:
                current_hash = sha256_text(raw)
                if current_hash == rec["content_hash"]:
                    state = "synced"
                else:
                    state = "drifted"
                    drifted += 1

        entries.append(
            {
                "itemId": rec["item_id"],
                "itemType": rec["item_type"],
                "provider": rec["provider"],
                "scope": rec["scope"],
                "targetPath": rec["target_path"],
                "syncMode": rec["sync_mode"],
                "syncedAt": rec["synced_at"],
                "state": state,
            }
        )

    return {
        "total": len(entries),
        "drifted": drifted,
        "missing": missing,
        "entries": entries,
    }


def apply_pack(
    vault: PandoraVault,
    pack_id: str,
    *,
    providers: list[str] | None = None,
    scope: str = "project",
    project_dir: str | Path | None = None,
    use_symlink: bool = False,
    dry_run: bool = False,
) -> dict[str, Any]:
    pack = vault.get_pack(pack_id)
    if not pack:
        raise KeyError(f"Pack '{pack_id}' não encontrado.")
    item_ids = list(dict.fromkeys([*pack.skills, *pack.agents]))
    target_providers = providers if providers else (pack.providers or ["claude", "codex", "antigravity"])
    res = sync_items(
        vault,
        providers=target_providers,
        item_ids=item_ids,
        scope=scope,
        project_dir=project_dir,
        use_symlink=use_symlink,
        dry_run=dry_run,
    )
    res["packId"] = pack.id
    res["packName"] = pack.name
    res["itemIds"] = item_ids
    res["providers"] = target_providers
    return res


def compute_sync_diff(vault: PandoraVault, item_id: str, provider: str) -> dict[str, Any]:
    records = vault.list_sync_records(provider=provider, item_id=item_id)
    if not records:
        raise KeyError(f"Nenhum registro de sync encontrado para '{item_id}' em '{provider}'.")
    item = vault.get_item(item_id)
    if not item:
        raise KeyError(f"Item '{item_id}' não encontrado na Pandora.")

    rec = records[0]
    target = Path(rec["target_path"])
    adapter = get_adapter(provider)
    compiled_list = adapter.compile(item, scope=rec["scope"])
    expected_cf = compiled_list[0]
    expected_text = expected_cf.content

    if not target.exists():
        actual_text = ""
    else:
        raw = target.read_text(encoding="utf-8", errors="replace")
        if expected_cf.mode == "managed_block":
            marker_start = f"<!-- pandora:start:{expected_cf.marker_id or item.id} -->"
            marker_end = f"<!-- pandora:end:{expected_cf.marker_id or item.id} -->"
            m = re.search(rf"{re.escape(marker_start)}\n([\s\S]*?)\n{re.escape(marker_end)}", raw)
            actual_text = m.group(1) if m else raw
        else:
            actual_text = raw

    diff_lines = list(
        difflib.unified_diff(
            expected_text.splitlines(keepends=False),
            actual_text.splitlines(keepends=False),
            fromfile=f"pandora/{item.id} (v{item.version})",
            tofile=f"{provider}:{target.name}",
            lineterm="",
        )
    )
    return {
        "itemId": item.id,
        "provider": provider,
        "targetPath": str(target),
        "hasDiff": len(diff_lines) > 0,
        "diff": "\n".join(diff_lines),
        "expected": expected_text,
        "actual": actual_text,
    }


def pull_drifted_item(vault: PandoraVault, item_id: str, provider: str) -> dict[str, Any]:
    diff_info = compute_sync_diff(vault, item_id, provider)
    actual_text = diff_info["actual"]
    if not actual_text.strip():
        raise ValueError(f"Arquivo de destino vazio ou ausente em '{diff_info['targetPath']}'.")

    meta, body = parse_frontmatter(actual_text)
    new_body = body.strip() if body.strip() else actual_text.strip()
    updates: dict[str, Any] = {"body": new_body}
    if meta.get("description"):
        updates["description"] = str(meta["description"])

    updated = vault.update_item(item_id, updates, reason=f"pull-from-{provider}")
    # Re-record sync hash with current target file so status becomes synced again
    target = Path(diff_info["targetPath"])
    records = vault.list_sync_records(provider=provider, item_id=item_id)
    if records and target.exists():
        rec = records[0]
        vault.record_sync(
            item_id=updated.id,
            item_type=updated.type,
            provider=provider,
            scope=rec["scope"],
            target_root=rec["target_root"],
            target_path=str(target),
            sync_mode=rec["sync_mode"],
            content_hash=sha256_text(actual_text),
        )
    return {
        "pulled": True,
        "item": updated.to_dict(include_body=True),
        "provider": provider,
        "targetPath": diff_info["targetPath"],
    }


def discover_adopt_candidates(
    project_dir: str | Path | None = None,
    *,
    include_global: bool = True,
) -> list[dict[str, Any]]:
    home = Path.home()
    roots: list[tuple[str, str, Path]] = []
    if include_global:
        roots.extend(
            [
                ("antigravity", "skill", home / ".agents" / "skills"),
                ("claude", "skill", home / ".claude" / "skills"),
                ("claude", "agent", home / ".claude" / "agents"),
                ("codex", "skill", home / ".codex" / "skills"),
                ("gemini", "skill", home / ".gemini" / "skills"),
            ]
        )
    if project_dir:
        proj = Path(project_dir).expanduser().resolve()
        roots.extend(
            [
                ("antigravity", "skill", proj / ".agents" / "skills"),
                ("claude", "skill", proj / ".claude" / "skills"),
                ("claude", "agent", proj / ".claude" / "agents"),
                ("cursor", "skill", proj / ".cursor" / "skills"),
                ("copilot", "skill", proj / ".github" / "skills"),
                ("jarvis", "skill", proj / "skills"),
            ]
        )

    candidates: list[dict[str, Any]] = []
    seen_paths: set[str] = set()

    for provider, item_type, base in roots:
        try:
            if not base.exists():
                continue
        except OSError:
            continue
        if item_type == "skill":
            try:
                found_files = sorted(base.rglob("SKILL.md"))
            except OSError:
                continue
            for skill_md in found_files:
                key = str(skill_md.resolve())
                if key in seen_paths:
                    continue
                seen_paths.add(key)
                try:
                    raw = skill_md.read_text(encoding="utf-8", errors="replace")
                except OSError:
                    continue
                meta, _ = parse_frontmatter(raw)
                slug = slugify(str(meta.get("id") or meta.get("name") or skill_md.parent.name))
                candidates.append(
                    {
                        "id": slug,
                        "name": str(meta.get("name") or skill_md.parent.name),
                        "type": "skill",
                        "provider": provider,
                        "description": str(meta.get("description") or ""),
                        "sourcePath": key,
                    }
                )
        else:
            try:
                found_files = sorted(base.glob("*.md"))
            except OSError:
                continue
            for agent_md in found_files:
                key = str(agent_md.resolve())
                if key in seen_paths:
                    continue
                seen_paths.add(key)
                try:
                    raw = agent_md.read_text(encoding="utf-8", errors="replace")
                except OSError:
                    continue
                meta, _ = parse_frontmatter(raw)
                slug = slugify(str(meta.get("name") or agent_md.stem))
                candidates.append(
                    {
                        "id": slug,
                        "name": str(meta.get("name") or agent_md.stem),
                        "type": "agent",
                        "provider": provider,
                        "description": str(meta.get("description") or ""),
                        "sourcePath": key,
                    }
                )
    return candidates


def adopt_local_vaults(
    vault: PandoraVault,
    *,
    project_dir: str | Path | None = None,
    include_global: bool = True,
    dry_run: bool = False,
    overwrite: bool = False,
) -> dict[str, Any]:
    vault.ensure_initialized()
    candidates = discover_adopt_candidates(project_dir, include_global=include_global)
    adopted: list[dict[str, Any]] = []
    skipped: list[dict[str, Any]] = []

    for cand in candidates:
        existing = vault.get_item(cand["id"])
        if existing and not overwrite:
            skipped.append({"id": cand["id"], "reason": "already_exists", "sourcePath": cand["sourcePath"]})
            continue
        if dry_run:
            adopted.append(cand)
            continue

        src = Path(cand["sourcePath"])
        raw = src.read_text(encoding="utf-8", errors="replace")
        meta, body = parse_frontmatter(raw)
        extra_files: dict[str, str] = {}
        if cand["type"] == "skill":
            parent = src.parent
            for sub in sorted(parent.rglob("*")):
                if sub.is_file() and sub != src:
                    rel = sub.relative_to(parent).as_posix()
                    try:
                        extra_files[rel] = sub.read_text(encoding="utf-8", errors="replace")
                    except OSError:
                        continue

        item = vault.create_item(
            item_id=cand["id"],
            name=str(meta.get("name") or cand["name"]),
            item_type=cand["type"],
            description=str(meta.get("description") or f"Importado de {cand['provider']}"),
            body=body,
            status="active",
            tags=[cand["provider"], "adopted"],
            origin=OriginInfo(
                kind="adopted",
                source_url=str(src),
                source_provider=cand["provider"],
            ),
            extra_files=extra_files,
            overwrite=overwrite,
        )
        adopted.append(item.to_dict(include_body=False))

    return {
        "dryRun": dry_run,
        "found": len(candidates),
        "adoptedCount": len(adopted),
        "skippedCount": len(skipped),
        "adopted": adopted,
        "skipped": skipped,
    }
