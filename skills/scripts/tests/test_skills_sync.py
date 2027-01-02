"""Unit and local-Git integration tests for skills/scripts/skills_sync.py and skills_sync_lib."""

import io
import json
import os
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

import skills.scripts.skills_sync as cli
from skills.scripts.skills_sync_lib.catalog import build_catalog, search_catalog
from skills.scripts.skills_sync_lib.fetcher import (
    install_targets,
    parse_target,
    temp_workspace,
    validate_skill_name,
)
from skills.scripts.skills_sync_lib.sources import (
    DEFAULT_MANIFEST_PATH,
    SourceSpec,
    commit_web_url,
    load_sources,
    repo_web_url,
)


def _git(repo: Path, *args: str) -> str:
    proc = subprocess.run(
        ["git", *args],
        cwd=str(repo),
        capture_output=True,
        text=True,
        check=True,
    )
    return proc.stdout.strip()


def _create_local_git_repo(repo_dir: Path, files: dict[str, str]) -> tuple[str, str]:
    """Create a local Git repo configured for sparse blobless file:// fetches."""
    repo_dir.mkdir(parents=True, exist_ok=True)
    _git(repo_dir, "init", "-q")
    _git(repo_dir, "config", "user.email", "test@example.com")
    _git(repo_dir, "config", "user.name", "Test User")
    _git(repo_dir, "config", "uploadpack.allowFilter", "true")
    _git(repo_dir, "config", "uploadpack.allowAnySHA1InWant", "true")
    for rel, content in files.items():
        path = repo_dir / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8", newline="\n")
    _git(repo_dir, "add", ".")
    _git(repo_dir, "commit", "-q", "-m", "initial")
    sha = _git(repo_dir, "rev-parse", "HEAD")
    return repo_dir.as_uri(), sha


class TestSourcesValidation(unittest.TestCase):
    def test_repo_manifest_is_valid_and_has_seven_full_sha_sources(self):
        sources = load_sources(DEFAULT_MANIFEST_PATH)
        self.assertEqual(
            sorted(sources.keys()),
            [
                "andrej-karpathy",
                "anthropics",
                "humanizer",
                "ppt-master",
                "scientific-agent-skills",
                "superpowers",
                "ui-ux-pro-max-skill",
            ],
        )
        for spec in sources.values():
            self.assertEqual(len(spec.ref), 40)
            self.assertTrue(all(ch in "0123456789abcdef" for ch in spec.ref))
        self.assertIn(".github", sources["humanizer"].install_exclude)

    def test_rejects_short_sha_bad_scheme_and_traversal_paths(self):
        with temp_workspace("test-src-") as root:
            cases = [
                ("short-ref", {"url": "https://github.com/a/b.git", "ref": "e4bb5d9", "skill_root": "skills", "tier": 2, "focus": "x", "license": "MIT"}),
                ("bad-scheme", {"url": "ftp://example.com/a.git", "ref": "a" * 40, "skill_root": "skills", "tier": 2, "focus": "x", "license": "MIT"}),
                ("option-url", {"url": "--upload-pack=evil", "ref": "a" * 40, "skill_root": "skills", "tier": 2, "focus": "x", "license": "MIT"}),
                ("traversal-root", {"url": "https://github.com/a/b.git", "ref": "a" * 40, "skill_root": "../skills", "tier": 2, "focus": "x", "license": "MIT"}),
                ("bad-tier", {"url": "https://github.com/a/b.git", "ref": "a" * 40, "skill_root": "skills", "tier": 7, "focus": "x", "license": "MIT"}),
                ("traversal-exclude", {"url": "https://github.com/a/b.git", "ref": "a" * 40, "skill_root": ".", "tier": 3, "focus": "x", "license": "MIT", "install_exclude": ["../x"]}),
                ("newline-ref", {"url": "https://github.com/a/b.git", "ref": "a" * 40 + "\n", "skill_root": "skills", "tier": 2, "focus": "x", "license": "MIT"}),
                ("newline-root", {"url": "https://github.com/a/b.git", "ref": "a" * 40, "skill_root": "skills\n", "tier": 2, "focus": "x", "license": "MIT"}),
                ("newline-exclude", {"url": "https://github.com/a/b.git", "ref": "a" * 40, "skill_root": ".", "tier": 3, "focus": "x", "license": "MIT", "install_exclude": [".github\n"]}),
            ]
            for label, entry in cases:
                manifest = root / f"{label}.json"
                manifest.write_text(
                    json.dumps({"schema_version": 1, "sources": {"demo": entry}}),
                    encoding="utf-8",
                )
                with self.subTest(case=label):
                    with self.assertRaises(ValueError):
                        load_sources(manifest)

            bool_manifest = root / "bool-ver.json"
            bool_manifest.write_text(
                json.dumps({"schema_version": True, "sources": {}}),
                encoding="utf-8",
            )
            with self.assertRaises(ValueError):
                load_sources(bool_manifest)

            newline_id_manifest = root / "newline-id.json"
            newline_id_manifest.write_text(
                json.dumps({"schema_version": 1, "sources": {"demo\n": {"url": "https://github.com/a/b.git", "ref": "a" * 40, "skill_root": "skills", "tier": 2, "focus": "x", "license": "MIT"}}}),
                encoding="utf-8",
            )
            with self.assertRaises(ValueError):
                load_sources(newline_id_manifest)

    def test_web_url_helpers(self):
        self.assertEqual(repo_web_url("https://github.com/obra/superpowers.git"), "https://github.com/obra/superpowers")
        self.assertEqual(
            commit_web_url("https://github.com/obra/superpowers.git", "a" * 40),
            f"https://github.com/obra/superpowers/commit/{'a' * 40}",
        )
        self.assertEqual(
            commit_web_url("https://github.com:443/obra/superpowers.git", "a" * 40),
            f"https://github.com:443/obra/superpowers/commit/{'a' * 40}",
        )
        self.assertEqual(
            commit_web_url("https://gitlab.com/org/repo.git", "b" * 40),
            f"https://gitlab.com/org/repo/-/commit/{'b' * 40}",
        )
        self.assertEqual(commit_web_url("https://notgitlab.example.com/org/repo.git", "b" * 40), "")
        self.assertEqual(commit_web_url("file:///tmp/repo", "a" * 40), "")


class TestTargetGuards(unittest.TestCase):
    def test_validate_skill_name_and_parse_target(self):
        sources = {
            "demo": SourceSpec(
                source_id="demo",
                url="https://github.com/a/b.git",
                ref="a" * 40,
                skill_root="skills",
                tier=3,
                focus="demo",
                license="MIT",
            ),
            "solo": SourceSpec(
                source_id="solo",
                url="https://github.com/a/solo.git",
                ref="b" * 40,
                skill_root=".",
                tier=3,
                focus="solo",
                license="MIT",
            ),
        }
        self.assertEqual(validate_skill_name("my-skill_1.0"), "my-skill_1.0")
        for bad in ("", ".", "..", "../evil", "a/b", "a\\b", "-flag", "alpha\n"):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    validate_skill_name(bad)
        self.assertEqual(parse_target("demo", sources), ("demo", None))
        self.assertEqual(parse_target("demo/alpha", sources), ("demo", "alpha"))
        self.assertEqual(parse_target("solo", sources), ("solo", None))
        self.assertEqual(parse_target("solo/solo", sources), ("solo", "solo"))
        with self.assertRaises(ValueError):
            parse_target("solo/bogus", sources)
        with self.assertRaises(ValueError):
            install_targets(["solo", "solo/bogus"], sources, Path("."))
        with self.assertRaises(ValueError):
            parse_target("unknown/alpha", sources)
        with self.assertRaises(ValueError):
            parse_target("demo/a/b", sources)


class TestLocalGitSyncEndToEnd(unittest.TestCase):
    def test_catalog_merge_search_and_install_with_excludes_and_overwrite_guard(self):
        with temp_workspace("test-e2e-") as root:
            nested_url, nested_sha = _create_local_git_repo(
                root / "nested-repo",
                {
                    "docs/huge.txt": "skip me",
                    "template/SKILL.md": "---\nname: template\ndescription: Template ignored\n---\n",
                    "skills/alpha/SKILL.md": "---\nname: alpha\ndescription: Alpha metabolic tool\n---\n# Alpha\n",
                    "skills/alpha/scripts/run.py": "print('ok')\n",
                    "skills/beta/SKILL.md": "---\nname: beta\ndescription: Beta docs tool\n---\n# Beta\n",
                },
            )
            solo_url, solo_sha = _create_local_git_repo(
                root / "solo-repo",
                {
                    "SKILL.md": "---\nname: solo\ndescription: Solo prose editor\n---\n# Solo\n",
                    "LICENSE": "MIT\n",
                    "scripts/helper.py": "x = 1\n",
                    ".github/workflows/ci.yml": "name: ci\n",
                    "AGENTS.md": "repo only\n",
                },
            )
            sources = {
                "nested": SourceSpec(
                    source_id="nested",
                    url=nested_url,
                    ref=nested_sha,
                    skill_root="skills",
                    tier=2,
                    focus="Nested skills",
                    license="Apache-2.0; alpha proprietary",
                ),
                "solo": SourceSpec(
                    source_id="solo",
                    url=solo_url,
                    ref=solo_sha,
                    skill_root=".",
                    tier=3,
                    focus="Standalone root skill",
                    license="MIT",
                    install_exclude=(".git", ".github", "AGENTS.md"),
                ),
            }
            cache_path = root / ".cache" / "external-catalog.json"
            dest_dir = root / "dest"

            # Refresh subset first, then merge second subset (verifying progress callback).
            progress_events: list[str] = []
            build_catalog(sources, cache_path, selected_sources=["nested"], on_progress=progress_events.append)
            self.assertTrue(any("Fetching nested" in msg for msg in progress_events))
            self.assertTrue(any("Done nested: 2 skills" in msg for msg in progress_events))
            payload = build_catalog(sources, cache_path, selected_sources=["solo"])
            self.assertEqual(sorted(payload["sources"].keys()), ["nested", "solo"])
            self.assertEqual([s["skill"] for s in payload["skills"]], ["alpha", "beta", "solo"])
            self.assertEqual(len(search_catalog(cache_path, "metabolic")), 1)
            self.assertEqual(len(search_catalog(cache_path, "tool", source_filter="nested")), 2)

            # Dry-run writes nothing.
            dry = install_targets(["nested/alpha"], sources, dest_dir, dry_run=True, cache_path=cache_path)
            self.assertEqual(dry[0].status, "would-install")
            self.assertFalse((dest_dir / "alpha").exists())

            # Install single nested skill with helper script.
            res_alpha = install_targets(["nested/alpha"], sources, dest_dir)
            self.assertEqual(res_alpha[0].status, "installed")
            self.assertTrue((dest_dir / "alpha" / "SKILL.md").is_file())
            self.assertTrue((dest_dir / "alpha" / "scripts" / "run.py").is_file())

            # Refuse overwrite without --force (and skip network fetch!).
            (dest_dir / "alpha" / "local.txt").write_text("keep", encoding="utf-8")
            with patch("skills.scripts.skills_sync_lib.fetcher.sparse_checkout_repo", side_effect=AssertionError("must not fetch")):
                res_skip = install_targets(["nested/alpha"], sources, dest_dir, force=False)
            self.assertEqual(res_skip[0].status, "skipped-exists")
            self.assertTrue((dest_dir / "alpha" / "local.txt").is_file())

            # Overwrite cleanly with --force.
            res_force = install_targets(["nested/alpha"], sources, dest_dir, force=True)
            self.assertEqual(res_force[0].status, "installed")
            self.assertFalse((dest_dir / "alpha" / "local.txt").exists())

            # Install standalone root skill honoring install_exclude.
            res_solo = install_targets(["solo"], sources, dest_dir)
            self.assertEqual(res_solo[0].status, "installed")
            self.assertTrue((dest_dir / "solo" / "SKILL.md").is_file())
            self.assertTrue((dest_dir / "solo" / "LICENSE").is_file())
            self.assertTrue((dest_dir / "solo" / "scripts" / "helper.py").is_file())
            self.assertFalse((dest_dir / "solo" / ".github").exists())
            self.assertFalse((dest_dir / "solo" / "AGENTS.md").exists())

            # Standalone root target also skips network fetch when already present without --force.
            with patch("skills.scripts.skills_sync_lib.fetcher.sparse_checkout_repo", side_effect=AssertionError("must not fetch")):
                res_solo_skip = install_targets(["solo"], sources, dest_dir, force=False)
            self.assertEqual(res_solo_skip[0].status, "skipped-exists")

            # Verify timeout translates to RuntimeError.
            with patch(
                "skills.scripts.skills_sync_lib.fetcher.subprocess.run",
                side_effect=subprocess.TimeoutExpired(cmd=["git", "fetch"], timeout=5),
            ):
                with self.assertRaisesRegex(RuntimeError, "timed out after 5s"):
                    from skills.scripts.skills_sync_lib.fetcher import _run_git

                    _run_git(["fetch"], root, timeout=5)

            # Install whole nested source.
            res_all = install_targets(["nested"], sources, dest_dir, force=True)
            self.assertEqual(sorted(r.skill_name for r in res_all), ["alpha", "beta"])
            self.assertTrue((dest_dir / "beta" / "SKILL.md").is_file())
            self.assertFalse((dest_dir / "template").exists())

            # CLI integration: missing cache error, search --json, install skip exit code 1 + license notice.
            manifest = root / "external-sources.json"
            manifest.write_text(
                json.dumps(
                    {
                        "schema_version": 1,
                        "sources": {
                            "nested": {
                                "url": nested_url,
                                "ref": nested_sha,
                                "skill_root": "skills",
                                "tier": 2,
                                "focus": "Nested",
                                "license": "Apache-2.0; alpha proprietary",
                            }
                        },
                    }
                ),
                encoding="utf-8",
            )
            missing_cache = root / "missing.json"
            stderr = io.StringIO()
            with patch("sys.stderr", stderr):
                rc = cli.main(["--manifest", str(manifest), "--cache", str(missing_cache), "search", "alpha"])
            self.assertEqual(rc, 1)
            self.assertIn("catalog", stderr.getvalue())

            stdout = io.StringIO()
            with patch("sys.stdout", stdout):
                rc = cli.main(["--manifest", str(manifest), "--cache", str(cache_path), "search", "metabolic", "--json"])
            self.assertEqual(rc, 0)
            self.assertEqual(json.loads(stdout.getvalue())[0]["skill"], "alpha")

            stdout = io.StringIO()
            with patch("sys.stdout", stdout):
                rc = cli.main(
                    ["--manifest", str(manifest), "--cache", str(cache_path), "install", "nested/alpha", "--dest", str(dest_dir)]
                )
            self.assertEqual(rc, 1)
            self.assertIn("License (nested): Apache-2.0; alpha proprietary", stdout.getvalue())
            self.assertIn("SKIP", stdout.getvalue())

            # CLI catalog, empty search, no-match search, dry-run variants, and --force overwrite.
            cli_cache = root / "cli-cache.json"
            stdout, stderr = io.StringIO(), io.StringIO()
            with patch("sys.stdout", stdout), patch("sys.stderr", stderr):
                rc = cli.main(["--manifest", str(manifest), "--cache", str(cli_cache), "catalog"])
            self.assertEqual(rc, 0)
            self.assertIn("Cached 2 skills across 1 sources", stdout.getvalue())
            self.assertIn("Fetching nested", stderr.getvalue())

            stderr = io.StringIO()
            with patch("sys.stderr", stderr):
                rc = cli.main(["--manifest", str(manifest), "--cache", str(cli_cache), "search", "   "])
            self.assertEqual(rc, 1)

            stdout = io.StringIO()
            with patch("sys.stdout", stdout):
                rc = cli.main(["--manifest", str(manifest), "--cache", str(cli_cache), "search", "zzznomatch"])
            self.assertEqual(rc, 0)
            self.assertIn("No matches", stdout.getvalue())

            stdout = io.StringIO()
            with patch("sys.stdout", stdout):
                rc = cli.main(["--manifest", str(manifest), "--cache", str(missing_cache), "install", "nested", "--dest", str(root / "empty-dest"), "--dry-run"])
            self.assertEqual(rc, 0)
            self.assertIn("nested/*", stdout.getvalue())

            stdout = io.StringIO()
            with patch("sys.stdout", stdout):
                rc = cli.main(["--manifest", str(manifest), "--cache", str(cli_cache), "install", "nested", "--dest", str(dest_dir), "--dry-run"])
            self.assertEqual(rc, 0)
            self.assertIn("SKIP", stdout.getvalue())

            stdout = io.StringIO()
            with patch("sys.stdout", stdout):
                rc = cli.main(["--manifest", str(manifest), "--cache", str(cli_cache), "install", "nested", "--dest", str(dest_dir), "--dry-run", "--force"])
            self.assertEqual(rc, 0)
            self.assertIn("WOULD-OVERWRITE: nested/alpha", stdout.getvalue())

            stdout = io.StringIO()
            with patch("sys.stdout", stdout):
                rc = cli.main(["--manifest", str(manifest), "--cache", str(cli_cache), "install", "nested/alpha", "--dest", str(dest_dir), "--force"])
            self.assertEqual(rc, 0)
            self.assertIn("INSTALLED: nested/alpha", stdout.getvalue())

            # Regular file at dest_path replaced cleanly with --force (B1-06).
            file_dest = root / "file-dest"
            file_dest.mkdir()
            (file_dest / "alpha").write_text("stray file", encoding="utf-8")
            res_file_force = install_targets(["nested/alpha"], sources, file_dest, force=True)
            self.assertEqual(res_file_force[0].status, "installed")
            self.assertTrue((file_dest / "alpha" / "SKILL.md").is_file())
            self.assertEqual([p.name for p in file_dest.iterdir()], ["alpha"])

            # Corrupt cache JSON: search raises ValueError, dry-run returns wildcard, build_catalog rebuilds (B1-03).
            corrupt_cache = root / "corrupt.json"
            corrupt_cache.write_text("[]", encoding="utf-8")
            with self.assertRaises(ValueError):
                search_catalog(corrupt_cache, "alpha")
            dry_corrupt = install_targets(["nested"], sources, root / "d2", dry_run=True, cache_path=corrupt_cache)
            self.assertEqual(dry_corrupt[0].skill_name, "*")
            corrupt_cache.write_text('{"schema_version": 1, "sources": [], "skills": 123}', encoding="utf-8")
            rebuilt = build_catalog(sources, corrupt_cache, selected_sources=["nested"])
            self.assertEqual(list(rebuilt["sources"].keys()), ["nested"])

            # Boolean schema_version rejected in load_catalog (B1-03).
            bool_cache = root / "bool-cache.json"
            bool_cache.write_text('{"schema_version": true, "sources": {}, "skills": []}', encoding="utf-8")
            with self.assertRaises(ValueError):
                search_catalog(bool_cache, "alpha")

            # Partial catalog refresh prunes sources removed from manifest.
            pruned = build_catalog({"nested": sources["nested"]}, cache_path, selected_sources=["nested"])
            self.assertEqual(list(pruned["sources"].keys()), ["nested"])
            self.assertTrue(all(item["source"] == "nested" for item in pruned["skills"]))

            # Symlink guards in _discover_fetched_skills and _copy_skill_tree (B1-05) using portable mocks.
            from skills.scripts.skills_sync_lib.fetcher import _copy_skill_tree, _discover_fetched_skills

            fake_checkout = root / "fake-checkout"
            fake_skill = fake_checkout / "skills" / "alpha"
            fake_skill.mkdir(parents=True)
            (fake_skill / "SKILL.md").write_text("---\nname: alpha\n---\n", encoding="utf-8")
            orig_is_symlink = Path.is_symlink
            with patch.object(Path, "is_symlink", lambda self: self == fake_checkout / "skills"):
                with self.assertRaisesRegex(ValueError, "symlink skill_root"):
                    _discover_fetched_skills(sources["nested"], fake_checkout, "alpha")
            with patch.object(Path, "is_symlink", lambda self: self == fake_skill):
                with self.assertRaisesRegex(ValueError, "symlink skill directory"):
                    _discover_fetched_skills(sources["nested"], fake_checkout, "alpha")
            with patch.object(Path, "is_symlink", lambda self: self == fake_skill / "SKILL.md" or orig_is_symlink(self)):
                with self.assertRaisesRegex(ValueError, "symlink file"):
                    _copy_skill_tree(fake_skill, root / "staged-sym")

            # _remove_readonly preserves existing POSIX-style mode bits (B1-07).
            from skills.scripts.skills_sync_lib.fetcher import _remove_readonly
            import stat as _stat

            target_file = root / "ro.txt"
            target_file.write_text("x", encoding="utf-8")
            chmod_calls: list[int] = []
            with patch("skills.scripts.skills_sync_lib.fetcher.os.stat") as m_stat, patch(
                "skills.scripts.skills_sync_lib.fetcher.os.chmod", side_effect=lambda _p, mode: chmod_calls.append(mode)
            ):
                m_stat.return_value.st_mode = 0o100555
                _remove_readonly(lambda _p: None, str(target_file), None)
            self.assertEqual(chmod_calls, [0o100555 | _stat.S_IWRITE])

            # cp1252 pipe handling for Unicode arrow characters (B1-01).
            arrow_cache = root / "arrow.json"
            arrow_cache.write_text(
                json.dumps(
                    {
                        "schema_version": 1,
                        "sources": {"nested": {"ref": nested_sha, "skill_root": "skills", "skill_count": 1}},
                        "skills": [{"source": "nested", "skill": "arrow", "name": "arrow", "path": "skills/arrow/SKILL.md", "description": "A \u2192 B"}],
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )
            env = dict(os.environ)
            env["PYTHONIOENCODING"] = "cp1252"
            env["PYTHONUTF8"] = "0"
            p_arrow = subprocess.run(
                [sys.executable, "-B", str(Path(cli.__file__).resolve()), "--cache", str(arrow_cache), "search", "arrow"],
                env=env,
                capture_output=True,
            )
            self.assertEqual(p_arrow.returncode, 0, p_arrow.stderr.decode("utf-8", errors="replace"))


if __name__ == "__main__":
    unittest.main()
