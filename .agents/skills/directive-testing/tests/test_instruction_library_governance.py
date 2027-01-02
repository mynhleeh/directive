"""Permanent governance checks for the Directive instruction library and runtime wiring.

Enforces three-tier isolation (0 cross-references, generalization, no unintended
hardcoded paths/URLs inside rules/ and skills/owned/; self-isolated bundles/
with zero back-links), internal skill link integrity, and runtime opencode.jsonc wiring.
"""

from __future__ import annotations

import importlib.util
import json
import os
from pathlib import Path
import re
import sys
from typing import Dict, Iterable, List, Optional, Set, Tuple

import pytest

from skills.scripts.generate_skill_index import parse_domain, parse_frontmatter
from skills.scripts.skills_sync_lib.sources import load_sources

REPO_ROOT = Path(__file__).resolve().parents[4]
_CHECK_MD_PATH = REPO_ROOT / ".agents" / "skills" / "md-audit-rewrite" / "scripts" / "check_md.py"
_CHECK_MD_SPEC = importlib.util.spec_from_file_location("directive_check_md", _CHECK_MD_PATH)
assert _CHECK_MD_SPEC is not None and _CHECK_MD_SPEC.loader is not None
_CHECK_MD_MOD = importlib.util.module_from_spec(_CHECK_MD_SPEC)
sys.modules["directive_check_md"] = _CHECK_MD_MOD
_CHECK_MD_SPEC.loader.exec_module(_CHECK_MD_MOD)
scan_inline_spans = _CHECK_MD_MOD.scan_inline_spans
RULES_DIR = REPO_ROOT / "rules"
SKILLS_OWNED = REPO_ROOT / "skills" / "owned"
RUNTIME_RULES_DIR = REPO_ROOT / ".agents" / "rules"
OPENCODE_CONFIG = REPO_ROOT / "opencode.jsonc"

GOVERNANCE_RULE_NAME = "instruction-library-governance.rule.md"

STATIC_EXTERNAL_DENYLIST: frozenset[str] = frozenset(
    {
        "de-aigc-skills",
        "deep-literature-search",
        "teaching-app-builder",
        "markdown-mermaid-writing",
        "matplotlib",
        "seaborn",
        "scientific-visualization",
        "scientific-schematics",
        "infographics",
        "canvas-design",
        "pptx",
        "scientific-slides",
        "ppt-master",
        "algorithmic-art",
        "frontend-design",
        "ui-ux-pro-max",
        "web-artifacts-builder",
        "paper-lookup",
        "research-lookup",
        "humanizer",
        "doc-coauthoring",
        "diagram-skills",
        "mermaid-diagram",
        "mermaid-architect-guide",
        "plantuml-guide",
        "excalidraw-diagram-guide",
        "latex-posters",
        "venue-templates",
        "systematic-debugging",
        "karpathy-guidelines",
        "brainstorming",
        "drawio",
        "writing-skills",
        "skill-creator",
        "autoskill",
        "using-superpowers",
        "verification-before-completion",
        "test-driven-development",
        "sdd",
    }
)

FORMAT_TOKENS: frozenset[str] = frozenset({"docx", "xlsx", "pptx", "pdf", "drawio", "mermaid"})
SPECIAL_CONTEXT_TOKENS: frozenset[str] = FORMAT_TOKENS | {"sdd", "learning"}

RULE_TITLE_ALIASES: Dict[str, List[str]] = {
    "core-collaboration-charter": ["Core Collaboration Charter"],
    "decision-autonomy-and-batching": [
        "Decision Autonomy & Batching",
        "Decision Autonomy and Batching",
    ],
    "review-fix-convergence": [
        "Review-Fix Convergence",
        "Review-Fix Convergence Rule",
    ],
    "knowledge-grounding-and-citation": [
        "Knowledge Grounding & Source Attribution",
        "Knowledge Grounding and Source Attribution",
    ],
    "chat-issue-presentation": ["Chat Issue Presentation"],
    "markdown-formatting-and-layout": [
        "Markdown Formatting & Layout Standards",
        "Markdown Formatting and Layout",
    ],
    "file-folder-organization": [
        "File and Folder Organization Rules",
        "File and Folder Organization",
    ],
    "clean-engineering-and-testing": [
        "Clean Engineering & Testing Discipline",
        "Clean Engineering and Testing",
    ],
}

FENCE_RE = re.compile(r"^(\s*)(`{3,}|~{3,})(.*)$")
DELEGATE_SLUG_RE = re.compile(
    r"\b(?i:(?:delegate|hand\s+off)\s+to)\s+(?:`([a-z0-9][a-z0-9-]*)`|([a-z0-9]+-[a-z0-9-]+)(?![A-Za-z0-9_-]))"
)
CHARTER_ID_RE = re.compile(r"\bR[1-9]\d*\b")
HOST_TIER_RE = re.compile(r"\bHost\s+Tier\s+[1-4]\b", re.IGNORECASE)
TIER_NUM_RE = re.compile(r"\bTier\s+[1-4]\b")
AUTHORITY_CONTEXT_RE = re.compile(
    r"\b(?:slides?|syllabus|rubric|business\s+rules?|past\s+papers?|authority|course\s+tier)\b",
    re.IGNORECASE,
)
WAIVER_RE = re.compile(r"Autonomous\s+Read-Only\s+External-Output\s+Waiver", re.IGNORECASE)
UNRELATED_MODE_RE = re.compile(r"\b(?:LEARN|Review Loop|GUIDE)\b")

ROLE_COLUMN_RE = re.compile(r"\b(?:owner|skill|delegate|companion|agent|rule)\b", re.IGNORECASE)
ROUTING_LINE_RE = re.compile(
    r"\b(?:do\s+not|don't|instead|delegate|hand\s+off|skill|activate|trigger|use|"
    r"excluding|excluded|fallback|replace)\b",
    re.IGNORECASE,
)
FORMAT_NOUN_FOLLOW_RE = re.compile(
    r"^\s*(?:fence|block|diagram|file|format|export|conversion|tag|syntax|code|report|output)s?\b",
    re.IGNORECASE,
)
SKILL_LEAD_RE_TEMPLATE = (
    r"\b(?:delegate\s+to|hand\s+off\s+to|pair\s+with|route\s+to|see|invoke|use)\s+"
    r"(?:`{tok}`|(?<![A-Za-z0-9_-]){tok}(?![A-Za-z0-9_-]))"
)

URL_RE = re.compile(r"https?://[A-Za-z0-9.-]+(?:/[^\s)\]`\"'<>]*)?", re.IGNORECASE)
FILE_URI_RE = re.compile(r"file://[^\s)\]`\"'<>]*", re.IGNORECASE)
WIN_PATH_RE = re.compile(r"(?<![A-Za-z0-9_])[A-Za-z]:[\\/]")
TILDE_PATH_RE = re.compile(r"(?<![A-Za-z0-9_.-])~/")
MOUNT_PATH_RE = re.compile(r"(?<![A-Za-z0-9_.-])/(?:content|workspace)/")
HARNESS_DIR_RE = re.compile(r"(?<![A-Za-z0-9_.-])\.(?:agents|claude|codex|cursor|opencode)/")
HARNESS_FILE_RE = re.compile(r"\b(?:AGENTS|CLAUDE|GEMINI)\.md\b")
TASK_MD_RE = re.compile(r"(?<![A-Za-z0-9_.-])task\.md\b")
DOCS_SUB_RE = re.compile(r"(?<![<A-Za-z0-9_.-])docs/(?:exports|reference|chapters)\b")
LIBRARY_PATH_RE = re.compile(
    r"(?<![/<A-Za-z0-9_.-])(?:instructions/(?:agents|rules|skills)/|rules/|skills/(?:owned|external|diagram-skills-package)/|skills/INDEX\.md|guides/INDEX\.md)"
)
BARE_PATH_RE = re.compile(
    r"(?:(?<=^)|(?<=[\s`(,]))(policies|standards|academic|knowledge|reference|figures|build)/"
    r"(?!scratch\b)(?=[\s`.,;:)\]<]|$|[A-Za-z0-9_*.-])"
)
MD_LINK_RE = re.compile(r"\[[^\]]*\]\(([^)\s]+(?:\s+\"[^\"]*\")?)\)")
BACKTICK_REL_RE = re.compile(r"`([^`\n]+)`")

LEAKED_TERM_PATTERNS: List[Tuple[str, re.Pattern[str], bool]] = [
    # (label, regex, prose_only)
    ("KTCT", re.compile(r"\bKTCT\b", re.IGNORECASE), False),
    ("hotspots", re.compile(r"\bhotspots\b", re.IGNORECASE), False),
    ("mcq-bank", re.compile(r"\bmcq-bank\b", re.IGNORECASE), False),
    ("error-bank", re.compile(r"\berror-bank\b", re.IGNORECASE), False),
    ("pfms", re.compile(r"\bpfms\b", re.IGNORECASE), False),
    ("BigDecimal", re.compile(r"\bBigDecimal\b"), False),
    ("HALF_EVEN", re.compile(r"\bHALF_EVEN\b"), False),
    ("java.time", re.compile(r"\bjava\.time\b"), False),
    ("mvn", re.compile(r"\bmvn\b"), False),
    ("Antigravity", re.compile(r"\bAntigravity\b", re.IGNORECASE), False),
    ("Claude", re.compile(r"\bClaude\b", re.IGNORECASE), False),
    ("Codex", re.compile(r"\bCodex\b", re.IGNORECASE), False),
    ("Gemini", re.compile(r"\bGemini\b", re.IGNORECASE), False),
    ("Cursor", re.compile(r"\bCursor\b"), False),
    ("VS Code", re.compile(r"\bVS\s+Code\b", re.IGNORECASE), False),
    ("JetBrains", re.compile(r"\bJetBrains\b", re.IGNORECASE), False),
    ("Colab", re.compile(r"\bColab\b", re.IGNORECASE), False),
    ("Jupyter", re.compile(r"\bJupyter\b", re.IGNORECASE), False),
    ("Marimo", re.compile(r"\bMarimo\b", re.IGNORECASE), False),
    ("Anki", re.compile(r"\bAnki\b", re.IGNORECASE), False),
    ("Quizlet", re.compile(r"\bQuizlet\b", re.IGNORECASE), False),
    ("read_file", re.compile(r"\bread_file\b"), False),
    ("write_file", re.compile(r"\bwrite_file\b"), False),
    ("edit_file", re.compile(r"\bedit_file\b"), False),
    ("run_command", re.compile(r"\brun_command\b"), False),
    ("list_plugin_accounts", re.compile(r"\blist_plugin_accounts\b"), False),
    ("manage_task", re.compile(r"\bmanage_task\b"), False),
    ("search_web", re.compile(r"\bsearch_web\b"), False),
    ("search_marketplace", re.compile(r"\bsearch_marketplace\b"), False),
    ("invoke_subagent", re.compile(r"\binvoke_subagent\b"), False),
    ("define_subagent", re.compile(r"\bdefine_subagent\b"), False),
    ("manage_subagents", re.compile(r"\bmanage_subagents\b"), False),
    ("send_message", re.compile(r"\bsend_message\b"), False),
]
ASK_QUESTION_RE = re.compile(r"\bask_question\b")
SCHEDULE_YAML_RE = re.compile(r"^\s*-\s*['\"]?schedule['\"]?\s*(?:#.*)?$")


def strip_jsonc_comments(text: str) -> str:
    """Remove // and /* */ comments outside double-quoted JSON strings."""
    out: List[str] = []
    i = 0
    n = len(text)
    in_str = False
    while i < n:
        ch = text[i]
        if in_str:
            out.append(ch)
            if ch == "\\" and i + 1 < n:
                out.append(text[i + 1])
                i += 2
                continue
            if ch == '"':
                in_str = False
            i += 1
            continue
        if ch == '"':
            in_str = True
            out.append(ch)
            i += 1
            continue
        if ch == "/" and i + 1 < n and text[i + 1] == "/":
            i += 2
            while i < n and text[i] != "\n":
                i += 1
            continue
        if ch == "/" and i + 1 < n and text[i + 1] == "*":
            i += 2
            while i + 1 < n and not (text[i] == "*" and text[i + 1] == "/"):
                i += 1
            i += 2
            continue
        out.append(ch)
        i += 1
    return "".join(out)


def split_frontmatter_and_body(text: str) -> Tuple[List[str], int, List[str]]:
    """Return (frontmatter_lines_without_delims, body_start_lineno_1based, body_lines)."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return [], 1, lines
    for idx in range(1, len(lines)):
        if lines[idx].strip() in ("---", "..."):
            return lines[1:idx], idx + 2, lines[idx + 1 :]
    return [], 1, lines


def parse_yaml_frontmatter_fields(text: str) -> Dict[str, object]:
    """Parse lightweight YAML frontmatter fields needed for governance checks."""
    fm_lines, _, _ = split_frontmatter_and_body(text)
    fields: Dict[str, object] = {}
    name, desc = parse_frontmatter(text)
    domain = parse_domain(text)
    if name is not None:
        fields["name"] = name
    if desc is not None and any(l.startswith("description:") for l in fm_lines):
        fields["description"] = desc
    if domain is not None:
        fields["domain"] = domain

    tags: List[str] = []
    in_tags = False
    for line in fm_lines:
        if in_tags:
            m_item = re.match(r"^\s+-\s*(.+?)\s*$", line)
            if m_item:
                tags.append(m_item.group(1).strip().strip("'\""))
                continue
            if line.strip() == "":
                continue
            in_tags = False
        m_tags_inline = re.match(r"^tags:\s*\[(.*)\]\s*$", line)
        if m_tags_inline:
            tags.extend(
                t.strip().strip("'\"") for t in m_tags_inline.group(1).split(",") if t.strip()
            )
            continue
        if re.match(r"^tags:\s*$", line):
            in_tags = True
            continue
        for key in ("trigger", "globs", "version"):
            m = re.match(rf"^{key}:\s*(.+?)\s*$", line)
            if m:
                fields[key] = m.group(1).strip().strip("'\"")
    if tags or any(re.match(r"^tags:", l) for l in fm_lines):
        fields["tags"] = tags
    return fields


def collect_scan_files(root: Path = REPO_ROOT) -> List[Path]:
    """Collect reusable owned library Markdown files excluding test fixtures."""
    files: List[Path] = []
    files.extend(sorted((root / "rules").glob("*.rule.md")))
    for path in sorted((root / "skills" / "owned").rglob("*.md")):
        if "fixtures" not in path.parts:
            files.append(path)
    return files


def _read_h1(path: Path) -> Optional[str]:
    if not path.is_file():
        return None
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        m = re.match(r"^#\s+(.+?)\s*$", line)
        if m:
            return m.group(1).strip()
    return None


def collect_owned_resources(root: Path = REPO_ROOT) -> Dict[str, Set[str]]:
    """Return mapping slug -> set of titles/aliases for owned resources."""
    resources: Dict[str, Set[str]] = {}
    for rule in sorted((root / "rules").glob("*.rule.md")):
        slug = rule.name[: -len(".rule.md")]
        titles = set(RULE_TITLE_ALIASES.get(slug, []))
        title = _read_h1(rule)
        if title:
            titles.add(title)
        resources.setdefault(slug, set()).update(titles)
    for skill in sorted((root / "skills" / "owned").glob("*/SKILL.md")):
        title = _read_h1(skill)
        resources.setdefault(skill.parent.name, set()).update({title} if title else set())
    return resources


def collect_external_top(root: Path = REPO_ROOT) -> Set[str]:
    names: Set[str] = set()
    skills_dir = root / "skills"
    if skills_dir.is_dir():
        for d in skills_dir.iterdir():
            if (
                d.is_dir()
                and not d.name.startswith(".")
                and d.name not in ("owned", "scripts", "external", "__pycache__")
            ):
                names.add(d.name)
    ext = skills_dir / "external"
    if ext.is_dir():
        names.update(d.name for d in ext.iterdir() if d.is_dir())
    manifest = skills_dir / "external-sources.json"
    if manifest.is_file():
        names.update(load_sources(manifest).keys())
    return names


def _own_slug_for_path(path: Path) -> str:
    parts = path.parts
    if path.name.endswith(".rule.md"):
        return path.name[: -len(".rule.md")]
    if path.name == "SKILL.md":
        return path.parent.name
    if "owned" in parts:
        idx = parts.index("owned")
        if idx + 1 < len(parts):
            return parts[idx + 1]
    return path.stem


def _strip_inline_code(line: str) -> str:
    """Remove balanced single- and multi-backtick inline code spans."""
    spans = scan_inline_spans(line)
    if not spans:
        return line
    parts: List[str] = []
    cursor = 0
    for start, end, _, _ in spans:
        parts.append(line[cursor:start])
        cursor = end
    parts.append(line[cursor:])
    return "".join(parts)


def _iter_fenced_status(lines: List[str], start_lineno: int) -> Iterable[Tuple[int, str, bool]]:
    """Yield (lineno, line, in_fence). Opening and closing fence lines report in_fence=True."""
    fence: Optional[Tuple[str, int]] = None
    for offset, line in enumerate(lines):
        lineno = start_lineno + offset
        m = FENCE_RE.match(line)
        if fence is None:
            if m and not (m.group(2)[0] == "`" and "`" in m.group(3)):
                fence = (m.group(2)[0], len(m.group(2)))
                yield lineno, line, True
                continue
            yield lineno, line, False
        else:
            yield lineno, line, True
            if m and not m.group(3).strip() and m.group(2)[0] == fence[0] and len(m.group(2)) >= fence[1]:
                fence = None


def _split_md_table_cells(line: str) -> List[str]:
    stripped = line.strip()
    if not (stripped.startswith("|") and stripped.endswith("|")):
        return []
    inner = stripped[1:-1]
    # Split on unescaped |
    return [c.strip() for c in re.split(r"(?<!\\)\|", inner)]


def _is_delim_row(line: str) -> bool:
    return bool(re.match(r"^\s*\|(?:\s*:?-{3,}:?\s*\|)+\s*$", line))


def _check_special_context_token(
    tok: str,
    line: str,
    role_col_indices: Set[int],
    is_table_data: bool,
) -> bool:
    """Return True if a special-context token (sdd, learning, format token) is used as a skill ref."""
    if tok == "sdd" and "`sdd`" in line:
        return True
    # (i) preceded by delegation/use verb (optionally backticked)
    lead_re = re.compile(SKILL_LEAD_RE_TEMPLATE.format(tok=re.escape(tok)), re.IGNORECASE)
    for m in lead_re.finditer(line):
        if tok in FORMAT_TOKENS:
            tail = line[m.end() :]
            if FORMAT_NOUN_FOLLOW_RE.match(tail):
                continue
        if tok == "learning":
            tail = line[m.end() :]
            if tail.startswith("-"):
                continue
        return True

    # (ii) inside a table column whose header names an owner/skill/delegate/companion/agent/rule
    if is_table_data and role_col_indices:
        cells = _split_md_table_cells(line)
        tok_re = re.compile(rf"(?<![A-Za-z0-9_-]){re.escape(tok)}(?![A-Za-z0-9_-])")
        for idx in role_col_indices:
            if idx < len(cells) and tok_re.search(cells[idx]):
                return True

    # (iii) standalone lowercase token inside parentheses on an exclusion/activation/routing line
    if ROUTING_LINE_RE.search(line):
        for pm in re.finditer(r"\(([^()]*)\)", line):
            inside = pm.group(1)
            for tm in re.finditer(rf"(?<![A-Za-z0-9_-]){re.escape(tok)}(?![A-Za-z0-9_-])", inside):
                if inside[tm.start() : tm.end()] == tok:
                    if tok in FORMAT_TOKENS and FORMAT_NOUN_FOLLOW_RE.match(inside[tm.end() :]):
                        continue
                    return True
    return False


def find_cross_references(
    path: Path,
    text: str,
    owned_slugs: Set[str],
    external_top: Set[str],
    owned_titles: Optional[Dict[str, Set[str]]] = None,
) -> List[str]:
    """Return list of cross-reference violation messages for a library Markdown file."""
    hits: List[str] = []
    own_slug = _own_slug_for_path(path)
    other_owned = {s for s in owned_slugs if s != own_slug}
    external_all = (set(external_top) | set(STATIC_EXTERNAL_DENYLIST)) - {own_slug}

    fm_lines, body_start, body_lines = split_frontmatter_and_body(text)

    # Check frontmatter: tags checked against other_owned only; other fields checked fully.
    in_tags = False
    for idx, line in enumerate(fm_lines, 2):
        if in_tags:
            m_item = re.match(r"^\s+-\s*(.+?)\s*$", line)
            if m_item:
                tag = m_item.group(1).strip().strip("'\"")
                if tag in other_owned:
                    hits.append(f"L{idx}: tag references owned resource '{tag}'")
                continue
            if line.strip() != "":
                in_tags = False
        if re.match(r"^tags:\s*$", line):
            in_tags = True
            continue
        m_inline = re.match(r"^tags:\s*\[(.*)\]\s*$", line)
        if m_inline:
            for raw_t in m_inline.group(1).split(","):
                tag = raw_t.strip().strip("'\"")
                if tag in other_owned:
                    hits.append(f"L{idx}: tag references owned resource '{tag}'")
            continue
        hits.extend(_scan_line_cross_refs(idx, line, own_slug, other_owned, external_all, owned_titles or {}, set(), False))

    # Track Markdown table headers outside fences for clause (ii)
    body_list = list(_iter_fenced_status(body_lines, body_start))
    role_col_indices: Set[int] = set()
    in_table = False
    for pos, (lineno, line, in_fence) in enumerate(body_list):
        if in_fence:
            in_table = False
            role_col_indices = set()
            continue
        stripped = line.strip()
        if stripped.startswith("|") and stripped.endswith("|"):
            if not in_table and pos + 1 < len(body_list) and not body_list[pos + 1][2] and _is_delim_row(body_list[pos + 1][1]):
                headers = _split_md_table_cells(line)
                role_col_indices = {i for i, h in enumerate(headers) if ROLE_COLUMN_RE.search(h)}
                in_table = True
                is_data = False
            elif _is_delim_row(line):
                is_data = False
            else:
                is_data = in_table
        else:
            in_table = False
            role_col_indices = set()
            is_data = False

        hits.extend(
            _scan_line_cross_refs(
                lineno,
                line,
                own_slug,
                other_owned,
                external_all,
                owned_titles or {},
                role_col_indices,
                is_data,
            )
        )
    return hits


def _scan_line_cross_refs(
    lineno: int,
    line: str,
    own_slug: str,
    other_owned: Set[str],
    external_all: Set[str],
    owned_titles: Dict[str, Set[str]],
    role_col_indices: Set[int],
    is_table_data: bool,
) -> List[str]:
    hits: List[str] = []
    # Check normal (non-special) owned and external slugs
    for slug in sorted((other_owned | external_all) - SPECIAL_CONTEXT_TOKENS):
        if re.search(rf"(?<![A-Za-z0-9_-]){re.escape(slug)}(?![A-Za-z0-9_-])", line, re.IGNORECASE):
            # Ignore matches inside a hyphenated compound already filtered by lookaround, or `sdd` already in special
            hits.append(f"L{lineno}: references slug '{slug}'")

    # Check owned titles/aliases
    for slug, titles in sorted(owned_titles.items()):
        if slug == own_slug:
            continue
        for title in sorted(titles):
            if len(title) < 6 or " " not in title:
                continue
            if re.search(rf"(?<![A-Za-z0-9_]){re.escape(title)}(?![A-Za-z0-9_])", line, re.IGNORECASE):
                hits.append(f"L{lineno}: references title '{title}' ({slug})")

    # Check special-context tokens (sdd, learning, format tokens)
    for tok in sorted(SPECIAL_CONTEXT_TOKENS & (other_owned | external_all)):
        if _check_special_context_token(tok, line, role_col_indices, is_table_data):
            hits.append(f"L{lineno}: skill-reference token '{tok}'")

    # Check generic delegation pattern (`delegate to` / `hand off to` followed by slug)
    for m in DELEGATE_SLUG_RE.finditer(line):
        slug = m.group(1) or m.group(2)
        if slug and slug != own_slug:
            hits.append(f"L{lineno}: delegates to slug '{slug}'")

    # Foreign internal IDs / tokens
    if own_slug != "core-collaboration-charter":
        for m in CHARTER_ID_RE.finditer(line):
            hits.append(f"L{lineno}: foreign charter ID '{m.group(0)}'")
        if WAIVER_RE.search(line):
            hits.append(f"L{lineno}: foreign waiver name")

    if own_slug != "knowledge-grounding-and-citation":
        if HOST_TIER_RE.search(line) or (TIER_NUM_RE.search(line) and AUTHORITY_CONTEXT_RE.search(line)):
            hits.append(f"L{lineno}: foreign authority-tier reference")

    if own_slug in ("chat-issue-presentation", "markdown-formatting-and-layout"):
        for m in UNRELATED_MODE_RE.finditer(line):
            hits.append(f"L{lineno}: unrelated mode label '{m.group(0)}'")

    return hits


def find_hardcoded_urls_or_paths(path: Path, text: str) -> List[str]:
    """Return list of unintended hardcoded URL or path violation messages."""
    hits: List[str] = []
    is_ffo = path.name == "file-folder-organization.rule.md"
    for lineno, line in enumerate(text.splitlines(), 1):
        for m in URL_RE.finditer(line):
            url = m.group(0).rstrip(".,;:")
            if url == "http://www.w3.org/2000/svg":
                continue
            hits.append(f"L{lineno}: hardcoded URL '{url}'")
        for m in FILE_URI_RE.finditer(line):
            uri = m.group(0).rstrip(",;:")
            if uri.endswith(".") and not uri.endswith(".."):
                uri = uri.rstrip(".")
            rest = uri[len("file://") :]
            if not rest or rest in ("/", "/..."):
                continue
            hits.append(f"L{lineno}: hardcoded file URI '{uri}'")
        if WIN_PATH_RE.search(line):
            hits.append(f"L{lineno}: Windows drive path")
        if TILDE_PATH_RE.search(line):
            hits.append(f"L{lineno}: home-directory path '~/'")
        if MOUNT_PATH_RE.search(line):
            hits.append(f"L{lineno}: platform mount path")
        for m in HARNESS_DIR_RE.finditer(line):
            hits.append(f"L{lineno}: harness config dir '{m.group(0)}'")
        for m in HARNESS_FILE_RE.finditer(line):
            hits.append(f"L{lineno}: harness config file '{m.group(0)}'")
        if TASK_MD_RE.search(line):
            hits.append(f"L{lineno}: hardcoded 'task.md'")
        for m in DOCS_SUB_RE.finditer(line):
            hits.append(f"L{lineno}: hardcoded path '{m.group(0)}'")
        for m in LIBRARY_PATH_RE.finditer(line):
            hits.append(f"L{lineno}: hardcoded library path '{m.group(0)}'")
        if not is_ffo:
            for m in BARE_PATH_RE.finditer(line):
                hits.append(f"L{lineno}: bare path token '{m.group(1)}/'")
    return hits


def find_leaked_terms(path: Path, text: str) -> List[str]:
    """Return list of leaked project, vendor, IDE, or harness-tool terms."""
    hits: List[str] = []
    own_slug = _own_slug_for_path(path)
    fm_lines, body_start, body_lines = split_frontmatter_and_body(text)
    all_lines: List[Tuple[int, str, bool, bool]] = [(i, l, False, True) for i, l in enumerate(fm_lines, 2)]
    all_lines.extend((ln, l, inf, False) for ln, l, inf in _iter_fenced_status(body_lines, body_start))
    for lineno, line, in_fence, is_fm in all_lines:
        for label, rgx, prose_only in LEAKED_TERM_PATTERNS:
            target = _strip_inline_code(line) if prose_only else line
            if prose_only and in_fence:
                continue
            if rgx.search(target):
                hits.append(f"L{lineno}: leaked term '{label}'")
        if ASK_QUESTION_RE.search(line):
            hits.append(f"L{lineno}: leaked term 'ask_question'")
        if (is_fm and SCHEDULE_YAML_RE.match(line)) or "`schedule`" in line:
            hits.append(f"L{lineno}: leaked term 'schedule'")
    return hits


def _clean_rel_candidate(raw: str) -> Optional[str]:
    cand = raw.strip().strip("'\"")
    if not cand:
        return None
    # Strip trailing link title or CLI flags after whitespace
    cand = cand.split()[0]
    cand = cand.replace("<SKILL_DIR>/", "").replace("<skill_dir>/", "")
    cand = cand.split("#", 1)[0]
    if not cand or cand.startswith(("http://", "https://", "mailto:", "file://", "#")):
        return None
    return cand


def find_broken_internal_links(path: Path, text: str, skill_root: Optional[Path] = None) -> List[str]:
    """Verify relative links and references/scripts/assets paths inside a skill resolve in-package."""
    if skill_root is None:
        if path.name == "SKILL.md":
            skill_root = path.parent
        elif path.parent.name == "references":
            skill_root = path.parent.parent
        else:
            return []
    skill_root_resolved = skill_root.resolve()
    hits: List[str] = []
    _, body_start, body_lines = split_frontmatter_and_body(text)
    for lineno, line, in_fence in _iter_fenced_status(body_lines, body_start):
        if in_fence:
            continue
        candidates: List[str] = []
        for m in MD_LINK_RE.finditer(_strip_inline_code(line)):
            cleaned = _clean_rel_candidate(m.group(1))
            if cleaned:
                candidates.append(cleaned)
        for m in BACKTICK_REL_RE.finditer(line):
            span = m.group(1).strip()
            for pm in re.finditer(
                r"(?:<SKILL_DIR>/|<skill_dir>/)?((?:references|scripts|assets)/[^\s\"'`,;)]*)",
                span,
            ):
                cleaned = _clean_rel_candidate(pm.group(1))
                if cleaned and cleaned not in candidates:
                    candidates.append(cleaned)
        for cand in candidates:
            if "<" in cand or ">" in cand or "{" in cand or "}" in cand:
                continue
            rel_path = cand.rstrip("/")
            if not rel_path:
                continue
            # Check against referencing file's dir or skill root
            resolved_ok = False
            escaped = False
            for base in (path.parent, skill_root):
                if "*" in rel_path:
                    parent_dir = (base / Path(rel_path).parent).resolve()
                    if not parent_dir.is_relative_to(skill_root_resolved):
                        escaped = True
                        continue
                    matches = list(base.glob(rel_path))
                    if matches:
                        if all(x.resolve().is_relative_to(skill_root_resolved) for x in matches):
                            resolved_ok = True
                            break
                        escaped = True
                else:
                    target = (base / rel_path).resolve()
                    if not target.is_relative_to(skill_root_resolved):
                        escaped = True
                        continue
                    if target.exists():
                        resolved_ok = True
                        break
            if not resolved_ok:
                reason = "escapes skill root" if escaped else "missing target"
                hits.append(f"L{lineno}: broken internal link '{cand}' ({reason})")
    return hits


def _scan_ids(paths: List[Path]) -> List[str]:
    return [p.relative_to(REPO_ROOT).as_posix() for p in paths]


ALL_SCAN_FILES = collect_scan_files()
SKILL_DOC_FILES = [
    p for p in ALL_SCAN_FILES if p.name == "SKILL.md" or p.parent.name == "references"
]
OWNED_RESOURCES = collect_owned_resources()
OWNED_SLUGS = set(OWNED_RESOURCES.keys())
EXTERNAL_TOP = collect_external_top()


@pytest.mark.parametrize("path", ALL_SCAN_FILES, ids=_scan_ids(ALL_SCAN_FILES))
def test_library_frontmatter_required(path: Path) -> None:
    if path.parent.name == "references":
        return
    text = path.read_text(encoding="utf-8")
    fields = parse_yaml_frontmatter_fields(text)
    if path.name.endswith(".rule.md"):
        assert fields.get("trigger"), f"{path}: missing trigger"
        assert fields.get("description"), f"{path}: missing description"
        if fields.get("trigger") == "glob":
            assert fields.get("globs"), f"{path}: glob trigger missing globs"
    elif path.name == "SKILL.md":
        assert fields.get("name"), f"{path}: missing name"
        assert fields.get("domain"), f"{path}: missing domain"
        desc = str(fields.get("description") or "")
        assert desc, f"{path}: missing description"
        assert len(desc) <= 1024, f"{path}: description length {len(desc)} > 1024"
        assert desc.startswith("Use when"), f"{path}: description must start with 'Use when'"


@pytest.mark.parametrize("path", ALL_SCAN_FILES, ids=_scan_ids(ALL_SCAN_FILES))
def test_no_cross_references_in_library(path: Path) -> None:
    text = path.read_text(encoding="utf-8")
    hits = find_cross_references(path, text, OWNED_SLUGS, EXTERNAL_TOP, OWNED_RESOURCES)
    assert hits == [], f"{path.relative_to(REPO_ROOT)}:\n" + "\n".join(hits)


@pytest.mark.parametrize("path", ALL_SCAN_FILES, ids=_scan_ids(ALL_SCAN_FILES))
def test_no_unintended_hardcoded_urls_or_paths(path: Path) -> None:
    text = path.read_text(encoding="utf-8")
    hits = find_hardcoded_urls_or_paths(path, text)
    assert hits == [], f"{path.relative_to(REPO_ROOT)}:\n" + "\n".join(hits)


@pytest.mark.parametrize("path", ALL_SCAN_FILES, ids=_scan_ids(ALL_SCAN_FILES))
def test_no_leaked_project_or_vendor_terms(path: Path) -> None:
    text = path.read_text(encoding="utf-8")
    hits = find_leaked_terms(path, text)
    assert hits == [], f"{path.relative_to(REPO_ROOT)}:\n" + "\n".join(hits)


@pytest.mark.parametrize("path", SKILL_DOC_FILES, ids=_scan_ids(SKILL_DOC_FILES))
def test_internal_skill_links_exist(path: Path) -> None:
    text = path.read_text(encoding="utf-8")
    hits = find_broken_internal_links(path, text)
    assert hits == [], f"{path.relative_to(REPO_ROOT)}:\n" + "\n".join(hits)


def test_owned_resource_discovery_covers_expected_families() -> None:
    rules = sorted((REPO_ROOT / "rules").glob("*.rule.md"))
    skills = sorted((REPO_ROOT / "skills" / "owned").glob("*/SKILL.md"))
    assert len(rules) == 8, f"Expected eight reusable rules; found {len(rules)}"
    assert len(skills) == 9, f"Expected nine reusable owned skills; found {len(skills)}"
    assert len(collect_scan_files()) >= 18, "A missing source tree must not produce vacuous passes"


def test_academy_skills_are_local_to_course_starter() -> None:
    academy_skills = REPO_ROOT / "bundles" / "academy" / ".agents" / "skills"
    expected = {"exam-prep", "guided-coaching", "interactive-visualizer", "learning", "mastery-loop"}
    discovered = {path.parent.name for path in academy_skills.glob("*/SKILL.md")}
    assert discovered == expected
    for name in expected:
        assert not (SKILLS_OWNED / name).exists(), f"Duplicate Academy skill: {name}"
    visualizer = academy_skills / "interactive-visualizer"
    assert (visualizer / "references" / "visualizer-architecture.md").is_file()
    assert (visualizer / "scripts" / "validate_visualizer.py").is_file()
    assert (visualizer / "scripts" / "test_validate_visualizer.py").is_file()
    assert (academy_skills / "learning" / "references" / "cognitive-models.md").is_file()
    tracker = academy_skills / "mastery-loop"
    assert (tracker / "scripts" / "mastery_tracker.py").is_file()
    assert (tracker / "tests" / "test_mastery_tracker.py").is_file()
    assert (tracker / "references" / "tracker-schema.md").is_file()


def find_bundle_isolation_violations(bundle_root: Path) -> List[str]:
    """Check that a bundle under bundles/<name>/ never points outside itself."""
    hits: List[str] = []
    root_resolved = bundle_root.resolve()
    forbidden_patterns: List[Tuple[str, re.Pattern[str]]] = [
        ("Directive repo name", re.compile(r"\bDirective\b")),
        (
            "lowercase directive repo reference",
            re.compile(
                r"\b(?:back|pointer|link|points?)\s+to\s+directive\b|\b(?:from|see)\s+directive\b|(?<![A-Za-z0-9_.-])repos/directive\b",
                re.IGNORECASE,
            ),
        ),
        ("directive-architect reference", re.compile(r"\bdirective-architect\b", re.IGNORECASE)),
        ("library index path", re.compile(r"(?<![A-Za-z0-9_./-])(?:rules|skills|bundles|templates|guides)/INDEX\.md")),
        ("legacy workspaces path", re.compile(r"(?<![A-Za-z0-9_.-])workspaces/")),
        ("library root path", re.compile(r"(?<![A-Za-z0-9_./-])(?:rules/|skills/(?:owned|external|diagram-skills-package)/)")),
    ]
    md_inline_link_re = re.compile(r"\[[^\]]*\]\((<[^>]+>|[^)]+)\)")
    md_ref_def_re = re.compile(r"^\s*\[[^\]]+\]:\s*(<[^>]+>|\S+)")
    rel_parent_re = re.compile(
        r"(?<![A-Za-z0-9_./\\])(?:(?!\.{3,})[A-Za-z0-9_.-]+(?:/|\\\\|\\))*\.\.(?:/|\\\\|\\)(?:[A-Za-z0-9_.*-]+(?:/|\\\\|\\)?)*"
    )
    url_scheme_re = re.compile(r"""https?://[^\s"'`()[\]{},;<>]+$""", re.IGNORECASE)
    text_suffixes = {
        ".md",
        ".py",
        ".json",
        ".jsonc",
        ".toml",
        ".yaml",
        ".yml",
        ".sh",
        ".ps1",
        ".txt",
        ".html",
        ".js",
        ".css",
    }
    is_junction = getattr(os.path, "isjunction", lambda _p: False)

    def _clean_md_target(raw: str) -> Optional[str]:
        val = raw.strip()
        if val.startswith("<") and val.endswith(">"):
            val = val[1:-1].strip()
        else:
            # Drop optional Markdown link title: path "title" or path 'title'
            val = re.sub(r'\s+(?:"[^"]*"|\'[^\']*\')\s*$', "", val).strip()
        val = val.split("#", 1)[0].strip()
        if not val or val.startswith(("mailto:", "#")):
            return None
        return val

    def _check_rel_escape(rel_file: str, lineno: int, path_parent: Path, raw_target: str, seen: Set[str]) -> None:
        raw_clean = raw_target.rstrip(".") if raw_target.endswith(".") and not raw_target.endswith("..") else raw_target
        normalized = raw_clean.replace("\\\\", "/").replace("\\", "/")
        if normalized.startswith(("http://", "https://", "file://")):
            return
        if "<" in normalized or ">" in normalized or "{" in normalized or "}" in normalized:
            return
        target_str = normalized.rstrip("/")
        if not target_str:
            return
        resolved = (path_parent / target_str).resolve()
        if not resolved.is_relative_to(root_resolved):
            key = f"{rel_file}:L{lineno}:{target_str}"
            if key not in seen:
                seen.add(key)
                hits.append(f"{rel_file}:L{lineno}: link escapes bundle root '{raw_clean}'")

    def _is_inside_http_url(line: str, match_start: int) -> bool:
        prefix = line[:match_start]
        return bool(url_scheme_re.search(prefix))

    def _check_link_entry(entry_path: Path) -> None:
        if not (os.path.islink(entry_path) or is_junction(entry_path)):
            return
        rel_entry = entry_path.relative_to(bundle_root).as_posix()
        try:
            target_resolved = entry_path.resolve(strict=False)
        except OSError as exc:
            hits.append(f"{rel_entry}: unresolvable symlink/junction ({exc})")
            return
        if not target_resolved.is_relative_to(root_resolved):
            hits.append(f"{rel_entry}: symlink/junction escapes bundle root '{target_resolved}'")

    for dirpath, dirnames, filenames in os.walk(bundle_root, followlinks=False):
        dp = Path(dirpath)
        if "__pycache__" in dp.parts:
            dirnames[:] = []
            continue
        dirnames[:] = sorted(d for d in dirnames if d != "__pycache__")
        for dname in list(dirnames):
            entry = dp / dname
            if os.path.islink(entry) or is_junction(entry):
                _check_link_entry(entry)
                dirnames.remove(dname)
        for fname in sorted(filenames):
            path = dp / fname
            if os.path.islink(path) or is_junction(path):
                _check_link_entry(path)
                continue
            if path.suffix.lower() not in text_suffixes:
                continue
            text = path.read_text(encoding="utf-8")
            rel = path.relative_to(bundle_root).as_posix()
            is_md = path.suffix.lower() == ".md"
            seen: Set[str] = set()
            line_iter = (
                _iter_fenced_status(text.splitlines(), 1)
                if is_md
                else ((i, l, False) for i, l in enumerate(text.splitlines(), 1))
            )
            for lineno, line, in_fence in line_iter:
                if is_md and not in_fence:
                    stripped_code = _strip_inline_code(line)
                    for m in md_inline_link_re.finditer(stripped_code):
                        cand = _clean_md_target(m.group(1))
                        if cand:
                            _check_rel_escape(rel, lineno, path.parent, cand, seen)
                    m_ref = md_ref_def_re.match(stripped_code)
                    if m_ref:
                        cand = _clean_md_target(m_ref.group(1))
                        if cand:
                            _check_rel_escape(rel, lineno, path.parent, cand, seen)
                # Catch escaping relative parent paths across all scanned text files
                for m_rel in rel_parent_re.finditer(line):
                    if _is_inside_http_url(line, m_rel.start()):
                        continue
                    _check_rel_escape(rel, lineno, path.parent, m_rel.group(0), seen)
                for m_uri in FILE_URI_RE.finditer(line):
                    uri = m_uri.group(0).rstrip(",;:")
                    if uri.endswith(".") and not uri.endswith(".."):
                        uri = uri.rstrip(".")
                    rest = uri[len("file://") :]
                    if not rest or rest in ("/", "/..."):
                        continue
                    hits.append(f"{rel}:L{lineno}: external file URI '{uri}'")
                for label, pat in forbidden_patterns:
                    if pat.search(line):
                        hits.append(f"{rel}:L{lineno}: {label}")
    return hits


def test_bundles_are_self_isolated() -> None:
    bundles_dir = REPO_ROOT / "bundles"
    bundle_dirs = sorted(p for p in bundles_dir.iterdir() if p.is_dir())
    assert bundle_dirs, "Expected at least one bundle directory under bundles/"
    assert (bundles_dir / "academy").is_dir()
    for bundle in bundle_dirs:
        hits = find_bundle_isolation_violations(bundle)
        assert hits == [], f"{bundle.relative_to(REPO_ROOT)}:\n" + "\n".join(hits)


def test_bundle_isolation_detector_catches_backlinks_and_allows_generic_word(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    bundle = tmp_path / "sample"
    nested = bundle / ".agents" / "agents" / "a"
    nested.mkdir(parents=True)
    (bundle / ".agents" / "rules").mkdir(parents=True)
    (bundle / ".agents" / "rules" / "local.rule.md").write_text("# Local\n", encoding="utf-8")
    (bundle / "docs").mkdir(parents=True)
    (bundle / "docs" / "ok.md").write_text(
        "Follow the control directive inside this file and check docs/skills/owned/ notes.\n"
        "Ellipsis .../foo and URLs https://example.com/a/../b and HTTPS://example.com/a/../b stay allowed.\n",
        encoding="utf-8",
    )
    (bundle / "README.md").write_text(
        "Safe leading segments: docs/../README.md and [ok](docs/../README.md) stay inside.\n",
        encoding="utf-8",
    )
    (nested / "agent.md").write_text(
        "See [local](../../rules/local.rule.md) inside this bundle.\n",
        encoding="utf-8",
    )
    assert find_bundle_isolation_violations(bundle) == []

    (nested / "bad.md").write_text(
        "See [idx](../../../../../skills/INDEX.md) and Directive rules/ or directive-architect.\n"
        "Also check workspaces/old/, bundles/INDEX.md, templates/INDEX.md, skills/owned/, and skills/external/.\n"
        "Backticked `../../../../../rules/foo.rule.md` and [ref][r1].\n"
        "[r1]: ../../../../../other/README.md\n"
        "Spaces [s](../../../../other dir/x.md) and angle [a](<../../../../other dir/y.md>).\n"
        "URI [u](file:///C:/Personal%20Files/repos/directive/README.md).\n"
        "Phrase: do not point back to directive or repos/directive.\n",
        encoding="utf-8",
    )
    (bundle / "lead.md").write_text(
        "Escape [b](docs/../../outside.md) and .agents/rules/../../../outside2.md.\n",
        encoding="utf-8",
    )
    (bundle / "config.json").write_text(
        '{"url":"https://example.com","ref":"../../outside.json","win":"..\\\\outside-win.json"}\n',
        encoding="utf-8",
    )
    (bundle / "run.sh").write_text("cat ../outside.sh\nexport PATH=/usr/bin:../outside/bin\n", encoding="utf-8")
    (bundle / "run.ps1").write_text("Get-Content ..\\outside.ps1\n", encoding="utf-8")
    (bundle / "note.txt").write_text("See ../outside.txt\nkey:sub/../../outside-colon.txt\n", encoding="utf-8")
    (bundle / "page.html").write_text(
        '<a href="https://example.com"></a><script src="../outside.js"></script>\n',
        encoding="utf-8",
    )
    (bundle / "app.js").write_text("import x from '../outside.mjs';\n", encoding="utf-8")
    (bundle / "style.css").write_text("body { background: url(../outside.png); }\n", encoding="utf-8")
    hits = find_bundle_isolation_violations(bundle)
    assert any("escapes bundle root '../../../../../skills/INDEX.md'" in h for h in hits)
    assert any("escapes bundle root '../../../../../rules/foo.rule.md'" in h for h in hits)
    assert any("escapes bundle root '../../../../../other/README.md'" in h for h in hits)
    assert any("escapes bundle root '../../../../other dir/x.md'" in h for h in hits)
    assert any("escapes bundle root '../../../../other dir/y.md'" in h for h in hits)
    lead_hits = [h for h in hits if h.startswith("lead.md:L1:") and "docs/../../outside.md" in h]
    assert len(lead_hits) == 1, f"Expected exactly 1 hit for docs/../../outside.md, got {lead_hits}"
    assert any("lead.md:L1: link escapes bundle root '.agents/rules/../../../outside2.md'" in h for h in hits)
    assert any("config.json:L1: link escapes bundle root '../../outside.json'" in h for h in hits)
    assert any("config.json:L1: link escapes bundle root '..\\\\outside-win.json'" in h for h in hits)
    assert any("run.sh:L1: link escapes bundle root '../outside.sh'" in h for h in hits)
    assert any("run.sh:L2: link escapes bundle root '../outside/bin'" in h for h in hits)
    assert any("run.ps1:L1: link escapes bundle root '..\\outside.ps1'" in h for h in hits)
    assert any("note.txt:L1: link escapes bundle root '../outside.txt'" in h for h in hits)
    assert any("note.txt:L2: link escapes bundle root 'sub/../../outside-colon.txt'" in h for h in hits)
    assert any("page.html:L1: link escapes bundle root '../outside.js'" in h for h in hits)
    assert any("app.js:L1: link escapes bundle root '../outside.mjs'" in h for h in hits)
    assert any("style.css:L1: link escapes bundle root '../outside.png'" in h for h in hits)
    assert any("external file URI" in h for h in hits)
    assert any("Directive repo name" in h for h in hits)
    assert any("lowercase directive repo reference" in h for h in hits)
    assert any("library index path" in h for h in hits)
    assert any("directive-architect reference" in h for h in hits)
    assert any("legacy workspaces path" in h for h in hits)
    assert any("library root path" in h for h in hits)

    for token in ("skills/owned/", "skills/external/", "skills/diagram-skills-package/"):
        single = tmp_path / f"single_{token.strip('/').replace('/', '_')}"
        single.mkdir()
        (single / "t.md").write_text(f"Read {token} now.\n", encoding="utf-8")
        assert any("library root path" in h for h in find_bundle_isolation_violations(single))

    for index_token in ("bundles/INDEX.md", "templates/INDEX.md"):
        single_idx = tmp_path / f"single_{index_token.replace('/', '_').replace('.', '_')}"
        single_idx.mkdir()
        (single_idx / "t.md").write_text(f"Read {index_token} now.\n", encoding="utf-8")
        assert any("library index path" in h for h in find_bundle_isolation_violations(single_idx))

    outside_dir = tmp_path / "external_target"
    outside_dir.mkdir()
    outside_file = outside_dir / "leak.md"
    outside_file.write_text("# Directive leak\n", encoding="utf-8")
    link_bundle = tmp_path / "link_bundle"
    link_bundle.mkdir()
    ext_link_dir = link_bundle / "ext_dir"
    ext_link_dir.mkdir()
    (ext_link_dir / "nested.md").write_text("# Directive nested child\n", encoding="utf-8")
    ext_link_file = link_bundle / "ext_file.bin"
    ext_link_file.write_text("binary", encoding="utf-8")
    ext_junc_dir = link_bundle / "ext_junc"
    ext_junc_dir.mkdir()
    (ext_junc_dir / "nested.md").write_text("# Directive junction child\n", encoding="utf-8")
    monkeypatch.setattr(
        os.path,
        "islink",
        lambda p: Path(p) in (ext_link_dir, ext_link_file),
    )
    monkeypatch.setattr(
        os.path,
        "isjunction",
        lambda p: Path(p) == ext_junc_dir,
        raising=False,
    )
    orig_resolve = Path.resolve

    def _fake_resolve(self: Path, strict: bool = False) -> Path:
        if self in (ext_link_dir, ext_junc_dir):
            return outside_dir
        if self == ext_link_file:
            return outside_file
        return orig_resolve(self, strict=strict)

    monkeypatch.setattr(Path, "resolve", _fake_resolve)
    link_hits = find_bundle_isolation_violations(link_bundle)
    assert any(h.startswith("ext_dir: symlink/junction escapes bundle root") for h in link_hits)
    assert any(h.startswith("ext_file.bin: symlink/junction escapes bundle root") for h in link_hits)
    assert any(h.startswith("ext_junc: symlink/junction escapes bundle root") for h in link_hits)
    assert not any("ext_dir/nested.md" in h or "ext_junc/nested.md" in h for h in link_hits)


def test_runtime_opencode_rules_wiring() -> None:
    raw = OPENCODE_CONFIG.read_text(encoding="utf-8")
    data = json.loads(strip_jsonc_comments(raw))
    declared = set(data["instructions"])
    actual = {f".agents/rules/{p.name}" for p in RUNTIME_RULES_DIR.glob("*.rule.md")}
    assert declared == actual, f"Mismatch opencode.jsonc vs .agents/rules/: {declared ^ actual}"
    assert len(data["instructions"]) == len(declared) > 0, "opencode.jsonc instructions must be non-empty and duplicate-free"
    for entry in data["instructions"]:
        assert (REPO_ROOT / entry).is_file(), f"Missing runtime rule: {entry}"
    gov_path = RUNTIME_RULES_DIR / GOVERNANCE_RULE_NAME
    assert gov_path.is_file(), f"Missing {gov_path}"
    gov_fields = parse_yaml_frontmatter_fields(gov_path.read_text(encoding="utf-8"))
    assert gov_fields.get("trigger") == "always_on"


@pytest.mark.parametrize("rule_root", [RULES_DIR, RUNTIME_RULES_DIR])
def test_decision_prompt_delivery_policy_in_both_stores(rule_root: Path) -> None:
    """Require documented same-turn delivery and chat fallback in both rule stores."""
    text = (rule_root / "decision-autonomy-and-batching.rule.md").read_text(encoding="utf-8")
    section = text.split("## 6. Interactive Question Channel and Single-Topic Rule", 1)[1].split("\n## 7.", 1)[0]
    assert "same turn" in section and "before ending the turn" in section
    assert "tool call fails" in section and "question and options in chat" in section
    assert "state that the attempted tool call failed" in section


def test_governance_helpers_reject_leaks_and_allow_homonyms(tmp_path: Path) -> None:
    assert "core-collaboration-charter" in RULE_TITLE_ALIASES

    # JSONC comment stripping preserves URLs inside strings
    sample_jsonc = '// header\n{"$schema": "https://opencode.ai/config.json" /* ok */, "a": 1}\n'
    parsed = json.loads(strip_jsonc_comments(sample_jsonc))
    assert parsed["$schema"] == "https://opencode.ai/config.json"

    assert "guided-coaching" not in OWNED_SLUGS
    assert "core-collaboration-charter" in OWNED_SLUGS

    dummy = Path("skills/owned/demo/SKILL.md")
    owned = {"demo", "learning", "mastery-loop", "review-fix-convergence", "core-collaboration-charter"}
    ext = {"superpowers", "humanizer"}

    # Allowed homonyms & format tokens
    safe_doc = "\n".join(
        [
            "---",
            "name: demo",
            "domain: workflow",
            "description: Use when testing SDD workflows, DOCX/XLSX/PPTX/PDF conversion, or Draw.io and Mermaid files.",
            "tags: [sdd, flashcards, diagrams]",
            "---",
            "# Demo",
            "Tutorials are (learning-oriented hands-on progression) with plain learning prose.",
            "Use `mermaid` diagram syntax and `cursor: pointer` styling.",
            "## Pre-Rendering Diagrams (`mermaid`, `drawio`, `dot`)",
            "```mermaid",
            "graph TD; A-->B;",
            "```",
            "Use http://www.w3.org/2000/svg and file:// notation; skip transient build/scratch output in <build-dir>.",
            "Show clickable file:///... or file:///<path> output and `file://`-safe loading.",
            "External Source Credibility Tier 1 applies to international standards.",
            "Delegate to Custom-Team leads when escalating an exception.",
            "We schedule a quarterly review once milestones close.",
            "- schedule a follow-up check after deployment",
        ]
    )
    assert find_cross_references(dummy, safe_doc, owned, ext, RULE_TITLE_ALIASES) == []
    assert find_hardcoded_urls_or_paths(dummy, safe_doc) == []
    assert find_leaked_terms(dummy, safe_doc) == []
    self_demo = Path("skills/owned/demo/SKILL.md")
    assert find_cross_references(self_demo, "---\ntags: [demo]\n---\nBody", owned, ext, RULE_TITLE_ALIASES) == []
    assert find_leaked_terms(self_demo, "Host interactive tool (for example, `ask_question`).")
    assert _strip_inline_code("a ``b`c`` d") == "a  d"

    # Rejected leaks
    bad_cases = [
        "| Need | Companion Skill |\n| --- | --- |\n| Spec | `sdd` |",
        "Use `sdd` for feature specs.",
        "Follow `sdd` instead.",
        "Prefer `sdd` for feature specs.",
        "Always delegate to custom-slug here.",
        "Hand off to `my-skill` once drafted.",
        "Do NOT use for static slides (pptx) or editable diagrams (drawio).",
        "| Need | Dedicated Owner |\n| --- | --- |\n| Slides | pptx |",
        "Do NOT use for concept teaching (learning).",
        "See R9 for details.",
        "Use Host Tier 1 slides as authority.",
        "Check review-fix-convergence first.",
        "Wait per Autonomous Read-Only External-Output Waiver.",
        "---\ntags: [mastery-loop]\n---\nBody",
        "---\ntags: [learning]\n---\nBody",
        "---\ntags:\n  - learning\n---\nBody",
    ]
    for case in bad_cases:
        assert find_cross_references(dummy, case, owned, ext, RULE_TITLE_ALIASES), f"Expected hit for: {case!r}"

    assert find_hardcoded_urls_or_paths(dummy, "Write output to build/report.tex and figures/a.pdf.")
    assert find_hardcoded_urls_or_paths(dummy, "Inspect docs/reference/ and policies/ folders.")
    assert find_hardcoded_urls_or_paths(dummy, "See https://example.com/guide.")
    assert find_hardcoded_urls_or_paths(dummy, "Open file:///C:/Users/demo/x.html now.")
    assert find_hardcoded_urls_or_paths(dummy, "Open file:///etc/passwd now.")
    assert find_hardcoded_urls_or_paths(dummy, "Open file:///.. now.")
    assert find_hardcoded_urls_or_paths(dummy, "Read C:/Users/demo/report.md.")
    assert find_hardcoded_urls_or_paths(dummy, "Read C:\\Users\\demo\\x.md.")
    assert find_hardcoded_urls_or_paths(dummy, "See skills/INDEX.md for catalog.")
    assert find_hardcoded_urls_or_paths(dummy, "See guides/INDEX.md for catalog.")
    assert find_hardcoded_urls_or_paths(dummy, "See skills/owned/demo/SKILL.md for details.")
    assert find_hardcoded_urls_or_paths(dummy, "See skills/diagram-skills-package/README.md for details.")
    assert find_hardcoded_urls_or_paths(dummy, "Read rules/foo.rule.md.")
    assert find_hardcoded_urls_or_paths(dummy, "See instructions/skills/INDEX.md for catalog.")
    assert find_hardcoded_urls_or_paths(dummy, "Read instructions/rules/foo.rule.md.")
    assert find_hardcoded_urls_or_paths(dummy, "Check instructions/agents/demo/agent.md.")
    assert find_hardcoded_urls_or_paths(dummy, "Review docs/rules/skills/configs.") == []
    assert find_leaked_terms(dummy, "Call `read_file` and use BigDecimal in Cursor.")
    assert find_leaked_terms(dummy, "Configure `Cursor` rules here.")
    for tool_name in (
        "list_plugin_accounts",
        "manage_task",
        "search_web",
        "search_marketplace",
        "invoke_subagent",
        "define_subagent",
        "manage_subagents",
        "send_message",
        "ask_question",
    ):
        assert find_leaked_terms(dummy, f"Invoke {tool_name} directly."), f"Expected hit for {tool_name}"
    assert find_leaked_terms(dummy, "---\ntools:\n  - schedule\n---\nBody")
    assert find_leaked_terms(dummy, "Call `schedule` to register a timer.")

    # Internal link check including glob, escape, and sibling prefix-collision escape
    sk = tmp_path / "demo"
    (sk / "references").mkdir(parents=True)
    (sk / "references" / "a.md").write_text("# A\n", encoding="utf-8")
    (tmp_path / "outside.md").write_text("# Out\n", encoding="utf-8")
    sibling = tmp_path / "demo-out"
    sibling.mkdir()
    (sibling / "x.md").write_text("# Sibling\n", encoding="utf-8")
    sk_md = sk / "SKILL.md"
    assert find_broken_internal_links(sk_md, "Read [a](references/a.md) and `references/*.md`.", sk) == []
    assert find_broken_internal_links(sk_md, "Show ``[example](missing.md)`` syntax literally.", sk) == []
    assert find_broken_internal_links(sk_md, "Read [missing](references/missing.md).", sk)
    assert find_broken_internal_links(sk_md, "Read [out](../outside.md).", sk)
    assert find_broken_internal_links(sk_md, "Read [sib](../demo-out/x.md).", sk)
    assert find_broken_internal_links(sk_md, "Read [sibg](../demo-out/*.md).", sk)


def test_collect_external_top_includes_local_dirs_and_remote_manifest(tmp_path: Path) -> None:
    (tmp_path / "skills" / "owned").mkdir(parents=True)
    (tmp_path / "skills" / "scripts").mkdir(parents=True)
    (tmp_path / "skills" / ".cache").mkdir(parents=True)
    (tmp_path / "skills" / "root-pack").mkdir(parents=True)
    (tmp_path / "skills" / "external" / "local-pack").mkdir(parents=True)
    (tmp_path / "skills" / "external-sources.json").write_text(
        json.dumps(
            {
                "schema_version": 2,
                "sources": {
                    "remote-pack": {
                        "url": "https://github.com/example/remote.git",
                        "skill_root": "skills",
                        "description": "Demo",
                    }
                },
            }
        ),
        encoding="utf-8",
    )
    assert collect_external_top(tmp_path) == {"root-pack", "local-pack", "remote-pack"}
    repo_external = collect_external_top(REPO_ROOT)
    assert {
        "andrej-karpathy",
        "anthropics",
        "humanizer",
        "ppt-master",
        "scientific-agent-skills",
        "superpowers",
        "ui-ux-pro-max-skill",
        "deeptutor-eduhub",
        "diagram-skills-package",
    }.issubset(repo_external)
