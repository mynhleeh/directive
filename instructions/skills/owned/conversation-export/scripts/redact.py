"""Deterministic stdlib secret redaction for exported conversations."""

from __future__ import annotations

import re
from typing import Any

REDACTED = "[REDACTED]"

_PATTERNS: tuple[re.Pattern[str], ...] = (
    # PEM private key blocks
    re.compile(
        r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----[\s\S]*?-----END [A-Z0-9 ]*PRIVATE KEY-----",
        re.MULTILINE,
    ),
    # Authorization headers / Bearer tokens
    re.compile(r"(?i)\b(bearer\s+)([A-Za-z0-9._\-~+/=]{16,})"),
    # Well-known API key prefixes (kept vendor-neutral in comments)
    re.compile(r"\b((?:sk-ant|sk-proj|sk)-[A-Za-z0-9_\-]{16,})\b"),
    re.compile(r"\b(AIza[0-9A-Za-z_\-]{30,})\b"),
    re.compile(r"\b((?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{20,})\b"),
    re.compile(r"\b(github_pat_[A-Za-z0-9_]{20,})\b"),
    re.compile(r"\b(AKIA[0-9A-Z]{16})\b"),
    re.compile(r"\b(xox[baprs]-[A-Za-z0-9\-]{10,})\b"),
    # Common credential assignments in config/env/log lines
    re.compile(
        r"(?i)(\b(?:api[_-]?key|access[_-]?token|refresh[_-]?token|client[_-]?secret|"
        r"auth[_-]?token|token|password|passwd|secret|private[_-]?key)\b"
        r"\s*[\"']?\s*[:=]\s*[\"']?)(?!\[REDACTED\])([^\s\"',;\}]{8,})"
    ),
)

_SENSITIVE_KEY_RE = re.compile(
    r"(?i)^(?:api[_-]?key|access[_-]?token|refresh[_-]?token|client[_-]?secret|"
    r"auth[_-]?token|authorization|password|passwd|secret|private[_-]?key|token)$"
)


def _replace_match(match: re.Match[str]) -> str:
    if match.lastindex and match.lastindex >= 2:
        return f"{match.group(1)}{REDACTED}"
    return REDACTED


def redact_text(text: str) -> tuple[str, int]:
    """Replace likely secrets with [REDACTED] and return (text, count)."""
    if not text:
        return text, 0
    total = 0
    current = text
    for pat in _PATTERNS:
        current, n = pat.subn(_replace_match, current)
        total += n
    return current, total


def redact_value(value: Any, *, key_hint: str = "") -> tuple[Any, int]:
    """Recursively redact likely secrets inside JSON-like structures."""
    if isinstance(value, str):
        if key_hint and _SENSITIVE_KEY_RE.match(key_hint) and value and value != REDACTED:
            return REDACTED, 1
        return redact_text(value)
    if isinstance(value, list):
        total = 0
        out = []
        for item in value:
            new_item, n = redact_value(item)
            out.append(new_item)
            total += n
        return out, total
    if isinstance(value, dict):
        total = 0
        out_dict: dict[Any, Any] = {}
        for k, v in value.items():
            new_v, n = redact_value(v, key_hint=str(k))
            out_dict[k] = new_v
            total += n
        return out_dict, total
    return value, 0
