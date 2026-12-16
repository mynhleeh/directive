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
                "| [`archive`](archive/) | x | `Tier 6` | In-house | 1 | n |\n"
                "| [`superpowers`](external/superpowers/) | x | `Tier 3` | Git | 1 | n |\n\n"
                "## Active Skills\n\n"
                "### academy\n\n| # | Skill | Description |\n| --- | --- | --- |\n| 1 | a | d |\n\n"
                "### engineering\n\n| # | Skill | Description |\n| --- | --- | --- |\n| 1 | b | d |\n\n"
                "### workflow\n\n| # | Skill | Description |\n| --- | --- | --- |\n| 1 | w | d |\n\n"
                "## Archived Skills\n\n| # | Skill | Domain | Description |\n| --- | --- | --- | --- |\n| 1 | c | `workflow` | d |\n\n"
                "## External Skills\n\n"
                "### superpowers\n\n| # | Skill | Description |\n| --- | --- | --- |\n| 1 | s | d |\n"
            )
            with patch("scripts.generate_skill_index.generate_index_content", return_value=sample):
                with patch("sys.argv", ["generate_skill_index.py", "--write", "--output", str(out_file)]):
                    buf = io.StringIO()
                    with patch("sys.stdout", buf):
                        rc = gsi.main()
            self.assertEqual(rc, 0)
            msg = buf.getvalue()
            self.assertIn("5 canonical skills across 3 sources", msg)
            self.assertIn("3 active across 3 domains", msg)
            self.assertIn("1 archived", msg)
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
            self.assertIn("## Active Skills\n", output)
            self.assertIn("## Archived Skills\n", output)
            self.assertIn("## External Skills\n", output)
            overview = output.split("## Choose a Source\n", 1)[1].split(
                "## Active Skills\n", 1
            )[0]
            self.assertLess(overview.index("[`active`]"), overview.index("[`archive`]"))
            self.assertLess(overview.index("[`archive`]"), overview.index("[`humanizer`]"))
            self.assertLess(output.index("## Active Skills"), output.index("## Archived Skills"))
            self.assertLess(output.index("## Archived Skills"), output.index("## External Skills"))
            self.assertIn("| Source | Used for | Tier | Origin | Skills | Notes |", overview)
            self.assertIn("Find a skill by its purpose", output)

    def test_active_grouped_by_domain_and_archive_listed_separately(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            skills_root = Path(tmp_dir)
            active_dir = skills_root / "active"
            archive_dir = skills_root / "archive"
            external_dir = skills_root / "external"

            s_eng = active_dir / "commit-slicer"
            s_acad = active_dir / "learning"
            s_arch = archive_dir / "skill-forge"
            for d, content in (
                (s_eng, "---\nname: commit-slicer\ndomain: engineering\ndescription: Split commits\n---\n"),
                (s_acad, "---\nname: learning\ndomain: academy\ndescription: Goal-backward study\n---\n"),
                (s_arch, "---\nname: skill-forge\ndomain: workflow\ndescription: Retired builder\n---\n"),
            ):
                d.mkdir(parents=True)
                (d / "SKILL.md").write_text(content, encoding="utf-8")

            output = gsi.generate_index_content(active_dir, external_dir, skills_root, archive_dir=archive_dir)
            active_section = output.split("## Active Skills\n", 1)[1].split("## Archived Skills\n", 1)[0]
            archive_section = output.split("## Archived Skills\n", 1)[1].split("## External Skills\n", 1)[0]
            self.assertIn("### academy", active_section)
            self.assertIn("### engineering", active_section)
            self.assertLess(active_section.index("### academy"), active_section.index("### engineering"))
            self.assertIn("[learning](active/learning/SKILL.md)", active_section)
            self.assertNotIn("skill-forge", active_section)
            self.assertIn("| # | Skill | Domain | Description |", archive_section)
            self.assertIn("[skill-forge](archive/skill-forge/SKILL.md) | `workflow` |", archive_section)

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
            self.assertNotIn("For human developers:", out)
            self.assertNotIn("For AI agents:", out)
            self.assertNotIn("Exported ID", out)
            self.assertIn("| # | Skill | Description |", out)
            idx_a = out.index("[alpha-skill]")
            idx_b = out.index("[zeta-skill]")
            self.assertLess(idx_a, idx_b)
            self.assertNotIn("on collision", out)


if __name__ == "__main__":
    unittest.main()
