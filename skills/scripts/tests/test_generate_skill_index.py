"""Unit tests for skills/scripts/generate_skill_index.py."""

import io
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import skills.scripts.generate_skill_index as gsi


class TestParseFrontmatter(unittest.TestCase):
    def test_single_line_unquoted(self):
        text = "---\nname: my-skill\ndescription: Simple single line description\n---\n# Body\n"
        name, desc = gsi.parse_frontmatter(text)
        self.assertEqual(name, "my-skill")
        self.assertEqual(desc, "Simple single line description")

    def test_single_line_quoted(self):
        text = '---\nname: "quoted-skill"\ndescription: "Quoted description with spaces"\n---\n'
        name, desc = gsi.parse_frontmatter(text)
        self.assertEqual(name, "quoted-skill")
        self.assertEqual(desc, "Quoted description with spaces")

    def test_block_scalar_gt(self):
        text = "---\nname: block-skill\ndescription: >\n  First line of block\n  second line of block\nversion: 1.0\n---\n"
        name, desc = gsi.parse_frontmatter(text)
        self.assertEqual(name, "block-skill")
        self.assertEqual(desc, "First line of block second line of block")

    def test_block_scalar_pipe(self):
        text = "---\nname: pipe-skill\ndescription: |\n  Line 1\n  Line 2\n---\n"
        name, desc = gsi.parse_frontmatter(text)
        self.assertEqual(name, "pipe-skill")
        self.assertEqual(desc, "Line 1 Line 2")

    def test_fallback_to_body_paragraph(self):
        text = "---\nname: no-desc-skill\nversion: 1.0\n---\n# Heading\n\nThis is the first body paragraph.\nIt continues here.\n\nSecond paragraph."
        name, desc = gsi.parse_frontmatter(text)
        self.assertEqual(name, "no-desc-skill")
        self.assertEqual(desc, "This is the first body paragraph. It continues here.")

    def test_no_frontmatter(self):
        text = "# Just markdown without frontmatter\nSome content."
        name, desc = gsi.parse_frontmatter(text)
        self.assertIsNone(name)
        self.assertIsNone(desc)

    def test_parse_domain_reads_quoted_and_unquoted_values(self):
        self.assertEqual(gsi.parse_domain("---\nname: x\ndomain: academy\n---\n"), "academy")
        self.assertEqual(gsi.parse_domain('---\nname: x\ndomain: "engineering"\n---\n'), "engineering")
        self.assertEqual(gsi.parse_domain("---\nname: x\ndomain: 'workflow'\n---\n"), "workflow")
        self.assertIsNone(gsi.parse_domain("---\nname: x\n---\n"))
        self.assertIsNone(gsi.parse_domain("# No frontmatter\ndomain: academy\n"))


class TestCleanDescription(unittest.TestCase):
    def test_unicode_arrows(self):
        self.assertEqual(gsi.clean_description("Step 1 → Step 2 ⇒ Step 3"), "Step 1 -> Step 2 -> Step 3")

    def test_dashes(self):
        self.assertEqual(gsi.clean_description("A — B – C"), "A - B - C")

    def test_pipe_escaping(self):
        self.assertEqual(gsi.clean_description("Option A | Option B"), r"Option A \| Option B")
        # Ensure already escaped pipe is not double escaped
        self.assertEqual(gsi.clean_description(r"Option A \| Option B"), r"Option A \| Option B")

    def test_whitespace_collapsing(self):
        self.assertEqual(gsi.clean_description("Multiple   spaces\tand\n\nnewlines"), "Multiple spaces and newlines")

    def test_trailing_backslash(self):
        cleaned = gsi.clean_description("Ending with backslash\\")
        self.assertFalse(cleaned.endswith("\\"))


class TestOwnedSourceContract(unittest.TestCase):
    def test_owned_skill_is_discovered_and_rendered_without_status_column(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            root = Path(tmp_dir)
            owned = root / "owned" / "study-guide"
            owned.mkdir(parents=True)
            (owned / "SKILL.md").write_text(
                "---\nname: study-guide\ndomain: workflow\ndescription: Use when studying.\n---\n",
                encoding="utf-8",
            )
            discovered = gsi.find_all_skills(root / "owned", root / "external")
            self.assertEqual(discovered, [("owned", "study-guide", owned)])
            output = gsi.generate_index_content(root / "owned", root / "external", root)
            self.assertIn("[study-guide](owned/study-guide/SKILL.md)", output)
            self.assertIn("| # | Skill | Description |", output)
            self.assertEqual(output.count("## Owned Skills"), 1)

    def test_empty_owned_source_is_registered_even_when_no_skills_exist(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            root = Path(tmp_dir)
            output = gsi.generate_index_content(root / "owned", root / "external", root)
            remote_section = output.split("## Remote Skill Sources\n", 1)[1].split("## Owned Skills\n", 1)[0]
            self.assertNotIn("[owned](owned/)", remote_section)
            self.assertIn("## Owned Skills", output)
            self.assertIn("## External Skills", output)


class TestUnregisteredSourceGuard(unittest.TestCase):
    def test_unknown_source_raises_error(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_path = Path(tmp_dir)
            owned_dir = tmp_path / "owned"
            external_dir = tmp_path / "external"
            skills_root = tmp_path

            # Create an unregistered external source
            alien_skill = external_dir / "alien-repo" / "skills" / "alien-skill"
            alien_skill.mkdir(parents=True)
            (alien_skill / "SKILL.md").write_text("---\nname: alien\ndescription: Alien\n---\n", encoding="utf-8")

            with self.assertRaises(ValueError) as ctx:
                gsi.generate_index_content(owned_dir, external_dir, skills_root)
            self.assertIn("Unregistered skill source(s) discovered", str(ctx.exception))
            self.assertIn("alien-repo", str(ctx.exception))

    def test_missing_or_unknown_domain_raises_error(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_path = Path(tmp_dir)
            owned_dir = tmp_path / "owned"
            external_dir = tmp_path / "external"
            missing = owned_dir / "no-domain"
            missing.mkdir(parents=True)
            (missing / "SKILL.md").write_text("---\nname: no-domain\ndescription: Missing\n---\n", encoding="utf-8")

            with self.assertRaises(ValueError) as ctx_missing:
                gsi.generate_index_content(owned_dir, external_dir, tmp_path)
            self.assertIn("no-domain", str(ctx_missing.exception))

            (missing / "SKILL.md").write_text(
                "---\nname: no-domain\ndomain: workflow\ndescription: Fixed\n---\n",
                encoding="utf-8",
            )
            bad_skill = owned_dir / "bad-domain"
            bad_skill.mkdir(parents=True)
            (bad_skill / "SKILL.md").write_text(
                "---\nname: bad-domain\ndomain: unknown-topic\ndescription: Bad\n---\n",
                encoding="utf-8",
            )

            with self.assertRaises(ValueError) as ctx_bad:
                gsi.generate_index_content(owned_dir, external_dir, tmp_path)
            self.assertIn("unknown-topic", str(ctx_bad.exception))


class TestAcademyOwnership(unittest.TestCase):
    def test_academy_domain_is_not_a_reusable_owned_source(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            root = Path(tmp_dir)
            skill = root / "owned" / "course-drill"
            skill.mkdir(parents=True)
            (skill / "SKILL.md").write_text(
                "---\nname: course-drill\ndomain: academy\ndescription: Use when drilling.\n---\n",
                encoding="utf-8",
            )
            with self.assertRaisesRegex(ValueError, "academy"):
                gsi.generate_index_content(root / "owned", root / "external", root)


class TestCheckDriftDetection(unittest.TestCase):
    def test_check_passes_when_matching(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_path = Path(tmp_dir)
            out_file = tmp_path / "SKILL_INDEX.md"

            # Mock generate_index_content to return fixed text
            with patch("skills.scripts.generate_skill_index.generate_index_content", return_value="EXPECTED\n"):
                out_file.write_text("EXPECTED\n", encoding="utf-8", newline="\n")
                with patch("sys.argv", ["generate_skill_index.py", "--check", "--output", str(out_file)]):
                    with patch("sys.stdout", new_callable=io.StringIO):
                        rc = gsi.main()
                        self.assertEqual(rc, 0)

    def test_check_fails_when_stale(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_path = Path(tmp_dir)
            out_file = tmp_path / "SKILL_INDEX.md"

            with patch("skills.scripts.generate_skill_index.generate_index_content", return_value="NEW\n"):
                out_file.write_text("OLD\n", encoding="utf-8")
                with patch("sys.argv", ["generate_skill_index.py", "--check", "--output", str(out_file)]):
                    with patch("sys.stdout", new_callable=io.StringIO):
                        rc = gsi.main()
                        self.assertEqual(rc, 1)

    def test_check_fails_when_file_missing(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_path = Path(tmp_dir)
            out_file = tmp_path / "NON_EXISTENT.md"

            with patch("skills.scripts.generate_skill_index.generate_index_content", return_value="NEW\n"):
                with patch("sys.argv", ["generate_skill_index.py", "--check", "--output", str(out_file)]):
                    with patch("sys.stdout", new_callable=io.StringIO):
                        rc = gsi.main()
                        self.assertEqual(rc, 1)

    def test_write_banner_reports_owned_and_external_counts(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            out_file = Path(tmp_dir) / "SKILL_INDEX.md"
            sample = (
                "## Remote Skill Sources\n\n"
                "| Source | Description | Tier |\n"
                "| --- | --- | --- |\n"
                "| [superpowers](https://github.com/obra/superpowers) | x | 3 |\n"
                "| local-file-src | y | 4 |\n\n"
                "## Owned Skills\n\n"
                "| # | Skill | Description |\n| --- | --- | --- |\n"
                "| **documentation** |  |  |\n"
                "| 1 | [a](owned/a/SKILL.md) | d |\n"
                "| **engineering** |  |  |\n"
                "| 2 | [b](owned/b/SKILL.md) | d |\n\n"
                "## External Skills\n\n### diagram-skills-package\n\n"
                "| # | Skill | Description |\n| --- | --- | --- |\n| 1 | s | d |\n"
            )
            with patch("skills.scripts.generate_skill_index.generate_index_content", return_value=sample):
                with patch("sys.argv", ["generate_skill_index.py", "--write", "--output", str(out_file)]):
                    buf = io.StringIO()
                    with patch("sys.stdout", buf):
                        rc = gsi.main()
            self.assertEqual(rc, 0)
            self.assertIn("3 canonical local skills across 2 local sources", buf.getvalue())
            self.assertIn("2 owned across 2 domains", buf.getvalue())
            self.assertIn("1 vendored external sources", buf.getvalue())
            self.assertIn("2 remote sources", buf.getvalue())


class TestSkillDiscovery(unittest.TestCase):
    def test_find_all_skills_owned_standalone_and_nested_dedup(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_path = Path(tmp_dir)
            owned_dir = tmp_path / "owned"
            external_dir = tmp_path / "external"
            z_skill = owned_dir / "z-skill"
            a_skill = owned_dir / "a-skill"
            z_skill.mkdir(parents=True)
            a_skill.mkdir(parents=True)
            (z_skill / "SKILL.md").write_text("---\nname: z-skill\n---\n", encoding="utf-8")
            (a_skill / "SKILL.md").write_text("---\nname: a-skill\n---\n", encoding="utf-8")
            (owned_dir / "not-a-skill").mkdir(parents=True)

            standalone = external_dir / "standalone-pack"
            standalone.mkdir(parents=True)
            (standalone / "SKILL.md").write_text("---\nname: standalone-pack\n---\n", encoding="utf-8")

            nested = external_dir / "ext-pack" / "skills" / "sub-skill"
            nested.mkdir(parents=True)
            (nested / "SKILL.md").write_text("---\nname: sub-skill\n---\n", encoding="utf-8")
            dup = external_dir / "ext-pack" / "mirror" / "sub-skill"
            dup.mkdir(parents=True)
            (dup / "SKILL.md").write_text("---\nname: sub-skill\n---\n", encoding="utf-8")

            found = gsi.find_all_skills(owned_dir, external_dir)
            self.assertEqual(
                found,
                [
                    ("owned", "a-skill", a_skill),
                    ("owned", "z-skill", z_skill),
                    ("ext-pack", "sub-skill", dup),
                    ("standalone-pack", "standalone-pack", standalone),
                ],
            )

    def test_find_submodule_skills_sorts_unsorted_walk_dirs(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            sub_dir = Path(tmp_dir) / "ext-pack"
            a_skill = sub_dir / "a-first" / "dup-skill"
            z_skill = sub_dir / "z-second" / "dup-skill"
            a_skill.mkdir(parents=True)
            z_skill.mkdir(parents=True)
            (a_skill / "SKILL.md").write_text("---\nname: dup-skill\n---\n", encoding="utf-8")
            (z_skill / "SKILL.md").write_text("---\nname: dup-skill\n---\n", encoding="utf-8")

            def unsorted_walk(root_path):
                root_p = Path(root_path)
                dirs = ["z-second", "a-first"]
                yield str(root_p), dirs, []
                for d in dirs:
                    sub = root_p / d
                    yield str(sub), ["dup-skill"], []
                    yield str(sub / "dup-skill"), [], ["SKILL.md"]

            with patch("os.walk", side_effect=unsorted_walk):
                found = gsi.find_submodule_skills(sub_dir)

            self.assertEqual(found, [("ext-pack", "dup-skill", a_skill)])

    def test_find_all_skills_ignores_missing_dirs_and_loose_files(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_path = Path(tmp_dir)
            self.assertEqual(gsi.find_all_skills(tmp_path / "missing-a", tmp_path / "missing-e"), [])

            owned_dir = tmp_path / "owned"
            external_dir = tmp_path / "external"
            owned_dir.mkdir()
            external_dir.mkdir()
            (owned_dir / "SKILL.md").write_text("---\nname: loose\n---\n", encoding="utf-8")
            (owned_dir / "notes.md").write_text("# stray", encoding="utf-8")
            (external_dir / "README.md").write_text("# stray", encoding="utf-8")

            self.assertEqual(gsi.find_all_skills(owned_dir, external_dir), [])

    def test_find_all_skills_discovers_root_local_pack_and_rejects_duplicates(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            skills_root = Path(tmp_dir)
            owned_dir = skills_root / "owned"
            external_dir = skills_root / "external"
            root_pack = skills_root / "diagram-skills-package" / "skills" / "erd"
            root_pack.mkdir(parents=True)
            (root_pack / "SKILL.md").write_text("---\nname: erd\n---\n", encoding="utf-8")
            scripts_dir = skills_root / "scripts" / "helper"
            scripts_dir.mkdir(parents=True)
            (scripts_dir / "SKILL.md").write_text("---\nname: ignored-script\n---\n", encoding="utf-8")
            cache_dir = skills_root / ".cache" / "cached"
            cache_dir.mkdir(parents=True)
            (cache_dir / "SKILL.md").write_text("---\nname: ignored-cache\n---\n", encoding="utf-8")

            found = gsi.find_all_skills(owned_dir, external_dir, skills_root=skills_root)
            self.assertEqual(found, [("diagram-skills-package", "erd", root_pack)])

            dup_pack = external_dir / "diagram-skills-package" / "skills" / "erd"
            dup_pack.mkdir(parents=True)
            (dup_pack / "SKILL.md").write_text("---\nname: erd\n---\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "Duplicate skill source 'diagram-skills-package'"):
                gsi.find_all_skills(owned_dir, external_dir, skills_root=skills_root)


class TestGeneratedFormat(unittest.TestCase):
    def test_remote_sources_table_excludes_local_sources_and_dropped_columns(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            root = Path(tmp_dir)
            owned = root / "owned" / "local-skill"
            local_pack = root / "diagram-skills-package" / "external-skill"
            owned.mkdir(parents=True)
            local_pack.mkdir(parents=True)
            (owned / "SKILL.md").write_text(
                "---\nname: local-skill\ndomain: workflow\ndescription: Example\n---\n", encoding="utf-8"
            )
            (local_pack / "SKILL.md").write_text(
                "---\nname: external-skill\ndescription: Example\n---\n", encoding="utf-8"
            )
            output = gsi.generate_index_content(root / "owned", root / "external", root)
            self.assertIn("local skills under `owned/` and `diagram-skills-package/`", output)
            self.assertNotIn("## Choose a Source", output)
            overview = output.split("## Remote Skill Sources\n", 1)[1].split("## Owned Skills\n", 1)[0]
            self.assertIn("| Source | Description | Tier |", overview)
            self.assertNotIn("| Origin |", overview)
            self.assertNotIn("| Skills |", overview)
            self.assertNotIn("[owned]", overview)
            self.assertNotIn("[diagram-skills-package]", overview)
            self.assertNotIn("[`", overview)
            self.assertNotIn("`Tier ", overview)
            self.assertLess(output.index("## Owned Skills"), output.index("## External Skills"))
            self.assertIn("[local-skill](owned/local-skill/SKILL.md)", output)
            self.assertIn("[external-skill](diagram-skills-package/external-skill/SKILL.md)", output)

    def test_owned_skills_grouped_in_single_table_without_toggles(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            root = Path(tmp_dir)
            fixtures = (
                ("format-guide", "documentation"),
                ("doc-author", "documentation"),
                ("commit-slicer", "engineering"),
            )
            for name, domain in fixtures:
                skill_dir = root / "owned" / name
                skill_dir.mkdir(parents=True)
                (skill_dir / "SKILL.md").write_text(
                    f"---\nname: {name}\ndomain: {domain}\ndescription: Example\n---\n",
                    encoding="utf-8",
                )
            output = gsi.generate_index_content(root / "owned", root / "external", root)
            owned_section = output.split("## Owned Skills\n", 1)[1].split("## External Skills\n", 1)[0]
            self.assertNotIn("### ", owned_section)
            self.assertNotIn("<details>", owned_section)
            self.assertEqual(owned_section.count("| # | Skill | Description |"), 1)
            self.assertIn(
                "| # | Skill | Description |\n"
                "| --- | --- | --- |\n"
                "| **documentation** |  |  |\n"
                "| 1 | [doc-author](owned/doc-author/SKILL.md) | Example |\n"
                "| 2 | [format-guide](owned/format-guide/SKILL.md) | Example |\n"
                "| **engineering** |  |  |\n"
                "| 3 | [commit-slicer](owned/commit-slicer/SKILL.md) | Example |",
                owned_section,
            )

    def test_owned_skills_empty_renders_no_domain_toggles(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            root = Path(tmp_dir)
            output = gsi.generate_index_content(root / "owned", root / "external", root)
            owned_section = output.split("## Owned Skills\n", 1)[1].split("## External Skills\n", 1)[0]
            self.assertNotIn("### ", owned_section)
            self.assertNotIn("<details>", owned_section)
            self.assertNotIn("| # |", owned_section)

    def test_external_skills_rendered_as_plain_tables_without_toggles(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            skills_root = Path(tmp_dir)
            external_dir = skills_root / "external"
            for base, rel, name, desc in (
                (external_dir, "solo-ext/single", "single", "Single skill"),
                (skills_root, "diagram-skills-package/skills/alpha", "alpha", "First"),
                (skills_root, "diagram-skills-package/skills/beta", "beta", "Second"),
            ):
                skill_dir = base / rel
                skill_dir.mkdir(parents=True)
                (skill_dir / "SKILL.md").write_text(
                    f"---\nname: {name}\ndescription: {desc}\n---\n",
                    encoding="utf-8",
                )

            patched_meta = {
                **gsi.SOURCE_METADATA,
                "solo-ext": {
                    "tier": 4,
                    "rel_path": "external/solo-ext/",
                },
            }
            with patch.dict(gsi.SOURCE_METADATA, patched_meta, clear=True):
                output = gsi.generate_index_content(skills_root / "owned", external_dir, skills_root)
            external_section = output.split("## External Skills\n", 1)[1]
            self.assertNotIn("<details", external_section)
            self.assertNotIn("</details>", external_section)
            self.assertIn(
                "### solo-ext\n\n"
                "| # | Skill | Description |\n| --- | --- | --- |\n"
                "| 1 | [single](external/solo-ext/single/SKILL.md) | Single skill |",
                external_section,
            )
            self.assertIn(
                "### diagram-skills-package\n\n"
                "| # | Skill | Description |\n| --- | --- | --- |\n"
                "| 1 | [alpha](diagram-skills-package/skills/alpha/SKILL.md) | First |\n"
                "| 2 | [beta](diagram-skills-package/skills/beta/SKILL.md) | Second |",
                external_section,
            )

    def test_empty_vendored_external_source_renders_plain_table(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            skills_root = Path(tmp_dir)
            output = gsi.generate_index_content(skills_root / "owned", skills_root / "external", skills_root)
            external_section = output.split("## External Skills\n", 1)[1]
            self.assertNotIn("<details", external_section)
            self.assertIn(
                "### diagram-skills-package\n\n"
                "| # | Skill | Description |\n| --- | --- | --- |\n",
                external_section,
            )

    def test_remote_sources_sorted_by_tier_without_origin_skills_commit_or_license(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            root = Path(tmp_dir)
            remote = {
                "humanizer": gsi.SourceSpec(
                    source_id="humanizer",
                    url="https://github.com/blader/humanizer.git",
                    skill_root=".",
                    description="Prose | editing",
                ),
                "anthropics": gsi.SourceSpec(
                    source_id="anthropics",
                    url="https://github.com/anthropics/skills.git",
                    skill_root="skills",
                    description="Official suite (excludes template/).",
                ),
            }
            output = gsi.generate_index_content(root / "owned", root / "external", root, remote_sources=remote)
            overview = output.split("## Remote Skill Sources\n", 1)[1].split("## Owned Skills\n", 1)[0]
            self.assertNotIn("## Choose a Source", output)
            self.assertNotIn("Pinned Ref", output)
            self.assertNotIn("License", output)
            self.assertNotIn("/commit/", output)
            self.assertIn(
                "| [anthropics](https://github.com/anthropics/skills) | Official suite (excludes template/). | 2 |",
                overview,
            )
            self.assertIn(
                "| [humanizer](https://github.com/blader/humanizer) | Prose \\| editing | 3 |",
                overview,
            )
            self.assertLess(overview.index("[anthropics]"), overview.index("[humanizer]"))
            self.assertNotIn("[owned]", overview)
            self.assertNotIn("[diagram-skills-package]", overview)

    def test_unregistered_remote_source_missing_tier_raises_error(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            root = Path(tmp_dir)
            remote = {
                "unregistered-remote": gsi.SourceSpec(
                    source_id="unregistered-remote",
                    url="https://github.com/example/new.git",
                    skill_root="skills",
                    description="New source",
                )
            }
            with self.assertRaisesRegex(ValueError, "unregistered-remote"):
                gsi.generate_index_content(root / "owned", root / "external", root, remote_sources=remote)

    def test_overlapping_local_and_remote_source_raises_error(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            root = Path(tmp_dir)
            remote = {
                "owned": gsi.SourceSpec(
                    source_id="owned",
                    url="https://github.com/example/owned.git",
                    skill_root="skills",
                    description="Colliding source",
                )
            }
            with self.assertRaisesRegex(ValueError, r"both local SOURCE_METADATA and remote manifest.*owned"):
                gsi.generate_index_content(root / "owned", root / "external", root, remote_sources=remote)

    def test_minimal_catalog_format(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_path = Path(tmp_dir)
            owned_dir = tmp_path / "owned"
            external_dir = tmp_path / "external"
            skill_b = owned_dir / "zeta-skill"
            skill_a = owned_dir / "alpha-skill"
            skill_b.mkdir(parents=True)
            skill_a.mkdir(parents=True)
            (skill_b / "SKILL.md").write_text(
                "---\nname: zeta-skill\ndomain: engineering\ndescription: Zeta desc\n---\n",
                encoding="utf-8",
            )
            (skill_a / "SKILL.md").write_text(
                "---\nname: alpha-skill\ndomain: engineering\ndescription: Alpha desc\n---\n",
                encoding="utf-8",
            )

            out = gsi.generate_index_content(owned_dir, external_dir, tmp_path)
            owned_section = out.split("## Owned Skills\n", 1)[1].split("## External Skills\n", 1)[0]
            self.assertNotIn("For human developers:", out)
            self.assertNotIn("For AI agents:", out)
            self.assertNotIn("Exported ID", out)
            self.assertIn("| # | Skill | Description |", owned_section)
            self.assertIn("| # | Skill | Description |", out.split("## External Skills\n", 1)[1])
            idx_a = owned_section.index("| 1 | [alpha-skill]")
            idx_b = owned_section.index("| 2 | [zeta-skill]")
            self.assertLess(idx_a, idx_b)
            self.assertNotIn("on collision", out)


if __name__ == "__main__":
    unittest.main()
