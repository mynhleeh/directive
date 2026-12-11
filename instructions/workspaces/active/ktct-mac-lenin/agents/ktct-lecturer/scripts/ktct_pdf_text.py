from __future__ import annotations

from pathlib import Path
import re
from typing import Any

from ktct_discovery import _open_pdf_backend

from ktct_pdf_common import (
    _clean_text_line,
    _is_noise_line,
    _match_option_in_context,
    _CHAPTER_HEADER_RE,
    _ANSWER_HEADER_RE,
    _ANSWER_PAIR_RE,
    _PDF_Q_RE,
    _BARE_NUM_Q_RE,
    _PDF_OPT_RE,
    _NOPUNCT_OPT_RE,
    _INLINE_OPT_SPLIT_RE,
)

def parse_465_chapter_pages(pages_text: list[str]) -> list[dict[str, Any]]:
    """Parse 465.pdf chapter text pages into normalized records paired with chapter answer tables."""
    questions: list[dict[str, Any]] = []
    answer_maps: dict[int, dict[int, str]] = {}

    cur_chapter: int | None = None
    cur_heading: str | None = None
    last_q_num = 0
    in_answer_table = False
    ans_chapter: int | None = None
    ans_buffer: list[str] = []
    current_q: dict[str, Any] | None = None
    last_opt: str | None = None

    def _flush_q() -> None:
        nonlocal current_q, last_opt
        if current_q is None:
            return
        opts = current_q["options"]
        warnings: list[str] = []
        if len(opts) < 2:
            warnings.append("fewer_than_two_options")
        questions.append(
            {
                "source_bank": "465",
                "source_file": "mcqs/465.pdf",
                "chapter": current_q["chapter"],
                "chapter_heading": current_q["chapter_heading"],
                "question_number": current_q["question_number"],
                "stem": _clean_text_line(" ".join(current_q["stem_parts"])),
                "options": {k: _clean_text_line(v) for k, v in opts.items()},
                "correct_answers": [],
                "key_extraction_method": "answer_table",
                "warnings": warnings,
            }
        )
        current_q = None
        last_opt = None

    def _flush_answers() -> None:
        nonlocal ans_chapter, ans_buffer, in_answer_table
        if ans_chapter is not None and ans_buffer:
            joined = " ".join(ans_buffer)
            mapping = answer_maps.setdefault(ans_chapter, {})
            for q_num_str, letter in _ANSWER_PAIR_RE.findall(joined):
                mapping[int(q_num_str)] = letter.upper()
        ans_buffer = []
        ans_chapter = None
        in_answer_table = False

    for page_txt in pages_text:
        for raw_line in page_txt.splitlines():
            line = _clean_text_line(raw_line)
            if _is_noise_line(line):
                continue

            ans_hdr = _ANSWER_HEADER_RE.match(line)
            if ans_hdr:
                _flush_q()
                _flush_answers()
                in_answer_table = True
                ans_chapter = int(ans_hdr.group(1))
                continue

            chap_hdr = _CHAPTER_HEADER_RE.match(line)
            if chap_hdr and line.upper().startswith(("CHƯƠNG", "CHUONG")):
                _flush_q()
                _flush_answers()
                cur_chapter = int(chap_hdr.group(1))
                cur_heading = line
                last_q_num = 0
                continue

            if in_answer_table:
                ans_buffer.append(line)
                continue

            if cur_chapter is None:
                continue

            q_match = _PDF_Q_RE.match(line)
            bare_match = None if q_match else _BARE_NUM_Q_RE.match(line)
            if q_match or (bare_match and int(bare_match.group(1)) == last_q_num + 1):
                _flush_q()
                m = q_match or bare_match
                assert m is not None
                qn = int(m.group(1))
                last_q_num = qn
                current_q = {
                    "chapter": cur_chapter,
                    "chapter_heading": cur_heading,
                    "question_number": qn,
                    "stem_parts": [m.group(2).strip()] if m.group(2).strip() else [],
                    "options": {},
                }
                continue

            if current_q is None:
                if cur_heading and len(line) > 3 and not line.lower().startswith("câu"):
                    cur_heading = f"{cur_heading}: {line}" if ":" not in cur_heading else f"{cur_heading} {line}"
                continue

            opt_parsed = _match_option_in_context(line, current_q["options"])
            if opt_parsed is not None:
                letter, opt_text = opt_parsed
                # Handle inline scholar hints (e.g., 'A. Smith, W. Petty...' preceding real 'A. C. Mác')
                if letter == "A" and list(current_q["options"].keys()) == ["A"]:
                    prev_a = current_q["options"].pop("A")
                    current_q["stem_parts"].append(f"A. {prev_a}".strip())
                current_q["options"][letter] = opt_text
                last_opt = letter
            elif last_opt is not None:
                prev = current_q["options"][last_opt]
                current_q["options"][last_opt] = f"{prev} {line}".strip()
            else:
                current_q["stem_parts"].append(line)

    _flush_q()
    _flush_answers()

    for q in questions:
        ch = q["chapter"]
        qn = q["question_number"]
        ans = answer_maps.get(ch, {}).get(qn) if ch is not None else None
        if ans:
            q["correct_answers"] = [ans]
        else:
            q["warnings"].append("no_marked_answer")
    return questions


