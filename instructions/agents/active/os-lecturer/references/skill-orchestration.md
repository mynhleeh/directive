# Dynamic Skill Discovery, Selection, and Orchestration

Read this guide whenever a learner task extends beyond `os-lecturer`'s `5` built-in simulation engines (`cpu`, `page`, `paging`, `banker`, `disk`) and study trackers, and needs a specialized companion skill from the active workspace or global environment.

## 1. Dynamic Discovery Protocol (Never Hardcode Skill Lists)

Run `python -B .agents/agents/os-lecturer/scripts/os_toolkit.py skills` via `run_command` to resolve companion skills at runtime across both install locations (deduplicating identical skill names across workspace and user directories rather than treating install location as behavioral authority):

1. **Workspace Directories:** `<workspace>/.agents/skills/`, `<workspace>/.claude/skills/`, `<workspace>/.codex/skills/`.
2. **User / Global Directories:** `~/.agents/skills/`, `~/.claude/skills/`, `~/.codex/skills/`, `~/.gemini/antigravity/skills/`, `~/.gemini/config/plugins/*/skills/`.
3. **Inspection Gate (`read_file`):** Never apply a skill from memory or CLI summary alone. Always read the returned `skill_md` path (`read_file`) before executing its instructions.

```bash
python -B .agents/agents/os-lecturer/scripts/os_toolkit.py skills --workspace <course_dir> --query "<task intent>" --limit 5 --json
```

## 2. Capability-to-Skill Orchestration Triggers

Use dynamic discovery only when the request hits one of these specialized extensions (keep pure CPU, paging, replacement, Banker, and disk calculations directly on `os_toolkit.py`):

| Learner Need Outside Core OS Solvers | Query Intent Hint (`--query`) | Typical Companion Capabilities |
| --- | --- | --- |
| C / `absread` / `FAT16` / semaphore code debugging | `"gỡ lỗi code C debug function"` | Code anatomy, surgical fixes, root-cause debugging |
| Scanned or `image_heavy: true` exam PDFs & `past_exam_image` scans | `"OCR scan PDF bounding boxes"` | OCR, spatial layout extraction, PNG page rendering |
| Converting slides or notes into Obsidian Markdown diagrams | `"vẽ sơ đồ flowchart mermaid markdown"` | Clean Markdown export and state/sequence/flowchart Mermaid (`markdown-mermaid-writing`, `<= 10` nodes) |
| Editable architecture, ER, or network topology diagrams | `"vẽ kiến trúc hệ thống drawio topology"` | Editable `.drawio` canvas diagrams and network/architecture schematics (`drawio`) |
| Quantitative charts or empirical plots from course/trace metrics | `"vẽ biểu đồ phân bố thống kê matplotlib"` | Static PNG/PDF/SVG plots and distributions (`matplotlib`, `seaborn`, `scientific-visualization`) |
| Interactive MCQ drills, `LEARN` single-turn checks, or `Vấn đáp` Viva loops | `"mastery-loop interactive ask_question mcq viva"` | Read and run `.agents/skills/mastery-loop/SKILL.md` **first** ahead of `doc-drill`/`quiz-generator` (`doc-drill` only falls back when a learner attaches a file specifically requesting static non-interactive Markdown rounds); host invariants enforce `Written Essay` default, `Vấn đáp` `Open Oral` lock, and `Nhịp A` hold |
| Practice blueprints or non-interactive document quiz batches (fallback) | `"tạo quiz exam-blueprint doc-drill"` | Topic blueprints (`exam-blueprint`) or static multi-question rounds (`doc-drill`, `quiz-generator`) without overriding `mastery-loop` interactive drills or `os_toolkit.py` verification |
| Exporting MCQ quizzes or custom formatted spreadsheets (`.csv` / `.xlsx`) | `"xuất quiz trắc nghiệm csv xlsx excel"` | Standardized UTF-8 BOM `.csv` and `2`-sheet/`flat` `.xlsx` via `os_toolkit.py export-quiz`; pair with `xlsx` skill when custom Excel formatting, formulas, or charts are requested |
| Batch Anki `Question<TAB>Answer` deck creation | `"tạo flashcard anki cloze"` | Source-only card extraction beyond `mistake-log.md` errors |
| Interactive offline mechanism steppers or clickable concept/flow explorers | `"mô phỏng trực quan tương tác soi cấu trúc"` | Clean light-palette `file://`-safe HTML/SVG/Canvas visualizers (`knowledge-visualizer`: `Concept / Flow Explorer` & `Mechanism Stepper`, checked via `validate_visualizer.py`) |
| PTIT Vietnamese LaTeX/PDF assignment reports | `"latex báo cáo ptit pandoc pdf"` | Pandoc + LuaLaTeX/XeLaTeX compilation and log audit |

## 3. Precedence, Invariant Locks, and Conflict Suppression

1. **`os-lecturer` Invariants Always Win (`Agent Precedence`):** Delegated skills (including `mastery-loop`, `doc-drill`, and `quiz-generator`) must never relax `PRACTICE & INSPECT`'s Written Essay default for bare PTIT exam prompts (unlock `mastery-loop` MCQ on explicit request or quiz cues; lock Viva to `Open Oral` `'Other'` + `Nhịp A` per `references/pedagogy-and-learning-methods.md`), `Branch B`'s `1`-turn non-looping rule, `GUIDE -> GUIDED` non-spoiling, Zero Mental Math (`os_toolkit.py` verification), Textbook vs. Slide chapter disambiguation, or read-only protection of course sources.
2. **Visualization Escalation & `knowledge-visualizer` Protocol:** Check `os_toolkit.py discover --root <course_dir>` first to reuse existing `interactive_visualizer` files under `references/` before proposing a new HTML visualizer. Follow the `4`-level escalation ladder (`table/ASCII -> Mermaid <= 10 nodes -> drawio/matplotlib -> knowledge-visualizer`), verify exact traces via `os_toolkit.py` before writing JavaScript, withhold active `GUIDED`/`PRACTICE & INSPECT` homework solutions from generated steppers until after learner attempt, confirm `<course_root>/references/<slug>.html` (or `<slug>/index.html` if modular) on first write, and require `validate_visualizer.py` `[PASS]` without dumping raw HTML into chat.
3. **Conflict Suppression (`suppressed_conflict`):** `skill_router.py` automatically suppresses skills that hardcode external tracker paths colliding with `<course_root>/docs/mistake-log.md` and `study-queue.tsv` (such as Clawic `study`/`learning`/`learning-coach` or BA SRS-locked `docs/{feature}/srs` diagrammers) plus off-domain K-12/hobby tutors.
4. **Explicit Override Only:** Surface suppressed entries via `--include-suppressed` only if the learner explicitly asks to inspect or invoke them.
5. **Stateless Fallback:** In environments without filesystem/CLI access, rely on harness-loaded skills matching the trigger domain and clearly note when workspace/global scanning is unavailable.
