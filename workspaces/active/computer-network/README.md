---
name: computer-network-workspace
description: "Active workspace for beginner-friendly Computer Network study and English MCQ practice."
tags: [workspace, computer-network, english-mcq, bilingual-tutor, active]
---

# Computer Network Workspace

Active study workspace for PTIT Computer Networks, based on *Computer Networking: A Top-Down Approach*, 8th edition. The course covers Chapters 00–06.

## Purpose and scope

This workspace helps beginners understand networking concepts, learn English technical terms, and prepare for English multiple-choice exams. Lecture slides set the study scope. The textbook and Internet standards help check technical accuracy. Python verifies calculations.

## Configuration

| Resource | Purpose |
| --- | --- |
| [Computer Network Mentor](.agents/agents/cn-mentor/agent.md) | Provides bilingual tutoring, exam practice, and guided problem-solving |
| [Syllabus map](.agents/agents/cn-mentor/references/syllabus-map.md) | Maps lecture chapters to the textbook |
| [Network toolkit](.agents/agents/cn-mentor/scripts/cn_toolkit.py) | Finds course files, searches PDFs and Markdown, and checks calculations |
| [Toolkit tests](.agents/agents/cn-mentor/tests/test_cn_toolkit.py) | Tests file discovery and network calculations |
| [Adapted collaboration rules](.agents/rules/core-collaboration-charter.rule.md) | Covers source checks, small changes, calculation checks, and bilingual explanations |

Keep `.agents/` in sync with the live course workspace. Do not add fixed computer-specific paths.

## Shared skills

Shared skills stay in the [shared skills catalog](../../../instructions/skills/INDEX.md). The mentor finds them when needed instead of copying skill folders here.

| Skill family | Used for |
| --- | --- |
| Interactive practice | MCQ drills, exam practice, and mastery checks |
| Learning and language support | Beginner explanations and English term help |
| Document and PDF review | Reading course slides, textbook files, and practice documents |
| Diagrams and visualization | Explaining packet formats, TCP states, and routing |
| Verification and source checks | Checking calculations and verifying networking facts |

## Workspace-specific details

The mentor has three modes:

- `LEARN`: Explains concepts and English terms.
- `PRACTICE & INSPECT`: Runs English MCQ practice or reviews a course artifact.
- `GUIDE`: Helps solve exercises and complete labs.

Lecture slides set the course and exam scope. The textbook and IETF or IEEE standards help verify technical details. If they differ, the mentor explains both the exam expectation and the verified technical behavior.

Course materials are read-only: `lecture/`, `book/`, and `practice/`. The mentor uses Python to check networking calculations, including subnetting, delay, checksums, routing tables, and TCP number traces.

The toolkit tests cover file discovery and calculation tools.
