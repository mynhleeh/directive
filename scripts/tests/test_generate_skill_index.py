"""Unit tests for scripts/generate_skill_index.py."""

import io
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import scripts.generate_skill_index as gsi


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


class TestUnregisteredSourceGuard(unittest.TestCase):
    def test_unknown_source_raises_error(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_path = Path(tmp_dir)
            active_dir = tmp_path / "active"
            external_dir = tmp_path / "external"
            skills_root = tmp_path

            # Create an unregistered external source
            alien_skill = external_dir / "alien-repo" / "skills" / "alien-skill"
            alien_skill.mkdir(parents=True)
            (alien_skill / "SKILL.md").write_text("---\nname: alien\ndescription: Alien\n---\n", encoding="utf-8")

            with self.assertRaises(ValueError) as ctx:
                gsi.generate_index_content(active_dir, external_dir, skills_root)
            self.assertIn("Unregistered skill source(s) discovered", str(ctx.exception))
            self.assertIn("alien-repo", str(ctx.exception))

    def test_missing_or_unknown_domain_raises_error(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_path = Path(tmp_dir)
            active_dir = tmp_path / "active"
            archive_dir = tmp_path / "archive"
            external_dir = tmp_path / "external"
            missing = active_dir / "no-domain"
            missing.mkdir(parents=True)
            (missing / "SKILL.md").write_text("---\nname: no-domain\ndescription: Missing\n---\n", encoding="utf-8")

            with self.assertRaises(ValueError) as ctx_missing:
                gsi.generate_index_content(active_dir, external_dir, tmp_path, archive_dir=archive_dir)
            self.assertIn("no-domain", str(ctx_missing.exception))

            (missing / "SKILL.md").write_text(
                "---\nname: no-domain\ndomain: workflow\ndescription: Fixed\n---\n",
                encoding="utf-8",
            )
            bad_arch = archive_dir / "bad-arch"
            bad_arch.mkdir(parents=True)
            (bad_arch / "SKILL.md").write_text(
                "---\nname: bad-arch\ndomain: unknown-topic\ndescription: Bad\n---\n",
                encoding="utf-8",
            )

            with self.assertRaises(ValueError) as ctx_bad:
                gsi.generate_index_content(active_dir, external_dir, tmp_path, archive_dir=archive_dir)
            self.assertIn("unknown-topic", str(ctx_bad.exception))


class TestCheckDriftDetection(unittest.TestCase):
    def test_check_passes_when_matching(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_path = Path(tmp_dir)
            out_file = tmp_path / "SKILL_INDEX.md"

            # Mock generate_index_content to return fixed text
            with patch("scripts.generate_skill_index.generate_index_content", return_value="EXPECTED\n"):
                out_file.write_text("EXPECTED\n", encoding="utf-8", newline="\n")
                with patch("sys.argv", ["generate_skill_index.py", "--check", "--output", str(out_file)]):
                    with patch("sys.stdout", new_callable=io.StringIO):
                        rc = gsi.main()
                        self.assertEqual(rc, 0)

    def test_check_fails_when_stale(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_path = Path(tmp_dir)
            out_file = tmp_path / "SKILL_INDEX.md"

            with patch("scripts.generate_skill_index.generate_index_content", return_value="NEW\n"):
                out_file.write_text("OLD\n", encoding="utf-8")
                with patch("sys.argv", ["generate_skill_index.py", "--check", "--output", str(out_file)]):
                    with patch("sys.stdout", new_callable=io.StringIO):
                        rc = gsi.main()
                        self.assertEqual(rc, 1)

    def test_check_fails_when_file_missing(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_path = Path(tmp_dir)
            out_file = tmp_path / "NON_EXISTENT.md"

            with patch("scripts.generate_skill_index.generate_index_content", return_value="NEW\n"):
                with patch("sys.argv", ["generate_skill_index.py", "--check", "--output", str(out_file)]):
                    with patch("sys.stdout", new_callable=io.StringIO):
                        rc = gsi.main()
                        self.assertEqual(rc, 1)

    def test_write_banner_reports_actual_source_and_lifecycle_counts(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_path = Path(tmp_dir)
            out_file = tmp_path / "SKILL_INDEX.md"
            sample = (
                "## Choose a Source\n\n"
                "| Source | Used for | Tier | Origin | Skills | Notes |\n"
                "| --- | --- | --- | --- | --- | --- |\n"
                "| [`active`](active/) | x | `Tier 5` | In-house | 3 | n |\n"
                "| [`archive`](archive/) | x | `Tier 6` | In-house | 2 | n |\n"
                "| [`superpowers`](external/superpowers/) | x | `Tier 3` | Git | 1 | n |\n\n"
                "## Owned Skills\n\n"
                "### academy\n\n<details>\n<summary>Show 1 skill</summary>\n\n"
                "| # | Skill | Status | Description |\n| --- | --- | --- | --- |\n"
                "| 1 | [a](active/a/SKILL.md) | `active` | d |\n\n</details>\n\n"
                "### documentation\n\n<details>\n<summary>Show 1 skill</summary>\n\n"
                "| # | Skill | Status | Description |\n| --- | --- | --- | --- |\n"
                "| 2 | [old-doc](archive/old-doc/SKILL.md) | `archive` | mentions \\| `active` \\| safely |\n\n</details>\n\n"
                "### engineering\n\n<details>\n<summary>Show 1 skill</summary>\n\n"
                "| # | Skill | Status | Description |\n| --- | --- | --- | --- |\n"
                "| 3 | [b](active/b/SKILL.md) | `active` | d |\n\n</details>\n\n"
                "### workflow\n\n<details>\n<summary>Show 2 skills</summary>\n\n"
                "| # | Skill | Status | Description |\n| --- | --- | --- | --- |\n"
                "| 4 | [c](archive/c/SKILL.md) | `archive` | d |\n"
                "| 5 | [w](active/w/SKILL.md) | `active` | d |\n\n</details>\n\n"
                "## External Skills\n\n"
                "### superpowers\n\n<details>\n<summary>Show 1 skill</summary>\n\n"
                "| # | Skill | Description |\n| --- | --- | --- |\n| 1 | s | d |\n\n</details>\n"
            )
            with patch("scripts.generate_skill_index.generate_index_content", return_value=sample):
                with patch("sys.argv", ["generate_skill_index.py", "--write", "--output", str(out_file)]):
                    buf = io.StringIO()
                    with patch("sys.stdout", buf):
                        rc = gsi.main()
            self.assertEqual(rc, 0)
            msg = buf.getvalue()
            self.assertIn("6 canonical skills across 3 sources", msg)
            self.assertIn("3 active, 2 archived across 4 domains", msg)
            self.assertIn("1 external sources", msg)


class TestSkillDiscovery(unittest.TestCase):
    def test_find_all_skills_active_standalone_and_nested_dedup(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_path = Path(tmp_dir)
            active_dir = tmp_path / "active"
            external_dir = tmp_path / "external"
            z_skill = active_dir / "z-skill"
            a_skill = active_dir / "a-skill"
            z_skill.mkdir(parents=True)
            a_skill.mkdir(parents=True)
            (z_skill / "SKILL.md").write_text("---\nname: z-skill\n---\n", encoding="utf-8")
            (a_skill / "SKILL.md").write_text("---\nname: a-skill\n---\n", encoding="utf-8")
            (active_dir / "not-a-skill").mkdir(parents=True)

            standalone = external_dir / "standalone-pack"
            standalone.mkdir(parents=True)
            (standalone / "SKILL.md").write_text("---\nname: standalone-pack\n---\n", encoding="utf-8")

            nested = external_dir / "ext-pack" / "skills" / "sub-skill"
            nested.mkdir(parents=True)
            (nested / "SKILL.md").write_text("---\nname: sub-skill\n---\n", encoding="utf-8")
            dup = external_dir / "ext-pack" / "mirror" / "sub-skill"
            dup.mkdir(parents=True)
            (dup / "SKILL.md").write_text("---\nname: sub-skill\n---\n", encoding="utf-8")

            found = gsi.find_all_skills(active_dir, external_dir)
            self.assertEqual(
                found,
                [
                    ("active", "a-skill", a_skill),
                    ("active", "z-skill", z_skill),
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

            active_dir = tmp_path / "active"
            external_dir = tmp_path / "external"
            active_dir.mkdir()
            external_dir.mkdir()
            (active_dir / "SKILL.md").write_text("---\nname: loose\n---\n", encoding="utf-8")
            (active_dir / "notes.md").write_text("# stray", encoding="utf-8")
            (external_dir / "README.md").write_text("# stray", encoding="utf-8")

            self.assertEqual(gsi.find_all_skills(active_dir, external_dir), [])


class TestGeneratedFormat(unittest.TestCase):
    def test_active_source_precedes_external_sources_in_both_catalogs(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            skills_root = Path(tmp_dir)
            active_skill = skills_root / "active" / "local-skill"
            external_skill = skills_root / "external" / "humanizer" / "external-skill"
            active_skill.mkdir(parents=True)
            external_skill.mkdir(parents=True)
            (active_skill / "SKILL.md").write_text(
                "---\nname: local-skill\ndomain: workflow\ndescription: Example\n---\n",
                encoding="utf-8",
            )
            (external_skill / "SKILL.md").write_text(
                "---\nname: external-skill\ndescription: Example\n---\n",
                encoding="utf-8",
            )

            output = gsi.generate_index_content(
                skills_root / "active", skills_root / "external", skills_root
            )
            self.assertIn("## Choose a Source\n", output)
            self.assertIn("## Owned Skills\n", output)
            self.assertNotIn("## Active Skills\n", output)
            self.assertNotIn("## Archived Skills\n", output)
            self.assertIn("## External Skills\n", output)
            overview = output.split("## Choose a Source\n", 1)[1].split(
                "## Owned Skills\n", 1
            )[0]
            self.assertLess(overview.index("[`active`]"), overview.index("[`archive`]"))
            self.assertLess(overview.index("[`archive`]"), overview.index("[`humanizer`]"))
            self.assertLess(output.index("## Owned Skills"), output.index("## External Skills"))
            self.assertIn("| Source | Used for | Tier | Origin | Skills | Notes |", overview)
            self.assertIn("Find a skill by its purpose", output)

    def test_owned_skills_grouped_alphabetically_by_domain_with_status(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            skills_root = Path(tmp_dir)
            active_dir = skills_root / "active"
            archive_dir = skills_root / "archive"
            external_dir = skills_root / "external"

            fixtures = (
                (active_dir / "commit-slicer", "commit-slicer", "engineering", "Split commits"),
                (archive_dir / "code-auditor", "code-auditor", "engineering", "Audit code"),
                (active_dir / "doc-author", "doc-author", "documentation", "Write specs"),
                (active_dir / "learning", "learning", "academy", "Goal-backward study"),
                (archive_dir / "skill-forge", "skill-forge", "workflow", "Retired builder"),
            )
            for skill_dir, name, domain, desc in fixtures:
                skill_dir.mkdir(parents=True)
                (skill_dir / "SKILL.md").write_text(
                    f"---\nname: {name}\ndomain: {domain}\ndescription: {desc}\n---\n",
                    encoding="utf-8",
                )

            output = gsi.generate_index_content(active_dir, external_dir, skills_root, archive_dir=archive_dir)
            owned_section = output.split("## Owned Skills\n", 1)[1].split("## External Skills\n", 1)[0]
            self.assertNotIn("## Active Skills", output)
            self.assertNotIn("## Archived Skills", output)
            self.assertNotIn("<details open", output)
            self.assertNotIn(gsi.DOMAIN_METADATA["academy"], owned_section)
            self.assertNotIn("### visualization", owned_section)

            headings = [line for line in owned_section.splitlines() if line.startswith("### ")]
            self.assertEqual(headings, ["### academy", "### documentation", "### engineering", "### workflow"])
            self.assertEqual(owned_section.count("<details>"), 4)
            self.assertEqual(owned_section.count("</details>"), 4)
            expected_eng = (
                "### engineering\n\n"
                "<details>\n"
                "<summary>Show 2 skills</summary>\n\n"
                "| # | Skill | Status | Description |\n"
                "| --- | --- | --- | --- |\n"
                "| 3 | [code-auditor](archive/code-auditor/SKILL.md) | `archive` | Audit code |\n"
                "| 4 | [commit-slicer](active/commit-slicer/SKILL.md) | `active` | Split commits |\n\n"
                "</details>"
            )
            self.assertIn(expected_eng, owned_section)
            self.assertIn("<summary>Show 1 skill</summary>\n\n| # | Skill | Status | Description |\n| --- | --- | --- | --- |\n| 1 | [learning](active/learning/SKILL.md) | `active` | Goal-backward study |\n\n</details>", owned_section)
            self.assertIn("| 2 | [doc-author](active/doc-author/SKILL.md) | `active` | Write specs |", owned_section)
            self.assertIn("| 5 | [skill-forge](archive/skill-forge/SKILL.md) | `archive` | Retired builder |", owned_section)

    def test_owned_skills_empty_renders_no_domain_toggles(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_path = Path(tmp_dir)
            output = gsi.generate_index_content(
                tmp_path / "active", tmp_path / "external", tmp_path, archive_dir=tmp_path / "archive"
            )
            owned_section = output.split("## Owned Skills\n", 1)[1].split("## External Skills\n", 1)[0]
            self.assertNotIn("### ", owned_section)
            self.assertNotIn("<details>", owned_section)
            self.assertNotIn("| # |", owned_section)

    def test_external_skills_wrapped_in_collapsed_toggles_with_pluralization(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            skills_root = Path(tmp_dir)
            external_dir = skills_root / "external"
            for rel, name, desc in (
                ("humanizer", "humanizer", "Single skill"),
                ("superpowers/skills/alpha", "alpha", "First"),
                ("superpowers/skills/beta", "beta", "Second"),
            ):
                skill_dir = external_dir / rel
                skill_dir.mkdir(parents=True)
                (skill_dir / "SKILL.md").write_text(
                    f"---\nname: {name}\ndescription: {desc}\n---\n",
                    encoding="utf-8",
                )

            output = gsi.generate_index_content(skills_root / "active", external_dir, skills_root)
            external_section = output.split("## External Skills\n", 1)[1]
            self.assertNotIn("<details open", external_section)
            self.assertEqual(external_section.count("<details>"), 12)
            self.assertEqual(external_section.count("</details>"), 12)
            self.assertIn(
                "### humanizer\n\n<details>\n<summary>Show 1 skill</summary>\n\n"
                "| # | Skill | Description |\n| --- | --- | --- |\n"
                "| 1 | [humanizer](external/humanizer/SKILL.md) | Single skill |\n\n</details>",
                external_section,
            )
            self.assertIn(
                "### superpowers\n\n<details>\n<summary>Show 2 skills</summary>\n\n"
                "| # | Skill | Description |\n| --- | --- | --- |\n"
                "| 1 | [alpha](external/superpowers/skills/alpha/SKILL.md) | First |\n"
                "| 2 | [beta](external/superpowers/skills/beta/SKILL.md) | Second |\n\n</details>",
                external_section,
            )
            self.assertIn(
                "### ppt-master\n\n<details>\n<summary>Show 0 skills</summary>\n\n"
                "| # | Skill | Description |\n| --- | --- | --- |\n\n</details>",
                external_section,
            )

    def test_minimal_catalog_format(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_path = Path(tmp_dir)
            active_dir = tmp_path / "active"
            external_dir = tmp_path / "external"
            skill_b = active_dir / "zeta-skill"
            skill_a = active_dir / "alpha-skill"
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

            out = gsi.generate_index_content(active_dir, external_dir, tmp_path)
            owned_section = out.split("## Owned Skills\n", 1)[1].split("## External Skills\n", 1)[0]
            self.assertNotIn("For human developers:", out)
            self.assertNotIn("For AI agents:", out)
            self.assertNotIn("Exported ID", out)
            self.assertIn("| # | Skill | Status | Description |", owned_section)
            self.assertIn("| # | Skill | Description |", out.split("## External Skills\n", 1)[1])
            idx_a = owned_section.index("| 1 | [alpha-skill]")
            idx_b = owned_section.index("| 2 | [zeta-skill]")
            self.assertLess(idx_a, idx_b)
            self.assertNotIn("on collision", out)


if __name__ == "__main__":
    unittest.main()
