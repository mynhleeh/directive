"""Permanent governance checks for the Directive instruction library and runtime wiring.

Enforces two-tier isolation (0 cross-references, generalization, no unintended
hardcoded paths/URLs inside instructions/), internal skill link integrity,
runtime opencode.jsonc wiring, and agent-workspaces mirror parity.
"""

from __future__ import annotations

import json
from pathlib import Path
import re
from typing import Dict, Iterable, List, Optional, Set, Tuple

import pytest

from scripts.check_markdown import scan_inline_spans
from scripts.generate_skill_index import parse_domain, parse_frontmatter

REPO_ROOT = Path(__file__).resolve().parents[2]
INSTRUCTIONS_DIR = REPO_ROOT / "instructions"
RULES_ACTIVE = INSTRUCTIONS_DIR / "rules" / "active"
SKILLS_ACTIVE = INSTRUCTIONS_DIR / "skills" / "active"
EXTERNAL_DIR = INSTRUCTIONS_DIR / "skills" / "external"
RUNTIME_RULES_DIR = REPO_ROOT / ".agents" / "rules"
OPENCODE_CONFIG = REPO_ROOT / "opencode.jsonc"
AGENT_WORKSPACES_AGENTS = REPO_ROOT / ".agents" / "skills" / "agent-workspaces" / "SKILL.md"
AGENT_WORKSPACES_OPENCODE = REPO_ROOT / ".opencode" / "skills" / "agent-workspaces" / "SKILL.md"

EXPECTED_RUNTIME_RULE_COUNT = 8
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
    "task-workflow-and-construction": [
        "Task Workflow & Construction Lifecycle",
        "Task Workflow and Construction",
    ],
    "clean-engineering-and-testing": [
        "Clean Engineering & Testing Discipline",
        "Clean Engineering and Testing",
    ],
    "technical-writing-principles": [
        "Universal Technical Writing and Engineering Documentation Principles",
        "Universal Technical Writing",
        "Technical Writing",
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
INSTRUCTIONS_PATH_RE = re.compile(r"(?<![<A-Za-z0-9_.-])instructions/(?:agents|rules|skills)/")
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
    """Collect active library Markdown files excluding archived files and test fixtures."""
    files: List[Path] = []
    agents_active = root / "instructions" / "agents" / "active"
    rules_active = root / "instructions" / "rules" / "active"
    skills_active = root / "instructions" / "skills" / "active"
    if agents_active.is_dir():
        files.extend(sorted(agents_active.rglob("agent.md")))
    if rules_active.is_dir():
        files.extend(sorted(rules_active.glob("*.rule.md")))
    if skills_active.is_dir():
        for p in sorted(skills_active.rglob("*.md")):
            if "fixtures" not in p.parts:
                files.append(p)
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
    """Return mapping slug -> set of titles/aliases for all owned active/archive resources."""
    inst = root / "instructions"
    resources: Dict[str, Set[str]] = {}
    for state in ("active", "archive"):
        for d in sorted((inst / "agents" / state).glob("*")) if (inst / "agents" / state).is_dir() else []:
            if d.is_dir():
                titles = set()
                h1 = _read_h1(d / "agent.md")
                if h1:
                    titles.add(h1)
                resources.setdefault(d.name, set()).update(titles)
        for f in sorted((inst / "rules" / state).glob("*.rule.md")) if (inst / "rules" / state).is_dir() else []:
            slug = f.name[: -len(".rule.md")]
            titles = set(RULE_TITLE_ALIASES.get(slug, []))
            h1 = _read_h1(f)
            if h1:
                titles.add(h1)
            resources.setdefault(slug, set()).update(titles)
        for d in sorted((inst / "skills" / state).glob("*")) if (inst / "skills" / state).is_dir() else []:
            if d.is_dir():
                titles = set()
                h1 = _read_h1(d / "SKILL.md")
                if h1:
                    titles.add(h1)
                resources.setdefault(d.name, set()).update(titles)
    return resources


def collect_external_top(root: Path = REPO_ROOT) -> Set[str]:
    ext = root / "instructions" / "skills" / "external"
    if not ext.is_dir():
        return set()
    return {d.name for d in ext.iterdir() if d.is_dir()}


def _own_slug_for_path(path: Path) -> str:
    parts = path.parts
    if path.name.endswith(".rule.md"):
        return path.name[: -len(".rule.md")]
    for idx, part in enumerate(parts):
        if part in ("active", "archive") and idx + 1 < len(parts):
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
        for m in INSTRUCTIONS_PATH_RE.finditer(line):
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
        if own_slug != "mastery-loop" and ASK_QUESTION_RE.search(line):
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
        if path.name in ("SKILL.md", "agent.md"):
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
    p for p in ALL_SCAN_FILES if p.name in ("SKILL.md", "agent.md") or p.parent.name == "references"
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
    elif path.name == "agent.md":
        assert fields.get("name"), f"{path}: missing name"
        assert fields.get("description"), f"{path}: missing description"
    elif path.name == "SKILL.md":
        assert fields.get("name"), f"{path}: missing name"
        assert fields.get("domain"), f"{path}: missing domain"
        desc = str(fields.get("description") or "")
        assert desc, f"{path}: missing description"
        assert len(desc) <= 1024, f"{path}: description length {len(desc)} > 1024"
        assert desc.startswith("Use when"), f"{path}: description must start with 'Use when'"


@pytest.mark.parametrize("path", ALL_SCAN_FILES, ids=_scan_ids(ALL_SCAN_FILES))
def test_no_cross_references_in_library(path: Path) -> None:
    assert len(STATIC_EXTERNAL_DENYLIST) == 39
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


def test_runtime_opencode_rules_wiring() -> None:
    raw = OPENCODE_CONFIG.read_text(encoding="utf-8")
    data = json.loads(strip_jsonc_comments(raw))
    declared = set(data["instructions"])
    actual = {f".agents/rules/{p.name}" for p in RUNTIME_RULES_DIR.glob("*.rule.md")}
    assert declared == actual, f"Mismatch opencode.jsonc vs .agents/rules/: {declared ^ actual}"
    assert len(data["instructions"]) == EXPECTED_RUNTIME_RULE_COUNT
    for entry in data["instructions"]:
        assert (REPO_ROOT / entry).is_file(), f"Missing runtime rule: {entry}"
    gov_path = RUNTIME_RULES_DIR / GOVERNANCE_RULE_NAME
    assert gov_path.is_file(), f"Missing {gov_path}"
    gov_fields = parse_yaml_frontmatter_fields(gov_path.read_text(encoding="utf-8"))
    assert gov_fields.get("trigger") == "always_on"


def test_agent_workspaces_mirror_parity() -> None:
    a = AGENT_WORKSPACES_AGENTS.read_text(encoding="utf-8").replace("\r\n", "\n")
    b = AGENT_WORKSPACES_OPENCODE.read_text(encoding="utf-8").replace("\r\n", "\n")
    assert a == b, "agent-workspaces SKILL.md differs between .agents/ and .opencode/"


def test_governance_helpers_reject_leaks_and_allow_homonyms(tmp_path: Path) -> None:
    assert len(STATIC_EXTERNAL_DENYLIST) == 39

    # JSONC comment stripping preserves URLs inside strings
    sample_jsonc = '// header\n{"$schema": "https://opencode.ai/config.json" /* ok */, "a": 1}\n'
    parsed = json.loads(strip_jsonc_comments(sample_jsonc))
    assert parsed["$schema"] == "https://opencode.ai/config.json"

    # Archive files excluded from SCAN_TARGETS while included in OWNED_RESOURCES
    assert all("archive" not in p.parts for p in collect_scan_files())
    assert "database-design-and-sql" in OWNED_SLUGS
    assert "academic-mentor" in OWNED_SLUGS
    assert "cv-architect" in OWNED_SLUGS
    assert any(p.name == "agent.md" and "cv-architect" in p.parts for p in collect_scan_files())

    dummy = Path("instructions/skills/active/demo/SKILL.md")
    owned = {"demo", "learning", "mastery-loop", "technical-writing-principles", "core-collaboration-charter"}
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
    self_learning = Path("instructions/skills/active/learning/SKILL.md")
    assert find_cross_references(self_learning, "---\ntags: [learning]\n---\nBody", owned, ext, RULE_TITLE_ALIASES) == []
    mastery_md = Path("instructions/skills/active/mastery-loop/SKILL.md")
    assert find_leaked_terms(mastery_md, "Host interactive tool (for example, `ask_question`).") == []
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
        "Check technical-writing-principles first.",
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
    assert find_hardcoded_urls_or_paths(dummy, "See instructions/skills/INDEX.md for catalog.")
    assert find_hardcoded_urls_or_paths(dummy, "Read instructions/rules/active/foo.rule.md.")
    assert find_hardcoded_urls_or_paths(dummy, "Check instructions/agents/active/demo/agent.md.")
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

    # Internal link check including glob, escape, sibling prefix-collision escape, and agent.md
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
    ag_dir = tmp_path / "my-agent"
    (ag_dir / "references").mkdir(parents=True)
    (ag_dir / "references" / "guide.md").write_text("# G\n", encoding="utf-8")
    ag_md = ag_dir / "agent.md"
    assert find_broken_internal_links(ag_md, "See [guide](references/guide.md).") == []
    assert find_broken_internal_links(ag_md, "See [missing](references/missing.md).")
    assert find_broken_internal_links(ag_md, "See [out](../outside.md).")
    assert any(p.name == "agent.md" and "cv-architect" in p.parts for p in SKILL_DOC_FILES)
