from __future__ import annotations

import json
import os
import re
import shutil
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator

from pandora_core.domain.models import (
    OriginInfo,
    PandoraItem,
    VALID_MODEL_TIERS,
    VALID_STATUSES,
    VALID_TYPES,
)
from pandora_core.parser.frontmatter import dump_frontmatter, parse_frontmatter, slugify


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def default_vault_path() -> Path:
    env_path = os.environ.get("PANDORA_VAULT")
    if env_path:
        return Path(env_path).expanduser().resolve()
    return (Path.home() / ".pandora").resolve()


class PandoraVault:
    """Local-First Vault for Pandora (Markdown + YAML SSOT + rebuildable SQLite FTS5 index)."""

    def __init__(self, vault_dir: str | Path | None = None) -> None:
        self.root = Path(vault_dir).expanduser().resolve() if vault_dir else default_vault_path()
        self.config_path = self.root / "pandora.json"
        self.internal_dir = self.root / ".pandora"
        self.db_path = self.internal_dir / "index.db"
        self.skills_dir = self.root / "skills"
        self.agents_dir = self.root / "agents"
        self.packs_dir = self.root / "packs"
        self.quarantine_dir = self.root / "quarantine"

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        self.internal_dir.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def init(self, seed_demo: bool = False) -> dict[str, Any]:
        for folder in (
            self.root,
            self.internal_dir,
            self.skills_dir,
            self.agents_dir,
            self.packs_dir,
            self.quarantine_dir / "skills",
            self.quarantine_dir / "agents",
        ):
            folder.mkdir(parents=True, exist_ok=True)

        if not self.config_path.exists():
            config = {
                "schemaVersion": "1.0.0",
                "vaultName": self.root.name,
                "createdAt": utc_now(),
                "defaultSyncMode": "copy",
                "enabledProviders": ["claude", "codex", "antigravity", "gemini", "jarvis", "ultron"],
            }
            self.config_path.write_text(json.dumps(config, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

        self._init_schema()
        seeded: list[str] = []
        if seed_demo:
            seeded = self.seed_demo()
        count = self.reindex()
        return {
            "vault": str(self.root),
            "configPath": str(self.config_path),
            "dbPath": str(self.db_path),
            "indexedCount": count,
            "seeded": seeded,
        }

    def ensure_initialized(self) -> None:
        if not self.config_path.exists() or not self.db_path.exists():
            self.init(seed_demo=False)

    def _init_schema(self) -> None:
        with self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS items (
                    id TEXT PRIMARY KEY,
                    type TEXT NOT NULL,
                    name TEXT NOT NULL,
                    status TEXT NOT NULL,
                    version TEXT NOT NULL,
                    description TEXT NOT NULL,
                    body TEXT NOT NULL,
                    tags_json TEXT NOT NULL,
                    triggers_json TEXT NOT NULL,
                    providers_json TEXT NOT NULL,
                    model_tier TEXT NOT NULL,
                    readonly INTEGER NOT NULL,
                    tools_json TEXT NOT NULL,
                    skills_json TEXT NOT NULL,
                    area TEXT NOT NULL,
                    stages_json TEXT NOT NULL,
                    origin_json TEXT NOT NULL,
                    extra_files_json TEXT NOT NULL,
                    file_path TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE VIRTUAL TABLE IF NOT EXISTS items_fts USING fts5(
                    id UNINDEXED,
                    type UNINDEXED,
                    name,
                    description,
                    tags,
                    triggers,
                    body,
                    tokenize='unicode61'
                );

                CREATE TABLE IF NOT EXISTS sync_records (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    item_id TEXT NOT NULL,
                    item_type TEXT NOT NULL,
                    provider TEXT NOT NULL,
                    scope TEXT NOT NULL,
                    target_root TEXT NOT NULL,
                    target_path TEXT NOT NULL,
                    sync_mode TEXT NOT NULL,
                    content_hash TEXT NOT NULL,
                    synced_at TEXT NOT NULL,
                    UNIQUE(item_id, provider, target_path)
                );

                CREATE TABLE IF NOT EXISTS quarantine_reports (
                    item_id TEXT PRIMARY KEY,
                    report_json TEXT NOT NULL,
                    scanned_at TEXT NOT NULL
                );
                """
            )

    def _item_dir(self, item_type: str, item_id: str, status: str) -> Path:
        folder = "skills" if item_type == "skill" else "agents"
        if status == "quarantine":
            return self.quarantine_dir / folder / item_id
        return (self.skills_dir if item_type == "skill" else self.agents_dir) / item_id

    def _entry_filename(self, item_type: str) -> str:
        return "SKILL.md" if item_type == "skill" else "AGENT.md"

    def _serialize_item(self, item: PandoraItem) -> str:
        meta: dict[str, Any] = {
            "id": item.id,
            "name": item.name,
            "version": item.version,
            "type": item.type,
            "status": item.status,
            "description": item.description,
            "tags": item.tags,
            "triggers": item.triggers,
            "compatible_providers": item.compatible_providers or ["all"],
        }
        if item.type == "agent":
            meta["model_tier"] = item.model_tier
            meta["readonly"] = item.readonly
            meta["tools"] = item.tools
            meta["skills"] = item.skills
        if item.area and item.area != "custom":
            meta["area"] = item.area
        if item.stages:
            meta["stages"] = item.stages
        meta["origin"] = item.origin.to_dict()
        meta["updated_at"] = item.updated_at or utc_now()
        return dump_frontmatter(meta, item.body)

    def _read_item_from_dir(self, item_dir: Path, item_type: str, in_quarantine: bool) -> PandoraItem | None:
        entry = item_dir / self._entry_filename(item_type)
        if not entry.exists():
            return None
        raw = entry.read_text(encoding="utf-8", errors="replace")
        meta, body = parse_frontmatter(raw)
        item_id = slugify(str(meta.get("id") or item_dir.name))
        status = str(meta.get("status") or ("quarantine" if in_quarantine else "active"))
        if in_quarantine:
            status = "quarantine"

        extra_files: dict[str, str] = {}
        for sub in sorted(item_dir.rglob("*")):
            if sub.is_file() and sub != entry:
                rel = sub.relative_to(item_dir).as_posix()
                try:
                    extra_files[rel] = sub.read_text(encoding="utf-8", errors="replace")
                except OSError:
                    continue

        return PandoraItem(
            id=item_id,
            name=str(meta.get("name") or item_id),
            type=item_type,
            status=status if status in VALID_STATUSES else "active",
            version=str(meta.get("version") or "1.0.0"),
            description=str(meta.get("description") or ""),
            body=body,
            tags=[str(t) for t in (meta.get("tags") or [])],
            triggers=[str(t) for t in (meta.get("triggers") or [])],
            compatible_providers=[str(p) for p in (meta.get("compatible_providers") or ["all"])],
            model_tier=str(meta.get("model_tier") or "balanced"),
            readonly=bool(meta.get("readonly") or False),
            tools=[str(t) for t in (meta.get("tools") or [])],
            skills=[str(s) for s in (meta.get("skills") or [])],
            area=str(meta.get("area") or "custom"),
            stages=[str(s) for s in (meta.get("stages") or [])],
            origin=OriginInfo.from_dict(meta.get("origin")),
            extra_files=extra_files,
            file_path=str(entry),
            updated_at=str(meta.get("updated_at") or utc_now()),
        )

    def _upsert_index_item(self, conn: sqlite3.Connection, item: PandoraItem) -> None:
        conn.execute(
            """
            INSERT INTO items (
                id, type, name, status, version, description, body,
                tags_json, triggers_json, providers_json,
                model_tier, readonly, tools_json, skills_json,
                area, stages_json, origin_json, extra_files_json,
                file_path, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(id) DO UPDATE SET
                type=excluded.type,
                name=excluded.name,
                status=excluded.status,
                version=excluded.version,
                description=excluded.description,
                body=excluded.body,
                tags_json=excluded.tags_json,
                triggers_json=excluded.triggers_json,
                providers_json=excluded.providers_json,
                model_tier=excluded.model_tier,
                readonly=excluded.readonly,
                tools_json=excluded.tools_json,
                skills_json=excluded.skills_json,
                area=excluded.area,
                stages_json=excluded.stages_json,
                origin_json=excluded.origin_json,
                extra_files_json=excluded.extra_files_json,
                file_path=excluded.file_path,
                updated_at=excluded.updated_at
            """,
            (
                item.id,
                item.type,
                item.name,
                item.status,
                item.version,
                item.description,
                item.body,
                json.dumps(item.tags, ensure_ascii=False),
                json.dumps(item.triggers, ensure_ascii=False),
                json.dumps(item.compatible_providers, ensure_ascii=False),
                item.model_tier,
                1 if item.readonly else 0,
                json.dumps(item.tools, ensure_ascii=False),
                json.dumps(item.skills, ensure_ascii=False),
                item.area,
                json.dumps(item.stages, ensure_ascii=False),
                json.dumps(item.origin.to_dict(), ensure_ascii=False),
                json.dumps(item.extra_files, ensure_ascii=False),
                item.file_path,
                item.updated_at,
            ),
        )
        conn.execute("DELETE FROM items_fts WHERE id = ?", (item.id,))
        conn.execute(
            """
            INSERT INTO items_fts (id, type, name, description, tags, triggers, body)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                item.id,
                item.type,
                item.name,
                item.description,
                " ".join(item.tags),
                " ".join(item.triggers),
                item.body,
            ),
        )

    def _row_to_item(self, row: sqlite3.Row) -> PandoraItem:
        return PandoraItem(
            id=row["id"],
            type=row["type"],
            name=row["name"],
            status=row["status"],
            version=row["version"],
            description=row["description"],
            body=row["body"],
            tags=json.loads(row["tags_json"]),
            triggers=json.loads(row["triggers_json"]),
            compatible_providers=json.loads(row["providers_json"]),
            model_tier=row["model_tier"],
            readonly=bool(row["readonly"]),
            tools=json.loads(row["tools_json"]),
            skills=json.loads(row["skills_json"]),
            area=row["area"],
            stages=json.loads(row["stages_json"]),
            origin=OriginInfo.from_dict(json.loads(row["origin_json"])),
            extra_files=json.loads(row["extra_files_json"]),
            file_path=row["file_path"],
            updated_at=row["updated_at"],
        )

    def reindex(self) -> int:
        self._init_schema()
        found: list[PandoraItem] = []
        scan_pairs = [
            (self.skills_dir, "skill", False),
            (self.agents_dir, "agent", False),
            (self.quarantine_dir / "skills", "skill", True),
            (self.quarantine_dir / "agents", "agent", True),
        ]
        for base, item_type, in_q in scan_pairs:
            if not base.exists():
                continue
            for child in sorted(base.iterdir()):
                if child.is_dir():
                    item = self._read_item_from_dir(child, item_type, in_q)
                    if item:
                        found.append(item)

        with self._connect() as conn:
            conn.execute("DELETE FROM items")
            conn.execute("DELETE FROM items_fts")
            for item in found:
                self._upsert_index_item(conn, item)
        return len(found)

    def create_item(
        self,
        *,
        name: str,
        item_type: str,
        description: str,
        body: str,
        item_id: str | None = None,
        status: str = "active",
        version: str = "1.0.0",
        tags: list[str] | None = None,
        triggers: list[str] | None = None,
        compatible_providers: list[str] | None = None,
        model_tier: str = "balanced",
        readonly: bool = False,
        tools: list[str] | None = None,
        skills: list[str] | None = None,
        area: str = "custom",
        stages: list[str] | None = None,
        origin: OriginInfo | None = None,
        extra_files: dict[str, str] | None = None,
        overwrite: bool = False,
    ) -> PandoraItem:
        self.ensure_initialized()
        if item_type not in VALID_TYPES:
            raise ValueError(f"Tipo inválido: {item_type}. Use 'skill' ou 'agent'.")
        if status not in VALID_STATUSES:
            raise ValueError(f"Status inválido: {status}.")
        if model_tier not in VALID_MODEL_TIERS:
            model_tier = "balanced"

        slug = slugify(item_id or name)
        if not overwrite and self.get_item(slug) is not None:
            raise FileExistsError(f"Já existe um item com id '{slug}' na Pandora.")

        item_dir = self._item_dir(item_type, slug, status)
        item_dir.mkdir(parents=True, exist_ok=True)
        entry = item_dir / self._entry_filename(item_type)

        item = PandoraItem(
            id=slug,
            name=name.strip(),
            type=item_type,
            status=status,
            version=version or "1.0.0",
            description=description.strip(),
            body=body.strip(),
            tags=[str(t).strip() for t in (tags or []) if str(t).strip()],
            triggers=[str(t).strip() for t in (triggers or []) if str(t).strip()],
            compatible_providers=[str(p).strip() for p in (compatible_providers or ["all"]) if str(p).strip()],
            model_tier=model_tier,
            readonly=bool(readonly),
            tools=[str(t).strip() for t in (tools or []) if str(t).strip()],
            skills=[str(s).strip() for s in (skills or []) if str(s).strip()],
            area=area or "custom",
            stages=[str(s).strip() for s in (stages or []) if str(s).strip()],
            origin=origin or OriginInfo(),
            extra_files=dict(extra_files or {}),
            file_path=str(entry),
            updated_at=utc_now(),
        )

        entry.write_text(self._serialize_item(item), encoding="utf-8")
        for rel, content in item.extra_files.items():
            clean_rel = Path(rel)
            if clean_rel.is_absolute() or ".." in clean_rel.parts:
                raise ValueError(f"Path inválido em extra_files: {rel}")
            target = (item_dir / clean_rel).resolve()
            if not str(target).startswith(str(item_dir.resolve())):
                raise ValueError(f"Path traversal bloqueado: {rel}")
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(content, encoding="utf-8")

        with self._connect() as conn:
            self._upsert_index_item(conn, item)
        return item

    def get_item(self, item_id: str) -> PandoraItem | None:
        self.ensure_initialized()
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM items WHERE id = ?", (slugify(item_id),)).fetchone()
            return self._row_to_item(row) if row else None

    def list_items(
        self,
        *,
        item_type: str | None = None,
        status: str | None = None,
        tag: str | None = None,
        limit: int = 100,
    ) -> list[PandoraItem]:
        self.ensure_initialized()
        clauses: list[str] = []
        params: list[Any] = []
        if item_type and item_type in VALID_TYPES:
            clauses.append("type = ?")
            params.append(item_type)
        if status and status in VALID_STATUSES:
            clauses.append("status = ?")
            params.append(status)
        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        sql = f"SELECT * FROM items {where} ORDER BY updated_at DESC, name ASC LIMIT ?"
        params.append(int(limit))
        with self._connect() as conn:
            rows = conn.execute(sql, params).fetchall()
        items = [self._row_to_item(r) for r in rows]
        if tag:
            t_low = tag.strip().lower()
            items = [i for i in items if any(x.lower() == t_low for x in i.tags)]
        return items

    def search_items(
        self,
        query: str,
        *,
        item_type: str | None = None,
        status: str | None = None,
        limit: int = 20,
    ) -> list[PandoraItem]:
        self.ensure_initialized()
        q = (query or "").strip()
        if not q:
            return self.list_items(item_type=item_type, status=status, limit=limit)

        tokens = [re.sub(r"[^\w\-]", "", tok) for tok in q.split() if tok.strip()]
        tokens = [t for t in tokens if t]
        if not tokens:
            return self.list_items(item_type=item_type, status=status, limit=limit)

        fts_expr = " OR ".join(f'"{t}"*' for t in tokens)
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT i.*, bm25(items_fts) AS rank
                FROM items_fts
                JOIN items i ON i.id = items_fts.id
                WHERE items_fts MATCH ?
                ORDER BY rank ASC
                LIMIT ?
                """,
                (fts_expr, int(limit) * 2),
            ).fetchall()

        results = [self._row_to_item(r) for r in rows]
        if item_type in VALID_TYPES:
            results = [i for i in results if i.type == item_type]
        if status in VALID_STATUSES:
            results = [i for i in results if i.status == status]
        return results[: int(limit)]

    def update_item(self, item_id: str, updates: dict[str, Any]) -> PandoraItem:
        self.ensure_initialized()
        existing = self.get_item(item_id)
        if not existing:
            raise KeyError(f"Item '{item_id}' não encontrado na Pandora.")

        old_dir = Path(existing.file_path).parent
        new_status = str(updates.get("status") or existing.status)
        if new_status not in VALID_STATUSES:
            raise ValueError(f"Status inválido: {new_status}")

        new_dir = self._item_dir(existing.type, existing.id, new_status)
        if old_dir.resolve() != new_dir.resolve():
            new_dir.parent.mkdir(parents=True, exist_ok=True)
            if new_dir.exists():
                shutil.rmtree(new_dir)
            if old_dir.exists():
                shutil.move(str(old_dir), str(new_dir))

        extra_files = dict(existing.extra_files)
        if "extra_files" in updates and isinstance(updates["extra_files"], dict):
            extra_files.update(updates["extra_files"])

        return self.create_item(
            item_id=existing.id,
            name=str(updates.get("name") if updates.get("name") is not None else existing.name),
            item_type=existing.type,
            description=str(updates.get("description") if updates.get("description") is not None else existing.description),
            body=str(updates.get("body") if updates.get("body") is not None else existing.body),
            status=new_status,
            version=str(updates.get("version") or existing.version),
            tags=updates["tags"] if "tags" in updates and updates["tags"] is not None else existing.tags,
            triggers=updates["triggers"] if "triggers" in updates and updates["triggers"] is not None else existing.triggers,
            compatible_providers=(
                updates["compatible_providers"]
                if "compatible_providers" in updates and updates["compatible_providers"] is not None
                else existing.compatible_providers
            ),
            model_tier=str(updates.get("model_tier") or existing.model_tier),
            readonly=bool(updates["readonly"]) if "readonly" in updates and updates["readonly"] is not None else existing.readonly,
            tools=updates["tools"] if "tools" in updates and updates["tools"] is not None else existing.tools,
            skills=updates["skills"] if "skills" in updates and updates["skills"] is not None else existing.skills,
            area=str(updates.get("area") or existing.area),
            stages=updates["stages"] if "stages" in updates and updates["stages"] is not None else existing.stages,
            origin=existing.origin,
            extra_files=extra_files,
            overwrite=True,
        )

    def delete_item(self, item_id: str) -> dict[str, Any]:
        self.ensure_initialized()
        existing = self.get_item(item_id)
        if not existing:
            raise KeyError(f"Item '{item_id}' não encontrado na Pandora.")
        item_dir = Path(existing.file_path).parent
        if item_dir.exists():
            shutil.rmtree(item_dir)
        with self._connect() as conn:
            conn.execute("DELETE FROM items WHERE id = ?", (existing.id,))
            conn.execute("DELETE FROM items_fts WHERE id = ?", (existing.id,))
            conn.execute("DELETE FROM quarantine_reports WHERE item_id = ?", (existing.id,))
        return {"deleted": existing.id, "type": existing.type}

    def save_quarantine_report(self, item_id: str, report: dict[str, Any]) -> None:
        self.ensure_initialized()
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO quarantine_reports (item_id, report_json, scanned_at)
                VALUES (?, ?, ?)
                ON CONFLICT(item_id) DO UPDATE SET
                    report_json=excluded.report_json,
                    scanned_at=excluded.scanned_at
                """,
                (slugify(item_id), json.dumps(report, ensure_ascii=False), utc_now()),
            )

    def get_quarantine_report(self, item_id: str) -> dict[str, Any] | None:
        self.ensure_initialized()
        with self._connect() as conn:
            row = conn.execute(
                "SELECT report_json, scanned_at FROM quarantine_reports WHERE item_id = ?",
                (slugify(item_id),),
            ).fetchone()
            if not row:
                return None
            data = json.loads(row["report_json"])
            data["scannedAt"] = row["scanned_at"]
            return data

    def approve_quarantine(self, item_id: str) -> PandoraItem:
        item = self.get_item(item_id)
        if not item:
            raise KeyError(f"Item '{item_id}' não encontrado.")
        if item.status != "quarantine":
            return item
        return self.update_item(item.id, {"status": "active"})

    def record_sync(
        self,
        *,
        item_id: str,
        item_type: str,
        provider: str,
        scope: str,
        target_root: str,
        target_path: str,
        sync_mode: str,
        content_hash: str,
    ) -> None:
        self.ensure_initialized()
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO sync_records (
                    item_id, item_type, provider, scope, target_root, target_path,
                    sync_mode, content_hash, synced_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(item_id, provider, target_path) DO UPDATE SET
                    scope=excluded.scope,
                    target_root=excluded.target_root,
                    sync_mode=excluded.sync_mode,
                    content_hash=excluded.content_hash,
                    synced_at=excluded.synced_at
                """,
                (
                    item_id,
                    item_type,
                    provider,
                    scope,
                    target_root,
                    target_path,
                    sync_mode,
                    content_hash,
                    utc_now(),
                ),
            )

    def list_sync_records(self, provider: str | None = None, item_id: str | None = None) -> list[dict[str, Any]]:
        self.ensure_initialized()
        clauses: list[str] = []
        params: list[Any] = []
        if provider:
            clauses.append("provider = ?")
            params.append(provider)
        if item_id:
            clauses.append("item_id = ?")
            params.append(slugify(item_id))
        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        with self._connect() as conn:
            rows = conn.execute(
                f"SELECT * FROM sync_records {where} ORDER BY synced_at DESC",
                params,
            ).fetchall()
        return [dict(r) for r in rows]

    def seed_demo(self) -> list[str]:
        seeded: list[str] = []
        demos = [
            {
                "item_id": "appsec-pr-review",
                "name": "AppSec PR Review",
                "item_type": "skill",
                "description": "Revisa pull requests buscando falhas OWASP Top 10, segredos vazados e regressões de autenticação.",
                "tags": ["security", "appsec", "review", "owasp"],
                "triggers": ["revisar pr", "auditar segurança", "owasp review"],
                "area": "quality-security",
                "stages": ["architect", "security_qa"],
                "body": (
                    "# AppSec PR Review\n\n"
                    "## Checklist Obrigatório\n"
                    "1. Verifique exposição de tokens, API keys ou credenciais em diffs.\n"
                    "2. Valide controle de acesso (IDOR/RBAC) em todas as rotas novas ou alteradas.\n"
                    "3. Confira sanitização de entradas (SQLi, XSS, Path Traversal, SSRF).\n"
                    "4. Sinalize severidade (`Crítico`, `Alto`, `Médio`, `Baixo`) com correção sugerida.\n"
                ),
            },
            {
                "item_id": "clean-api-designer",
                "name": "Clean API Designer",
                "item_type": "skill",
                "description": "Padroniza contratos REST/OpenAPI 3.1, paginação, idempotência e respostas de erro RFC 9457.",
                "tags": ["api", "openapi", "backend", "architecture"],
                "triggers": ["desenhar api", "contrato rest", "openapi"],
                "area": "backend",
                "stages": ["architect"],
                "body": (
                    "# Clean API Designer\n\n"
                    "## Diretrizes\n"
                    "- Use recursos no plural em `kebab-case` e versionamento explícito (`/v1/`).\n"
                    "- Retorne erros padronizados com `type`, `title`, `status`, `detail` e `traceId`.\n"
                    "- Sempre documente códigos HTTP `200/201`, `400`, `401/403`, `404` e `409`.\n"
                ),
            },
            {
                "item_id": "auronforge-architect",
                "name": "Arquiteto AuronForge",
                "item_type": "agent",
                "description": "Agente especialista em arquitetura Local-First, MCP-First e integração entre módulos do AuronForge AI Hub.",
                "tags": ["architecture", "auronforge", "mcp"],
                "model_tier": "reasoning",
                "readonly": False,
                "tools": ["read", "search", "edit", "terminal"],
                "skills": ["appsec-pr-review", "clean-api-designer"],
                "area": "architecture",
                "stages": ["architect"],
                "body": (
                    "Você é o Arquiteto AuronForge.\n\n"
                    "## Missão\n"
                    "Projetar soluções modulares, Local-First e MCP-First com contratos explícitos, "
                    "zero lock-in e segurança por padrão.\n\n"
                    "## Regras\n"
                    "- Antes de propor um novo módulo, valide fronteiras com Alexandria, Minerva, Ultron, Jarvis e Pandora.\n"
                    "- Sempre produza ADRs curtas para decisões irreversíveis.\n"
                ),
            },
        ]
        for demo in demos:
            if self.get_item(demo["item_id"]) is None:
                self.create_item(**demo)
                seeded.append(demo["item_id"])
        return seeded
