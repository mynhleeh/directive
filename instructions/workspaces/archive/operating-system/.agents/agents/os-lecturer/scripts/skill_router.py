"""Dynamic discovery, conflict filtering, and intent-based selection of workspace and global skills."""

from __future__ import annotations

import os
from pathlib import Path
import re
from typing import Any

_VALID_WORKSPACE_SUBDIRS = (
    (".agents", "skills"),
    (".claude", "skills"),
    (".codex", "skills"),
)

_CONFLICT_SKILL_NAMES = {"study", "learning", "learning-coach"}
_CONFLICT_BODY_MARKERS = (
    ("~/clawic/data/", "Conflicts with os-lecturer built-in study state and hardcodes external tracker paths"),
    ("data/subjects/<subject-slug>", "Conflicts with os-lecturer built-in study state and hardcodes subject folders"),
    ("docs/{feature}/srs", "Locked to BA SRS feature directory conventions"),
)
_OFF_DOMAIN_SKILL_NAMES = {
    "acg-rust-teacher",
    "algorithmic-art",
    "calculus-lobster-teacher",
    "english-homework-grader",
    "football-english",
    "friendship-conflict-roleplay",
    "guitar-practice-coach",
    "ib-dp-english-a-langlit",
    "investment-mentor",
    "japanese-translation-and-tutor",
    "ket-exam-prep-app",
    "language-learning",
    "language-tutor-en",
    "piano-teacher",
    "primary-school-homework",
    "slack-gif-creator",
    "teaching-physical-skills",
    "zuowen-score-expert",
}

_INTENT_ALIAS_GROUPS: tuple[tuple[frozenset[str], frozenset[str], frozenset[str]], ...] = (
    (
        frozenset({"c", "absread", "fat16", "code", "debug", "pointer", "semaphore", "mutex", "kernel", "bug", "function", "dissect"}),
        frozenset({"gỡ lỗi", "sửa lỗi", "giải thích code", "lập trình c"}),
        frozenset({"debug", "bugs", "bug", "fix", "fixes", "dissects", "function", "functions", "diagnose", "software", "surgical", "system", "kernel", "mentorship"}),
    ),
    (
        frozenset({"ocr", "scan", "image_heavy", "pdf", "parse", "extract", "markitdown", "liteparse", "bounding", "boxes"}),
        frozenset({"ảnh chụp", "tách trang", "bóc bảng", "đọc pdf"}),
        frozenset({"ocr", "scanned", "pdf", "extract", "bounding", "tables", "png", "rendering", "raster"}),
    ),
    (
        frozenset({"quiz", "drill", "mock", "exam", "blueprint", "mcq", "adaptive"}),
        frozenset({"tạo quiz", "trắc nghiệm", "luyện đề", "tạo đề", "ôn tập tài liệu", "kiểm tra"}),
        frozenset({"quiz", "drill", "adaptive", "exam", "mcq", "blueprint"}),
    ),
    (
        frozenset({"flashcard", "flashcards", "anki", "cloze", "spaced"}),
        frozenset({"thẻ nhớ", "ghi nhớ", "tạo flashcard", "xuất anki"}),
        frozenset({"flashcard", "flashcards", "anki", "cloze", "spaced", "repetition"}),
    ),
    (
        frozenset({"mermaid", "diagram", "diagrams", "state", "sequence", "flowchart", "obsidian", "markdown"}),
        frozenset({"sơ đồ", "lưu đồ", "trạng thái", "kiến thức", "liên kết"}),
        frozenset({"mermaid", "diagram", "diagrams", "state", "sequence", "flowchart", "markdown", "knowledge"}),
    ),
    (
        frozenset({"drawio", "wireframe", "mockup", "topology", "architecture"}),
        frozenset({"kiến trúc", "sơ đồ mạng", "wireframe", "drawio"}),
        frozenset({"drawio", "architecture", "wireframe", "mockup", "network", "diagram"}),
    ),
    (
        frozenset({"matplotlib", "seaborn", "plotly", "plot", "plots", "histogram", "histograms", "heatmap", "heatmaps", "chart", "charts", "figure", "figures", "statistical"}),
        frozenset({"biểu đồ", "đồ thị", "thống kê", "phân bố"}),
        frozenset({"matplotlib", "seaborn", "plotly", "plot", "plots", "histograms", "heatmaps", "statistical", "figures", "distributions", "scientific"}),
    ),
    (
        frozenset({"html", "interactive", "demo", "explorer", "stepper", "anatomy", "canvas", "offline"}),
        frozenset({"mô phỏng", "trực quan", "tương tác", "trực quan hóa", "soi cấu trúc", "cơ chế"}),
        frozenset({"html", "offline-html", "interactive", "visualization", "simulation", "stepper", "explorer", "svg", "active-recall", "anatomy"}),
    ),
    (
        frozenset({"latex", "pandoc", "ptit"}),
        frozenset({"báo cáo", "tiểu luận", "xuất pdf"}),
        frozenset({"latex", "pandoc", "report", "ptit"}),
    ),
    (
        frozenset({"xlsx", "excel", "csv", "spreadsheet", "spreadsheets", "workbook", "sheet", "tabular"}),
        frozenset({"bảng tính", "file excel", "xuất excel", "xuất csv", "tạo bảng tính"}),
        frozenset({"xlsx", "csv", "tsv", "spreadsheet", "tabular", "xlsm"}),
    ),
)

_FORMAT_TOKENS = frozenset({"pdf", "docx", "pptx", "xlsx", "csv", "tsv", "md", "markdown"})
_SPREADSHEET_SKILL_NAMES = frozenset({"xlsx"})


def _require_strict_int(value: Any, field: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{field} must be an integer")
    return value


def _validate_roots_arg(roots: Any, field: str) -> list[Path] | None:
    if roots is None:
        return None
    if not isinstance(roots, list):
        raise ValueError(f"{field} must be a list of directory paths")
    paths: list[Path] = []
    for item in roots:
        if not isinstance(item, (str, Path)):
            raise ValueError(f"{field} entries must be directory paths")
        if isinstance(item, str) and not item.strip():
            raise ValueError(f"{field} entries must not be empty")
        paths.append(Path(item))
    return paths


def _resolve_workspace_skill_dirs(workspace_roots: list[Path] | None) -> list[Path]:
    bases = workspace_roots if workspace_roots is not None else [Path.cwd()]
    dirs: list[Path] = []
    seen: set[Path] = set()
    for base in bases:
        candidates = [base.joinpath(*parts) for parts in _VALID_WORKSPACE_SUBDIRS]
        if base.name == "skills" or any(
            child.is_dir() and not child.name.startswith(".") and (child / "SKILL.md").is_file()
            for child in (base.iterdir() if base.is_dir() else ())
        ):
            candidates.append(base)
        for cand in candidates:
            if cand.is_dir():
                resolved = cand.resolve()
                if resolved not in seen:
                    seen.add(resolved)
                    dirs.append(cand)
    return dirs


def _resolve_global_skill_dirs(global_roots: list[Path] | None, include_global: bool) -> list[Path]:
    if not include_global:
        return []
    if global_roots is not None:
        candidates = list(global_roots)
    else:
        home = Path.home()
        candidates = [
            home / ".agents" / "skills",
            home / ".claude" / "skills",
            home / ".codex" / "skills",
            home / ".gemini" / "antigravity" / "skills",
        ]
        plugins_dir = home / ".gemini" / "config" / "plugins"
        if plugins_dir.is_dir():
            for sub in sorted(plugins_dir.iterdir()):
                skills_sub = sub / "skills"
                if skills_sub.is_dir():
                    candidates.append(skills_sub)

    dirs: list[Path] = []
    seen: set[Path] = set()
    for cand in candidates:
        if cand.is_dir():
            resolved = cand.resolve()
            if resolved not in seen:
                seen.add(resolved)
                dirs.append(cand)
    return dirs


def _unquote_yaml_scalar(raw: str) -> str:
    val = raw.strip()
    if len(val) >= 2 and val[0] == val[-1] and val[0] in {"'", '"'}:
        return val[1:-1]
    return val


def _strip_yaml_comment(raw: str) -> str:
    val = raw.strip()
    if not val or val[0] in {"'", '"', ">", "|"}:
        return val
    return re.sub(r"\s+#.*$", "", val).strip()


def _parse_frontmatter(skill_md: Path) -> tuple[str, str, list[str], str]:
    raw_text = skill_md.read_text(encoding="utf-8", errors="ignore")
    lines = raw_text.splitlines()
    name = skill_md.parent.name
    description = ""
    tags: list[str] = []
    body_start_idx = 0

    if lines and lines[0].strip() == "---":
        fm_lines: list[str] = []
        for idx in range(1, len(lines)):
            if lines[idx].strip() == "---":
                body_start_idx = idx + 1
                break
            fm_lines.append(lines[idx])

        i = 0
        while i < len(fm_lines):
            line = fm_lines[i]
            match = re.match(r"^([A-Za-z0-9_-]+):\s*(.*)$", line)
            if not match:
                i += 1
                continue
            key, val = match.group(1), _strip_yaml_comment(match.group(2))
            if key == "name" and val:
                name = _unquote_yaml_scalar(val) or name
                i += 1
            elif key == "description":
                if re.match(r"^[>|][-+]?\d*$", val) or val == "":
                    block_lines: list[str] = []
                    j = i + 1
                    while j < len(fm_lines):
                        nxt = fm_lines[j]
                        if re.match(r"^[A-Za-z0-9_-]+:\s*", nxt):
                            break
                        if nxt.strip():
                            block_lines.append(nxt.strip())
                        j += 1
                    description = re.sub(r"\s+", " ", " ".join(block_lines)).strip()
                    i = j
                elif val[0] in {'"', "'"} and (len(val) == 1 or not val.endswith(val[0])):
                    quote = val[0]
                    parts = [val[1:].strip()]
                    j = i + 1
                    while j < len(fm_lines):
                        nxt_strip = fm_lines[j].strip()
                        if nxt_strip.endswith(quote) and not nxt_strip.endswith("\\" + quote):
                            parts.append(nxt_strip[:-1].strip())
                            j += 1
                            break
                        parts.append(nxt_strip)
                        j += 1
                    description = re.sub(r"\s+", " ", " ".join(parts)).strip()
                    i = j
                else:
                    description = _unquote_yaml_scalar(val)
                    i += 1
            elif key == "tags":
                if val.startswith("[") and val.endswith("]"):
                    tags = [_unquote_yaml_scalar(t) for t in val[1:-1].split(",") if t.strip()]
                    i += 1
                elif not val:
                    j = i + 1
                    tag_items: list[str] = []
                    while j < len(fm_lines):
                        nxt = fm_lines[j].strip()
                        if nxt.startswith("- "):
                            tag_items.append(_unquote_yaml_scalar(nxt[2:]))
                            j += 1
                        elif not nxt:
                            j += 1
                        else:
                            break
                    tags = tag_items
                    i = j
                else:
                    tags = [_unquote_yaml_scalar(val)]
                    i += 1
            else:
                i += 1

    body_text = "\n".join(lines[body_start_idx:])[:8000]
    return name, re.sub(r"\s+", " ", description).strip(), tags, body_text


def _classify_skill(name: str, description: str, body_text: str) -> tuple[str, str | None]:
    name_low = name.strip().lower()
    full_low = f"{description}\n{body_text}".lower()
    if name_low in _CONFLICT_SKILL_NAMES:
        return "suppressed_conflict", "Conflicts with os-lecturer built-in study tracking and pedagogy modes"
    for marker, reason in _CONFLICT_BODY_MARKERS:
        if marker in full_low:
            return "suppressed_conflict", reason
    if name_low in _OFF_DOMAIN_SKILL_NAMES:
        return "off_domain", "Off-domain skill for PTIT Operating Systems coursework"
    return "available", None


def _iter_skill_files(root_dir: Path) -> list[Path]:
    found: list[Path] = []
    visited_dirs: set[Path] = set()
    for dirpath, dirnames, filenames in os.walk(root_dir, followlinks=True):
        resolved_dir = Path(dirpath).resolve()
        if resolved_dir in visited_dirs:
            dirnames[:] = []
            continue
        visited_dirs.add(resolved_dir)
        dirnames[:] = sorted(
            d for d in dirnames if not d.startswith(".") and d not in {"__pycache__", "node_modules"}
        )
        if "SKILL.md" in filenames:
            found.append(Path(dirpath) / "SKILL.md")
    return sorted(found)


def _truncate_description(desc: str, max_len: int = 240) -> str:
    if len(desc) <= max_len:
        return desc
    cut = desc[:max_len].rstrip()
    if " " in cut and len(desc) > max_len and not desc[max_len].isspace():
        word_safe = cut.rsplit(" ", 1)[0]
        if len(word_safe) >= max_len // 2:
            return word_safe
    return cut


def _split_positive_description(desc: str) -> str:
    parts = re.split(
        r"(?:^|[.;!?]\s+|\s+)(?:Do\s+NOT\s+(?:trigger|use|activate)|NOT\s+for|Skip\s+(?:it\s+)?when)\b",
        desc,
        maxsplit=1,
        flags=re.IGNORECASE,
    )
    return parts[0].strip()


def _scan_scoped_dirs(
    dirs: list[Path],
    scope: str,
    seen_by_name: dict[str, dict[str, Any]],
    seen_files: set[Path],
) -> None:
    for root_dir in dirs:
        for skill_md in _iter_skill_files(root_dir):
            resolved_file = skill_md.resolve()
            if resolved_file in seen_files:
                continue
            seen_files.add(resolved_file)

            name, desc, tags, body_text = _parse_frontmatter(skill_md)
            key = name.lower()
            if key in seen_by_name:
                seen_by_name[key]["shadowed_count"] += 1
                continue
            status, reason = _classify_skill(name, desc, body_text)
            seen_by_name[key] = {
                "name": name,
                "scope": scope,
                "source_dir": str(root_dir),
                "skill_md": str(skill_md),
                "tags": tags,
                "description": _truncate_description(desc),
                "_positive_description": _split_positive_description(desc),
                "status": status,
                "reason": reason,
                "shadowed_count": 0,
            }


def _strip_internal_fields(entries: list[dict[str, Any]]) -> list[dict[str, Any]]:
    cleaned: list[dict[str, Any]] = []
    for entry in entries:
        copy = {k: v for k, v in entry.items() if not k.startswith("_")}
        cleaned.append(copy)
    return cleaned


def _collect_skill_inventory(
    workspace_roots: list[str | Path] | None = None,
    global_roots: list[str | Path] | None = None,
    extra_roots: list[str | Path] | None = None,
    include_global: bool = True,
) -> tuple[list[Path], list[Path], list[Path], list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]:
    if not isinstance(include_global, bool):
        raise ValueError("include_global must be a boolean")

    ws_bases = _validate_roots_arg(workspace_roots, "workspace_roots")
    gbl_bases = _validate_roots_arg(global_roots, "global_roots")
    ext_bases = _validate_roots_arg(extra_roots, "extra_roots") or []

    ws_dirs = _resolve_workspace_skill_dirs(ws_bases)
    extra_dirs = [p for p in ext_bases if p.is_dir()]
    gbl_dirs = _resolve_global_skill_dirs(gbl_bases, include_global)

    seen_by_name: dict[str, dict[str, Any]] = {}
    seen_files: set[Path] = set()
    _scan_scoped_dirs(ws_dirs, "workspace", seen_by_name, seen_files)
    _scan_scoped_dirs(extra_dirs, "extra", seen_by_name, seen_files)
    _scan_scoped_dirs(gbl_dirs, "global", seen_by_name, seen_files)

    all_entries = sorted(seen_by_name.values(), key=lambda item: item["name"].lower())
    available_entries = [item for item in all_entries if item["status"] == "available"]
    suppressed_entries = [item for item in all_entries if item["status"] != "available"]
    return ws_dirs, extra_dirs, gbl_dirs, all_entries, available_entries, suppressed_entries


def discover_skills(
    workspace_roots: list[str | Path] | None = None,
    global_roots: list[str | Path] | None = None,
    extra_roots: list[str | Path] | None = None,
    include_global: bool = True,
    include_suppressed: bool = False,
) -> dict[str, Any]:
    """Discover workspace and global skills dynamically, enforcing workspace precedence and conflict filtering."""
    if not isinstance(include_suppressed, bool):
        raise ValueError("include_suppressed must be a boolean")
    ws_dirs, extra_dirs, gbl_dirs, all_entries, available_entries, suppressed_entries = _collect_skill_inventory(
        workspace_roots=workspace_roots,
        global_roots=global_roots,
        extra_roots=extra_roots,
        include_global=include_global,
    )
    return {
        "workspace_dirs": [str(d) for d in ws_dirs],
        "extra_dirs": [str(d) for d in extra_dirs],
        "global_dirs": [str(d) for d in gbl_dirs],
        "total_discovered": len(all_entries),
        "available_count": len(available_entries),
        "suppressed_count": len(suppressed_entries),
        "skills": _strip_internal_fields(all_entries if include_suppressed else available_entries),
    }


def _tokenize(text: str) -> list[str]:
    return [tok for tok in re.split(r"[^\w-]+", text.lower()) if tok]


def _contains_exact_name(name_low: str, query_lower: str) -> bool:
    return bool(re.search(rf"(?<![\w-]){re.escape(name_low)}(?![\w-])", query_lower))


def _expand_query_terms(query: str) -> tuple[set[str], set[str]]:
    q_low = re.sub(r"\s+", " ", query.strip().lower())
    raw_tokens = set(_tokenize(q_low))
    for tok in list(raw_tokens):
        if "-" in tok:
            raw_tokens.update(part for part in tok.split("-") if part)
    alias_tokens: set[str] = set()
    for token_triggers, phrase_triggers, targets in _INTENT_ALIAS_GROUPS:
        if (raw_tokens & token_triggers) or any(phrase in q_low for phrase in phrase_triggers):
            alias_tokens.update(targets)
    alias_tokens -= raw_tokens
    return raw_tokens, alias_tokens


def _score_skill(
    skill: dict[str, Any],
    query_lower: str,
    raw_tokens: set[str],
    alias_tokens: set[str],
) -> tuple[float, list[str]]:
    name_low = skill["name"].lower()
    name_tokens = set(_tokenize(name_low))
    name_parts = set(name_low.replace("-", " ").split())
    tag_tokens = {tok for tag in skill["tags"] for tok in _tokenize(tag)}
    desc_tokens = set(_tokenize(skill.get("_positive_description", skill["description"])))
    has_task_tokens = bool(raw_tokens - _FORMAT_TOKENS)

    score = 0.0
    matched: list[str] = []
    matched_concepts: set[str] = set()

    if _contains_exact_name(name_low, query_lower):
        is_downweighted_format = name_low in _FORMAT_TOKENS and has_task_tokens and name_low not in _SPREADSHEET_SKILL_NAMES
        score += 3.0 if is_downweighted_format else 12.0
        matched.append(skill["name"])
        matched_concepts.add(name_low)

    for tok in sorted(raw_tokens):
        is_format_only = (
            tok in _FORMAT_TOKENS
            and has_task_tokens
            and not (name_low in _SPREADSHEET_SKILL_NAMES and tok in {"xlsx", "csv"})
        )
        hit = False
        if tok in name_tokens or tok in name_parts:
            score += 2.0 if is_format_only else 4.0
            hit = True
        if tok in tag_tokens:
            score += 1.5 if is_format_only else 4.5
            hit = True
        if tok in desc_tokens:
            score += 0.5 if is_format_only else 2.2
            hit = True
        if hit:
            matched.append(tok)
            if not is_format_only:
                matched_concepts.add(tok)

    for tok in sorted(alias_tokens):
        hit = False
        if tok in name_tokens or tok in name_parts:
            score += 2.5
            hit = True
        if tok in tag_tokens:
            score += 2.0
            hit = True
        if tok in desc_tokens:
            score += 1.0
            hit = True
        if hit:
            matched.append(tok)
            matched_concepts.add(tok)

    if matched_concepts:
        score += 1.2 * min(len(matched_concepts), 5)

    if score > 0 and skill["scope"] == "workspace":
        score += 0.2

    dedup_matched = list(dict.fromkeys(matched))
    return round(score, 2), dedup_matched


def select_skills(
    query: str,
    workspace_roots: list[str | Path] | None = None,
    global_roots: list[str | Path] | None = None,
    extra_roots: list[str | Path] | None = None,
    limit: int = 5,
    include_global: bool = True,
    include_suppressed: bool = False,
) -> dict[str, Any]:
    """Select top matching workspace/global skills for an OS study/task intent."""
    if not isinstance(query, str) or not query.strip():
        raise ValueError("query must not be empty")
    limit_val = _require_strict_int(limit, "limit")
    if limit_val <= 0:
        raise ValueError("limit must be positive")

    if not isinstance(include_suppressed, bool):
        raise ValueError("include_suppressed must be a boolean")

    _, _, _, all_entries, available_entries, suppressed_entries = _collect_skill_inventory(
        workspace_roots=workspace_roots,
        global_roots=global_roots,
        extra_roots=extra_roots,
        include_global=include_global,
    )

    query_lower = query.strip().lower()
    raw_tokens, alias_tokens = _expand_query_terms(query)
    scored: list[dict[str, Any]] = []

    for skill in all_entries:
        status = skill["status"]
        if status == "suppressed_conflict" and not include_suppressed:
            continue
        if (
            status == "off_domain"
            and not include_suppressed
            and not _contains_exact_name(skill["name"].lower(), query_lower)
        ):
            continue

        score, matched_terms = _score_skill(skill, query_lower, raw_tokens, alias_tokens)
        if score <= 0:
            continue
        candidate = {k: v for k, v in skill.items() if not k.startswith("_")}
        candidate["score"] = score
        candidate["matched_terms"] = matched_terms
        scored.append(candidate)

    scored.sort(
        key=lambda item: (
            -item["score"],
            0 if item["scope"] == "workspace" else (1 if item["scope"] == "extra" else 2),
            item["name"].lower(),
        )
    )

    return {
        "query": query.strip(),
        "available_count": len(available_entries),
        "suppressed_count": len(suppressed_entries),
        "candidates": scored[:limit_val],
    }
