#!/usr/bin/env python3
"""Generate skills/INDEX.md from owned and external skills.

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

REPO_ROOT = Path(__file__).resolve().parents[2]
if __package__ in (None, ""):
    sys.path.insert(0, str(REPO_ROOT))

from skills.scripts.skills_sync_lib.sources import (
    DEFAULT_MANIFEST_PATH,
    SourceSpec,
    commit_web_url,
    load_sources,
    repo_web_url,
)

OWNED_PATH = REPO_ROOT / "skills" / "owned"
EXTERNAL_PATH = REPO_ROOT / "skills" / "external"
SKILLS_DIR = REPO_ROOT / "skills"
EXTERNAL_SOURCES_PATH = DEFAULT_MANIFEST_PATH
DEFAULT_OUTPUT = SKILLS_DIR / "INDEX.md"

SOURCE_METADATA: Dict[str, Dict[str, Any]] = {
    "deeptutor-eduhub": {
        "focus": "Education, tutoring, study, and cognitive model skills",
        "tier": 4,
        "origin": "Vendored Dir",
        "license": "Per-skill MIT / MIT-0; some missing",
        "notes": "EduHub registry (`.hub-lock.json`); absent from remote manifest",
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
    "owned": {
        "focus": "Owned standalone skills grouped by domain topic",
        "tier": 5,
        "origin": "In-house",
        "license": "MIT / Owned",
        "notes": "Reusable source; verify runtime availability separately",
        "rel_path": "owned/",
    },
}

DOMAIN_METADATA: Dict[str, str] = {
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


def find_owned_skills(dir_path: Path) -> List[Tuple[str, str, Path]]:
    """Discover flat owned skills containing SKILL.md directly under dir_path."""
    skills: List[Tuple[str, str, Path]] = []
    if not dir_path.is_dir():
        return skills
    for child in sorted(dir_path.iterdir()):
        if child.is_dir() and (child / "SKILL.md").exists():
            skills.append(("owned", child.name, child))
    return skills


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


def find_all_skills(owned_dir: Path, external_dir: Path) -> List[Tuple[str, str, Path]]:
    """Collect canonical owned and external skills across configured directories."""
    skills = find_owned_skills(owned_dir)
    if external_dir.is_dir():
        for sub in sorted(external_dir.iterdir()):
            if sub.is_dir():
                skills.extend(find_submodule_skills(sub))
    return skills


def compute_raw_counts(owned_dir: Path, external_dir: Path) -> Dict[str, int]:
    """Count raw SKILL.md occurrences per source directory on disk."""
    raw_counts: Dict[str, int] = {}
    if owned_dir.is_dir():
        raw_counts["owned"] = sum(1 for _, _, files in os.walk(owned_dir) if "SKILL.md" in files)
    if external_dir.is_dir():
        for sub in external_dir.iterdir():
            if sub.is_dir():
                raw_counts[sub.name] = sum(1 for _, _, files in os.walk(sub) if "SKILL.md" in files)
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
    """Render owned skills grouped by domain inside collapsed toggles."""
    section = [
        "",
        "## Owned Skills",
        "",
        "Owned skills are grouped alphabetically by domain topic. A listed source is not proof that a runtime loaded the skill.",
    ]
    row_number = 1
    for domain in sorted(owned_by_domain, key=str.lower):
        items = owned_by_domain[domain]
        if not items:
            continue
        rows = [
            f"| {row_number + offset} | [{item['display_name']}]({item['rel_path']}) | {item['description']} |"
            for offset, item in enumerate(items)
        ]
        row_number += len(items)
        section.extend(_render_toggle_table(domain, "| # | Skill | Description |", "| --- | --- | --- |", rows))
    return section


def _render_external_skills(
    sorted_sources: List[str], skills_by_source: Dict[str, List[Dict[str, str]]]
) -> List[str]:
    """Render external skill sources inside collapsed toggles below each H3 heading."""
    section = ["", "## External Skills"]
    for source in sorted_sources:
        if source == "owned":
            continue
        rows = [
            f"| {idx} | [{item['display_name']}]({item['rel_path']}) | {item['description']} |"
            for idx, item in enumerate(skills_by_source[source], 1)
        ]
        section.extend(_render_toggle_table(source, "| # | Skill | Description |", "| --- | --- | --- |", rows))
    return section


def _render_remote_sources(remote_sources: Dict[str, SourceSpec]) -> List[str]:
    """Render remote Git skill sources declared in skills/external-sources.json."""
    section = [
        "",
        "## Remote Skill Sources",
        "",
        "Declared in [external-sources.json](external-sources.json) and pinned by full 40-character commit SHA. "
        "Run `python skills/scripts/skills_sync.py catalog` to refresh the gitignored `.cache/external-catalog.json` index, "
        "`search <query>` to find skills, and `install <source/skill | source>` to fetch into `.agents/skills/`.",
        "",
        "| Source | Used for | Tier | Pinned Ref | Skill Root | License & Notes |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    if not remote_sources:
        return section
    for spec in sorted(remote_sources.values(), key=lambda s: (s.tier, s.source_id.lower())):
        web_url = repo_web_url(spec.url)
        source_cell = f"[{spec.source_id}]({web_url})" if web_url.startswith(("http://", "https://")) else spec.source_id
        short_ref = spec.ref[:7]
        commit_url = commit_web_url(spec.url, spec.ref)
        ref_cell = f"[`{short_ref}`]({commit_url})" if commit_url else f"`{short_ref}`"
        focus_cell = clean_description(spec.focus)
        lic_notes_raw = spec.license
        if spec.notes:
            sep = " " if lic_notes_raw.endswith(".") else ". "
            lic_notes_raw = f"{lic_notes_raw}{sep}{spec.notes}"
        if lic_notes_raw and not lic_notes_raw.endswith("."):
            lic_notes_raw += "."
        lic_notes_cell = clean_description(lic_notes_raw)
        section.append(
            f"| {source_cell} | {focus_cell} | {spec.tier} | {ref_cell} | `{spec.skill_root}` | {lic_notes_cell} |"
        )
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
    external_block = _slice_section(content, "## External Skills", "## Remote Skill Sources")
    if not external_block:
        external_block = _slice_section(content, "## External Skills")
    remote_block = _slice_section(content, "## Remote Skill Sources")
    owned_lines = owned_block.splitlines()
    skill_count = sum(1 for line in (owned_block + "\n" + external_block).splitlines() if re.match(r"^\|\s*\d+\s*\|", line))
    source_count = sum(1 for line in choose_block.splitlines() if re.match(r"^\|\s*\[", line))
    owned_count = sum(1 for line in owned_lines if re.match(r"^\|\s*\d+\s*\|", line))
    domain_count = sum(1 for line in owned_lines if line.startswith("### "))
    ext_source_count = sum(1 for line in external_block.splitlines() if line.startswith("### "))
    remote_count = 0
    in_remote_rows = False
    for line in remote_block.splitlines():
        if re.match(r"^\|\s*---\s*\|", line):
            in_remote_rows = True
            continue
        if in_remote_rows:
            if line.startswith("|"):
                remote_count += 1
            elif line.strip():
                break
    return (
        f"SUCCESS: Generated {output_path} ({skill_count} canonical local skills across {source_count} local sources: "
        f"{owned_count} owned across {domain_count} domains, {ext_source_count} vendored external sources; "
        f"{remote_count} remote sources)."
    )


def generate_index_content(
    owned_dir: Path,
    external_dir: Path,
    skills_root: Path,
    remote_sources: Optional[Dict[str, SourceSpec]] = None,
) -> str:
    """Generate the full content of skills/INDEX.md."""
    if remote_sources is None:
        manifest_candidate = skills_root / "external-sources.json"
        remote_sources = load_sources(manifest_candidate) if manifest_candidate.is_file() else {}
    skills = find_all_skills(owned_dir, external_dir)
    discovered_sources: Set[str] = set(s[0] for s in skills)

    unknown_sources = discovered_sources - set(SOURCE_METADATA.keys())
    if unknown_sources:
        raise ValueError(
            f"Unregistered skill source(s) discovered: {sorted(unknown_sources)}. "
            "Update SOURCE_METADATA with tier and provenance metadata before generating index."
        )

    raw_counts = compute_raw_counts(owned_dir, external_dir)

    # Show owned first, then external sources by tier and name.
    def _source_sort_key(source: str) -> Tuple[int, int, str]:
        if source == "owned":
            return (0, 0, source)
        return (1, SOURCE_METADATA[source]["tier"], source.lower())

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

        if source == "owned":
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
            owned_by_domain[domain].append(entry)

        skills_by_source[source].append(entry)

    for src in sorted_sources:
        skills_by_source[src].sort(key=lambda s: (s["display_name"].lower(), s["rel_path"].lower()))
    for dom in owned_by_domain:
        owned_by_domain[dom].sort(key=lambda s: (s["display_name"].lower(), s["rel_path"].lower()))

    lines: List[str] = [
        "---",
        "name: skills-index",
        'description: "Catalog of local owned/vendored skills and remote external skill sources under skills/. Read to find a skill by name, domain, or source."',
        "version: 4.0.0",
        "tags: [skills, index, tiers, domains, catalog, capabilities]",
        "metadata:",
        '  author: "directive"',
        '  scope: "Local skills and declared remote external sources under skills/"',
        "---",
        "",
        "# Skill Index",
        "",
        "Find a skill by its purpose, then read its full `SKILL.md` before using it. This catalog covers local skills under `owned/` and `external/`, plus remote external Git sources declared in [external-sources.json](external-sources.json). The [repository README](../README.md) defines source-trust tiers.",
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
        source_link = f"[{src}]({meta['rel_path']})"
        tier_str = str(meta["tier"])
        lines.append(
            f"| {source_link} | {meta['focus']} | {tier_str} | {meta['origin']} | {count_str} | {meta['notes']} |"
        )

    lines.extend(_render_owned_skills(owned_by_domain))

    lines.extend(_render_external_skills(sorted_sources, skills_by_source))

    lines.extend(_render_remote_sources(remote_sources))

    lines.append("")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate skills/INDEX.md")
    parser.add_argument("--write", action="store_true", help="Write generated index to target output file.")
    parser.add_argument("--check", action="store_true", help="Check if target output file matches generated content.")
    parser.add_argument("--output", type=Path, default=None, help="Target output file path.")
    args = parser.parse_args()

    if not args.write and not args.check:
        args.write = True

    output_path = args.output if args.output else DEFAULT_OUTPUT
    remote_sources = load_sources(EXTERNAL_SOURCES_PATH)
    content = generate_index_content(OWNED_PATH, EXTERNAL_PATH, SKILLS_DIR, remote_sources=remote_sources)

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
