"""Unit tests pinning the contract of scripts/export-conversation.py."""

from __future__ import annotations

import importlib.util
import io
import json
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


def test_v2_subcommands_root_filtering_redaction_and_audit(tmp_path: Path, capsys) -> None:
    mod = _load_module()
    root = tmp_path / "logs"
    root.mkdir()
    (root / "thread-a.jsonl").write_text(
        "\n".join(
            [
                json.dumps({"step_index": 0, "role": "user", "content": "Goal: check token=sk-proj-abcdefghijklmnopqrstuvwxyz123456"}),
                json.dumps({"step_index": 1, "role": "assistant", "content": "Agreed: keep stdlib only."}),
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    (root / "thread-b.jsonl").write_text('{"step_index": 0, "content": "broken', encoding="utf-8")

    assert mod.main(["list", "--root", str(root), "--format", "json"]) == 0
    rows = json.loads(capsys.readouterr().out)
    assert len(rows) == 2

    assert mod.main(["search", "stdlib", "--root", str(root), "--format", "json"]) == 0
    hits = json.loads(capsys.readouterr().out)
    assert len(hits) == 1 and hits[0]["conversation_id"] == "thread-a"

    assert mod.main(["read", "thread-a", "--root", str(root), "--user-only", "--format", "json"]) == 0
    rec = json.loads(capsys.readouterr().out)
    assert rec["step_count"] == 1
    assert rec["redactions"] == 1
    assert "abcdefghijklmnopqrstuvwxyz123456" not in json.dumps(rec)

    assert mod.main(["read", "thread-a", "--root", str(root), "--no-redact", "--format", "json"]) == 0
    raw_rec = json.loads(capsys.readouterr().out)
    assert raw_rec["redactions"] == 0
    assert "abcdefghijklmnopqrstuvwxyz123456" in json.dumps(raw_rec)

    out_dir = tmp_path / "exports"
    assert mod.main(["export", "thread-a", "--root", str(root), "--out", str(out_dir), "--format", "md"]) == 0
    meta = json.loads(capsys.readouterr().out)
    md_bytes = Path(meta["output"]).read_bytes()
    assert b"\r\n" not in md_bytes
    assert b"abcdefghijklmnopqrstuvwxyz123456" not in md_bytes
    assert b"[REDACTED]" in md_bytes

    ho_dir = tmp_path / "handoff"
    assert mod.main(["handoff", "--conversation-id", "thread-a", "--root", str(root), "--out", str(ho_dir)]) == 0
    ho_out = capsys.readouterr().out
    assert "[CONTEXT HANDOFF]" in ho_out
    assert "abcdefghijklmnopqrstuvwxyz123456" not in ho_out

    assert mod.main(["audit", "--root", str(root), "--format", "json"]) == 0
    audit = json.loads(capsys.readouterr().out)
    assert audit["total_files"] == 2
    assert audit["content_complete"] == 1
    assert audit["real_gaps"] == 1
    assert audit["malformed_lines"] == 1


def test_b1_library_regressions_multiparagraph_warnings_roles_and_legacy_error(
    tmp_path: Path, capsys
) -> None:
    mod = _load_module()
    root = tmp_path / "logs"
    root.mkdir()
    (root / "mixed.jsonl").write_text(
        "\n".join(
            [
                json.dumps({"step_index": 0, "source": "USER_EXPLICIT", "type": "USER_INPUT", "content": "Goal: first.\n\nSecond paragraph."}),
                json.dumps({"step_index": 1, "source": "MODEL", "type": "GENERIC", "content": "RAW_TOOL_DUMP"}),
                json.dumps({"step_index": 2, "source": "SYSTEM", "type": "SYSTEM_MESSAGE", "content": "SYS_DUMP"}),
                json.dumps({"step_index": 3, "source": "MODEL", "type": "PLANNER_RESPONSE", "content": "Agreed: done.\n\nUser: quoted line."}),
            ]
        )
        + "\n{broken_tail",
        encoding="utf-8",
    )

    ho_dir = tmp_path / "ho"
    assert mod.main(["handoff", "--conversation-id", "mixed", "--root", str(root), "--out", str(ho_dir)]) == 0
    cap = capsys.readouterr()
    assert "malformed JSONL line" in cap.err
    assert "Turns processed: 2" in cap.out
    assert "RAW_TOOL_DUMP" not in cap.out and "SYS_DUMP" not in cap.out
    ho_md = next(ho_dir.glob("conversation-export-*.md")).read_text(encoding="utf-8")
    assert "## Notes" in ho_md and "malformed JSONL line" in ho_md

    # Mutually exclusive audit_generic (1 file with valid steps + bad line -> real_gaps=1, content_complete=0)
    assert mod.main(["audit", "--root", str(root), "--format", "json"]) == 0
    audit = json.loads(capsys.readouterr().out)
    assert audit["total_files"] == 1 and audit["content_complete"] == 0 and audit["real_gaps"] == 1

    # Missing legacy --file exits cleanly with code 1
    assert mod.main(["--file", str(tmp_path / "nope.txt"), "--out", str(tmp_path)]) == 1
    assert "Error:" in capsys.readouterr().err


def test_r2_shared_helper_regressions_in_repo(tmp_path: Path, capsys) -> None:
    mod = _load_module()
    scripts_dir = str(SCRIPT_PATH.parent)
    if scripts_dir not in sys.path:
        sys.path.insert(0, scripts_dir)
    from adapters.plaintext import _normalize_role, read_generic, read_jsonl_file
    from redact import redact_text

    # B1-06: standalone token= and idempotent re-redaction
    r_tok, n_tok = redact_text("token=mysecrettoken999")
    assert n_tok == 1 and "mysecrettoken999" not in r_tok and "[REDACTED]" in r_tok
    r_again, n_again = redact_text(r_tok)
    assert r_again == r_tok and n_again == 0

    # B1-07: word-boundary role matching
    assert _normalize_role("main", "") == "system"
    assert _normalize_role("email", "") == "system"
    assert _normalize_role("detail", "") == "system"
    assert _normalize_role("ai", "") == "assistant"

    # B1-08: JSON null stays empty string
    null_path = tmp_path / "nulls.jsonl"
    null_path.write_text(
        json.dumps({"step_index": 0, "role": "assistant", "content": None, "thinking": None}) + "\n",
        encoding="utf-8",
    )
    nsteps, _ = read_jsonl_file(null_path)
    assert nsteps[0].content == "" and nsteps[0].thinking == ""

    # B1-09: path traversal rejected before reading
    outside = tmp_path / "outside.jsonl"
    outside.write_text(json.dumps({"step_index": 0, "role": "user", "content": "nope"}) + "\n", encoding="utf-8")
    root = tmp_path / "logs"
    root.mkdir()
    with pytest.raises(FileNotFoundError):
        read_generic(root, "../outside.jsonl")

    # B1-05: export --format json --max-chars meta truncated matches written file
    (root / "big.jsonl").write_text(
        "\n".join(
            [
                json.dumps({"step_index": 0, "role": "user", "content": "first message " * 10}),
                json.dumps({"step_index": 1, "role": "assistant", "content": "second message " * 10}),
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    out_dir = tmp_path / "ex"
    assert mod.main(["export", "big", "--root", str(root), "--out", str(out_dir), "--format", "json", "--max-chars", "80"]) == 0
    meta = json.loads(capsys.readouterr().out)
    payload = json.loads(Path(meta["output"]).read_text(encoding="utf-8"))
    assert meta["truncated"] == payload["truncated"] is True
