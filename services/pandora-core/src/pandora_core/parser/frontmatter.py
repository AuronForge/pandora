from __future__ import annotations

import json
import re
from typing import Any


SLUG_RE = re.compile(r"[^a-z0-9]+")


def slugify(value: str) -> str:
    cleaned = SLUG_RE.sub("-", (value or "").strip().lower()).strip("-")
    return cleaned[:64] or "untitled"


def _parse_scalar(raw: str) -> Any:
    val = raw.strip()
    if val in ("", "null", "None", "~"):
        return None
    if val.lower() == "true":
        return True
    if val.lower() == "false":
        return False
    if (val.startswith('"') and val.endswith('"')) or (val.startswith("'") and val.endswith("'")):
        return val[1:-1]
    if val.startswith("[") and val.endswith("]"):
        inner = val[1:-1].strip()
        if not inner:
            return []
        parts = [p.strip() for p in inner.split(",")]
        return [_parse_scalar(p) for p in parts if p != ""]
    if re.fullmatch(r"-?\d+", val):
        try:
            return int(val)
        except ValueError:
            return val
    return val


def parse_frontmatter(text: str) -> tuple[dict[str, Any], str]:
    normalized = text.replace("\r\n", "\n")
    if not normalized.startswith("---\n"):
        return {}, normalized.strip()

    end_idx = normalized.find("\n---\n", 4)
    if end_idx == -1:
        if normalized.endswith("\n---"):
            end_idx = len(normalized) - 4
            body = ""
        else:
            return {}, normalized.strip()
    else:
        body = normalized[end_idx + 5 :].lstrip("\n")

    raw_yaml = normalized[4:end_idx]
    data: dict[str, Any] = {}
    current_key: str | None = None
    current_nested: dict[str, Any] | None = None

    for line in raw_yaml.split("\n"):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        indent = len(line) - len(line.lstrip(" "))
        stripped = line.strip()

        if indent >= 2 and stripped.startswith("- ") and current_key is not None:
            if not isinstance(data.get(current_key), list):
                data[current_key] = []
            data[current_key].append(_parse_scalar(stripped[2:]))
            continue

        if indent >= 2 and ":" in stripped and current_key is not None:
            sub_k, sub_v = stripped.split(":", 1)
            if current_nested is None:
                current_nested = {}
                data[current_key] = current_nested
            current_nested[sub_k.strip()] = _parse_scalar(sub_v)
            continue

        if ":" in stripped:
            key, val = stripped.split(":", 1)
            key = key.strip()
            val_stripped = val.strip()
            current_key = key
            current_nested = None
            if val_stripped == "":
                data[key] = None
            else:
                data[key] = _parse_scalar(val_stripped)

    return data, body


def _format_scalar(value: Any) -> str:
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (int, float)):
        return str(value)
    s = str(value)
    if s == "" or any(ch in s for ch in (":", "#", "[", "]", "{", "}", "\n", '"')) or s.lower() in ("true", "false", "null"):
        return json.dumps(s, ensure_ascii=False)
    return s


def dump_frontmatter(meta: dict[str, Any], body: str) -> str:
    lines: list[str] = ["---"]
    for key, val in meta.items():
        if isinstance(val, dict):
            lines.append(f"{key}:")
            for sub_k, sub_v in val.items():
                lines.append(f"  {sub_k}: {_format_scalar(sub_v)}")
        elif isinstance(val, list):
            if not val:
                lines.append(f"{key}: []")
            else:
                formatted = ", ".join(_format_scalar(x) for x in val)
                lines.append(f"{key}: [{formatted}]")
        else:
            lines.append(f"{key}: {_format_scalar(val)}")
    lines.append("---")
    body_clean = (body or "").rstrip()
    if body_clean:
        lines.append("")
        lines.append(body_clean)
    return "\n".join(lines) + "\n"
