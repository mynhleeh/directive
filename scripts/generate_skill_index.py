#!/usr/bin/env python3
"""Generate instructions/skills/INDEX.md from active and external skills.

Enforces deterministic sorting, canonical source trust tiers, license attribution,
description sanitization, and Markdown formatting compliance.
"""

import argparse
import difflib
import os
from pathlib import Path
import re
import sys
from typing import Any, Dict, List, Optional, Set, Tuple

REPO_ROOT = Path(__file__).resolve().parent.parent

ACTIVE_PATH = REPO_ROOT / "instructions" / "skills" / "active"
ARCHIVE_PATH = REPO_ROOT / "instructions" / "skills" / "archive"
EXTERNAL_PATH = REPO_ROOT / "instructions" / "skills" / "external"
SKILLS_DIR = REPO_ROOT / "instructions" / "skills"
DEFAULT_OUTPUT = SKILLS_DIR / "INDEX.md"

SOURCE_METADATA: Dict[str, Dict[str, Any]] = {
    "anthropics": {
        "focus": "Official Claude skills, skill creation, and document formats",
        "tier": 2,
        "origin": "Git Submodule",
        "license": "Apache-2.0 (most); `docx`/`pdf`/`pptx`/`xlsx` proprietary",
        "notes": "4 document skills source-available only",
        "rel_path": "external/anthropics/",
    },
    "AI-Research-SKILLs": {
        "focus": "ML engineering, training, evaluation, and LLM serving",
        "tier": 3,
        "origin": "Git Submodule",
        "license": "MIT",
        "notes": "23 numbered ML research topic folders",
        "rel_path": "external/AI-Research-SKILLs/",
    },
    "Auto-Empirical-Research-Skills": {
        "focus": "Econometric pipelines, causal inference, and replication",
        "tier": 3,
        "origin": "Git Submodule",
        "license": "MIT",
        "notes": "78 top-level suites with nested skills",
        "rel_path": "external/Auto-Empirical-Research-Skills/",
    },
    "humanizer": {
        "focus": "Prose revision removing stock AI writing tells",
        "tier": 3,
        "origin": "Git Submodule",
        "license": "MIT",
        "notes": "Standalone skill",
        "rel_path": "external/humanizer/",
    },
    "ppt-master": {
        "focus": "Native editable PPTX generation, templates, and SVG-to-DrawingML workflows",
        "tier": 3,
        "origin": "Git Submodule",
        "license": "MIT (optional `PyMuPDF` dependency is AGPL-3.0)",
        "notes": "Standalone skill under `skills/ppt-master/`; optional `PyMuPDF` is AGPL-3.0",
        "rel_path": "external/ppt-master/",
    },
    "scientific-agent-skills": {
        "focus": "Scientific computing, bioinformatics, chemistry, quantum",
        "tier": 3,
        "origin": "Git Submodule",
        "license": "MIT",
        "notes": "Canonical skills under `skills/`",
        "rel_path": "external/scientific-agent-skills/",
    },
    "superpowers": {
        "focus": "Structured brainstorming, TDD, planning, verification",
        "tier": 3,
        "origin": "Git Submodule",
        "license": "MIT",
        "notes": "Canonical skills under `skills/`",
        "rel_path": "external/superpowers/",
    },
    "ui-ux-pro-max-skill": {
        "focus": "UI/UX design intelligence, design systems, and slides",
        "tier": 3,
        "origin": "Git Submodule",
        "license": "MIT",
        "notes": "`.claude/skills` deduplicates `cli/assets`",
        "rel_path": "external/ui-ux-pro-max-skill/",
    },
    "andrej-karpathy": {
        "focus": "Behavioral coding heuristics adapted from Karpathy notes",
        "tier": 4,
        "origin": "Git Submodule",
        "license": "MIT (in skill)",
        "notes": "Third-party self-authored adaptation; candidate heuristics",
        "rel_path": "external/andrej-karpathy/",
    },
    "deeptutor-eduhub": {
        "focus": "Education, tutoring, study, and cognitive model skills",
        "tier": 4,
        "origin": "Vendored Dir",
        "license": "Per-skill MIT / MIT-0; some missing",
        "notes": "EduHub registry (`.hub-lock.json`); absent from `.gitmodules`",
        "rel_path": "external/deeptutor-eduhub/",
    },
    "diagram-skills-package": {
        "focus": "IT Business Analyst diagramming (Mermaid, PlantUML, D2, BPMN, DBML)",
        "tier": 4,
        "origin": "Vendored Dir",
        "license": "MIT",
        "notes": "Canonical skills reside under `claude-code/.claude/skills/`",
        "rel_path": "external/diagram-skills-package/",
    },
    "reuseforge-standalone-bundle-v1.0.0": {
        "focus": "ReuseForge architecture, scouting, and gate routing family",
        "tier": 4,
        "origin": "Vendored Dir",
        "license": "Unspecified (`MANIFEST.json`)",
        "notes": "Standalone bundle (`reuseforge/1.0`) under `skills/`",
        "rel_path": "external/reuseforge-standalone-bundle-v1.0.0/",
    },
    "active": {
        "focus": "Owned standalone skills grouped by domain topic",
        "tier": 5,
        "origin": "In-house",
        "license": "MIT / Owned",
        "notes": "Operational Role: Executable",
        "rel_path": "active/",
    },
    "archive": {
        "focus": "Retired owned skills retained for historical reference",
        "tier": 6,
        "origin": "In-house",
        "license": "MIT / Owned",
        "notes": "Not active defaults",
        "rel_path": "archive/",
    },
}

DOMAIN_METADATA: Dict[str, str] = {
    "academy": "Studying, concept explanation, interactive drills, coaching, and exam prep.",
    "engineering": "Coding, git workflows, code comprehension, auditing, and system optimization.",
    "documentation": "Technical specs, report authoring, and document format conversion.",
    "visualization": "Interactive diagrams, steppers, and unified system or concept maps.",
    "workflow": "Source grounding, literature synthesis, conversation export, and meta-tooling.",
}


def parse_frontmatter(text: str) -> Tuple[Optional[str], Optional[str]]:
    """Parse YAML frontmatter name and description without external dependencies."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return None, None

    fm_lines = []
    closing_idx = -1
    for idx, line in enumerate(lines[1:], 1):
        if line.strip() in ("---", "..."):
            closing_idx = idx
            break
        fm_lines.append(line)

    name = None
    desc_lines = []
    in_desc = False

    for line in fm_lines:
        if not in_desc:
            name_match = re.match(r"^name:\s*(.*)$", line)
            if name_match:
                val = name_match.group(1).strip().strip("'\"")
                name = val
                continue
            desc_match = re.match(r"^description:\s*(.*)$", line)
            if desc_match:
                val = desc_match.group(1).strip()
                in_desc = True
                if val in (">", ">-", "|", "|-", ""):
                    pass
                else:
                    if (val.startswith('"') and val.endswith('"')) or (val.startswith("'") and val.endswith("'")):
                        desc_lines.append(val[1:-1])
                    else:
                        desc_lines.append(val)
                continue
        else:
            if re.match(r"^[a-zA-Z0-9_-]+:\s*", line):
                in_desc = False
                name_match = re.match(r"^name:\s*(.*)$", line)
                if name_match:
                    name = name_match.group(1).strip().strip("'\"")
                continue

            if line.strip() == "":
                continue

            indent = len(line) - len(line.lstrip())
            if indent > 0:
                desc_lines.append(line.strip())
            else:
                in_desc = False

    description = " ".join([l for l in desc_lines if l]).strip() if desc_lines else None

    # Fallback to first body paragraph if description is absent
    if not description and closing_idx != -1 and closing_idx + 1 < len(lines):
        body_lines = lines[closing_idx + 1 :]
        body_para = []
        for bline in body_lines:
            sline = bline.strip()
            if not sline:
                if body_para:
                    break
                continue
            if sline.startswith("#"):
                continue
            body_para.append(sline)
        if body_para:
            description = " ".join(body_para).strip()

    return name, description


def parse_domain(text: str) -> Optional[str]:
    """Parse top-level YAML frontmatter domain key without external dependencies."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return None
    for line in lines[1:]:
        if line.strip() in ("---", "..."):
            break
        match = re.match(r"^domain:\s*(.+?)\s*$", line)
        if match:
            val = match.group(1).strip().strip("'\"")
            return val if val else None
    return None


def clean_description(desc: Optional[str]) -> str:
    """Normalize and escape description string for single-line Markdown table cells."""
    if not desc:
        return ""
    desc = desc.replace("→", "->").replace("⇒", "->")
    desc = desc.replace("—", " - ").replace("–", " - ")
    desc = re.sub(r"[\r\n\t]+", " ", desc)
    desc = re.sub(r" {2,}", " ", desc)
    # Unescape escaped pipes first, then escape all pipes
    desc = desc.replace(r"\|", "|")
    desc = desc.replace("|", r"\|")
    if re.search(r"(?<!\\)\\$", desc):
        desc = desc[:-1] + " "

    # Protect pseudo-markdown links like [text](url) in descriptions from rendering as broken links
    def _quote_pseudo_link(match: re.Match) -> str:
        text, url = match.group(1), match.group(2)
        if url.startswith(("http://", "https://", "mailto:", "#")):
            return match.group(0)
        return f"`[{text}]({url})`"

    desc = re.sub(r"(?<!`)(?<!\\)\[([^\]]+)\]\(([^)]+)\)(?!`)", _quote_pseudo_link, desc)
    return desc.strip()


def find_owned_skills(dir_path: Path, state: str) -> List[Tuple[str, str, Path]]:
    """Discover flat owned skills containing SKILL.md directly under dir_path."""
    skills: List[Tuple[str, str, Path]] = []
    if not dir_path.is_dir():
        return skills
    for child in sorted(dir_path.iterdir()):
        if child.is_dir() and (child / "SKILL.md").exists():
            skills.append((state, child.name, child))
    return skills


def find_active_skills(dir_path: Path) -> List[Tuple[str, str, Path]]:
    """Discover active skills containing SKILL.md directly under active/."""
    return find_owned_skills(dir_path, "active")


def find_submodule_skills(sub_dir: Path) -> List[Tuple[str, str, Path]]:
    """Discover deduplicated skills inside an external skill source directory."""
    skills: List[Tuple[str, str, Path]] = []
    seen: Set[str] = set()
    if not sub_dir.is_dir():
        return skills
    for root, dirs, files in os.walk(sub_dir):
        dirs.sort()
        if "SKILL.md" in files:
            current = Path(root)
            skill_name = sub_dir.name if current == sub_dir else current.name
            if skill_name in seen:
                continue
            seen.add(skill_name)
            skills.append((sub_dir.name, skill_name, current))
    return skills


def find_all_skills(
    active_dir: Path, external_dir: Path, archive_dir: Optional[Path] = None
) -> List[Tuple[str, str, Path]]:
    """Collect canonical active, archived, and external skills across configured directories."""
    skills: List[Tuple[str, str, Path]] = []
    skills.extend(find_owned_skills(active_dir, "active"))
    if archive_dir is not None:
        skills.extend(find_owned_skills(archive_dir, "archive"))
    if external_dir.is_dir():
        for sub in sorted(external_dir.iterdir()):
            if sub.is_dir():
                skills.extend(find_submodule_skills(sub))
    return skills


def compute_raw_counts(
    active_dir: Path, external_dir: Path, archive_dir: Optional[Path] = None
) -> Dict[str, int]:
    """Count raw SKILL.md occurrences per source directory on disk."""
    raw_counts: Dict[str, int] = {}
    if active_dir.is_dir():
        raw_counts["active"] = sum(1 for root, _, files in os.walk(active_dir) if "SKILL.md" in files)
    if archive_dir is not None and archive_dir.is_dir():
        raw_counts["archive"] = sum(1 for root, _, files in os.walk(archive_dir) if "SKILL.md" in files)
    if external_dir.is_dir():
        for sub in external_dir.iterdir():
            if sub.is_dir():
                raw_counts[sub.name] = sum(1 for root, _, files in os.walk(sub) if "SKILL.md" in files)
    return raw_counts


def _render_toggle_table(heading: str, header: str, delimiter: str, rows: List[str]) -> List[str]:
    """Render an H3 subsection wrapping a compact Markdown table inside a collapsed toggle."""
    label = f"Show {len(rows)} skill" if len(rows) == 1 else f"Show {len(rows)} skills"
    return [
        "",
        f"### {heading}",
        "",
        "<details>",
        f"<summary>{label}</summary>",
        "",
        header,
        delimiter,
        *rows,
        "",
        "</details>",
    ]


def _render_owned_skills(owned_by_domain: Dict[str, List[Dict[str, str]]]) -> List[str]:
    """Render owned active and archived skills grouped by domain inside collapsed toggles."""
    section = [
        "",
        "## Owned Skills",
        "",
        "Owned skills grouped alphabetically by domain topic (`active` is Tier 5 executable; `archive` is Tier 6 historical reference, not active defaults). Workspace `README.md` files reference these domains rather than duplicating skill directories.",
    ]
    row_number = 1
    for domain in sorted(owned_by_domain, key=str.lower):
        items = owned_by_domain[domain]
        if not items:
            continue
        rows = [
            f"| {row_number + offset} | [{item['display_name']}]({item['rel_path']}) | `{item['status']}` | {item['description']} |"
            for offset, item in enumerate(items)
        ]
        row_number += len(items)
        section.extend(_render_toggle_table(domain, "| # | Skill | Status | Description |", "| --- | --- | --- | --- |", rows))
    return section


def _render_external_skills(
    sorted_sources: List[str], skills_by_source: Dict[str, List[Dict[str, str]]]
) -> List[str]:
    """Render external skill sources inside collapsed toggles below each H3 heading."""
    section = ["", "## External Skills"]
    for source in sorted_sources:
        if source in ("active", "archive"):
            continue
        rows = [
            f"| {idx} | [{item['display_name']}]({item['rel_path']}) | {item['description']} |"
            for idx, item in enumerate(skills_by_source[source], 1)
        ]
        section.extend(_render_toggle_table(source, "| # | Skill | Description |", "| --- | --- | --- |", rows))
    return section


def _slice_section(content: str, start_heading: str, end_heading: Optional[str] = None) -> str:
    """Return text between start_heading and end_heading, or empty string if absent."""
    if start_heading not in content:
        return ""
    after = content.split(start_heading, 1)[1]
    if end_heading is None:
        return after
    return after.split(end_heading, 1)[0] if end_heading in after else ""


def _format_write_summary(output_path: Path, content: str) -> str:
    """Build the single-line stdout summary reported after writing INDEX.md."""
    choose_block = _slice_section(content, "## Choose a Source", "## Owned Skills")
    owned_block = _slice_section(content, "## Owned Skills", "## External Skills")
    external_block = _slice_section(content, "## External Skills")
    owned_lines = owned_block.splitlines()
    skill_count = sum(1 for line in content.splitlines() if re.match(r"^\|\s*\d+\s*\|", line))
    source_count = sum(1 for line in choose_block.splitlines() if re.match(r"^\|\s*\[", line))
    active_count = sum(1 for line in owned_lines if re.match(r"^\|\s*\d+\s*\|\s*[^|]+\|\s*`active`\s*\|", line))
    archive_count = sum(1 for line in owned_lines if re.match(r"^\|\s*\d+\s*\|\s*[^|]+\|\s*`archive`\s*\|", line))
    domain_count = sum(1 for line in owned_lines if line.startswith("### "))
    ext_source_count = sum(1 for line in external_block.splitlines() if line.startswith("### "))
    return (
        f"SUCCESS: Generated {output_path} ({skill_count} canonical skills across {source_count} sources: "
        f"{active_count} active, {archive_count} archived across {domain_count} domains, {ext_source_count} external sources)."
    )


def generate_index_content(
    active_dir: Path,
    external_dir: Path,
    skills_root: Path,
    archive_dir: Optional[Path] = None,
) -> str:
    """Generate the full content of instructions/skills/INDEX.md."""
    skills = find_all_skills(active_dir, external_dir, archive_dir=archive_dir)
    discovered_sources: Set[str] = set(s[0] for s in skills)

    unknown_sources = discovered_sources - set(SOURCE_METADATA.keys())
    if unknown_sources:
        raise ValueError(
            f"Unregistered skill source(s) discovered: {sorted(unknown_sources)}. "
            "Update SOURCE_METADATA with tier and provenance metadata before generating index."
        )

    raw_counts = compute_raw_counts(active_dir, external_dir, archive_dir=archive_dir)

    # Show owned sources (active, archive) first, then external sources by tier and name.
    def _source_sort_key(source: str) -> Tuple[int, int, str]:
        if source == "active":
            return (0, 0, source)
        if source == "archive":
            return (1, 0, source)
        return (2, SOURCE_METADATA[source]["tier"], source.lower())

    sorted_sources = sorted(SOURCE_METADATA.keys(), key=_source_sort_key)

    skills_by_source: Dict[str, List[Dict[str, str]]] = {src: [] for src in sorted_sources}
    owned_by_domain: Dict[str, List[Dict[str, str]]] = {
        dom: [] for dom in sorted(DOMAIN_METADATA.keys(), key=str.lower)
    }

    for source, dir_name, path in skills:
        skill_file = path / "SKILL.md"
        text = skill_file.read_text(encoding="utf-8", errors="replace")
        yaml_name, desc = parse_frontmatter(text)
        display_name = yaml_name if yaml_name else dir_name
        rel_path = skill_file.relative_to(skills_root).as_posix()
        cleaned_desc = clean_description(desc)

        entry: Dict[str, str] = {
            "display_name": display_name,
            "rel_path": rel_path,
            "description": cleaned_desc,
        }

        if source in ("active", "archive"):
            domain = parse_domain(text)
            if not domain:
                raise ValueError(
                    f"Owned skill '{display_name}' ({rel_path}) is missing required 'domain:' frontmatter."
                )
            if domain not in DOMAIN_METADATA:
                raise ValueError(
                    f"Owned skill '{display_name}' ({rel_path}) has unknown domain '{domain}'. "
                    f"Register it in DOMAIN_METADATA ({sorted(DOMAIN_METADATA.keys())})."
                )
            entry["domain"] = domain
            entry["status"] = source
            owned_by_domain[domain].append(entry)

        skills_by_source[source].append(entry)

    for src in sorted_sources:
        skills_by_source[src].sort(key=lambda s: (s["display_name"].lower(), s["rel_path"].lower()))
    for dom in owned_by_domain:
        owned_by_domain[dom].sort(key=lambda s: (s["display_name"].lower(), s["rel_path"].lower()))

    lines: List[str] = [
        "---",
        "name: skills-index",
        'description: "Catalog of skills under instructions/skills/ organized by lifecycle state, domain topic, and source. Read to find a skill by name, domain, and description."',
        "version: 3.0.0",
        "tags: [skills, index, tiers, lifecycle, domains, catalog, capabilities]",
        "metadata:",
        '  author: "directive"',
        '  scope: "All active, archived, and external skills under instructions/skills/"',
        "---",
        "",
        "# Skill Index",
        "",
        "Find a skill by its purpose, then read its full `SKILL.md` before using it. This catalog covers skills stored under `instructions/skills/`, keeping `active/` and `archive/` flat on disk while grouping owned skills by domain topic. The [repository README](../../README.md) defines source-trust tiers.",
        "",
        "## Choose a Source",
        "",
        "| Source | Used for | Tier | Origin | Skills | Notes |",
        "| --- | --- | --- | --- | --- | --- |",
    ]

    for src in sorted_sources:
        meta = SOURCE_METADATA[src]
        canonical_count = len(skills_by_source[src])
        raw_count = raw_counts.get(src, canonical_count)
        count_str = f"{canonical_count} ({raw_count} raw)" if raw_count > canonical_count else str(canonical_count)
        source_link = f"[`{src}`]({meta['rel_path']})"
        tier_str = f"`Tier {meta['tier']}`"
        lines.append(
            f"| {source_link} | {meta['focus']} | {tier_str} | {meta['origin']} | {count_str} | {meta['notes']} |"
        )

    lines.extend(_render_owned_skills(owned_by_domain))

    lines.extend(_render_external_skills(sorted_sources, skills_by_source))

    lines.append("")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate instructions/skills/INDEX.md")
    parser.add_argument("--write", action="store_true", help="Write generated index to target output file.")
    parser.add_argument("--check", action="store_true", help="Check if target output file matches generated content.")
    parser.add_argument("--output", type=Path, default=None, help="Target output file path.")
    args = parser.parse_args()

    if not args.write and not args.check:
        args.write = True

    output_path = args.output if args.output else DEFAULT_OUTPUT
    content = generate_index_content(ACTIVE_PATH, EXTERNAL_PATH, SKILLS_DIR, archive_dir=ARCHIVE_PATH)

    if args.check:
        if not output_path.exists():
            print(f"FAIL: Target file {output_path} does not exist.")
            return 1
        current = output_path.read_bytes().decode("utf-8")
        if current == content:
            print(f"PASS: {output_path} is synchronized with source trees (0 drift).")
            return 0
        diff = list(
            difflib.unified_diff(
                current.splitlines(keepends=True),
                content.splitlines(keepends=True),
                fromfile=str(output_path),
                tofile="generated",
                n=3,
            )
        )
        print(f"FAIL: Drift detected between {output_path} and canonical skills ({len(diff)} diff lines):")
        sys.stdout.writelines(diff[:40])
        if len(diff) > 40:
            print(f"... and {len(diff) - 40} more lines.")
        return 1

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(content, encoding="utf-8", newline="\n")
    print(_format_write_summary(output_path, content))
    return 0


if __name__ == "__main__":
    sys.exit(main())
