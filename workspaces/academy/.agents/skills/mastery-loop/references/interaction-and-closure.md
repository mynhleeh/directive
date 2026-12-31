# Mastery Loop — Interaction Contract & Closure Template

Reference contract for the host interactive question tool (for example, `ask_question`), edge-selection handling, plain-Markdown fallback, and structured closure summaries. Keep generic tool phrasing primary so the skill stays portable across harnesses.

## 1. Bilingual Interactive UI Strings (EN / VI)

| UI Slot | English (`en`) | Vietnamese (`vi`) |
| --- | --- | --- |
| Epistemic exit (Review / Check) | "Not sure — give me a hint / explain" | "Chưa chắc — gợi ý / giải thích giúp mình" |
| Batch skip option (Exam) | "Skip this question" | "Bỏ qua câu này" |
| Fill-in-blank option 0 | "Fill in the blank (type the missing term/number in Other below)" | "Điền đáp án (gõ từ/số còn thiếu vào ô Other bên dưới)" |
| Open Oral / Viva option 0 | "Answer orally (type your response in Other below)" | "Trả lời vấn đáp (gõ câu trả lời của bạn vào ô Other bên dưới)" |
| Exam item prefix | `Q<N>:` | `Câu <N>:` |
| Control cues | "stop" / "submit" / "switch unit" | "dừng" / "nộp bài" / "chuyển đơn vị" |

## 2. Mechanical Widget Schema (4 Formats)

| Format | Multi-Select | Stem & Options | Randomization & Rules |
| --- | --- | --- | --- |
| Single-select MCQ | `is_multi_select: false` | 3–4 unnumbered plausible options (omit **Other**); localized "Not sure" or "Skip" last | Uniformly randomize the correct index across available options |
| Multi-select MCQ | `is_multi_select: true` | 3–4 unnumbered plausible options (omit **Other**); localized "Not sure" or "Skip" last | 1 to N correct options; 0 "select all" / "chọn tất cả" hints in stems |
| Fill-in-blank | `is_multi_select: false` | Explicit `_____` blank in stem | Options = `[Fill-in-blank option 0, Not sure / Skip]` |
| Open Oral / Vấn đáp | `is_multi_select: false` | 1 atomic topic | Options = `[Open Oral option 0, Not sure / Skip]` |

**Prohibited UI text:**
- Zero `(Recommended)` markers on options.
- Zero tags such as "Câu 1 (Chọn 1):" inside Review Loop.
- Keep math inside options on 1 compact line.

## 3. Edge-Selection & Control-Routing Rules

- **Mixed `[option(s) + Not sure]`:** Treat as Uncertain in Review Loop, or skipped in Exam Batch.
- **Blank Other click:** Emit a 1-line reminder to type the answer in **Other**, and re-emit the exact same interactive question.
- **Dual payload (selected option(s) plus a question, conditional stop, or switch cue in Other):** Execute strictly in order within the same response:
  1. Grade the selected answer.
  2. Update the unit mastery state and include this turn in the session tally.
  3. Apply the control directive:
     - If an explicit stop ("dừng", "stop", "dừng và tổng kết") or satisfied conditional stop applies, emit the closure summary with 0 new questions.
     - If "chuyển đơn vị" / "switch unit" is given (even under Single-Unit Lock or Part Lock), switch to the named unit **in place** — resetting the per-unit rung ladder while keeping the session tally — and attach the first question for the new unit, **unless** the host explicitly overrides unit-switch to exit with the closure summary.
     - If a conditional stop is not yet met, explain briefly and attach the next question.

## 4. Plain-Markdown Fallback (Mandatory When Tool Unavailable)

Switch to plain Markdown **only** when the host provides no interactive question tool, the learner explicitly requests plain text, or the host mandates written essays.

- **Review Loop fallback:** 1 item per turn in plain Markdown, preserving the same options, epistemic exit, and post-answer review cycle.
- **Exam Batch fallback:** 10 items per batch in plain Markdown, withholding keys and scores until "submit" / "nộp bài".

## 5. Structured Closure Summary Template

Emit this block on every Review Loop or Exam Batch exit (never exit on a bare grade line). Omit it after a Single-Turn Check (grade + brief re-teaching only, then return control).

```markdown
## Tổng kết phiên quiz
- **Phán quyết kiểm chứng:** <verified | in-progress> (Phạm vi: <scope_id>; từng đơn vị: <unit_id>: untested | learning | verified)
- **Thống kê phiên:** Số câu đã trả lời: <n> | Chuẩn xác: <c> | Đúng một phần: <p> | Sai: <i> | Chưa chắc: <u>
- **Đã nắm chắc:** <units or Không có>
- **Điểm còn vấp & bẫy cần nhớ:** <unit + error_type + trap, or Không có>
- **Bước tiếp theo:** <next unit, next Part, or synthesis inside scope>
```

For English sessions, use the heading `## Quiz Session Summary` with matching fields: **Verification Verdict**, **Session Tally**, **Mastered**, **Gaps & Traps**, and **Next Step**.

When a persistent tracker is enabled (`tracker_mode` `on`), report the tracker's persistent `untested` / `learning` / `verified` label for each tracked unit, and add 1 short note whenever a unit stays `learning` because in-session answers occurred early without enough intervening questions on other units.
