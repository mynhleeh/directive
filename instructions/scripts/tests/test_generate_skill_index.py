"""Unit tests for instructions/scripts/generate_skill_index.py."""

import io
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import instructions.scripts.generate_skill_index as gsi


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


class TestCheckDriftDetection(unittest.TestCase):
    def test_check_passes_when_matching(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_path = Path(tmp_dir)
            out_file = tmp_path / "SKILL_INDEX.md"

            # Mock generate_index_content to return fixed text
            with patch("instructions.scripts.generate_skill_index.generate_index_content", return_value="EXPECTED\n"):
                out_file.write_text("EXPECTED\n", encoding="utf-8", newline="\n")
                with patch("sys.argv", ["generate_skill_index.py", "--check", "--output", str(out_file)]):
                    with patch("sys.stdout", new_callable=io.StringIO):
                        rc = gsi.main()
                        self.assertEqual(rc, 0)

    def test_check_fails_when_stale(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_path = Path(tmp_dir)
            out_file = tmp_path / "SKILL_INDEX.md"

            with patch("instructions.scripts.generate_skill_index.generate_index_content", return_value="NEW\n"):
                out_file.write_text("OLD\n", encoding="utf-8")
                with patch("sys.argv", ["generate_skill_index.py", "--check", "--output", str(out_file)]):
                    with patch("sys.stdout", new_callable=io.StringIO):
                        rc = gsi.main()
                        self.assertEqual(rc, 1)

    def test_check_fails_when_file_missing(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_path = Path(tmp_dir)
            out_file = tmp_path / "NON_EXISTENT.md"

            with patch("instructions.scripts.generate_skill_index.generate_index_content", return_value="NEW\n"):
                with patch("sys.argv", ["generate_skill_index.py", "--check", "--output", str(out_file)]):
                    with patch("sys.stdout", new_callable=io.StringIO):
                        rc = gsi.main()
                        self.assertEqual(rc, 1)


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
            for skill in (active_skill, external_skill):
                skill.mkdir(parents=True)
                (skill / "SKILL.md").write_text(
                    f"---\nname: {skill.name}\ndescription: Example\n---\n",
                    encoding="utf-8",
                )

            output = gsi.generate_index_content(
                skills_root / "active", skills_root / "external", skills_root
            )
            self.assertIn("## Choose a Source\n", output)
            self.assertIn("## Skills by Source\n", output)
            overview = output.split("## Choose a Source\n", 1)[1].split(
                "## Skills by Source\n", 1
            )[0]
            catalog = output.split("## Skills by Source\n", 1)[1]
            self.assertLess(overview.index("[`active`]"), overview.index("[`humanizer`]"))
            self.assertLess(catalog.index("### active"), catalog.index("### humanizer"))
            self.assertIn("| Source | Used for | Tier | Origin | Skills | Notes |", overview)
            self.assertIn("Find a skill by its purpose", output)

    def test_minimal_catalog_format(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_path = Path(tmp_dir)
            active_dir = tmp_path / "active"
            external_dir = tmp_path / "external"
            skill_b = active_dir / "zeta-skill"
            skill_a = active_dir / "alpha-skill"
            skill_b.mkdir(parents=True)
            skill_a.mkdir(parents=True)
            (skill_b / "SKILL.md").write_text("---\nname: zeta-skill\ndescription: Zeta desc\n---\n", encoding="utf-8")
            (skill_a / "SKILL.md").write_text("---\nname: alpha-skill\ndescription: Alpha desc\n---\n", encoding="utf-8")

            out = gsi.generate_index_content(active_dir, external_dir, tmp_path)
            self.assertNotIn("For human developers:", out)
            self.assertNotIn("For AI agents:", out)
            self.assertNotIn("Exported ID", out)
            self.assertIn("| # | Skill | Description |", out)
            # Alphabetical order inside source
            idx_a = out.index("[alpha-skill]")
            idx_b = out.index("[zeta-skill]")
            self.assertLess(idx_a, idx_b)
            self.assertNotIn("on collision", out)


if __name__ == "__main__":
    unittest.main()
