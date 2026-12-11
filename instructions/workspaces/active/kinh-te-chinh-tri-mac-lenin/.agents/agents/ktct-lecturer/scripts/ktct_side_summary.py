"""Read-only Antigravity side-question transcript summary parser for ktct-lecturer."""

from __future__ import annotations

import json
from pathlib import Path
import re
from typing import Any

_SKIP_CUES = ("bỏ qua câu này", "skip this question")
_UNSURE_CUES = ("chưa chắc — gợi ý", "not sure — give me a hint")
_STANDALONE_STOP_RE = re.compile(
    r"^\s*(dừng(?:\s+và\s+tổng\s+kết)?(?:\s+lại)?|chuyển\s+đơn\s+vị|stop)\s*[.!?]*\s*$",
    flags=re.IGNORECASE,
)
_TRAILING_STOP_RE = re.compile(
    r"(?:^|[,;\n.])\s*(?:nếu\s+[\w\s]+?\s+(?:thì\s+)?(?:hãy\s+)?|hãy\s+)?(dừng(?:\s+và\s+tổng\s+kết)?|chuyển\s+đơn\s+vị|stop)(?:\s+lại)?\s*[.!?]*\s*$",
    flags=re.IGNORECASE,
)


def _default_brain_dir() -> Path:
    return Path.home() / ".gemini" / "antigravity" / "brain"


def _pick_log_file(directory: Path, relative_candidates: tuple[Path, ...]) -> Path | None:
    for rel in relative_candidates:
        path = directory / rel
        if path.is_file() and (not rel.name.endswith("_full.jsonl") or path.stat().st_size > 0):
            return path
    return None


def _resolve_transcript_path(session: str | Path, brain_dir: str | Path | None = None) -> Path:
    candidate = Path(session)
    if candidate.is_file():
        return candidate
    if candidate.is_dir():
        picked = _pick_log_file(
            candidate,
            (
                Path(".system_generated/logs/transcript_full.jsonl"),
                Path(".system_generated/logs/transcript.jsonl"),
                Path("transcript_full.jsonl"),
                Path("transcript.jsonl"),
            ),
        )
        if picked is not None:
            return picked
    root = Path(brain_dir) if brain_dir is not None else _default_brain_dir()
    resolved = _pick_log_file(
        root / str(session).strip() / ".system_generated" / "logs",
        (Path("transcript_full.jsonl"), Path("transcript.jsonl")),
    )
    if resolved is None:
        raise FileNotFoundError(f"Side-session transcript not found: {session}")
    return resolved


def _load_jsonl_records(path: Path) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    with path.open(encoding="utf-8-sig", errors="replace") as fh:
        for raw_line in fh:
            line = raw_line.strip()
            if not line:
                continue
            try:
                parsed = json.loads(line)
            except json.JSONDecodeError:
                continue
            if isinstance(parsed, dict):
                records.append(parsed)
    return records


def _extract_user_prompts(records: list[dict[str, Any]]) -> list[str]:
    prompts: list[str] = []
    for rec in records:
        if rec.get("type") != "USER_INPUT":
            continue
        raw = str(rec.get("content") or "")
        body = raw.split("<USER_REQUEST>", 1)[1].split("</USER_REQUEST>", 1)[0].strip() if "<USER_REQUEST>" in raw else raw.strip()
        if body:
            prompts.append(body)
    return prompts


def _extract_ask_stem(tool_call: dict[str, Any]) -> str | None:
    if (tool_call.get("name") or tool_call.get("tool_name")) != "ask_question":
        return None
    args = tool_call.get("arguments") or tool_call.get("args") or {}
    if isinstance(args, str):
        try:
            args = json.loads(args)
        except json.JSONDecodeError:
            return None
    if not isinstance(args, dict):
        return None
    questions = args.get("questions")
    if isinstance(questions, str):
        try:
            questions = json.loads(questions)
        except json.JSONDecodeError:
            return None
    if isinstance(questions, list) and questions and isinstance(questions[0], dict):
        return str(questions[0].get("question") or "").strip() or None
    return None


def _extract_answer_text(record: dict[str, Any]) -> str | None:
    raw = str(record.get("content") or "").strip()
    if not raw or not re.search(r"(?m)^A\d+\s*:", raw):
        return None
    body_lines: list[str] = []
    in_answer = False
    for ln in raw.splitlines():
        stripped = ln.strip()
        if not in_answer:
            if re.match(r"^A\d+\s*:", stripped):
                in_answer = True
                body_lines.append(re.sub(r"^A\d+\s*:\s*", "", stripped))
        elif stripped:
            body_lines.append(stripped)
    text = " ".join(part for part in body_lines if part).strip()
    return text or None


def _detect_stop_cue(text: str) -> str | None:
    m = _STANDALONE_STOP_RE.match(text) or _TRAILING_STOP_RE.search(text)
    if m:
        return text[m.start(1) : m.end(1)]
    return None


def _is_standalone_stop_command(text: str) -> bool:
    return bool(_STANDALONE_STOP_RE.match(text))


_CANONICAL_ERROR_TYPES = (
    "Concept Confusion",
    "Formula / Sign Error",
    "Policy / Historical Slip",
    "Keyword Trap",
)


_DIAG_STOP_RE = re.compile(
    r"^(?:#{1,6}\s+(?:Tổng kết\b|Quiz Session Summary\b)|(?:Câu\s+\d+|Q\d+)\s*[:.]|[-*_]{3,}$)",
    re.IGNORECASE,
)


def _collect_diagnosis_lines(lines: list[str], *, max_lines: int = 12) -> list[str]:
    if not lines:
        return []
    collected = [lines[0]]
    for ln in lines[1:max_lines]:
        if _DIAG_STOP_RE.match(ln):
            break
        collected.append(ln)
    return collected


def _extract_canonical_paren_errors(header_lines: list[str]) -> str | None:
    snippet = "\n".join(header_lines)
    found: list[tuple[int, str]] = []
    lowered = snippet.lower()
    for canonical in _CANONICAL_ERROR_TYPES:
        idx = lowered.find(canonical.lower())
        if idx != -1:
            found.append((idx, canonical))
    if not found:
        return None
    found.sort(key=lambda item: item[0])
    return " + ".join(label for _, label in found)


def _parse_verdict_and_error(content: str) -> tuple[str | None, str | None, str]:
    lines = [ln.strip() for ln in content.splitlines() if ln.strip()]
    if not lines:
        return None, None, ""
    head = lines[0]
    head_lower = head.lower()
    head_clean = re.sub(r"^[`*_#\s]+", "", head_lower)

    verdict: str | None = None
    if "đúng một phần" in head_lower:
        verdict = "partial"
    elif "chưa chắc" in head_lower:
        verdict = "unsure"
    elif "⚠️" in head:
        verdict = "partial"
    elif (
        head_clean.startswith(("chuẩn xác", "correct"))
        or ("✅" in head and "❌" not in head)
    ):
        verdict = "correct"
    elif (
        "❌" in head
        or any(neg in head_lower for neg in ("chưa chuẩn xác", "không chuẩn xác", "chưa đúng", "không đúng", "vấp bẫy"))
        or re.match(r"^(?:sai(?:\s+rồi)?|incorrect)(?:\b|[:—(\s])", head_clean)
    ):
        verdict = "incorrect"

    if verdict is None:
        return None, None, ""

    diag_lines = _collect_diagnosis_lines(lines, max_lines=12)
    err_match = re.search(
        r"(?:Loại\s+lỗi|Lỗi|Error\s+type)\s*[*]*\s*:\s*[*]*\s*(?:`([^`]+)`|([^—|\n*)]+))",
        "\n".join(diag_lines),
        flags=re.IGNORECASE,
    )
    error_type = (err_match.group(1) or err_match.group(2) or "").strip() if err_match else None
    if not error_type and verdict in {"partial", "incorrect"}:
        error_type = _extract_canonical_paren_errors(diag_lines)
    return verdict, (error_type or None), head


def _extract_closure_meta(content: str) -> tuple[str | None, str | None]:
    summary_heading: str | None = None
    mastery_verdict: str | None = None
    for ln in content.splitlines():
        s = ln.strip()
        if summary_heading is None and re.match(r"^#{1,3}\s+(?:Tổng kết\b|Quiz Session Summary\b)", s, flags=re.IGNORECASE):
            summary_heading = s
        if mastery_verdict is None and ("phán quyết kiểm chứng" in s.lower() or "verification verdict" in s.lower()):
            cleaned = re.sub(
                r"^[-\s]*(?:\*\*)?(?:Phán quyết kiểm chứng|Verification Verdict)\s*:?(?:\*\*)?\s*:?\s*",
                "",
                s,
                flags=re.IGNORECASE,
            )
            mastery_verdict = cleaned.strip() or None
    return summary_heading, mastery_verdict


def _is_intermediate_tool_turn(content: str, ask_stems: list[str], tool_calls: list[Any], verdict: str | None, summary_heading: str | None) -> bool:
    if ask_stems or verdict is not None or summary_heading is not None:
        return False
    return bool(tool_calls)


def _apply_turn_outcome(
    state: dict[str, Any],
    stem: str,
    answer: str,
    response_content: str,
    *,
    at_eof: bool = False,
) -> None:
    verdict, error_type, diag = _parse_verdict_and_error(response_content)
    ans_cue = _detect_stop_cue(answer)

    ans_lower = answer.lower()
    if verdict is None and any(cue in ans_lower for cue in _UNSURE_CUES):
        verdict, error_type, diag = "unsure", None, diag

    if verdict is not None:
        if ans_cue:
            state["stop_trigger"] = ans_cue
        state["answered_count"] += 1
        state["counts"][verdict] += 1
        if verdict in {"partial", "incorrect", "unsure"}:
            state["missed_items"].append(
                {
                    "q_index": state["answered_count"],
                    "stem": stem,
                    "answer": answer,
                    "verdict": verdict,
                    "error_type": error_type,
                    "diagnosis_line": diag,
                }
            )
            if error_type:
                errs = state["error_types"]
                errs[error_type] = errs.get(error_type, 0) + 1
        return

    if any(cue in ans_lower for cue in _SKIP_CUES):
        state["answered_count"] += 1
        state["counts"]["skipped"] += 1
        return

    if _is_standalone_stop_command(answer) or (not at_eof and ans_cue is not None):
        state["stop_trigger"] = ans_cue
        state["counts"]["stopped"] += 1
        return

    if at_eof:
        state["ungraded_eof"] = True


def summarize_side_session(session: str | Path, brain_dir: str | Path | None = None) -> dict[str, Any]:
    """Summarize answered items, verdicts, error categories, and closure state from a side-question transcript."""
    transcript_path = _resolve_transcript_path(session, brain_dir=brain_dir)
    records = _load_jsonl_records(transcript_path)

    state: dict[str, Any] = {
        "counts": {"correct": 0, "partial": 0, "incorrect": 0, "unsure": 0, "skipped": 0, "stopped": 0},
        "error_types": {},
        "missed_items": [],
        "stop_trigger": None,
        "answered_count": 0,
        "ungraded_eof": False,
    }
    summary_heading: str | None = None
    mastery_verdict: str | None = None
    pending_stem: str | None = None
    pending_answer: str | None = None
    total_ask_calls = 0
    last_planner_has_ask = False
    last_planner_has_text = False

    for rec in records:
        rec_type = rec.get("type")
        if rec_type == "PLANNER_RESPONSE":
            content = str(rec.get("content") or "").strip()
            tcs = rec.get("tool_calls") or []
            ask_stems = [s for s in (_extract_ask_stem(tc) for tc in tcs if isinstance(tc, dict)) if s]
            last_planner_has_ask, last_planner_has_text = bool(ask_stems), bool(content)

            heading, verdict_line = _extract_closure_meta(content)
            summary_heading = summary_heading or heading
            mastery_verdict = mastery_verdict or verdict_line

            if pending_stem is not None and pending_answer is not None:
                verdict, _, _ = _parse_verdict_and_error(content)
                if _is_intermediate_tool_turn(content, ask_stems, tcs, verdict, heading):
                    continue
                _apply_turn_outcome(state, pending_stem, pending_answer, content)
                pending_stem, pending_answer = None, None

            if ask_stems:
                total_ask_calls += len(ask_stems)
                pending_stem, pending_answer = ask_stems[-1], None

        elif rec_type == "GENERIC" and pending_stem is not None and pending_answer is None:
            ans = _extract_answer_text(rec)
            if ans is not None:
                pending_answer = ans

    if pending_stem is not None and pending_answer is not None:
        _apply_turn_outcome(state, pending_stem, pending_answer, "", at_eof=True)
        pending_stem, pending_answer = None, None

    unanswered_trailing = 1 if pending_stem is not None else 0
    ended_cleanly = (
        total_ask_calls > 0
        and unanswered_trailing == 0
        and not state["ungraded_eof"]
        and (
            state["stop_trigger"] is not None
            or summary_heading is not None
            or (not last_planner_has_ask and last_planner_has_text)
        )
    )

    return {
        "session": str(session),
        "transcript_path": str(transcript_path),
        "user_prompts": _extract_user_prompts(records),
        "total_ask_calls": total_ask_calls,
        "answered_count": state["answered_count"],
        "unanswered_trailing": unanswered_trailing,
        "ended_cleanly": ended_cleanly,
        "stop_trigger": state["stop_trigger"],
        "counts": state["counts"],
        "error_types": state["error_types"],
        "missed_items": state["missed_items"],
        "summary_heading": summary_heading,
        "mastery_verdict": mastery_verdict,
    }
