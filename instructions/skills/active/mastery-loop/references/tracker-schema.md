# Persistent Unit Tracker — Schema and CLI Reference

Canonical contract for the optional, question-count spaced-repetition unit tracker at `<SKILL_DIR>/scripts/mastery_tracker.py`. It stores all durable quiz state in 1 JSON file (`<state-path>`), requires only the Python standard library, and schedules reviews by a monotonic count of graded questions (`q_count`) rather than calendar days.

## 1. Generic JSON Schema Template (`schema_version` 1)

```json
{
  "schema_version": 1,
  "q_count": "integer (>= 0)",
  "due_streak_since_new": "integer (>= 0)",
  "updated_at": "YYYY-MM-DD | null",
  "units": {
    "<unit_id>": {
      "order": "integer (>= 1)",
      "box": "null | 0 | 1 | 2 | 3 | 4",
      "status": "untested | learning | verified",
      "due_at_q": "null | integer (>= 3)",
      "last_seen_q": "null | integer (>= 1)",
      "last_outcome": "null | correct | partial | incorrect | unsure",
      "attempts": "integer (>= 0)",
      "correct": "integer (>= 0)",
      "incorrect": "integer (>= 0)",
      "partial": "integer (>= 0)",
      "unsure": "integer (>= 0)",
      "streak": "integer (>= 0)",
      "in_syllabus": "true | false",
      "traps": [
        {
          "q": "integer (>= 1)",
          "date": "YYYY-MM-DD",
          "outcome": "correct | partial | incorrect | unsure",
          "note": "string"
        }
      ]
    }
  }
}
```

## 2. Field Definitions

| Field | Allowed values / default | Plain meaning |
| --- | --- | --- |
| `schema_version` | 1 | Schema version identifier for safe future migrations |
| `q_count` | Integer >= 0 (default 0) | Total graded questions across the tracked course; advances by 1 per graded answer and serves as the review clock |
| `due_streak_since_new` | Integer >= 0 (default 0) | Consecutive `due` answers graded since the most recent `untested` unit entered the queue; drives 3:1 mixing |
| `updated_at` | `YYYY-MM-DD` or `null` | Date of the latest write for human reference only; never read by review ordering or spacing math |
| `units.<unit_id>` | Non-empty string key | One canonical record per knowledge unit (for example, `U1`, `W02-SQL`, or `C1 P1-K1`); matched ignoring case and repeated spaces |
| `order` | Integer >= 1 | 1-based position in the supplied unit list; preserves curriculum order for `untested` items and tie-breaks |
| `box` | `null` or 0, 1, 2, 3, 4 | Internal Leitner level and single source of truth for mastery depth and `gap` |
| `status` | `untested`, `learning`, `verified` | Three-label display state always recomputed from `box` on load and save |
| `due_at_q` | `null` or integer >= 3 | `q_count` threshold at which the unit becomes `due` again (minimum 1 + 2 = 3 after a first miss) |
| `last_seen_q` | `null` or `1 <= int <= q_count` | Value of `q_count` when the unit was most recently graded |
| `last_outcome` | `null`, `correct`, `partial`, `incorrect`, `unsure` | Most recent graded outcome for the unit |
| `attempts`, `correct`, `incorrect`, `partial`, `unsure` | Integers >= 0 (default 0) | Cumulative counts; `attempts` always equals the sum of the 4 outcome counts |
| `streak` | Integer >= 0 (default 0; `streak <= correct`) | Consecutive `correct` answers (including early reviews) as a display statistic; resets to 0 on any miss and never promotes `box` |
| `in_syllabus` | `true` or `false` | Indicates whether the unit is present in the active supplied unit source; `false` archives history without losing stats |
| `traps` | `[]` or list of objects | Short root-cause or trap notes (`q`, `date`, `outcome`, `note` non-empty after stripping) attached to the unit; deduplicated ignoring case and repeated spaces |

## 3. Three-Label Status Mapping and Five-Box Ladder

`due` is a derived flag (`box is not None and q_count >= due_at_q`), not a fourth status. There is no permanent retirement state: units at `box` 4 stay eligible and return after every 50 intervening questions on other units.

| `box` | `status` | `gap` (other-unit questions) | Meaning |
| --- | --- | --- | --- |
| `null` | `untested` | `null` | Never graded yet; sits in the new-unit queue |
| 0 | `learning` | 2 | Missed on first attempt or lapsed after a miss |
| 1 | `learning` | 5 | First correct answer, or passed once after a lapse |
| 2 | `learning` | 12 | Recalled correctly after at least 5 intervening other-unit questions |
| 3 | `verified` | 25 | Recalled correctly after at least 12 intervening other-unit questions |
| 4 | `verified` | 50 | Recurring ceiling; stays at `box` 4 and repeats every 50 other-unit questions |

## 4. Transition Rules and Edge Cases

Let `q_before` be `q_count` before grading and `q_after = q_before + 1`. A `miss` is `incorrect`, `partial`, or `unsure`.

| Prior state | Outcome | `classification` | `box` after | `due_at_q` after | `due_streak_since_new` |
| --- | --- | --- | --- | --- | --- |
| `box` is `null` | `correct` | `new` | 1 | `q_after + 5` | 0 |
| `box` is `null` | `miss` | `new` | 0 | `q_after + 2` | 0 |
| `q_before >= due_at_q` | `correct` | `due` | `min(box + 1, 4)` | `q_after + gap(box_after)` | `+1` |
| `q_before >= due_at_q` | `miss` | `due` | 0 | `q_after + 2` | `+1` |
| `q_before < due_at_q` | `correct` | `early` | unchanged | `q_after + gap(box)` | unchanged |
| `q_before < due_at_q` | `miss` | `early` | 0 | `q_after + 2` | unchanged |

Key invariants and edge cases:

- **Strict intervening spacing:** Answering `correct` before `due_at_q` keeps `box` unchanged and pushes `due_at_q` forward to `q_after + gap`, so promotion requires `gap` full questions on other units after the latest touch.
- **3:1 mixed selection (`next`):** Active (`in_syllabus` `true`) scoped units partition into `due`, `untested`, and `early`. `due` sorts by `(box, due_at_q, -(incorrect + partial + unsure), order)`. When both `due` and `untested` are non-empty and `due_streak_since_new >= 3`, `next` returns the first `untested` unit (`new_interleave`); otherwise it returns the first `due` unit (`due`), then the first `untested` unit (`new_no_due`), then the soonest `early` unit sorted by `(due_at_q, box, order)` (`early_fallback`, `is_early` `true`). Passing `--due-only` returns `no_due` instead of introducing `untested` or `early` units. An empty active scope returns `empty_scope`.
- **Always pass the full unit source:** Supply the complete course unit list on every call and narrow selection with `--prefix` (boundary-safe across space, `-`, `.`, `_`, `/`, `:`) or `--unit` / `--scope-unit`. Passing a subset marks omitted units `in_syllabus` `false` until the full list is supplied again (preserving all history).
- **Read-only before initialization:** `status` and `next` create 0 files or directories when `<state-path>` is missing (`initialized` `false`). `record` and non-empty `record-batch` fail with exit 1 unless `--init` is supplied after learner path confirmation; repeating `--init` on an existing file is idempotent.
- **Batch atomicity and `skip`:** `record-batch` validates the full JSON array (including object shape, non-empty string `unit`, valid `outcome`, and string `note` / `date` when present — `null` is rejected — on `skip` rows, while bypassing active-syllabus lookup and `YYYY-MM-DD` date validation on `skip`) before changing state. Empty or all-`skip` batches return exit 0 with `written` `false` and 0 mutations (after validating any existing state file so corrupt state always exits 1).
- **Trap notes:** Blank `--note` strings are ignored. Matching normalized notes update `q`, `date`, `outcome`, and the latest trimmed `note` in place.
- **Load-time healing and atomic persistence:** Reads accept UTF-8 with or without BOM (`utf-8-sig`) and reject duplicate JSON keys (both exact and normalized). Stored `status` must be a present string; a stale string paired with a valid `box` is healed in memory on load and persisted on the next write. Untouched-vs-touched history is strictly biconditional: `box` is `null` if and only if `due_at_q` is `null`, `attempts` is 0, `last_seen_q` is `null`, and `last_outcome` is `null` (do not hand-seed `box` 0 with `attempts` 0). Any violation (corrupt JSON, non-UTF-8 bytes, invalid `box` including booleans, missing/non-string `status`, history mismatch, bad counters, non-`YYYY-MM-DD` stored dates) exits 1 without overwriting the file. Writes flush to a temporary file in the target directory, call `fsync`, and replace atomically with UTF-8 (no BOM) and LF endings.
- **Archived counts:** `status` always excludes `in_syllabus` `false` units from `total`, `untested`, `learning`, `verified`, `due`, and `early`, and reports matching archived records under `counts.archived` (both with and without `--all`).

## 5. CLI Reference and Exit Codes

Place `--state <state-path>` and the unit-source flags after the subcommand name. Supply exactly 1 of `--units <csv>` or `--units-file <path>` (`-` reads stdin; flat files accept a JSON string array or 1 ID per line skipping blank and `#` lines). To extract from a Markdown pipe table, add both `--units-md-col <N>` (1-based positive integer) and `--unit-pattern <regex>` (GFM header rows, delimiter rows, and fenced code blocks are skipped, backslash-parity pipe splitting keeps escaped pipes intact, and 1 matching pair of outer backticks plus inner edge spaces are stripped).

| Subcommand | Writes | Key flags |
| --- | --- | --- |
| `status` | No | `--prefix`, `--unit`, `--all`, `--sort order\|priority` (default `order`), `--format json\|table` (default `json`) |
| `next` | No | `--prefix`, `--unit`, `--due-only` |
| `record` | Yes | `--unit`, `--outcome`, `--init`, `--note`, `--date`, `--prefix`, `--scope-unit`, `--due-only` |
| `record-batch` | Yes | `--input <path\|->`, `--init`, `--date`, `--prefix`, `--scope-unit`, `--due-only` |

Exit codes:

- Exit 0: success (JSON on stdout, or summary line plus Markdown table for `status --format table`).
- Exit 1: runtime or persisted-state error (missing state file without `--init`, corrupt JSON, unsupported `schema_version`, invalid stored unit/date, or I/O error).
- Exit 2: CLI usage or input validation error (conflicting flags, blank `--state`, missing `--unit-pattern`, invalid regex, missing/unreadable/non-UTF-8 `--units-file` or `--input`, duplicate or unknown unit ID, empty unit source on write, invalid `--date` or batch `date`, double stdin `-` on `record-batch`, or malformed batch input).

`record-batch` `--input` JSON array shape (`note` and `date` are optional strings; omit rather than passing `null`):

```json
[
  {"unit": "U1", "outcome": "correct | partial | incorrect | unsure", "note": "optional string", "date": "YYYY-MM-DD"},
  {"unit": "U2", "outcome": "skip"}
]
```

Stdout JSON top-level fields:

- `status --format json`: `state_path`, `initialized`, `q_count`, `due_streak_since_new`, `updated_at`, `counts` (`total`, `untested`, `learning`, `verified`, `due`, `early`, `archived`), `units` (each includes `id`, `order`, `in_syllabus`, `box`, `status`, `due_at_q`, `overdue_by`, `is_due`, `is_early`, `last_seen_q`, `last_outcome`, `attempts`, `correct`, `incorrect`, `partial`, `unsure`, `streak`, `traps`).
- `next`: `initialized`, `q_count`, `due_streak_since_new`, `counts` (scoped active counts, no `archived`), `reason`, `unit` (`null` or compact entry with `id`, `order`, `box`, `status`, `due_at_q`, `overdue_by`, `is_due`, `is_early`, `attempts`, `traps`).
- `record`: `state_path`, `initialized`, `written`, `q_count`, `due_streak_since_new`, `delta` (`unit`, `outcome`, `classification`, `box_before`, `box_after`, `status_before`, `status_after`, `due_at_q_before`, `due_at_q_after`, `trap_added`, `trap_updated`), `next`.
- `record-batch`: `state_path`, `initialized`, `written`, `recorded_count`, `skipped_count`, `q_count_before`, `q_count_after`, `due_streak_since_new`, `deltas`, `next`.

Example invocations:

```text
python -B <SKILL_DIR>/scripts/mastery_tracker.py status --state <state-path> --units "U1,U2,U3" --format table
python -B <SKILL_DIR>/scripts/mastery_tracker.py next --state <state-path> --units-file <units.md> --units-md-col 1 --unit-pattern "^W\d+-[A-Z]+$"
python -B <SKILL_DIR>/scripts/mastery_tracker.py record --state <state-path> --units-file <units.txt> --unit "U1" --outcome incorrect --note "Forgot unit conversion" --init
python -B <SKILL_DIR>/scripts/mastery_tracker.py record-batch --state <state-path> --units-file <units.json> --input <batch.json>
```
