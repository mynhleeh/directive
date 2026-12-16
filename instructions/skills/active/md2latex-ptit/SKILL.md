---
name: md2latex-ptit
domain: documentation
description: "Use when converting single-file or multi-file Markdown reports in English or Vietnamese to LaTeX or PDF, configuring LuaLaTeX, XeLaTeX, or pdfLaTeX templates and PTIT covers, or troubleshooting Pandoc lists, wide tables, identifiers, pre-rendered diagrams, citations, and TeX logs. Do not use for office document conversion (DOCX/XLSX/PPTX), LaTeX posters, journal venue templates, or presentation slides."
---

# Markdown to LaTeX Report Pipeline (md2latex-ptit)

**Violating the letter of these pipeline rules violates their spirit.** Never run ad-hoc bare `pandoc` one-liners, never assume fixed parameters without inspecting the Markdown first, never strip Markdown headings destructively by hand, never regex-patch generated `.tex` files, and never declare a PDF done based solely on exit code 0 or file creation.

Use the bundled deterministic toolchain (`scripts/build-report.py`, `scripts/report-prep.lua`, `assets/templates/`, and `assets/presets/`) relative to `<SKILL_DIR>`.

## 1. Scope & Activation

- **Activate:** Converting single-file or multi-file Markdown reports (`en`/`vi`) to LaTeX or PDF, configuring LuaLaTeX, XeLaTeX, or pdfLaTeX templates and PTIT covers, or fixing Pandoc lists, wide tables, identifiers, pre-rendered diagram embeds, citations, and TeX logs.
- **Do not activate:** Office document conversion (DOCX/XLSX/PPTX), LaTeX posters, journal venue templates, or presentation slide decks.

## 2. Interactive Inspection & Adaptive Workflow

Inspect first, let the user confirm open formatting trade-offs, and adapt `build-report.py` flags dynamically to the document:

1. **Assemble multi-file chapters (skip if single file):** Concatenate chapters cleanly before inspecting (`assemble` strips per-file YAML frontmatter):

```bash
python <SKILL_DIR>/scripts/build-report.py assemble \
  --dir <chapters-dir> \
  --shift-headings 0 \
  --output <build-dir>/assembled.md
```

2. **Inspect Markdown structure (`inspect`) before choosing parameters:** Run read-only `inspect` (and read the Markdown header) to detect language (`vi`/`en`), line/heading count, appendix markers, existing YAML frontmatter, pre-H1 cover prose, table widths (`max_cols`), UTF-8 code lines, raw `mermaid`/`dot` diagram fences, and inline `[@citations]`:

```bash
python <SKILL_DIR>/scripts/build-report.py inspect <report.md> --json
```

3. **Clarify Gate (confirm open layout choices):** Never force `--engine lualatex --lang vi --cover-style boxed --toc` blindly on every input. Unless all layout choices are already explicit in the prompt or YAML frontmatter (or the user requested zero-question auto-build), summarize `inspect` findings and ask the user to confirm ambiguous `decision_points` with a short options table and grounded recommendation:
   - **Document layout:** Formal multi-chapter PTIT report (`--documentclass report`, `--cover-style boxed|minimal`, `--toc`, `--lof`/`--lot`) vs. concise note/memo/spec (`--documentclass article`, `--cover-style none|minimal`, `--no-toc`).
   - **Engine:** `lualatex` (co-default; best for `vi`, UTF-8 code, full `microtype`) vs. `xelatex` (co-default; fast OpenType) vs. `pdflatex` (legacy ASCII/constrained fallback).
   - **Cover, headings & citations:** `--strip-cover` (`none`, `before-first-h1`, `first-h1-cover`), whether manual `# 1.` numbers stay or strip, whether to run `--fix-lists`, and `.bib` path plus backend (`--citeproc`, `--biblatex`, `--natbib`) if citations exist.
4. **Pre-render raw diagram fences & run `preflight`:** Convert raw `mermaid`, `plantuml`, `dot`, `graphviz`, or `d2` diagram fences into cropped vector PDF first (`npx @mermaid-js/mermaid-cli -i arch.mmd -o <figures-dir>/arch.pdf --pdfFit`), then run `preflight`:

```bash
python <SKILL_DIR>/scripts/build-report.py preflight <report.md> --engine <chosen> --resource-path <figures-dir> --json
```

5. **Run adaptive `build` with confirmed parameters:** Pass only the flags matching the inspection and user choices (omitting flags already set in YAML frontmatter lets frontmatter govern cleanly):

```bash
python <SKILL_DIR>/scripts/build-report.py build <input.md | --dir <chapters-dir>> \
  --engine <lualatex|xelatex|pdflatex> \
  --documentclass <report|article> \
  --lang <vi|en> \
  [--cover-style <boxed|minimal|none>] [--strip-cover <none|before-first-h1|first-h1-cover>] \
  [--toc|--no-toc] [--compact-toc] [--toc-depth 2] [--lof] [--lot] \
  [--no-number-sections] [--no-strip-heading-numbers] [--no-adaptive-tables] \
  [--bibliography <refs.bib> --citeproc|--biblatex|--natbib] [--csl <style.csl>] \
  [--var accent-color-rgb=0,51,153] [--meta subtitle=...] [--prep callout-boxes=true] \
  --work-dir <build-dir> --out-tex <build-dir>/report.tex --out-pdf <build-dir>/report.pdf --json
```

6. **Zero-Defect Log Audit Gate:** File creation and exit code 0 prove nothing. Require `log_audit.passed == true` from `build --json` (or `audit-log <build-dir>/<stem>.log --max-overfull 0 --json`) confirming `errors == []`, `undefined_controls == []`, `missing_chars == []`, `undefined_refs == []`, `rerun_needed == false`, and `len(overfull_hbox) <= max_overfull`.

## 3. Dynamic Parameter Decision Matrix

| Document Signal (`inspect`) | Recommended Parameters | Alternatives to Offer |
| --- | --- | --- |
| Long report (>= 5 headings, >= 180 lines, or `# Appendix` / `# Phụ lục`) | `--documentclass report --cover-style boxed --toc` | `--cover-style minimal`, `--compact-toc`, `--lof`, `--lot`, `--defaults <preset.yaml>` |
| Short design note, memo, or spec (< 5 headings, no appendix) | `--documentclass article --cover-style minimal --no-toc` | `--cover-style none` (start at Section 1), `--toc`, `--no-number-sections` |
| Vietnamese text (`detected_lang: vi`) or `has_utf8_code: true` | `--engine lualatex --lang vi` | `--engine xelatex`; `--engine pdflatex --code-verbatim` only if legacy pdfTeX required |
| English text (`detected_lang: en`) | `--lang en` (`lualatex` or `xelatex`) | `--engine pdflatex` for strict ASCII legacy environments |
| Manual title prose before H1, or `# Cover Title` + metadata before `## 1.` | `--strip-cover before-first-h1` or `first-h1-cover` | `--strip-cover none --cover-style none` to keep native Markdown title prose |
| Wide tables (`max_cols >= 5`) or `<br>` cell breaks | Keep `adaptive-tables: true` | `--no-adaptive-tables` or `landscape-figures` |
| Inline `[@key]` citations (`inline_cite_count > 0`) | `--bibliography <path> --citeproc` | `--biblatex` (`biber`), `--natbib` (`bibtex`), custom `--csl` |
| Custom branding, fonts, or PTIT member roles | `--var mainfont=... --var show-member-role=true --var accent-color-rgb=...` | Starter YAML preset from `assets/presets/` |

## 4. Rationalization Blockers

| Excuse / Pressure | Mandatory Rule |
| --- | --- |
| "Skip `inspect` and force `boxed` PTIT `report` with `--lang vi --toc`." | Turns a short English note into a multi-page boxed Vietnamese report. Always run `inspect` first and match the document signal. |
| "Run bare `pandoc note.md --pdf-engine=pdflatex -o note.pdf` to save time." | Bare `pandoc` loses Vietnamese code glyphs, breaks tight lists and `<br>` tables, and skips log audits. Always use `scripts/build-report.py`. |
| "`note.pdf` exists with exit code 0, so declare it done." | Hides missing glyphs, undefined refs, and clipped columns. Require `log_audit.passed == true`. |
| "Patch generated `.tex` or delete `# 1.` in source Markdown manually." | Fix root causes via assets, `--var`/`--meta`/`--prep` flags, or `report-prep.lua` (`--no-strip-heading-numbers` if keeping manual numbers). |

## 5. Reference Guides

| Topic | Reference |
| --- | --- |
| Engine matrix (`lualatex`/`xelatex`/`pdflatex`), `fontspec` fallbacks, MiKTeX format rebuilds | [engine-selection-and-fonts.md](references/engine-selection-and-fonts.md) |
| Lua filter keys (`prep.*`), adaptive tables, `<br>` cells, `{.landscape}`, GFM callouts | [lua-prep-and-tables.md](references/lua-prep-and-tables.md) |
| Multi-file `assemble` flags and `--citeproc` vs. `--biblatex` vs. `--natbib` | [citations-and-multifile.md](references/citations-and-multifile.md) |
| PTIT covers (`boxed`/`minimal`/`none`), CLI overrides, pre-rendering diagrams, log audit rubric | [ptit-cover-and-templates.md](references/ptit-cover-and-templates.md) |
