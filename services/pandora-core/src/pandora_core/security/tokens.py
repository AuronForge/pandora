from __future__ import annotations

import hashlib
import json
import secrets
from typing import Any

from pandora_core.storage.vault import PandoraVault, utc_now


def _hash_token(raw_token: str) -> str:
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def _load_config(vault: PandoraVault) -> dict[str, Any]:
    vault.ensure_initialized()
    return json.loads(vault.config_path.read_text(encoding="utf-8"))


def _save_config(vault: PandoraVault, cfg: dict[str, Any]) -> None:
    vault.config_path.write_text(json.dumps(cfg, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def create_token(vault: PandoraVault, name: str, scope: str = "write") -> dict[str, Any]:
    if scope not in ("read", "write"):
        raise ValueError("Escopo inválido. Use 'read' ou 'write'.")
    cfg = _load_config(vault)
    tokens: list[dict[str, Any]] = list(cfg.get("tokens") or [])
    raw = f"pnd_{secrets.token_urlsafe(24)}"
    tid = secrets.token_hex(6)
    record = {
        "id": tid,
        "name": name.strip() or f"token-{tid}",
        "prefix": raw[:12],
        "hash": _hash_token(raw),
        "scope": scope,
        "createdAt": utc_now(),
    }
    tokens.append(record)
    cfg["tokens"] = tokens
    _save_config(vault, cfg)
    return {
        "id": record["id"],
        "name": record["name"],
        "prefix": record["prefix"],
        "scope": record["scope"],
        "createdAt": record["createdAt"],
        "token": raw,
    }


def list_tokens(vault: PandoraVault) -> list[dict[str, Any]]:
    cfg = _load_config(vault)
    return [
        {
            "id": t["id"],
            "name": t["name"],
            "prefix": t["prefix"],
            "scope": t.get("scope", "write"),
            "createdAt": t.get("createdAt", ""),
        }
        for t in (cfg.get("tokens") or [])
    ]


def revoke_token(vault: PandoraVault, token_id: str) -> dict[str, Any]:
    cfg = _load_config(vault)
    tokens = list(cfg.get("tokens") or [])
    remaining = [t for t in tokens if t.get("id") != token_id]
    if len(remaining) == len(tokens):
        raise KeyError(f"Token '{token_id}' não encontrado.")
    cfg["tokens"] = remaining
    _save_config(vault, cfg)
    return {"revoked": token_id}


def verify_bearer(vault: PandoraVault, auth_header: str | None) -> tuple[bool, str]:
    """Returns (authorized, scope). If no tokens exist yet, allows local access with write scope."""
    cfg = _load_config(vault)
    tokens = list(cfg.get("tokens") or [])
    if not tokens:
        return True, "write"
    if not auth_header or not auth_header.startswith("Bearer "):
        return False, ""
    raw = auth_header[7:].strip()
    h = _hash_token(raw)
    for t in tokens:
        if t.get("hash") == h:
            return True, str(t.get("scope") or "read")
    return False, ""
