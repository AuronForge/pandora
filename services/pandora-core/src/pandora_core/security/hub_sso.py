from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import time
from typing import Any

from pandora_core import __version__


def _b64url_encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def _b64url_decode(encoded: str) -> bytes:
    pad = "=" * ((4 - len(encoded) % 4) % 4)
    return base64.urlsafe_b64decode(encoded + pad)


def _hub_secret() -> str:
    return os.environ.get("AURONFORGE_HUB_SSO_SECRET", "auronforge-dev-hub-secret")


def get_hub_manifest() -> dict[str, Any]:
    return {
        "module": "pandora",
        "name": "Pandora by AuronForge",
        "version": __version__,
        "tagline": "Crie uma vez. Equipe todas as IAs.",
        "role": "Biblioteca Centralizada, Registry e Adaptador Multi-Provedor de Skills e Agentes",
        "defaultPort": 4305,
        "endpoints": {
            "health": "/api/health",
            "mcpHttp": "/mcp",
            "handoff": "/api/hub/handoff",
            "identity": "/api/hub/identity",
        },
        "capabilities": [
            "skills-and-agents-vault",
            "multi-provider-adapters",
            "mcp-stdio-and-http",
            "quarantine-security-scanner",
            "packs-and-bidirectional-drift",
            "hybrid-rrf-search",
        ],
    }


def create_hub_handoff_token(email: str, role: str = "editor", ttl_seconds: int = 300) -> dict[str, Any]:
    payload = {
        "iss": "auronforge-hub",
        "aud": "pandora",
        "email": email.strip().lower(),
        "role": role,
        "iat": int(time.time()),
        "exp": int(time.time()) + int(ttl_seconds),
    }
    body_b64 = _b64url_encode(json.dumps(payload, separators=(",", ":")).encode("utf-8"))
    sig = hmac.new(_hub_secret().encode("utf-8"), body_b64.encode("ascii"), hashlib.sha256).digest()
    token = f"hub.{body_b64}.{_b64url_encode(sig)}"
    return {"token": token, "expiresAt": payload["exp"], "email": payload["email"], "role": role}


def verify_hub_handoff_token(token: str) -> dict[str, Any]:
    if not token or not token.startswith("hub."):
        raise ValueError("Token Hub SSO inválido.")
    parts = token.split(".")
    if len(parts) != 3:
        raise ValueError("Formato de token Hub SSO inválido.")
    _, body_b64, sig_b64 = parts
    expected_sig = hmac.new(_hub_secret().encode("utf-8"), body_b64.encode("ascii"), hashlib.sha256).digest()
    if not hmac.compare_digest(_b64url_encode(expected_sig), sig_b64):
        raise PermissionError("Assinatura Hub SSO inválida.")
    payload = json.loads(_b64url_decode(body_b64).decode("utf-8"))
    if int(payload.get("exp", 0)) < int(time.time()):
        raise PermissionError("Token Hub SSO expirado.")
    return payload
