#!/usr/bin/env python3
"""Two-way mirror synchronization between .agents/ and .claude/."""

from __future__ import annotations

import argparse
from dataclasses import dataclass, field
import hashlib
import json
from pathlib import Path
import re
import sys
from typing import Dict, List, Optional, Tuple

BIDIRECTIONAL_TOOL_PAIRS: Tuple[Tuple[str, str], ...] = (
    ("read_file", "Read"),
    ("write_file", "Write"),
    ("edit_file", "Edit"),
    ("run_command", "Bash"),
    ("search_web", "WebSearch"),
    ("read_url_content", "WebFetch"),
    ("ask_question", "AskUserQuestion"),
    ("invoke_subagent", "Agent"),
    ("send_message", "SendMessage"),
    ("list_resources", "ListMcpResourcesTool"),
    ("read_resource", "ReadMcpResourceTool"),
)

FORWARD_TOOL_MAP: Dict[str, str] = dict(BIDIRECTIONAL_TOOL_PAIRS)
REVERSE_TOOL_MAP: Dict[str, str] = {c: a for a, c in BIDIRECTIONAL_TOOL_PAIRS}

_TOP_KEY_RE = re.compile(r'^([A-Za-z0-9_.-]+|"[^"\n]+"|\'[^\'\n]+\'):(.*)$')
_LIST_ITEM_RE = re.compile(r"^\s+-\s+(.*)$")
_BACKTICK_RE = re.compile(r"`([^`\n]+)`")
_TOOLS_LINE_RE = re.compile(
    r"^((?:[^\n]*[│└├][^\n]*|[ \t]+)\bTools:[ \t]+)([^\n]+)$",
    re.MULTILINE,
)


@dataclass
class ParsedMarkdown:
    """Parsed YAML frontmatter fields, preserved raw YAML blocks, body, and EOL."""

    fields: Dict[str, str | List[str]]
    raw_blocks: Dict[str, List[str]]
    body: str
    eol: str
    has_frontmatter: bool
    raw_inline: Dict[str, str] = field(default_factory=dict)


def _strip_inline_comment(raw: str) -> str:
    quote: Optional[str] = None
    escaped = False
    for idx, ch in enumerate(raw):
        if quote is not None:
            if escaped:
                escaped = False
            elif quote == '"' and ch == "\\":
                escaped = True
            elif ch == quote:
                quote = None
            continue
        if ch in ('"', "'"):
            quote = ch
        elif ch == "#" and (idx == 0 or raw[idx - 1].isspace()):
            return raw[:idx].rstrip()
    return raw.strip()


def _unquote_scalar(raw: str) -> str:
    s = _strip_inline_comment(raw)
    if len(s) >= 2 and s[0] == '"' and s[-1] == '"':
        return s[1:-1].replace('\\"', '"').replace("\\\\", "\\")
    if len(s) >= 2 and s[0] == "'" and s[-1] == "'":
        return s[1:-1].replace("''", "'")
    return s


def _format_scalar(val: str, force_quote: bool = False) -> str:
    if val == "":
        return '""'
    needs_quotes = (
        force_quote
        or val.endswith(":")
        or any(ch in val for ch in (": ", "#", "*", ",", "[", "]", "{", "}", '"', "'", "&"))
        or val != val.strip()
        or val.lower() in ("true", "false", "null", "none", "yes", "no")
    )
    if needs_quotes:
        escaped = val.replace("\\", "\\\\").replace('"', '\\"')
        return f'"{escaped}"'
    return val


def _parse_flow_list(raw: str) -> List[str]:
    inner = raw.strip()[1:-1].strip()
    if not inner:
        return []
    items: List[str] = []
    cur: List[str] = []
    quote: Optional[str] = None
    escaped = False
    for ch in inner:
        if quote is not None:
            cur.append(ch)
            if escaped:
                escaped = False
            elif quote == '"' and ch == "\\":
                escaped = True
            elif ch == quote:
                quote = None
        elif ch in ('"', "'"):
            quote = ch
            cur.append(ch)
        elif ch == ",":
            token = _unquote_scalar("".join(cur))
            if token:
                items.append(token)
            cur = []
        else:
            cur.append(ch)
    if cur:
        token = _unquote_scalar("".join(cur))
        if token:
            items.append(token)
    return items


def _ends_with_unescaped_quote(text: str, quote_char: str) -> bool:
    if len(text) <= 1 or not text.endswith(quote_char):
        return False
    if quote_char == "'":
        # Double single-quotes ('') inside YAML single-quoted strings escape a literal apostrophe
        trailing = len(text) - len(text.rstrip("'"))
        return trailing % 2 == 1
    bslashes = 0
    idx = len(text) - 2
    while idx >= 0 and text[idx] == "\\":
        bslashes += 1
        idx -= 1
    return bslashes % 2 == 0


def _has_open_continuation(grouped: List[Tuple[str, str, List[str]]]) -> bool:
    if not grouped:
        return False
    prev_inline = grouped[-1][1].strip()
    prev_tail = " ".join(
        ln.strip() for ln in grouped[-1][2][1:] if ln.strip() and not ln.lstrip().startswith("#")
    )
    prev_combined = _strip_inline_comment(f"{prev_inline} {prev_tail}".strip())
    is_open_flow = prev_inline.startswith("[") and not prev_combined.endswith("]")
    is_open_quote = prev_inline.startswith(('"', "'")) and not _ends_with_unescaped_quote(
        prev_combined, prev_inline[0]
    )
    return is_open_flow or is_open_quote


def parse_markdown(text: str) -> ParsedMarkdown:
    """Parse YAML frontmatter without external dependencies, keeping unknown nested blocks."""
    eol = "\r\n" if "\r\n" in text else "\n"
    norm = text.replace("\r\n", "\n")
    lines = norm.split("\n")
    if not lines or lines[0].strip() != "---":
        return ParsedMarkdown(fields={}, raw_blocks={}, body=norm, eol=eol, has_frontmatter=False)

    closing_idx = -1
    for idx in range(1, len(lines)):
        if lines[idx].strip() in ("---", "..."):
            closing_idx = idx
            break
    if closing_idx == -1:
        return ParsedMarkdown(fields={}, raw_blocks={}, body=norm, eol=eol, has_frontmatter=False)

    fm_lines = lines[1:closing_idx]
    body = "\n".join(lines[closing_idx + 1 :])

    grouped: List[Tuple[str, str, List[str]]] = []
    for line in fm_lines:
        if line.lstrip().startswith("#") and (line.startswith("#") or not grouped):
            continue
        if _has_open_continuation(grouped):
            grouped[-1][2].append(line)
            continue
        m = _TOP_KEY_RE.match(line)
        if m:
            grouped.append((m.group(1), m.group(2), [line]))
        elif line.strip() == "" or line[:1].isspace():
            if grouped:
                grouped[-1][2].append(line)
        else:
            raise MirrorValidationError(f"Invalid YAML frontmatter line: {line!r}")

    fields: Dict[str, str | List[str]] = {}
    raw_blocks: Dict[str, List[str]] = {}
    raw_inline_map: Dict[str, str] = {}

    for key, inline_raw, block_lines in grouped:
        if key.startswith(('"', "'")):
            raw_blocks[key] = block_lines
            continue
        inline = inline_raw.strip()
        tail_lines = [
            ln for ln in block_lines[1:] if ln.strip() != "" and not ln.lstrip().startswith("#")
        ]
        if tail_lines:
            joined_flow = " ".join([inline, *(ln.strip() for ln in tail_lines)]).strip()
            stripped_flow = _strip_inline_comment(joined_flow)
            is_simple_list = inline == "" and all(_LIST_ITEM_RE.match(ln) for ln in tail_lines)
            if is_simple_list:
                list_items: List[str] = []
                for ln in tail_lines:
                    item_m = _LIST_ITEM_RE.match(ln)
                    assert item_m is not None
                    list_items.append(_unquote_scalar(item_m.group(1)))
                fields[key] = list_items
            elif stripped_flow.startswith("[") and stripped_flow.endswith("]"):
                fields[key] = _parse_flow_list(stripped_flow)
            elif inline.startswith(('"', "'")) and stripped_flow.endswith(inline[0]):
                fields[key] = _unquote_scalar(joined_flow)
            elif key == "description" and inline in (">", ">-", "|", "|-", ""):
                fields[key] = " ".join(ln.strip() for ln in tail_lines)
            else:
                raw_blocks[key] = block_lines
        else:
            cleaned_inline = _strip_inline_comment(inline)
            if cleaned_inline.startswith("[") and cleaned_inline.endswith("]"):
                fields[key] = _parse_flow_list(cleaned_inline)
            else:
                fields[key] = _unquote_scalar(cleaned_inline)
                if cleaned_inline and cleaned_inline[0] not in ('"', "'"):
                    raw_inline_map[key] = cleaned_inline

    return ParsedMarkdown(
        fields=fields,
        raw_blocks=raw_blocks,
        body=body,
        eol=eol,
        has_frontmatter=True,
        raw_inline=raw_inline_map,
    )


def render_markdown(
    field_items: List[Tuple[str, str | List[str] | None]],
    raw_blocks: Dict[str, List[str]],
    body: str,
    eol: str,
    raw_inline: Optional[Dict[str, str]] = None,
) -> str:
    """Render frontmatter fields, preserved raw blocks, and body with consistent EOL."""
    body_norm = body.replace("\r\n", "\n")
    out_lines: List[str] = ["---"]
    emitted_keys = set()
    pinned_inline = raw_inline or {}

    for key, val in field_items:
        if val is None:
            continue
        emitted_keys.add(key)
        if isinstance(val, list):
            if not val:
                out_lines.append(f"{key}: []")
            else:
                out_lines.append(f"{key}:")
                for item in val:
                    out_lines.append(f"  - {_format_scalar(item)}")
        elif key not in ("name", "description", "trigger", "globs") and key in pinned_inline:
            out_lines.append(f"{key}: {pinned_inline[key]}")
        else:
            out_lines.append(
                f"{key}: {_format_scalar(val, force_quote=(key in ('description', 'globs')))}"
            )

    for key, block_lines in raw_blocks.items():
        if key not in emitted_keys:
            out_lines.extend(block_lines)

    out_lines.append("---")
    if len(out_lines) == 2:
        rendered = body_norm
    else:
        rendered = "\n".join(out_lines) + "\n" + body_norm
    return rendered.replace("\n", eol)


def translate_body_tools(body: str, to_claude: bool) -> str:
    """Translate tool tokens in inline backticks and explicit 'Tools:' lines only."""
    mapping = FORWARD_TOOL_MAP if to_claude else REVERSE_TOOL_MAP
    word_re = re.compile(
        r"\b(" + "|".join(re.escape(k) for k in sorted(mapping, key=len, reverse=True)) + r")\b"
    )

    def _replace_backtick(match: re.Match[str]) -> str:
        inner = match.group(1)
        if inner in mapping:
            return f"`{mapping[inner]}`"
        return match.group(0)

    def _replace_tools_line(match: re.Match[str]) -> str:
        prefix, rest = match.group(1), match.group(2)
        return prefix + word_re.sub(lambda m: mapping[m.group(1)], rest)

    translated = _BACKTICK_RE.sub(_replace_backtick, body)
    translated = _TOOLS_LINE_RE.sub(_replace_tools_line, translated)
    return translated


class MirrorValidationError(ValueError):
    """Raised when rule, agent, or workspace invariants fail validation."""


def _split_glob_list(raw: str | List[str]) -> List[str]:
    if isinstance(raw, list):
        return [x.strip() for x in raw if x.strip()]
    items: List[str] = []
    cur: List[str] = []
    brace_depth = 0
    for ch in raw:
        if ch == "{":
            brace_depth += 1
            cur.append(ch)
        elif ch == "}":
            brace_depth = max(0, brace_depth - 1)
            cur.append(ch)
        elif ch == "," and brace_depth == 0:
            part = "".join(cur).strip()
            if part:
                items.append(part)
            cur = []
        else:
            cur.append(ch)
    if cur:
        part = "".join(cur).strip()
        if part:
            items.append(part)
    return items


def _ensure_no_unparsed_core_keys(parsed: ParsedMarkdown, keys: Tuple[str, ...]) -> None:
    for key in keys:
        if key in parsed.raw_blocks:
            raise MirrorValidationError(f"Unsupported nested/complex YAML syntax for frontmatter key {key!r}")


_VALID_SLUG_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
_TYPO_FRONTMATTER_KEYS = frozenset(
    {
        "tool",
        "descriptions",
        "triggers",
        "glob",
        "path",
        "allowed_tools",
        "disallowed_tools",
        "permission_mode",
        "max_turns",
        "mcp_servers",
        "skill",
    }
)
_SKILL_FORBIDDEN_KEYS = frozenset(_TYPO_FRONTMATTER_KEYS | {"trigger", "globs", "tools"})
_CLAUDE_PERMISSION_MODES = frozenset(
    {"default", "acceptEdits", "auto", "dontAsk", "bypassPermissions", "plan", "manual"}
)
_CLAUDE_EFFORTS = frozenset({"low", "medium", "high", "xhigh", "max"})
_CLAUDE_MEMORIES = frozenset({"user", "project", "local"})
_CLAUDE_ISOLATIONS = frozenset({"worktree"})
_ANTIGRAVITY_MODELS = frozenset({"flash", "flash_lite", "pro"})
_CLAUDE_MODELS = frozenset({"sonnet", "opus", "haiku"})


def _reject_frontmatter_keys(parsed: ParsedMarkdown, forbidden: frozenset[str], label: str) -> None:
    present = sorted((set(parsed.fields) | set(parsed.raw_blocks)) & forbidden)
    if present:
        raise MirrorValidationError(f"Forbidden/typo frontmatter key(s) in {label}: {', '.join(present)}")


def _expected_agent_name_from_key(key: str) -> str:
    parts = Path(key).parts
    if len(parts) == 3 and parts[2] == "agent.md":
        return parts[1]
    if len(parts) == 2 and parts[1].endswith(".md"):
        return Path(parts[1]).stem
    return ""


def _parse_agents_rule(agents_text: str) -> Tuple[str, List[str], str, ParsedMarkdown]:
    parsed = parse_markdown(agents_text)
    if not parsed.has_frontmatter:
        raise MirrorValidationError("Antigravity rule missing YAML frontmatter")
    _reject_frontmatter_keys(parsed, _TYPO_FRONTMATTER_KEYS | {"paths"}, ".agents/ rule")
    _ensure_no_unparsed_core_keys(parsed, ("trigger", "globs", "description"))
    trigger_val = parsed.fields.get("trigger")
    if not isinstance(trigger_val, str) or trigger_val not in ("always_on", "glob"):
        raise MirrorValidationError(
            f"Unsupported rule trigger {trigger_val!r}; only 'always_on' and 'glob' are allowed"
        )
    if trigger_val == "glob":
        raw_globs = parsed.fields.get("globs")
        if raw_globs is None:
            raise MirrorValidationError("Rule with trigger 'glob' must define non-empty 'globs'")
        globs = _split_glob_list(raw_globs)
        if not globs:
            raise MirrorValidationError("Rule with trigger 'glob' must define non-empty 'globs'")
    else:
        if "globs" in parsed.fields or "globs" in parsed.raw_blocks:
            raise MirrorValidationError("Rule with trigger 'always_on' must not define 'globs'")
        globs = []
    desc_val = parsed.fields.get("description")
    if "description" in parsed.fields and not isinstance(desc_val, str):
        raise MirrorValidationError("Antigravity rule 'description' must be a scalar string")
    desc = desc_val if isinstance(desc_val, str) else ""
    return trigger_val, globs, desc, parsed


def _parse_claude_rule(claude_text: str) -> Tuple[str, List[str], ParsedMarkdown]:
    parsed = parse_markdown(claude_text)
    _reject_frontmatter_keys(parsed, _TYPO_FRONTMATTER_KEYS | {"trigger", "globs"}, ".claude/ rule")
    _ensure_no_unparsed_core_keys(parsed, ("paths",))
    if parsed.has_frontmatter and "paths" in parsed.fields:
        raw_paths = parsed.fields["paths"]
        paths = _split_glob_list(raw_paths)
        if not paths:
            raise MirrorValidationError("Claude rule 'paths' must not be empty")
        return "glob", paths, parsed
    return "always_on", [], parsed


def _derive_rule_description(body: str, fallback_name: str) -> str:
    for line in body.splitlines():
        s = line.strip()
        if s.startswith("# "):
            return s[2:].strip()
    return fallback_name or "Workspace rule"


def rule_render_body(body: str) -> str:
    """Separate rule frontmatter from the body with the single blank line every store uses."""
    return "\n" + body.lstrip("\n")


def resolve_rule_description(
    fields: Dict[str, str], existing_fields: Dict[str, str], body: str, fallback_name: str
) -> str:
    """Prefer the source description, keep the destination's curated one, else derive a title."""
    return (
        fields.get("description")
        or existing_fields.get("description")
        or _derive_rule_description(body, fallback_name)
    )


def transform_rule_to_claude(agents_text: str, existing_claude_text: Optional[str] = None) -> str:
    """Convert an Antigravity rule (always_on or glob) into a Claude Code rule."""
    trigger_val, globs, _, parsed = _parse_agents_rule(agents_text)
    existing_parsed = parse_markdown(existing_claude_text) if existing_claude_text else None
    target_eol = existing_parsed.eol if existing_parsed else parsed.eol
    translated_body = translate_body_tools(parsed.body, to_claude=True)

    if trigger_val == "always_on":
        clean_body = translated_body.lstrip("\n")
        return clean_body.replace("\n", target_eol)

    clean_body = "\n" + translated_body.lstrip("\n")
    return render_markdown([("paths", globs)], {}, clean_body, target_eol)


def transform_rule_to_agents(
    claude_text: str,
    existing_agents_text: Optional[str] = None,
    fallback_name: str = "",
) -> str:
    """Convert a Claude Code rule back into an Antigravity rule, preserving description."""
    trigger_val, paths, parsed = _parse_claude_rule(claude_text)
    existing_parsed = parse_markdown(existing_agents_text) if existing_agents_text else None
    if existing_parsed:
        _ensure_no_unparsed_core_keys(existing_parsed, ("description",))
    target_eol = existing_parsed.eol if existing_parsed else parsed.eol

    existing_desc = (
        existing_parsed.fields.get("description")
        if existing_parsed and isinstance(existing_parsed.fields.get("description"), str)
        else None
    )
    desc = existing_desc if existing_desc is not None else _derive_rule_description(parsed.body, fallback_name)

    agents_body = "\n" + translate_body_tools(parsed.body, to_claude=False).lstrip("\n")
    fields: List[Tuple[str, str | List[str] | None]] = [("trigger", trigger_val)]
    if trigger_val == "glob":
        fields.append(("globs", ", ".join(paths)))
    fields.append(("description", desc))
    return render_markdown(fields, {}, agents_body, target_eol)


def extract_canonical_rule(text: str, side: str) -> Tuple[str, Tuple[str, ...], str]:
    """Return canonical (trigger, paths_tuple, antigravity_body) for --check equivalence."""
    if side == "agents":
        trigger_val, globs, _, parsed = _parse_agents_rule(text)
        body_norm = parsed.body.strip("\n") + "\n"
        return trigger_val, tuple(globs), body_norm
    if side == "claude":
        trigger_val, paths, parsed = _parse_claude_rule(text)
        body_norm = translate_body_tools(parsed.body, to_claude=False).strip("\n") + "\n"
        return trigger_val, tuple(paths), body_norm
    raise ValueError(f"Unknown side: {side!r}")


_DISALLOWED_IN_AGENTS_TOOLS = frozenset(
    {
        *REVERSE_TOOL_MAP.keys(),
        "Skill",
        "Glob",
        "Grep",
        "PowerShell",
        "LSP",
        "CronCreate",
        "CronDelete",
        "CronList",
        "TaskCreate",
        "TaskGet",
        "TaskList",
        "TaskUpdate",
        "TaskStop",
        "ListAgents",
        "NotebookEdit",
        "Monitor",
        "ToolSearch",
        "ExitPlanMode",
        "EnterPlanMode",
        "TodoWrite",
        "EndConversation",
        "SubagentHandback",
        # Antigravity IDE / SDK layer tools not valid on App/CLI subagents
        "grep_search",
        "find_by_name",
        "view_file",
        "create_file",
        "write_to_file",
        "replace_file_content",
        "multi_replace_file_content",
        "view_file_outline",
        "list_directory",
        "search_directory",
        "find_file",
        "notify_user",
        "start_subagent",
    }
)

_DISALLOWED_IN_CLAUDE_TOOLS = frozenset(
    {
        *FORWARD_TOOL_MAP.keys(),
        "list_plugin_accounts",
        "manage_task",
        "schedule",
        "search_marketplace",
        "define_subagent",
        "manage_subagents",
        "call_mcp_tool",
        "generate_image",
        "browser_subagent",
        "run_workflow",
        "grep_search",
        "find_by_name",
        "view_file",
        "create_file",
        "write_to_file",
        "replace_file_content",
        "multi_replace_file_content",
        "view_file_outline",
        "list_directory",
        "search_directory",
        "find_file",
        "notify_user",
        "start_subagent",
    }
)

_AGENTS_PINNED_KEYS = ("version", "tags", "mainAgent", "subagent", "model")
_CLAUDE_PINNED_KEYS = (
    "model",
    "effort",
    "permissionMode",
    "maxTurns",
    "disallowedTools",
    "skills",
    "memory",
    "background",
    "isolation",
)


def _parse_agent_tools(parsed: ParsedMarkdown, side: str) -> Optional[List[str]]:
    _ensure_no_unparsed_core_keys(parsed, ("tools",))
    if "tools" not in parsed.fields:
        return None
    raw_tools = parsed.fields["tools"]
    if isinstance(raw_tools, list):
        tools = [t.strip() for t in raw_tools if t.strip()]
    else:
        tools = [t.strip() for t in raw_tools.split(",") if t.strip()]
    if not tools:
        raise MirrorValidationError(f"Agent on {side!r} must not declare an empty 'tools: []' list")

    for tool in tools:
        if side == "agents":
            if (
                tool in _DISALLOWED_IN_AGENTS_TOOLS
                or tool.startswith("mcp__")
                or (tool.startswith("Agent(") and tool.endswith(")"))
            ):
                raise MirrorValidationError(
                    f"Tool {tool!r} is not valid in .agents/ App/CLI subagent allowlists"
                )
        elif side == "claude":
            if tool in _DISALLOWED_IN_CLAUDE_TOOLS:
                raise MirrorValidationError(
                    f"Tool {tool!r} is not valid in .claude/ subagent allowlists"
                )
    return tools


def _validate_bool_field(parsed: ParsedMarkdown, key: str, side: str) -> None:
    if key in parsed.raw_blocks:
        raise MirrorValidationError(f"Agent '{key}' on {side!r} must be a true/false scalar")
    if key in parsed.fields:
        bval = parsed.fields[key]
        if not isinstance(bval, str) or bval.strip().lower() not in ("true", "false"):
            raise MirrorValidationError(
                f"Agent '{key}' on {side!r} must be true/false, got {bval!r}"
            )


def _validate_model_field(
    parsed: ParsedMarkdown,
    side: str,
    disallowed_exact: frozenset[str],
    disallowed_prefix: str,
    platform_label: str,
) -> None:
    if "model" in parsed.raw_blocks:
        raise MirrorValidationError(f"Agent 'model' on {side!r} must be a non-empty scalar string")
    if "model" not in parsed.fields:
        return
    mval = parsed.fields["model"]
    if not isinstance(mval, str) or not mval.strip():
        raise MirrorValidationError(f"Agent 'model' on {side!r} must be a non-empty scalar string")
    ml = mval.strip().lower()
    if ml in disallowed_exact or ml.startswith(disallowed_prefix):
        raise MirrorValidationError(
            f"{platform_label} model {mval!r} is not valid in {side!r} agent frontmatter"
        )


def _validate_agent_fields(
    parsed: ParsedMarkdown,
    side: str,
    expected_name: Optional[str] = None,
) -> Tuple[str, str]:
    if not parsed.has_frontmatter:
        raise MirrorValidationError(f"Agent on {side!r} missing YAML frontmatter")
    _reject_frontmatter_keys(parsed, _TYPO_FRONTMATTER_KEYS, f"agent on {side!r}")
    _ensure_no_unparsed_core_keys(parsed, ("name", "description", "tools"))
    name = parsed.fields.get("name")
    desc = parsed.fields.get("description")
    if not isinstance(name, str) or not name.strip():
        raise MirrorValidationError(f"Agent on {side!r} missing required 'name'")
    clean_name = name.strip()
    if not _VALID_SLUG_RE.fullmatch(clean_name) or len(clean_name) > 64:
        raise MirrorValidationError(
            f"Agent name {clean_name!r} on {side!r} must be lowercase kebab-case (<= 64 chars)"
        )
    if expected_name and clean_name != expected_name:
        raise MirrorValidationError(
            f"Agent name {clean_name!r} on {side!r} does not match expected path identifier {expected_name!r}"
        )
    if not isinstance(desc, str) or not desc.strip():
        raise MirrorValidationError(f"Agent on {side!r} missing required 'description'")

    if side == "agents":
        for bool_key in ("mainAgent", "subagent"):
            _validate_bool_field(parsed, bool_key, side)
        _validate_model_field(parsed, side, _CLAUDE_MODELS, "claude-", "Claude")
    elif side == "claude":
        enum_checks = (
            ("permissionMode", _CLAUDE_PERMISSION_MODES),
            ("effort", _CLAUDE_EFFORTS),
            ("memory", _CLAUDE_MEMORIES),
            ("isolation", _CLAUDE_ISOLATIONS),
        )
        for key, allowed in enum_checks:
            if key in parsed.raw_blocks:
                raise MirrorValidationError(f"Agent '{key}' on 'claude' must be a scalar")
            if key in parsed.fields:
                val = parsed.fields[key]
                if not isinstance(val, str) or val.strip() not in allowed:
                    raise MirrorValidationError(
                        f"Invalid '{key}' value {val!r} on .claude/ agent; allowed: {sorted(allowed)}"
                    )
        if "maxTurns" in parsed.raw_blocks:
            raise MirrorValidationError("Agent 'maxTurns' on 'claude' must be a positive integer")
        if "maxTurns" in parsed.fields:
            turns = parsed.fields["maxTurns"]
            if not isinstance(turns, str) or not re.fullmatch(r"[1-9]\d*", turns.strip()):
                raise MirrorValidationError(
                    f"Invalid 'maxTurns' value {turns!r} on .claude/ agent; expected positive integer"
                )
        _validate_bool_field(parsed, "background", side)
        _validate_model_field(parsed, side, _ANTIGRAVITY_MODELS, "gemini-", "Antigravity")

    return clean_name, desc


def _require_agent_identity(parsed: ParsedMarkdown, side: str) -> Tuple[str, str]:
    return _validate_agent_fields(parsed, side)


def _validate_skill_frontmatter(skill_dir_name: str, text: str, label: str) -> None:
    parsed = parse_markdown(text)
    if not parsed.has_frontmatter:
        raise MirrorValidationError(f"Skill {label} missing YAML frontmatter")
    _reject_frontmatter_keys(parsed, _SKILL_FORBIDDEN_KEYS, f"skill {label}")
    _ensure_no_unparsed_core_keys(parsed, ("name", "description"))
    name = parsed.fields.get("name")
    desc = parsed.fields.get("description")
    if not isinstance(name, str) or not name.strip():
        raise MirrorValidationError(f"Skill {label} missing required 'name'")
    clean_name = name.strip()
    if not _VALID_SLUG_RE.fullmatch(clean_name) or len(clean_name) > 64:
        raise MirrorValidationError(
            f"Skill name {clean_name!r} in {label} must be lowercase kebab-case (<= 64 chars)"
        )
    if clean_name != skill_dir_name:
        raise MirrorValidationError(
            f"Skill name {clean_name!r} in {label} does not match directory {skill_dir_name!r}"
        )
    if not isinstance(desc, str) or not desc.strip():
        raise MirrorValidationError(f"Skill {label} missing required 'description'")


def _merge_tools_preserving_order(
    existing_target_tools: Optional[List[str]],
    new_mapped_tools: List[str],
    is_mapped_fn,
    default_pinned: Optional[List[str]] = None,
) -> List[str]:
    if existing_target_tools is None:
        merged = list(new_mapped_tools)
        for extra in default_pinned or ():
            if extra not in merged:
                merged.append(extra)
        return merged

    new_mapped_set = set(new_mapped_tools)
    merged: List[str] = []
    seen = set()
    for tool in existing_target_tools:
        if is_mapped_fn(tool):
            if tool in new_mapped_set and tool not in seen:
                merged.append(tool)
                seen.add(tool)
        elif tool not in seen:
            merged.append(tool)
            seen.add(tool)
    for tool in new_mapped_tools:
        if tool not in seen:
            merged.append(tool)
            seen.add(tool)
    return merged


def transform_agent_to_claude(
    agents_text: str,
    existing_claude_text: Optional[str] = None,
) -> str:
    """Convert an Antigravity agent to a Claude Code agent, preserving Claude-pinned fields."""
    parsed_a = parse_markdown(agents_text)
    name, desc = _require_agent_identity(parsed_a, "agents")
    agents_tools = _parse_agent_tools(parsed_a, "agents")

    existing_c = parse_markdown(existing_claude_text) if existing_claude_text else None
    existing_c_tools = _parse_agent_tools(existing_c, "claude") if existing_c else None

    if agents_tools is None and existing_c_tools is not None:
        raise MirrorValidationError(
            "Cannot delete 'tools:' on .agents/ while .claude/ still declares 'tools:'"
        )

    target_eol = existing_c.eol if existing_c else parsed_a.eol
    claude_tools: Optional[List[str]] = None
    if agents_tools is not None:
        mapped_c = [FORWARD_TOOL_MAP[t] for t in agents_tools if t in FORWARD_TOOL_MAP]
        seed = ["Skill", "Glob", "Grep"] if ("Read" in mapped_c or "Bash" in mapped_c) else []
        claude_tools = _merge_tools_preserving_order(
            existing_c_tools,
            mapped_c,
            lambda t: t in REVERSE_TOOL_MAP,
            default_pinned=seed if existing_c_tools is None else None,
        )
        if not claude_tools:
            raise MirrorValidationError(
                "Forward transform produced empty 'tools: []' on .claude/ (would spawn with zero tools)"
            )

    field_items: List[Tuple[str, str | List[str] | None]] = [
        ("name", name),
        ("description", desc),
    ]
    if existing_c:
        for key in _CLAUDE_PINNED_KEYS:
            if key in existing_c.fields:
                field_items.append((key, existing_c.fields[key]))
        for key, val in existing_c.fields.items():
            if key not in {"name", "description", "tools", *_CLAUDE_PINNED_KEYS}:
                field_items.append((key, val))
    if claude_tools is not None:
        field_items.append(("tools", claude_tools))

    raw_blocks = dict(existing_c.raw_blocks) if existing_c else {}
    raw_inline = dict(existing_c.raw_inline) if existing_c else {}
    claude_body = translate_body_tools(parsed_a.body, to_claude=True)
    return render_markdown(field_items, raw_blocks, claude_body, target_eol, raw_inline=raw_inline)


def transform_agent_to_agents(
    claude_text: str,
    existing_agents_text: Optional[str] = None,
) -> str:
    """Convert a Claude Code agent to an Antigravity agent, preserving Antigravity-pinned fields."""
    parsed_c = parse_markdown(claude_text)
    name, desc = _require_agent_identity(parsed_c, "claude")
    claude_tools = _parse_agent_tools(parsed_c, "claude")

    existing_a = parse_markdown(existing_agents_text) if existing_agents_text else None
    existing_a_tools = _parse_agent_tools(existing_a, "agents") if existing_a else None

    if claude_tools is None and existing_a_tools is not None:
        raise MirrorValidationError(
            "Cannot delete 'tools:' on .claude/ while .agents/ still declares 'tools:'"
        )

    target_eol = existing_a.eol if existing_a else parsed_c.eol
    agents_tools: Optional[List[str]] = None
    if claude_tools is not None:
        mapped_a = [REVERSE_TOOL_MAP[t] for t in claude_tools if t in REVERSE_TOOL_MAP]
        agents_tools = _merge_tools_preserving_order(
            existing_a_tools,
            mapped_a,
            lambda t: t in FORWARD_TOOL_MAP,
        )
        if not agents_tools:
            raise MirrorValidationError(
                "Reverse transform produced empty 'tools: []' on .agents/"
            )

    field_items: List[Tuple[str, str | List[str] | None]] = [
        ("name", name),
        ("description", desc),
    ]
    if existing_a:
        for key in _AGENTS_PINNED_KEYS:
            if key in existing_a.fields:
                field_items.append((key, existing_a.fields[key]))
        for key, val in existing_a.fields.items():
            if key not in {"name", "description", "tools", *_AGENTS_PINNED_KEYS}:
                field_items.append((key, val))
    else:
        field_items.append(("version", "1.0.0"))
    if agents_tools is not None:
        field_items.append(("tools", agents_tools))

    raw_blocks = dict(existing_a.raw_blocks) if existing_a else {}
    raw_inline = dict(existing_a.raw_inline) if existing_a else {}
    agents_body = translate_body_tools(parsed_c.body, to_claude=False)
    return render_markdown(field_items, raw_blocks, agents_body, target_eol, raw_inline=raw_inline)


def extract_shared_agent_canonical(
    text: str,
    side: str,
) -> Tuple[str, str, Optional[Tuple[str, ...]], str]:
    """Return canonical (name, description, sorted_mapped_tools_or_None, antigravity_body)."""
    parsed = parse_markdown(text)
    name, desc = _require_agent_identity(parsed, side)
    tools = _parse_agent_tools(parsed, side)

    if side == "agents":
        mapped = tuple(sorted({t for t in tools if t in FORWARD_TOOL_MAP})) if tools is not None else None
        body_norm = parsed.body.strip("\n") + "\n"
        return name, desc, mapped, body_norm
    if side == "claude":
        mapped = (
            tuple(sorted({REVERSE_TOOL_MAP[t] for t in tools if t in REVERSE_TOOL_MAP}))
            if tools is not None
            else None
        )
        body_norm = translate_body_tools(parsed.body, to_claude=False).strip("\n") + "\n"
        return name, desc, mapped, body_norm
    raise ValueError(f"Unknown side: {side!r}")


IGNORED_NAMES = frozenset(
    {
        "__pycache__",
        ".pytest_cache",
        ".DS_Store",
        "Thumbs.db",
        "desktop.ini",
    }
)
IGNORED_SUFFIXES = (".pyc", ".pyo")

DEFAULT_MANIFEST_FILENAME = ".claude-mirror-manifest.json"


def _has_harness_dirs(candidate: Path) -> bool:
    return (candidate / ".agents").is_dir() or (candidate / ".claude").is_dir()


def _resolve_repo_root(explicit_root: Optional[Path] = None) -> Path:
    """Resolve repository root cleanly via explicit --root or cwd ancestors (excluding user home)."""
    if explicit_root is not None:
        resolved = explicit_root.expanduser().resolve()
        if not _has_harness_dirs(resolved):
            raise MirrorValidationError(
                f"Repository root {resolved} must contain '.agents/' or '.claude/'"
            )
        return resolved

    try:
        user_home: Optional[Path] = Path.home().resolve()
    except RuntimeError:
        user_home = None

    cwd = Path.cwd().resolve()
    for candidate in (cwd, *cwd.parents):
        if user_home is not None and candidate == user_home:
            continue
        if _has_harness_dirs(candidate):
            return candidate

    raise MirrorValidationError(
        "Could not locate a workspace root containing '.agents/' or '.claude/'; pass --root PATH"
    )


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _is_ignored(path: Path, root: Path) -> bool:
    rel_parts = path.relative_to(root).parts
    if any(part in IGNORED_NAMES for part in rel_parts):
        return True
    return path.name.endswith(IGNORED_SUFFIXES)


def _validate_rel_scope(kind: str, rel_parts: Tuple[str, ...], side_dir: Path) -> None:
    if kind == "agents":
        valid = (len(rel_parts) == 1 and rel_parts[0].endswith(".md")) or (
            len(rel_parts) == 2 and rel_parts[1] == "agent.md"
        )
        if not valid:
            raise MirrorValidationError(
                f"Unexpected file in {side_dir / 'agents'}: {'/'.join(rel_parts)} "
                "(only <name>/agent.md or top-level <name>.md allowed)"
            )
    elif kind == "rules":
        if not rel_parts[-1].endswith(".md"):
            raise MirrorValidationError(
                f"Unexpected non-Markdown file in {side_dir / 'rules'}: {'/'.join(rel_parts)}"
            )


def _scan_side(side_dir: Path) -> Dict[str, Tuple[Path, bytes]]:
    """Return canonical_key -> (abs_path, raw_bytes) across agents, rules, skills."""
    result: Dict[str, Tuple[Path, bytes]] = {}
    if not side_dir.exists():
        return result

    for kind in ("agents", "rules", "skills"):
        sub_dir = side_dir / kind
        if not sub_dir.exists():
            continue
        for file_path in sorted(sub_dir.rglob("*")):
            if not file_path.is_file() or _is_ignored(file_path, sub_dir):
                continue
            rel = file_path.relative_to(sub_dir)
            _validate_rel_scope(kind, rel.parts, side_dir)
            key = f"{kind}/{rel.as_posix()}"
            result[key] = (file_path, file_path.read_bytes())
    return result


def _canonical_paths(repo_root: Path, key: str) -> Tuple[Path, Path]:
    rel = Path(key)
    return repo_root / ".agents" / rel, repo_root / ".claude" / rel


def _decode_utf8(raw: bytes, label: str) -> str:
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise MirrorValidationError(f"Invalid UTF-8 encoding in {label}: {exc}") from exc


def _transform_forward_bytes(key: str, agents_bytes: bytes, existing_claude: Optional[bytes]) -> bytes:
    kind = key.split("/", 1)[0]
    if kind == "skills":
        return agents_bytes
    agents_text = _decode_utf8(agents_bytes, f".agents/{key}")
    existing_text = _decode_utf8(existing_claude, f".claude/{key}") if existing_claude is not None else None
    if kind == "rules":
        return transform_rule_to_claude(agents_text, existing_text).encode("utf-8")
    if kind == "agents":
        return transform_agent_to_claude(agents_text, existing_text).encode("utf-8")
    raise MirrorValidationError(f"Unsupported mirror category in key {key!r}")


def _transform_reverse_bytes(key: str, claude_bytes: bytes, existing_agents: Optional[bytes]) -> bytes:
    kind = key.split("/", 1)[0]
    if kind == "skills":
        return claude_bytes
    claude_text = _decode_utf8(claude_bytes, f".claude/{key}")
    existing_text = _decode_utf8(existing_agents, f".agents/{key}") if existing_agents is not None else None
    if kind == "rules":
        fallback = Path(key).stem.removesuffix(".rule")
        return transform_rule_to_agents(claude_text, existing_text, fallback_name=fallback).encode("utf-8")
    if kind == "agents":
        return transform_agent_to_agents(claude_text, existing_text).encode("utf-8")
    raise MirrorValidationError(f"Unsupported mirror category in key {key!r}")


def _canonical_equal(key: str, agents_bytes: bytes, claude_bytes: bytes) -> bool:
    kind = key.split("/", 1)[0]
    if kind == "skills":
        return agents_bytes == claude_bytes
    agents_text = _decode_utf8(agents_bytes, f".agents/{key}")
    claude_text = _decode_utf8(claude_bytes, f".claude/{key}")
    if kind == "rules":
        return extract_canonical_rule(agents_text, "agents") == extract_canonical_rule(
            claude_text, "claude"
        )
    if kind == "agents":
        return extract_shared_agent_canonical(agents_text, "agents") == extract_shared_agent_canonical(
            claude_text, "claude"
        )
    raise MirrorValidationError(f"Unsupported mirror category in key {key!r}")


def _prune_empty_dirs(file_path: Path, stop_root: Path) -> None:
    cur = file_path.parent
    while cur != stop_root and cur.is_relative_to(stop_root):
        try:
            cur.rmdir()
        except OSError:
            break
        cur = cur.parent


def _load_manifest(manifest_path: Path) -> Dict[str, Dict[str, str]]:
    if not manifest_path.exists():
        return {}
    try:
        raw_text = manifest_path.read_text(encoding="utf-8")
        data = json.loads(raw_text)
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise MirrorValidationError(f"Corrupt manifest at {manifest_path}: {exc}") from exc
    if (
        not isinstance(data, dict)
        or data.get("version") != 1
        or not isinstance(data.get("entries"), dict)
        or not all(isinstance(k, str) and isinstance(v, dict) for k, v in data["entries"].items())
    ):
        raise MirrorValidationError(f"Invalid manifest schema in {manifest_path}")
    return data["entries"]


def _save_manifest(manifest_path: Path, entries: Dict[str, Dict[str, str]]) -> None:
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    payload = {"version": 1, "entries": dict(sorted(entries.items()))}
    manifest_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def _build_entry(key: str, agents_bytes: bytes, claude_bytes: bytes) -> Dict[str, str]:
    return {
        "agents_path": f".agents/{key}",
        "claude_path": f".claude/{key}",
        "agents_sha256": _sha256_bytes(agents_bytes),
        "claude_sha256": _sha256_bytes(claude_bytes),
    }


def _check_mirror(
    manifest_path: Path,
    agents_files: Dict[str, Tuple[Path, bytes]],
    claude_files: Dict[str, Tuple[Path, bytes]],
    manifest_entries: Dict[str, Dict[str, str]],
) -> int:
    if not manifest_path.exists():
        print(f"ERROR: Missing manifest at {manifest_path}", file=sys.stderr)
        return 1
    errors: List[str] = []
    all_keys = sorted(set(agents_files) | set(claude_files) | set(manifest_entries))
    for key in all_keys:
        a_item = agents_files.get(key)
        c_item = claude_files.get(key)
        m_item = manifest_entries.get(key)
        if a_item is None or c_item is None or m_item is None:
            errors.append(
                f"Drift on {key}: agents={a_item is not None}, claude={c_item is not None}, manifest={m_item is not None}"
            )
            continue
        a_bytes, c_bytes = a_item[1], c_item[1]
        if _sha256_bytes(a_bytes) != m_item.get("agents_sha256"):
            errors.append(f"Hash mismatch on .agents/{key}")
        if _sha256_bytes(c_bytes) != m_item.get("claude_sha256"):
            errors.append(f"Hash mismatch on .claude/{key}")
        if not _canonical_equal(key, a_bytes, c_bytes):
            errors.append(f"Canonical parity mismatch on {key}")
    if errors:
        for err in errors[:25]:
            print(f"ERROR: {err}", file=sys.stderr)
        if len(errors) > 25:
            print(f"ERROR: ... and {len(errors) - 25} more issues", file=sys.stderr)
        return 1
    print(f"OK: {len(all_keys)} mirror entries verified cleanly.")
    return 0


def _plan_sync(
    repo_root: Path,
    mode: str,
    prefer: Optional[str],
    agents_files: Dict[str, Tuple[Path, bytes]],
    claude_files: Dict[str, Tuple[Path, bytes]],
    manifest_entries: Dict[str, Dict[str, str]],
) -> Tuple[List[Tuple[Path, bytes, Path]], List[Tuple[Path, Path]], Dict[str, Dict[str, str]], List[str]]:
    agents_root = repo_root / ".agents"
    claude_root = repo_root / ".claude"
    all_keys = sorted(set(agents_files) | set(claude_files) | set(manifest_entries))
    planned_writes: List[Tuple[Path, bytes, Path]] = []
    planned_deletes: List[Tuple[Path, Path]] = []
    new_manifest: Dict[str, Dict[str, str]] = {}
    conflicts: List[str] = []

    for key in all_keys:
        a_bytes = agents_files[key][1] if key in agents_files else None
        c_bytes = claude_files[key][1] if key in claude_files else None
        m_item = manifest_entries.get(key)
        ma = m_item.get("agents_sha256") if m_item else None
        mc = m_item.get("claude_sha256") if m_item else None
        a_path, c_path = _canonical_paths(repo_root, key)

        if mode == "to-claude":
            if a_bytes is None:
                if c_bytes is not None:
                    planned_deletes.append((c_path, claude_root))
                continue
            new_c = _transform_forward_bytes(key, a_bytes, c_bytes)
            if c_bytes != new_c:
                planned_writes.append((c_path, new_c, claude_root))
            new_manifest[key] = _build_entry(key, a_bytes, new_c)
            continue

        if mode == "from-claude":
            if c_bytes is None:
                if a_bytes is not None:
                    planned_deletes.append((a_path, agents_root))
                continue
            new_a = _transform_reverse_bytes(key, c_bytes, a_bytes)
            if a_bytes != new_a:
                planned_writes.append((a_path, new_a, agents_root))
            new_manifest[key] = _build_entry(key, new_a, c_bytes)
            continue

        a_hash = _sha256_bytes(a_bytes) if a_bytes is not None else None
        c_hash = _sha256_bytes(c_bytes) if c_bytes is not None else None
        a_changed = a_hash != ma
        c_changed = c_hash != mc

        if a_bytes is None and c_bytes is None:
            continue

        direction: Optional[str] = None
        if not a_changed and not c_changed and a_bytes is not None and c_bytes is not None:
            if _canonical_equal(key, a_bytes, c_bytes):
                new_manifest[key] = m_item  # type: ignore[assignment]
                continue
            if prefer in ("agents", "claude"):
                direction = "to-claude" if prefer == "agents" else "from-claude"
            else:
                conflicts.append(f"{key} (canonical parity broken despite unchanged hashes)")
                continue
        elif a_bytes is None and not c_changed:
            planned_deletes.append((c_path, claude_root))
            continue
        elif c_bytes is None and not a_changed:
            planned_deletes.append((a_path, agents_root))
            continue
        elif a_changed and not c_changed and a_bytes is not None:
            direction = "to-claude"
        elif c_changed and not a_changed and c_bytes is not None:
            direction = "from-claude"
        else:
            if (
                a_bytes is not None
                and c_bytes is not None
                and ma is None
                and mc is None
                and _canonical_equal(key, a_bytes, c_bytes)
            ):
                new_manifest[key] = _build_entry(key, a_bytes, c_bytes)
                continue
            if prefer == "agents":
                direction = "to-claude" if a_bytes is not None else "delete-claude"
            elif prefer == "claude":
                direction = "from-claude" if c_bytes is not None else "delete-agents"
            else:
                conflicts.append(key)
                continue

        if direction == "to-claude":
            assert a_bytes is not None
            new_c = _transform_forward_bytes(key, a_bytes, c_bytes)
            if c_bytes != new_c:
                planned_writes.append((c_path, new_c, claude_root))
            new_manifest[key] = _build_entry(key, a_bytes, new_c)
        elif direction == "from-claude":
            assert c_bytes is not None
            new_a = _transform_reverse_bytes(key, c_bytes, a_bytes)
            if a_bytes != new_a:
                planned_writes.append((a_path, new_a, agents_root))
            new_manifest[key] = _build_entry(key, new_a, c_bytes)
        elif direction == "delete-claude":
            if c_bytes is not None:
                planned_deletes.append((c_path, claude_root))
        elif direction == "delete-agents":
            if a_bytes is not None:
                planned_deletes.append((a_path, agents_root))

    return planned_writes, planned_deletes, new_manifest, conflicts


def _apply_sync(
    manifest_path: Path,
    planned_writes: List[Tuple[Path, bytes, Path]],
    planned_deletes: List[Tuple[Path, Path]],
    new_manifest: Dict[str, Dict[str, str]],
) -> None:
    for target_path, data, _ in planned_writes:
        target_path.parent.mkdir(parents=True, exist_ok=True)
        target_path.write_bytes(data)

    for del_path, stop_root in planned_deletes:
        if del_path.exists():
            del_path.unlink()
            _prune_empty_dirs(del_path, stop_root)

    _save_manifest(manifest_path, new_manifest)


def _validate_side_files(
    files: Dict[str, Tuple[Path, bytes]],
    side: str,
    include_skills: bool = False,
) -> Tuple[List[str], int]:
    """Validate frontmatter schemas across scanned files; return (errors, checked_count)."""
    errors: List[str] = []
    checked = 0
    prefix = ".agents" if side == "agents" else ".claude"
    for key, (_, raw_bytes) in sorted(files.items()):
        kind = key.split("/", 1)[0]
        label = f"{prefix}/{key}"
        try:
            if kind == "agents":
                checked += 1
                text = _decode_utf8(raw_bytes, label)
                parsed = parse_markdown(text)
                expected_name = _expected_agent_name_from_key(key)
                _validate_agent_fields(parsed, side, expected_name=expected_name)
                _parse_agent_tools(parsed, side)
            elif kind == "rules":
                checked += 1
                text = _decode_utf8(raw_bytes, label)
                if side == "agents":
                    _parse_agents_rule(text)
                else:
                    _parse_claude_rule(text)
            elif include_skills and kind == "skills":
                parts = Path(key).parts
                if len(parts) == 3 and parts[2] == "SKILL.md":
                    checked += 1
                    text = _decode_utf8(raw_bytes, label)
                    _validate_skill_frontmatter(parts[1], text, label)
        except MirrorValidationError as exc:
            errors.append(f"{label}: {exc}")
    return errors, checked


def validate_workspace(repo_root: Path) -> int:
    """Validate .agents/ and .claude/ frontmatter schemas without modifying files."""
    agents_files = _scan_side(repo_root / ".agents")
    claude_files = _scan_side(repo_root / ".claude")
    a_errors, a_count = _validate_side_files(agents_files, "agents", include_skills=True)
    c_errors, c_count = _validate_side_files(claude_files, "claude", include_skills=True)
    errors = a_errors + c_errors
    total = a_count + c_count
    if errors:
        for err in errors[:25]:
            print(f"ERROR: {err}", file=sys.stderr)
        if len(errors) > 25:
            print(f"ERROR: ... and {len(errors) - 25} more validation errors", file=sys.stderr)
        return 1
    print(f"VALID: {total} frontmatter files verified across .agents/ and .claude/.")
    return 0


def sync_mirror(
    repo_root: Path,
    mode: str = "sync",
    prefer: Optional[str] = None,
    manifest_path: Optional[Path] = None,
) -> int:
    """Execute validate/sync/to-claude/from-claude/check between .agents/ and .claude/."""
    if mode not in ("validate", "sync", "to-claude", "from-claude", "check"):
        raise MirrorValidationError(f"Unsupported sync mode {mode!r}")
    if mode == "validate":
        return validate_workspace(repo_root)

    agents_files = _scan_side(repo_root / ".agents")
    claude_files = _scan_side(repo_root / ".claude")

    preflight_errors: List[str] = []
    if mode in ("sync", "check", "to-claude"):
        errs, _ = _validate_side_files(agents_files, "agents", include_skills=False)
        preflight_errors.extend(errs)
    if mode in ("sync", "check", "from-claude"):
        errs, _ = _validate_side_files(claude_files, "claude", include_skills=False)
        preflight_errors.extend(errs)
    if preflight_errors:
        raise MirrorValidationError(preflight_errors[0])

    resolved_manifest = (
        manifest_path.expanduser().resolve()
        if manifest_path is not None
        else repo_root / DEFAULT_MANIFEST_FILENAME
    )
    manifest_entries = {} if mode in ("to-claude", "from-claude") else _load_manifest(resolved_manifest)

    if mode == "check":
        return _check_mirror(resolved_manifest, agents_files, claude_files, manifest_entries)

    planned_writes, planned_deletes, new_manifest, conflicts = _plan_sync(
        repo_root, mode, prefer, agents_files, claude_files, manifest_entries
    )
    if conflicts:
        for key in conflicts:
            print(f"CONFLICT: {key} (re-run with --prefer agents or --prefer claude)", file=sys.stderr)
        return 1

    _apply_sync(resolved_manifest, planned_writes, planned_deletes, new_manifest)
    print(
        f"Synced ({mode}): {len(planned_writes)} written, "
        f"{len(planned_deletes)} deleted, {len(new_manifest)} total tracked."
    )
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    """CLI entrypoint for .agents/ <-> .claude/ mirror synchronization and validation."""
    parser = argparse.ArgumentParser(
        description="Two-way mirror synchronization and frontmatter validation between .agents/ and .claude/"
    )
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--sync", action="store_true", help="Two-way manifest-driven sync (default)")
    group.add_argument("--to-claude", action="store_true", help="Force one-way sync .agents/ -> .claude/")
    group.add_argument("--from-claude", action="store_true", help="Force one-way sync .claude/ -> .agents/")
    group.add_argument("--check", action="store_true", help="Verify manifest and canonical parity read-only")
    group.add_argument("--validate", action="store_true", help="Validate frontmatter schemas across .agents/ and .claude/")
    parser.add_argument(
        "--prefer",
        choices=("agents", "claude"),
        default=None,
        help="Resolve two-way conflicts during --sync in favor of one side",
    )
    parser.add_argument(
        "--root",
        type=Path,
        default=None,
        help="Repository root containing .agents/ and .claude/ (auto-discovered if omitted)",
    )
    parser.add_argument(
        "--manifest",
        type=Path,
        default=None,
        help=f"Manifest JSON path (default: <root>/{DEFAULT_MANIFEST_FILENAME})",
    )
    args = parser.parse_args(argv)

    if args.validate:
        mode = "validate"
    elif args.check:
        mode = "check"
    elif args.to_claude:
        mode = "to-claude"
    elif args.from_claude:
        mode = "from-claude"
    else:
        mode = "sync"

    if args.prefer is not None and mode != "sync":
        parser.error("--prefer can only be used with --sync")

    try:
        repo_root = _resolve_repo_root(args.root)
        return sync_mirror(repo_root, mode=mode, prefer=args.prefer, manifest_path=args.manifest)
    except MirrorValidationError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
