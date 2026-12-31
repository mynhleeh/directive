"""Contract tests for the streamlined Computer Network study workflow."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

AGENTS_DIR = Path(__file__).resolve().parents[3]
CN_MENTOR_DIR = AGENTS_DIR / "agents" / "cn-mentor"
RULES_DIR = AGENTS_DIR / "rules"
EXPECTED_TOOLS = [
    "read_file", "write_file", "edit_file",
    "run_command", "ask_question", "search_web", "manage_task",
]


def _extract_frontmatter_tools(text: str) -> list[str]:
    lines = text.splitlines()
    end = lines.index("---", 1)
    tools: list[str] = []
    in_tools = False
    for line in lines[1:end]:
        if re.match(r"^tools:\s*$", line):
            in_tools = True
            continue
        if in_tools:
            match = re.match(r"^\s+-\s*(\S+)\s*$", line)
            if match:
                tools.append(match.group(1))
            elif line.strip():
                break
    return tools


def test_modular_visualizer_contract_removed() -> None:
    assert not (CN_MENTOR_DIR / "references" / "modular-visualizer-contract.md").exists()


def _split_md_cells(line: str) -> list[str] | None:
    stripped = line.strip()
    if not stripped.startswith("|"):
        return None
    parts: list[str] = []
    buf: list[str] = []
    backslashes = 0
    last_was_delim = False
    for ch in stripped:
        if ch == "|" and backslashes % 2 == 0:
            parts.append("".join(buf))
            buf.clear()
            last_was_delim = True
        else:
            buf.append(ch)
            last_was_delim = False
        backslashes = backslashes + 1 if ch == "\\" else 0
    parts.append("".join(buf))
    parts = parts[1:]
    if last_was_delim and parts:
        parts = parts[:-1]
    return [c.strip() for c in parts] if parts else None


def _validate_syllabus_map_text(text: str) -> list[str]:
    assert "Visualizer Module" not in text
    assert "visualizers/chapters/" not in text

    unit_re = re.compile(r"^C\d+\s+P\d+-K\d+$")
    delim_re = re.compile(r"^:?-{3,}:?$")
    expected_header = ["Unit ID", "Slides (Unique)", "Focus", "Core Topics"]
    header_count = 0
    in_unit_table = False
    units: list[str] = []
    for line in text.splitlines():
        cells = _split_md_cells(line)
        if not cells:
            in_unit_table = False
            continue
        if cells[0] == "Unit ID":
            assert cells == expected_header, f"Unexpected unit table header: {cells}"
            header_count += 1
            in_unit_table = True
            continue
        if not in_unit_table:
            continue
        if all(delim_re.fullmatch(cell) for cell in cells):
            continue
        first = cells[0].strip("`").strip()
        assert unit_re.fullmatch(first), f"Malformed unit ID in Unit ID table: {first!r}"
        assert len(cells) == 4, f"Expected 4 columns for {first}, got {len(cells)}"
        units.append(first)

    assert header_count >= 1
    assert len(units) >= 1
    assert any(u.startswith("C1 ") for u in units), "Expected at least one Chapter 1 unit in syllabus-map.md"
    normalized = [" ".join(u.split()).lower() for u in units]
    assert len(normalized) == len(set(normalized)), "Duplicate unit IDs in syllabus-map.md"
    return units


def test_syllabus_map_four_columns_and_tracker_pattern() -> None:
    text = (CN_MENTOR_DIR / "references" / "syllabus-map.md").read_text(encoding="utf-8")
    units = _validate_syllabus_map_text(text)
    assert sum(u.startswith("C1 ") for u in units) == 7, "Expected 7 confirmed Chapter 1 units"
    assert sum(u.startswith("C2 ") for u in units) == 8, "Expected 8 confirmed Chapter 2 units"
    assert sum(u.startswith("C3 ") for u in units) == 8, "Expected 8 confirmed Chapter 3 units"
    assert len(units) >= 23, f"Expected at least 23 confirmed units across Chapters 1-3+, got {len(units)}"


def test_syllabus_validator_accepts_escaped_pipes_and_future_chapters() -> None:
    base = (CN_MENTOR_DIR / "references" / "syllabus-map.md").read_text(encoding="utf-8")
    base_units = _validate_syllabus_map_text(base)
    extended = (
        base
        + "\n### Chapter 99 (`lecture/99-synthetic.pdf`, 20 pages)\n\n"
        + "| Unit ID | Slides (Unique) | Focus | Core Topics |\n"
        + "| --- | --- | --- | --- |\n"
        + r"| `C99 P1-K1` | 1–10 (8) | Concept | HTTP GET \| POST methods, escape tail \\|"
        + "\n"
        + "| `C99 P1-K2` | 11–20 (8) | Quantitative | Persistent vs. non-persistent RTT |\n"
    )
    units = _validate_syllabus_map_text(extended)
    assert units == base_units + ["C99 P1-K1", "C99 P1-K2"]

    duplicated = extended + "| `C99  P1-K1` | 21–25 (4) | Concept | Duplicate unit |\n"
    with pytest.raises(AssertionError):
        _validate_syllabus_map_text(duplicated)

    malformed = extended + "| `C99 P1_K3` | 26–30 (4) | Concept | Malformed unit ID |\n"
    with pytest.raises(AssertionError):
        _validate_syllabus_map_text(malformed)


def test_agent_contract_v42_chunked_teaching_5w1h_and_adhoc_visualizer() -> None:
    text = (CN_MENTOR_DIR / "agent.md").read_text(encoding="utf-8")
    lower = text.lower()
    assert "name: cn-mentor" in text
    assert "version: 4.2.0" in text
    assert _extract_frontmatter_tools(text) == EXPECTED_TOOLS
    assert re.search(r"`tracker_state_path`?:\s*`?study-state\.json`", text)
    assert "100% canonical english" in lower
    assert "0 vietnamese glosses" in lower
    assert "Q<N>:" in text
    assert "Chưa chắc — gợi ý / giải thích giúp mình" in text
    assert "Bỏ qua câu này" in text
    assert "## Tổng kết phiên quiz" in text
    assert "READ SLIDES" in text and "LEARN / Q&A" in text and "MASTERY-LOOP" in text
    assert "DECOMPOSE" in text and "GUIDE & INSPECT" in text and "STATIC PREP" in text
    assert "ADHOC VISUALIZER" in text
    assert "interactive-visualizer" in lower
    assert "packaging: single" in lower
    assert "forbid `modular` web shells" in lower
    assert "visualizers/standalone/" in text
    assert "mermaid" in lower and "ascii" in lower
    adhoc_line = next(line.lower() for line in text.splitlines() if "adhoc visualizer" in line.lower())
    assert "0 files created" in adhoc_line
    assert adhoc_line.index("0 files created") < adhoc_line.index("packaging: single")
    assert "python -b .agents/skills/interactive-visualizer/scripts/validate_visualizer.py" in adhoc_line
    assert "--mode map" in adhoc_line
    assert "non-spoil" in lower
    assert "goal-backward" in lower and "memory hook" in lower
    assert "landmark" in lower and ("deduction" in lower or "suy luận" in lower)

    learn_line = next(line.lower() for line in text.splitlines() if "2. learn / q&a" in line.lower())
    assert "pacing_mode: chunked-progressive" in learn_line
    assert "5w1h" in learn_line
    assert "là cái gì" in learn_line
    assert "new-concept-on-arrival" in learn_line or "new concept" in learn_line
    assert re.search(
        r"without literal q&a labels[^)]*what\?\s*/\s*why\?\s*/\s*how\?[^)]*là cái gì\?\s*/\s*tại sao\?",
        learn_line,
    ), "LEARN / Q&A must forbid literal Q&A labels in both English and Vietnamese"
    assert re.search(
        r"(?:0\s+`?ask_question`?|no\s+`?ask_question`?)[^.)]*chunk transition",
        learn_line,
    ), "LEARN / Q&A must explicitly forbid ask_question widgets for chunk transitions"
    assert "plain-text pause" in learn_line and "tiếp" in learn_line
    assert "semicolon" in learn_line and "25–30" in learn_line
    assert "tóm tắt 1 lượt" in learn_line
    assert re.search(r"mermaid`?\s+conditional\s*\(<=\s*8\s+nodes", learn_line)
    assert "5-slot goal-backward deductive flow verbatim" not in learn_line

    assert any(
        "[open oral]" in line.lower() and "vietnamese" in line.lower()
        for line in text.splitlines()
    ), "Oral Viva override must declare Vietnamese default alongside [Open Oral]"

    forbidden = (
        "knowledge-logs/study-state.json",
        "modular-visualizer",
        "packaging: modular",
        "visualize & insights",
        "unit blueprint",
        "simple-english",
        "simple english",
        "english fix:",
        "trả lời bằng tiếng việt",
        "visualizers/chapters/",
    )
    for token in forbidden:
        assert token not in lower, f"Forbidden legacy token in agent.md: {token}"


def test_rules_clean_of_legacy_visualizer_and_simple_english_contracts() -> None:
    rule_names = (
        "core-collaboration-charter.rule.md",
        "chat-issue-presentation.rule.md",
        "knowledge-grounding-and-citation.rule.md",
    )
    forbidden = (
        "knowledge-logs/study-state.json",
        "modular-visualizer",
        "packaging: modular",
        "visualize & insights",
        "unit blueprint",
        "simple-english",
        "simple english",
        "english fix:",
        "trả lời bằng tiếng việt",
        "visualizers/chapters/",
    )
    for name in rule_names:
        text = (RULES_DIR / name).read_text(encoding="utf-8")
        lower = text.lower()
        for token in forbidden:
            assert token not in lower, f"Forbidden legacy token in {name}: {token}"

    chat_text = (RULES_DIR / "chat-issue-presentation.rule.md").read_text(encoding="utf-8")
    assert re.search(r"\bPRACTICE\b", chat_text) is None
    chat_lower = chat_text.lower()
    assert "ascii" in chat_lower and "mermaid" in chat_lower
    assert "0 files created" in chat_lower
    assert chat_lower.index("0 files created") < chat_lower.index("single-file `.html`")
    assert "chunked-progressive" in chat_lower
    assert "5w1h" in chat_lower
    assert "là cái gì" in chat_lower
    assert re.search(
        r"without[^.]*literal q&a labels[^.]*what\?\s*/\s*why\?\s*/\s*how\?[^.]*là cái gì\?\s*/\s*tại sao\?",
        chat_lower,
    ), "chat-issue-presentation.rule.md must forbid literal Q&A labels in both English and Vietnamese"
    assert re.search(
        r"(?:0\s+`?ask_question`?|no\s+`?ask_question`?)[^.)]*chunk transition",
        chat_lower,
    ), "chat-issue-presentation.rule.md must explicitly forbid ask_question widgets for chunk transitions"
    assert "tóm tắt 1 lượt" in chat_lower
    assert re.search(
        r"mermaid`?\s*<=\s*8\s+nodes\s+in\s+learn\s*/\s*q&a[^)]*<=\s*10\s+under\s+explicit\s+visualization",
        chat_lower,
    ), "chat-issue-presentation.rule.md must reconcile <= 8 LEARN / Q&A cap with <= 10 explicit visualization cap"
    assert "semicolon" in chat_lower
    assert "25–30" in chat_lower and "1–2 short lines" in chat_lower

    charter_lower = (RULES_DIR / "core-collaboration-charter.rule.md").read_text(encoding="utf-8").lower()
    assert "chunked-progressive" in charter_lower or "part-by-part" in charter_lower
    assert "5w1h" in charter_lower


def test_charter_and_grounding_declare_root_tracker_and_readonly_visualizers() -> None:
    charter = (RULES_DIR / "core-collaboration-charter.rule.md").read_text(encoding="utf-8")
    grounding = (RULES_DIR / "knowledge-grounding-and-citation.rule.md").read_text(encoding="utf-8")
    assert "study-state.json" in charter
    assert "study-state.json" in grounding
    assert "visualizers/standalone/" in charter
    assert "visualizers/standalone/" in grounding
    assert any(
        "visualizers/" in line
        and "read-only" in line.lower()
        and "never create, edit, or overwrite" in line.lower()
        and all(part in line for part in ("index.html", "shared/", "chapters/", "tests/"))
        for line in charter.splitlines()
    ), "Charter must forbid creating, editing, or overwriting v1 visualizers/ assets"
