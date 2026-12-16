"""Unit tests pinning the contract of scripts/export-conversation.py."""

from __future__ import annotations

import importlib.util
import io
from pathlib import Path
import sys

import pytest

from scripts.check_markdown import lint_bytes

SCRIPT_PATH = Path(__file__).resolve().parents[1] / "scripts" / "export-conversation.py"


def _load_module():
    spec = importlib.util.spec_from_file_location("export_conversation", SCRIPT_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _make_code_block(body_lines: int) -> str:
    body = "\n".join(f"x_{i} = {i}" for i in range(body_lines))
    return f"```python\n{body}\n```"


def test_code_block_preserved_verbatim_by_default() -> None:
    mod = _load_module()
    block = _make_code_block(58)  # 60 lines total including fences
    assert len(block.splitlines()) == 60

    assert mod.compress_code_block(block) == block
    assert "lines omitted" not in mod.compress_code_block(block)

    turns = [{"role": "agent", "category": "CODE", "content": f"Here is code:\n{block}"}]
    data = mod.compress(turns)
    assert data["artifacts"] == [block]


def test_code_block_truncates_only_with_max_code_lines() -> None:
    mod = _load_module()
    block = _make_code_block(58)  # 60 lines total

    truncated = mod.compress_code_block(block, max_code_lines=30)
    assert "lines omitted" in truncated
    assert "x_0 = 0" in truncated
    assert "x_57 = 57" in truncated
    assert "x_25 = 25" not in truncated


def test_report_includes_environment_rationale_and_artifact_columns() -> None:
    mod = _load_module()
    turns = [
        {"role": "user", "category": "GOAL", "content": "Goal: build retry helper."},
        {"role": "agent", "category": "DECISION", "content": "Agreed: use exponential backoff."},
    ]
    data = {
        "goals": ["Goal: build retry helper."],
        "decisions": ["Agreed: use exponential backoff."],
        "constraints": ["Use Python stdlib only."],
        "artifacts": ["```python\ndef retry(): pass\n```"],
    }
    report = mod.build_markdown_report(data, turns, "Retry Helper", "2026-12-16", 25, environment="CLI")
    assert "**Environment**: CLI" in report
    assert "| # | Decision | Rationale |" in report
    assert "| Artifact | Type | Description |" in report
    assert "## Key Decisions\n\n| # | Decision | Rationale |" in report
    assert "## Artifacts Produced\n\n| Artifact | Type | Description |" in report
    assert report.endswith("\n") and not report.endswith("\n\n")


@pytest.mark.parametrize(
    ("turns", "data"),
    [
        (
            [
                {"role": "user", "category": "GOAL", "content": "Goal: pick transport."},
                {
                    "role": "agent",
                    "category": "DECISION",
                    "content": "Decided: REST | gRPC bridge\nSecond line of detail | extra",
                },
            ],
            {
                "goals": ["Goal: pick transport."],
                "decisions": ["Decided: REST | gRPC bridge\nSecond line of detail | extra"],
                "constraints": ["Must stay stdlib-only."],
                "artifacts": ["```python\nx = 1 | 2\n```"],
            },
        ),
        (
            [],
            {"goals": [], "decisions": [], "constraints": [], "artifacts": []},
        ),
    ],
)
def test_report_passes_check_markdown_lint(turns: list[dict], data: dict) -> None:
    mod = _load_module()
    report = mod.build_markdown_report(data, turns, "Test Session", "2026-12-16", 0)
    assert "\n---\n" not in report
    assert "|---|---|" not in report
    assert "  \n" not in report
    assert lint_bytes(report.encode("utf-8")) == []


def test_report_avoids_trailing_whitespace_on_boundary_slice_and_empty_headers() -> None:
    mod = _load_module()
    boundary_turn = ("a" * 79) + " trailing words after column eighty"
    assert len(boundary_turn) > 80 and boundary_turn[79] == " "
    turns = [
        {"role": "user", "category": "GOAL", "content": "Goal: check lint hygiene."},
        {"role": "agent", "category": "DECISION", "content": boundary_turn},
        {"role": "user", "category": "DECISION", "content": "   "},
    ]
    lang_boundary = ("x" * 39) + " extra"
    data = {
        "goals": ["Goal: check lint hygiene."],
        "decisions": [boundary_turn],
        "constraints": [],
        "artifacts": [f"```{lang_boundary}\npass\n```"],
    }
    report = mod.build_markdown_report(data, turns, "", "2026-12-16", 10, environment="   ")
    assert "# Conversation Export: Exported Session" in report
    assert "**Environment**: CLI" in report
    assert f"Code block ({'x' * 39})" in report
    assert all(not line.endswith(" ") for line in report.splitlines())
    assert lint_bytes(report.encode("utf-8")) == []


def test_cli_supports_stdin_flag_and_rejects_file_plus_stdin() -> None:
    mod = _load_module()
    parser = mod.build_parser()

    args_stdin = parser.parse_args(["--stdin"])
    assert args_stdin.stdin is True
    assert args_stdin.file is None

    args_default = parser.parse_args([])
    assert args_default.file is None

    with pytest.raises(SystemExit) as exc:
        parser.parse_args(["--file", "x.txt", "--stdin"])
    assert exc.value.code == 2


def test_cli_runs_end_to_end_with_stdin(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys) -> None:
    mod = _load_module()
    sample = (
        "User: Goal: build a retry helper.\n\n"
        "Agent: Agreed: use exponential backoff with max 3 retries | cap 30s.\n\n"
        "User: Constraint: use Python stdlib only.\n\n"
        "User: Thanks!\n"
    )
    monkeypatch.setattr(sys, "stdin", io.StringIO(sample))
    rc = mod.main(["--stdin", "--out", str(tmp_path), "--title", "Retry Run"])
    assert rc == 0

    reports = list(tmp_path.glob("conversation-export-*.md"))
    assert len(reports) == 1
    raw_bytes = reports[0].read_bytes()
    assert b"\r\n" not in raw_bytes
    assert lint_bytes(raw_bytes) == []

    captured = capsys.readouterr()
    assert "[CONTEXT HANDOFF]" in captured.out
    assert "Retry Run" in captured.out


def test_multiline_items_preserved_in_prompt_and_report() -> None:
    mod = _load_module()
    data = {
        "goals": ["Goal:\nBuild retry helper\nwith jitter"],
        "decisions": ["Decided:\nUse exponential backoff"],
        "constraints": ["Constraint:\nPython stdlib only"],
        "artifacts": [],
    }
    prompt = mod.build_context_prompt(data, "Retry", "2026-12-16")
    assert "- Goal: Build retry helper with jitter" in prompt
    assert "- Constraint: Python stdlib only" in prompt
    assert "- Decided: Use exponential backoff" in prompt

    report = mod.build_markdown_report(data, [], "Retry", "2026-12-16", 20)
    assert "- Goal: Build retry helper with jitter" in report
    assert "- Constraint: Python stdlib only" in report
    assert "| 1 | Decided: Use exponential backoff |  |" in report
    assert lint_bytes(report.encode("utf-8")) == []


def test_extract_turns_normalizes_crlf_and_preserves_fenced_blank_lines() -> None:
    mod = _load_module()
    raw = (
        "User: Goal: add helper.\r\n\r\n"
        "Agent: Implementation:\r\n"
        "```python\r\n"
        "def add(a, b):\r\n"
        "    total = a + b\r\n"
        "\r\n"
        "    return total\r\n"
        "```\r\n\r\n"
        "User: Thanks!\r\n"
    )
    for sample in (raw, raw.replace("\r\n", "\n")):
        turns = mod.extract_turns(sample)
        assert len(turns) == 3
        assert "\r" not in turns[1]["content"]
        assert turns[1]["category"] == "CODE"
        data = mod.compress(turns)
        assert data["artifacts"] == [
            "```python\ndef add(a, b):\n    total = a + b\n\n    return total\n```"
        ]


def test_output_headers_and_summary_match_skill_contract() -> None:
    mod = _load_module()
    empty = {"goals": [], "decisions": [], "constraints": [], "artifacts": []}
    prompt = mod.build_context_prompt(empty, "Sync Check", "2026-12-16")
    assert "[CONTEXT HANDOFF]\nSession: Sync Check\nDate: 2026-12-16\n" in prompt

    report = mod.build_markdown_report(empty, [], "Sync Check", "2026-12-16", 0)
    assert "<summary>Click to expand extraction log</summary>" in report
    assert lint_bytes(report.encode("utf-8")) == []


def test_cli_file_and_environment_flags(tmp_path: Path, capsys) -> None:
    mod = _load_module()
    in_file = tmp_path / "chat.txt"
    in_file.write_text("User: Goal: verify file input.\n\nAgent: Agreed: use stdlib.\n", encoding="utf-8")
    out_dir = tmp_path / "out"
    rc = mod.main(["--file", str(in_file), "--out", str(out_dir), "--environment", "IDE", "--title", "File Run"])
    assert rc == 0
    report_path = next(out_dir.glob("conversation-export-*.md"))
    report_bytes = report_path.read_bytes()
    assert b"**Environment**: IDE" in report_bytes
    assert lint_bytes(report_bytes) == []
    assert "File Run" in capsys.readouterr().out


def test_cli_rejects_non_positive_max_code_lines() -> None:
    mod = _load_module()
    with pytest.raises(SystemExit) as exc:
        mod.main(["--max-code-lines", "0"])
    assert exc.value.code == 2


def test_tilde_fenced_code_block_with_blank_lines_extracted_and_lint_clean() -> None:
    mod = _load_module()
    expected_block = "~~~python\ndef greet(name):\n    msg = f'hi {name}'\n\n    return msg\n~~~"
    raw = f"User: Goal: add greeting.\n\nAgent: Here is the helper:\n{expected_block}\n\nUser: Thanks!\n"
    for sample in (raw, raw.replace("\n", "\r\n")):
        turns = mod.extract_turns(sample)
        assert len(turns) == 3
        assert turns[1]["category"] == "CODE"
        data = mod.compress(turns)
        assert data["artifacts"] == [expected_block]
        assert data["decisions"] == ["Here is the helper:"]
        prompt = mod.build_context_prompt(data, "Tilde Test", "2026-12-16")
        assert "- artifact-1: python" in prompt
        report = mod.build_markdown_report(data, turns, "Tilde Test", "2026-12-16", 30)
        assert "| artifact-1 | code | Code block (python) |" in report
        assert lint_bytes(report.encode("utf-8")) == []
