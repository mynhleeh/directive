---
name: skills-index
description: "Catalog of local owned/vendored skills and remote external skill sources under skills/. Read to find a skill by name, domain, or source."
version: 4.0.0
tags: [skills, index, tiers, domains, catalog, capabilities]
metadata:
  author: "directive"
  scope: "Local skills and declared remote external sources under skills/"
---

# Skill Index

Find a skill by its purpose, then read its full `SKILL.md` before using it. This catalog covers local skills under `owned/` and `external/`, plus remote external Git sources declared in [external-sources.json](external-sources.json). The [repository README](../README.md) defines source-trust tiers.

## Choose a Source

| Source | Description | Tier | Origin | Skills |
| --- | --- | --- | --- | --- |
| [owned](owned/) | Owned standalone skills grouped by domain topic; verify runtime availability separately. | 5 | In-house | 9 |
| [anthropics](https://github.com/anthropics/skills) | Official Claude skills, skill creation, and document formats (excludes template/). | 2 | Remote Git | — |
| [humanizer](https://github.com/blader/humanizer) | Prose revision removing stock AI writing tells. | 3 | Remote Git | — |
| [ppt-master](https://github.com/hugohe3/ppt-master) | Native editable PPTX generation, templates, and SVG-to-DrawingML workflows. | 3 | Remote Git | — |
| [scientific-agent-skills](https://github.com/K-Dense-AI/scientific-agent-skills) | Scientific computing, bioinformatics, chemistry, and quantum (skips docs/). | 3 | Remote Git | — |
| [superpowers](https://github.com/obra/superpowers) | Structured brainstorming, TDD, planning, and verification. | 3 | Remote Git | — |
| [ui-ux-pro-max-skill](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill) | UI/UX design intelligence, design systems, and slides (.claude/skills deduplicates cli/assets/skills/). | 3 | Remote Git | — |
| [andrej-karpathy](https://github.com/multica-ai/andrej-karpathy-skills) | Behavioral coding heuristics adapted from Karpathy notes (third-party candidate adaptation). | 4 | Remote Git | — |
| [deeptutor-eduhub](https://github.com/HKUDS/DeepTutor) | Education, tutoring, study, and cognitive model playbooks from HKUDS/DeepTutor EduHub (excludes kdense-* and superpowers-* duplicates). | 4 | Remote Git | — |
| [diagram-skills-package](external/diagram-skills-package/) | IT Business Analyst diagramming (Mermaid, PlantUML, D2, BPMN, DBML; canonical skills under `claude-code/.claude/skills/`). | 4 | Vendored Dir | 11 |

Remote Git sources are declared in [external-sources.json](external-sources.json) and track upstream HEAD. Run `python skills/scripts/skills_sync.py catalog` to refresh the gitignored `.cache/external-catalog.json` index, `search <query>` to find skills, and `install <source/skill-path | source>` to fetch into `.agents/skills/` (updating `.cache/external-catalog.json` with the installed `commit` SHA and metadata when upstream HEAD or source settings differ from or are absent in the cache).

## Owned Skills

Owned skills are grouped alphabetically by domain topic. A listed source is not proof that a runtime loaded the skill.

### documentation

<details>
<summary>Show 2 skills</summary>

| # | Skill | Description |
| --- | --- | --- |
| 1 | [md2latex-ptit](owned/md2latex-ptit/SKILL.md) | Use when converting single-file or multi-file Markdown reports in English or Vietnamese to LaTeX or PDF, configuring LuaLaTeX, XeLaTeX, or pdfLaTeX templates and PTIT covers, or troubleshooting Pandoc lists, wide tables, identifiers, pre-rendered diagrams, citations, and TeX logs. Do not use for office document conversion (DOCX/XLSX/PPTX), LaTeX posters, journal venue templates, or presentation slides. |
| 2 | [technical-doc-author](owned/technical-doc-author/SKILL.md) | Use when authoring, restructuring, or auditing software engineering specs and operational documents across 8 archetypes (SRS/PRD, SDD, ADR, RFC, benchmark report, postmortem/RCA, API spec, runbook/SOP). Triggers on 'SRS', 'PRD', 'SDD', 'design doc', 'ADR', 'RFC', 'postmortem', 'RCA', 'API spec', 'runbook', or 'SOP'. Do not use for standalone prose polishing, generic drafting without archetype governance, standalone diagram rendering, feature scaffolding, or application coding. |

</details>

### engineering

<details>
<summary>Show 3 skills</summary>

| # | Skill | Description |
| --- | --- | --- |
| 3 | [commit-slicer](owned/commit-slicer/SKILL.md) | Use when analyzing Git changes (whole working tree, current conversation, specific folder, feature group, branch, or diff range) to organize balanced single-intent commits, avoid over-splitting or dumping unrelated edits together, and draft plain-English Conventional Commits with optional body or footer. Do not use for a single tiny isolated edit with no grouping needed, or for running git commit automatically without explicit user confirmation. |
| 4 | [deep-system-optimizer](owned/deep-system-optimizer/SKILL.md) | Use when converting idle quota or unattended runs into an exhaustive, crash-safe, read-only audit and system optimization package for a codebase, workspace, or knowledge vault. Triggers on 'đốt token', 'burn quota', 'unattended optimization', 'resumable audit', or 'deep audit'. Do not use for live interactive coding, single-file bugfixes, interactive tutoring or quizzing, or workspace configuration syncing alone. |
| 5 | [tech-mentor](owned/tech-mentor/SKILL.md) | Use when understanding, tracing, or safely operating on a concrete software artifact: function/API dissection, codebase and execution-flow walkthroughs, or CLI/tooling and diagnostic coaching. Triggers on 'how does this function work', 'trace flow', 'explain this project', 'what does this flag mean', 'giải thích hàm này', 'trace luồng', 'cờ lệnh này làm gì', or 'lỗi này do đâu'. Do not use for abstract theory, quizzes, mock exams, full design specs, or debugging without teaching intent. |

</details>

### workflow

<details>
<summary>Show 4 skills</summary>

| # | Skill | Description |
| --- | --- | --- |
| 6 | [checkpoint-review](owned/checkpoint-review/SKILL.md) | Use when checking a completed decision boundary, an execution step, or an artifact for errors, omissions, or readiness to proceed. Includes discussions with no artifact, post-step evidence checks, formal artifact reviews, and scoped re-reviews. Do not use for every chat turn, direct fixes, academic manuscript peer review, or unattended multi-hour audits. |
| 7 | [conversation-export](owned/conversation-export/SKILL.md) | Use when discovering, reading, auditing, exporting, or compressing local conversation transcripts into full-fidelity Markdown/JSON or a reusable handoff package. Triggers on 'read conversation', 'export conversation', 'audit conversations', 'compress session', 'save context', 'hand off', 'đọc hội thoại', 'xuất cuộc trò chuyện', 'tóm tắt để dùng lại', or 'nén hội thoại'. Do not use for simple one-question answers with no history or reuse intent. |
| 8 | [grounding-source-finder](owned/grounding-source-finder/SKILL.md) | Use when a design choice, business rule, policy, formula, or methodological decision lacks coverage in local files and needs external standards, canonical books, or vetted specifications before proceeding. Triggers on 'find a source', 'need a reference', 'cơ sở lý thuyết', or 'tìm chuẩn cho quyết định'. Do not use for academic paper lookups, DOIs, preprints, systematic literature reviews, or reading existing local workspace files. |
| 9 | [skill-router](owned/skill-router/SKILL.md) | Use when selecting the minimal matching skills for a user prompt from the skills actually available in the active workspace. Scans live skill listings, catalogs, and directories dynamically, ranks candidates by intent, sub-phase, and exclusions, resolves conflicts against active workspace rules, loads 0 - 3 core skills per sub-phase, and announces routing only on gaps, conflicts, or explicit request. Do not use to replace active workspace rules or execute work before reading selected skills. |

</details>

## External Skills

### diagram-skills-package

<details>
<summary>Show 11 skills</summary>

| # | Skill | Description |
| --- | --- | --- |
| 1 | [activity](external/diagram-skills-package/claude-code/.claude/skills/activity/SKILL.md) | Dùng khi cần vẽ activity/flowchart diagram Mermaid cho 1 quy trình nghiệp vụ có nhiều nhánh quyết định (approval flow, refund workflow). Kích hoạt bằng `/activity "<mô tả quy trình>" --feature <slug>`. |
| 2 | [activity-swimlane](external/diagram-skills-package/claude-code/.claude/skills/activity-swimlane/SKILL.md) | Dùng khi cần vẽ activity diagram có SWIMLANE THẬT (mỗi vai trò 1 lane thẳng cột) cho quy trình đa vai trò bằng PlantUML - lane cố định, node nhảy lane theo actor, đẹp/rõ hơn Mermaid subgraph và D2 khi nhiều tương tác chéo lane. Kích hoạt bằng `/activity-swimlane "<mô tả quy trình>" --feature <slug>`. Khác `/activity` (Mermaid inline, subgraph giả), `/d2-activity` (D2, đẹp nhưng lane xô lệch khi nhiều cross-edge), `/bpmn` (chuẩn OMG import Camunda). |
| 3 | [bpmn](external/diagram-skills-package/claude-code/.claude/skills/bpmn/SKILL.md) | Dùng khi cần vẽ BPMN 2.0 chuẩn OMG cho 1 quy trình nghiệp vụ đa vai trò (approval, onboarding, refund...). Kích hoạt bằng `/bpmn "<mô tả quy trình>" --feature <slug>`. Khác `/activity` (Mermaid gần đúng, không phải chuẩn OMG). |
| 4 | [d2-activity](external/diagram-skills-package/claude-code/.claude/skills/d2-activity/SKILL.md) | Dùng khi cần vẽ activity/flowchart diagram ĐẸP đứng riêng (nhiều nhánh quyết định, swimlane) bằng D2 - layout ELK gọn hơn Mermaid rõ rệt. Kích hoạt bằng `/d2-activity "<mô tả quy trình>" --feature <slug>`. Khác `/activity` (Mermaid inline vào flows.md, dàn xấu khi nhiều nhánh), `/d2-erd` (ERD), `/d2-architect` (kiến trúc hệ thống) và `/bpmn` (chuẩn OMG, import Camunda). |
| 5 | [d2-architect](external/diagram-skills-package/claude-code/.claude/skills/d2-architect/SKILL.md) | Dùng khi cần vẽ sơ đồ kiến trúc hệ thống (component, service, DB lồng nhau) bằng D2 - layout ELK, đẹp hơn Mermaid cho loại sơ đồ này. Kích hoạt bằng `/d2-architect --feature <slug>`. Cùng họ với `/d2-activity`, `/d2-erd`. |
| 6 | [d2-erd](external/diagram-skills-package/claude-code/.claude/skills/d2-erd/SKILL.md) | Dùng khi cần vẽ ERD đẹp bằng D2 (sql_table với PK/FK, layout ELK). Kích hoạt bằng `/d2-erd --feature <slug>`. Khác `/erd` (Mermaid, nhúng inline). Cùng họ với `/d2-activity`, `/d2-architect`. |
| 7 | [dbdiagram](external/diagram-skills-package/claude-code/.claude/skills/dbdiagram/SKILL.md) | Dùng khi cần sinh schema database dạng DBML (.dbml, import dbdiagram.io / dbdocs.io, export SQL) cho data model 1 feature - tầng gần dev nhất trong họ ERD. Kích hoạt bằng `/dbdiagram --feature <slug>`. Khác `/erd` (Mermaid nhúng inline, type gọn cho BA đọc) và `/d2-erd` (D2 hình đẹp standalone). |
| 8 | [erd](external/diagram-skills-package/claude-code/.claude/skills/erd/SKILL.md) | Dùng khi cần vẽ Entity-Relationship Diagram (Mermaid) cho data model của 1 feature. Kích hoạt bằng `/erd --feature <slug>`. |
| 9 | [sequence](external/diagram-skills-package/claude-code/.claude/skills/sequence/SKILL.md) | Dùng khi cần vẽ sequence diagram Mermaid cho 1 flow (login, checkout, webhook, error recovery). Kích hoạt bằng `/sequence "<mô tả>" --feature <slug>`. |
| 10 | [state](external/diagram-skills-package/claude-code/.claude/skills/state/SKILL.md) | Dùng khi cần vẽ state diagram Mermaid cho 1 entity có nhiều trạng thái + transition (Account, Order, Subscription...). Kích hoạt bằng `/state <entity> --feature <slug>`. |
| 11 | [usecase-diagram](external/diagram-skills-package/claude-code/.claude/skills/usecase-diagram/SKILL.md) | Dùng khi cần vẽ use case diagram (tổng quan actor + use case bằng hình) cho 1 feature. Kích hoạt bằng `/usecase-diagram --feature <slug>`. Khác `/usecase` (doc text chi tiết từng use case). Dùng PlantUML native (không phải Mermaid workaround) - package grouping, include/extend/generalization chuẩn UML. |

</details>
