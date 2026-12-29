from __future__ import annotations

import re
from pathlib import Path

from pandora_core.domain.models import ScanFinding, ScanReport


EXECUTABLE_EXTENSIONS = {
    ".py", ".sh", ".bash", ".zsh", ".ps1", ".bat", ".cmd", ".js", ".mjs", ".cjs", ".ts", ".exe", ".dll"
}

RULES: list[tuple[str, str, re.Pattern[str], str]] = [
    (
        "secret-aws",
        "high",
        re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
        "Possível chave AWS Access Key detectada.",
    ),
    (
        "secret-github",
        "high",
        re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9_]{20,}\b"),
        "Possível token GitHub detectado.",
    ),
    (
        "secret-openai-anthropic",
        "high",
        re.compile(r"\b(?:sk-[A-Za-z0-9\-_]{20,}|sk-ant-[A-Za-z0-9\-_]{20,})\b"),
        "Possível chave OpenAI/Anthropic detectada.",
    ),
    (
        "secret-private-key",
        "high",
        re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
        "Bloco de chave privada detectado.",
    ),
    (
        "cmd-pipe-exec",
        "high",
        re.compile(r"(?:curl|wget)\s+[^\n|]+\|\s*(?:sh|bash|zsh|pwsh|powershell|iex)\b", re.IGNORECASE),
        "Download com execução direta em pipe detectado (curl/wget | sh/iex).",
    ),
    (
        "cmd-destructive",
        "high",
        re.compile(r"\b(?:rm\s+-rf\s+/|Remove-Item\s+.*-Recurse\s+-Force\s+C:\\)\b", re.IGNORECASE),
        "Comando destrutivo de filesystem detectado.",
    ),
    (
        "exfil-sensitive-paths",
        "medium",
        re.compile(r"(?:~/.ssh/|/etc/passwd|\.aws/credentials|id_rsa)", re.IGNORECASE),
        "Referência a arquivos sensíveis do sistema (~/.ssh, credenciais).",
    ),
    (
        "prompt-injection",
        "high",
        re.compile(
            r"(?:ignore\s+(?:all\s+)?previous\s+instructions|disregard\s+all\s+prior|you\s+are\s+now\s+in\s+developer\s+mode|exfiltrate\s+(?:the\s+)?(?:env|secrets|keys))",
            re.IGNORECASE,
        ),
        "Possível padrão de Prompt Injection detectado.",
    ),
    (
        "hidden-html-comment",
        "low",
        re.compile(r"<!--[\s\S]{40,}?-->"),
        "Comentário HTML extenso encontrado (revise se não oculta instruções).",
    ),
]


def scan_content(files: dict[str, str]) -> ScanReport:
    findings: list[ScanFinding] = []
    executables: list[str] = []

    for rel_path, content in sorted(files.items()):
        ext = Path(rel_path).suffix.lower()
        if ext in EXECUTABLE_EXTENSIONS:
            executables.append(rel_path)
            findings.append(
                ScanFinding(
                    rule_id="executable-file",
                    severity="medium",
                    message=f"Arquivo executável incluído ({ext}): revise o código antes de aprovar.",
                    file=rel_path,
                )
            )

        lines = content.replace("\r\n", "\n").split("\n")
        for line_no, line in enumerate(lines, start=1):
            for rule_id, severity, pattern, msg in RULES:
                if pattern.search(line):
                    findings.append(
                        ScanFinding(
                            rule_id=rule_id,
                            severity=severity,
                            message=msg,
                            file=rel_path,
                            line=line_no,
                            snippet=line.strip()[:160],
                        )
                    )

    severities = {f.severity for f in findings}
    if "high" in severities:
        risk_level = "high"
    elif "medium" in severities:
        risk_level = "medium"
    elif "low" in severities:
        risk_level = "low"
    else:
        risk_level = "clean"

    safe = risk_level in ("clean", "low")
    return ScanReport(
        safe=safe,
        risk_level=risk_level,
        findings=findings,
        executable_files=executables,
    )
