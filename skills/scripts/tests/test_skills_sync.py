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
from skills.scripts.skills_sync_lib.catalog import build_catalog, load_catalog, needs_catalog_refresh, search_catalog
from skills.scripts.skills_sync_lib.fetcher import (
    install_targets,
    parse_target,
    sparse_checkout_repo,
    temp_workspace,
    validate_skill_name,
)
from skills.scripts.skills_sync_lib.sources import (
    DEFAULT_MANIFEST_PATH,
    SourceSpec,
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
    def test_repo_manifest_is_valid_v2_and_has_seven_sources(self):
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
            self.assertTrue(spec.description.strip())
            self.assertFalse(hasattr(spec, "ref"))
            self.assertFalse(hasattr(spec, "tier"))
            self.assertFalse(hasattr(spec, "license"))
            self.assertFalse(hasattr(spec, "focus"))
            self.assertFalse(hasattr(spec, "notes"))
        self.assertIn(".github", sources["humanizer"].install_exclude)

    def test_rejects_v1_schema_deprecated_keys_bad_scheme_and_traversal_paths(self):
        with temp_workspace("test-src-") as root:
            cases = [
                ("bad-scheme", {"url": "ftp://example.com/a.git", "skill_root": "skills", "description": "x"}),
                ("option-url", {"url": "--upload-pack=evil", "skill_root": "skills", "description": "x"}),
                ("traversal-root", {"url": "https://github.com/a/b.git", "skill_root": "../skills", "description": "x"}),
                ("empty-desc", {"url": "https://github.com/a/b.git", "skill_root": "skills", "description": "   "}),
                ("deprecated-ref", {"url": "https://github.com/a/b.git", "skill_root": "skills", "description": "x", "ref": "a" * 40}),
                ("deprecated-tier", {"url": "https://github.com/a/b.git", "skill_root": "skills", "description": "x", "tier": 2}),
                ("deprecated-license", {"url": "https://github.com/a/b.git", "skill_root": "skills", "description": "x", "license": "MIT"}),
                ("deprecated-focus", {"url": "https://github.com/a/b.git", "skill_root": "skills", "description": "x", "focus": "x"}),
                ("deprecated-notes", {"url": "https://github.com/a/b.git", "skill_root": "skills", "description": "x", "notes": "n"}),
                ("unknown-key", {"url": "https://github.com/a/b.git", "skill_root": "skills", "description": "x", "extra": 1}),
                ("traversal-exclude", {"url": "https://github.com/a/b.git", "skill_root": ".", "description": "x", "install_exclude": ["../x"]}),
                ("newline-root", {"url": "https://github.com/a/b.git", "skill_root": "skills\n", "description": "x"}),
                ("newline-exclude", {"url": "https://github.com/a/b.git", "skill_root": ".", "description": "x", "install_exclude": [".github\n"]}),
            ]
            for label, entry in cases:
                manifest = root / f"{label}.json"
                manifest.write_text(
                    json.dumps({"schema_version": 2, "sources": {"demo": entry}}),
                    encoding="utf-8",
                )
                with self.subTest(case=label):
                    with self.assertRaises(ValueError):
                        load_sources(manifest)

            v1_manifest = root / "v1-ver.json"
            v1_manifest.write_text(json.dumps({"schema_version": 1, "sources": {}}), encoding="utf-8")
            with self.assertRaises(ValueError):
                load_sources(v1_manifest)

            bool_manifest = root / "bool-ver.json"
            bool_manifest.write_text(
                json.dumps({"schema_version": True, "sources": {}}),
                encoding="utf-8",
            )
            with self.assertRaises(ValueError):
                load_sources(bool_manifest)

            newline_id_manifest = root / "newline-id.json"
            newline_id_manifest.write_text(
                json.dumps({"schema_version": 2, "sources": {"demo\n": {"url": "https://github.com/a/b.git", "skill_root": "skills", "description": "x"}}}),
                encoding="utf-8",
            )
            with self.assertRaises(ValueError):
                load_sources(newline_id_manifest)

    def test_repo_web_url_helper(self):
        self.assertEqual(repo_web_url("https://github.com/obra/superpowers.git"), "https://github.com/obra/superpowers")
        self.assertEqual(repo_web_url("https://github.com/obra/superpowers"), "https://github.com/obra/superpowers")
        self.assertEqual(repo_web_url("file:///tmp/repo"), "file:///tmp/repo")


class TestTargetGuards(unittest.TestCase):
    def test_validate_skill_name_and_parse_target(self):
        sources = {
            "demo": SourceSpec(
                source_id="demo",
                url="https://github.com/a/b.git",
                skill_root="skills",
                description="demo",
            ),
            "solo": SourceSpec(
                source_id="solo",
                url="https://github.com/a/solo.git",
                skill_root=".",
                description="solo",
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
                    skill_root="skills",
                    description="Nested skills",
                ),
                "solo": SourceSpec(
                    source_id="solo",
                    url=solo_url,
                    skill_root=".",
                    description="Standalone root skill",
                    install_exclude=(".git", ".github", "AGENTS.md"),
                ),
            }
            cache_path = root / ".cache" / "external-catalog.json"
            dest_dir = root / "dest"

            # Refresh subset first, then merge second subset (verifying HEAD fetch, commit key, and progress callback).
            progress_events: list[str] = []
            build_catalog(sources, cache_path, selected_sources=["nested"], on_progress=progress_events.append)
            self.assertTrue(any("Fetching nested (HEAD)" in msg for msg in progress_events))
            self.assertTrue(any(f"Done nested @ {nested_sha[:7]}: 2 skills" in msg for msg in progress_events))
            payload = build_catalog(sources, cache_path, selected_sources=["solo"])
            self.assertEqual(payload["schema_version"], 2)
            self.assertEqual(sorted(payload["sources"].keys()), ["nested", "solo"])
            self.assertEqual(payload["sources"]["nested"]["commit"], nested_sha)
            self.assertEqual(payload["sources"]["solo"]["commit"], solo_sha)
            self.assertNotIn("ref", payload["sources"]["nested"])
            self.assertEqual([s["skill"] for s in payload["skills"]], ["alpha", "beta", "solo"])
            self.assertEqual(len(search_catalog(cache_path, "metabolic")), 1)
            self.assertEqual(len(search_catalog(cache_path, "tool", source_filter="nested")), 2)

            # Dry-run writes nothing and leaves commit None.
            dry = install_targets(["nested/alpha"], sources, dest_dir, dry_run=True, cache_path=cache_path)
            self.assertEqual(dry[0].status, "would-install")
            self.assertIsNone(dry[0].commit)
            self.assertFalse((dest_dir / "alpha").exists())

            # Install single nested skill with helper script and verify resolved commit.
            res_alpha = install_targets(["nested/alpha"], sources, dest_dir)
            self.assertEqual(res_alpha[0].status, "installed")
            self.assertEqual(res_alpha[0].commit, nested_sha)
            self.assertTrue((dest_dir / "alpha" / "SKILL.md").is_file())
            self.assertTrue((dest_dir / "alpha" / "scripts" / "run.py").is_file())

            # Refuse overwrite without --force (and skip network fetch!).
            (dest_dir / "alpha" / "local.txt").write_text("keep", encoding="utf-8")
            with patch("skills.scripts.skills_sync_lib.fetcher.sparse_checkout_repo", side_effect=AssertionError("must not fetch")):
                res_skip = install_targets(["nested/alpha"], sources, dest_dir, force=False)
            self.assertEqual(res_skip[0].status, "skipped-exists")
            self.assertIsNone(res_skip[0].commit)
            self.assertTrue((dest_dir / "alpha" / "local.txt").is_file())

            # Overwrite cleanly with --force.
            res_force = install_targets(["nested/alpha"], sources, dest_dir, force=True)
            self.assertEqual(res_force[0].status, "installed")
            self.assertEqual(res_force[0].commit, nested_sha)
            self.assertFalse((dest_dir / "alpha" / "local.txt").exists())

            # Install standalone root skill honoring install_exclude.
            res_solo = install_targets(["solo"], sources, dest_dir)
            self.assertEqual(res_solo[0].status, "installed")
            self.assertEqual(res_solo[0].commit, solo_sha)
            self.assertTrue((dest_dir / "solo" / "SKILL.md").is_file())
            self.assertTrue((dest_dir / "solo" / "LICENSE").is_file())
            self.assertTrue((dest_dir / "solo" / "scripts" / "helper.py").is_file())
            self.assertFalse((dest_dir / "solo" / ".github").exists())
            self.assertFalse((dest_dir / "solo" / "AGENTS.md").exists())

            # Standalone root target also skips network fetch when already present without --force.
            with patch("skills.scripts.skills_sync_lib.fetcher.sparse_checkout_repo", side_effect=AssertionError("must not fetch")):
                res_solo_skip = install_targets(["solo"], sources, dest_dir, force=False)
            self.assertEqual(res_solo_skip[0].status, "skipped-exists")
            self.assertIsNone(res_solo_skip[0].commit)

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

            # Whole-source nested install when all skills already exist returns skipped-exists with commit=None.
            res_all_skip = install_targets(["nested"], sources, dest_dir, force=False)
            self.assertTrue(all(r.status == "skipped-exists" and r.commit is None for r in res_all_skip))

            # Multi-skill install on same source performs exactly one sparse_checkout_repo call.
            multi_dest = root / "multi-dest"
            with patch(
                "skills.scripts.skills_sync_lib.fetcher.sparse_checkout_repo",
                wraps=sparse_checkout_repo,
            ) as m_fetch:
                res_multi = install_targets(["nested/alpha", "nested/beta"], sources, multi_dest)
            self.assertEqual(m_fetch.call_count, 1)
            self.assertEqual({r.commit for r in res_multi}, {nested_sha})

            # CLI integration: missing cache error, search --json, install skip exit code 1 (no License output).
            manifest = root / "external-sources.json"
            manifest.write_text(
                json.dumps(
                    {
                        "schema_version": 2,
                        "sources": {
                            "nested": {
                                "url": nested_url,
                                "skill_root": "skills",
                                "description": "Nested",
                            },
                            "solo": {
                                "url": solo_url,
                                "skill_root": ".",
                                "description": "Solo",
                                "install_exclude": [".git", ".github", "AGENTS.md"],
                            },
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
            self.assertNotIn("License", stdout.getvalue())
            self.assertIn("SKIP", stdout.getvalue())

            # CLI catalog, empty search, no-match search, dry-run variants, and --force overwrite.
            cli_cache = root / "cli-cache.json"
            stdout, stderr = io.StringIO(), io.StringIO()
            with patch("sys.stdout", stdout), patch("sys.stderr", stderr):
                rc = cli.main(["--manifest", str(manifest), "--cache", str(cli_cache), "catalog"])
            self.assertEqual(rc, 0)
            self.assertIn("Cached 3 skills across 2 sources", stdout.getvalue())
            self.assertIn("Fetching nested (HEAD)", stderr.getvalue())
            self.assertIn(f"@ {nested_sha[:7]}", stdout.getvalue())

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
            self.assertFalse(missing_cache.exists())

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
            self.assertIn(f"INSTALLED: nested/alpha @ {nested_sha[:7]}", stdout.getvalue())
            # Unchanged HEAD commit does not trigger redundant catalog refresh.
            self.assertNotIn("CACHE UPDATED", stdout.getvalue())

            # Moving upstream HEAD + single-skill install updates both installed skill and cache metadata.
            nested_repo = root / "nested-repo"
            new_skill = nested_repo / "skills" / "gamma" / "SKILL.md"
            new_skill.parent.mkdir(parents=True)
            new_skill.write_text("---\nname: gamma\ndescription: Gamma latest tool\n---\n# Gamma\n", encoding="utf-8")
            _git(nested_repo, "add", ".")
            _git(nested_repo, "commit", "-q", "-m", "add gamma")
            new_nested_sha = _git(nested_repo, "rev-parse", "HEAD")
            self.assertNotEqual(new_nested_sha, nested_sha)

            # Mixed skip (solo exists) + install (nested/gamma new) updates cache BEFORE returning exit code 1.
            stdout, stderr = io.StringIO(), io.StringIO()
            with patch("sys.stdout", stdout), patch("sys.stderr", stderr):
                rc = cli.main(
                    ["--manifest", str(manifest), "--cache", str(cli_cache), "install", "solo", "nested/gamma", "--dest", str(dest_dir)]
                )
            self.assertEqual(rc, 1)
            self.assertIn("SKIP", stdout.getvalue())
            self.assertIn(f"CACHE UPDATED: nested @ {new_nested_sha[:7]}", stdout.getvalue())
            updated = load_catalog(cli_cache)
            self.assertEqual(updated["sources"]["nested"]["commit"], new_nested_sha)
            self.assertEqual(updated["sources"]["nested"]["skill_count"], 3)
            self.assertEqual(updated["sources"]["solo"]["commit"], solo_sha)
            self.assertIn("gamma", [s["skill"] for s in updated["skills"]])

            # Install into missing cache builds a valid v2 cache entry for that installed source.
            fresh_cache = root / "fresh-cache.json"
            stdout, stderr = io.StringIO(), io.StringIO()
            with patch("sys.stdout", stdout), patch("sys.stderr", stderr):
                rc = cli.main(
                    ["--manifest", str(manifest), "--cache", str(fresh_cache), "install", "nested/gamma", "--dest", str(root / "fresh-dest")]
                )
            self.assertEqual(rc, 0)
            fresh_data = load_catalog(fresh_cache)
            self.assertEqual(fresh_data["sources"]["nested"]["commit"], new_nested_sha)
            self.assertEqual(fresh_data["sources"]["nested"]["skill_count"], 3)

            # Regular file at dest_path replaced cleanly with --force (B1-06).
            file_dest = root / "file-dest"
            file_dest.mkdir()
            (file_dest / "alpha").write_text("stray file", encoding="utf-8")
            res_file_force = install_targets(["nested/alpha"], sources, file_dest, force=True)
            self.assertEqual(res_file_force[0].status, "installed")
            self.assertTrue((file_dest / "alpha" / "SKILL.md").is_file())
            self.assertEqual([p.name for p in file_dest.iterdir()], ["alpha"])

            # Corrupt/v1 cache JSON: search raises ValueError, partial build_catalog fails loudly instead of wiping other sources.
            corrupt_cache = root / "corrupt.json"
            corrupt_cache.write_text("[]", encoding="utf-8")
            with self.assertRaises(ValueError):
                search_catalog(corrupt_cache, "alpha")
            dry_corrupt = install_targets(["nested"], sources, root / "d2", dry_run=True, cache_path=corrupt_cache)
            self.assertEqual(dry_corrupt[0].skill_name, "*")
            corrupt_cache.write_text('{"schema_version": 2, "sources": [], "skills": 123}', encoding="utf-8")
            with self.assertRaises(ValueError):
                build_catalog(sources, corrupt_cache, selected_sources=["nested"])
            rebuilt = build_catalog(sources, corrupt_cache)
            self.assertEqual(sorted(rebuilt["sources"].keys()), ["nested", "solo"])

            # v1, boolean schema_version, and invalid commit SHA rejected in load_catalog.
            for label, content in [
                ("v1", '{"schema_version": 1, "sources": {}, "skills": []}'),
                ("bool", '{"schema_version": true, "sources": {}, "skills": []}'),
                ("bad-commit", '{"schema_version": 2, "sources": {"nested": {"commit": "short", "skill_root": "skills", "skill_count": 0}}, "skills": []}'),
                ("bad-count", '{"schema_version": 2, "sources": {"nested": {"commit": "' + 'a' * 40 + '", "skill_root": "skills", "skill_count": true}}, "skills": []}'),
            ]:
                bad_cache = root / f"{label}-cache.json"
                bad_cache.write_text(content, encoding="utf-8")
                with self.subTest(bad_cache=label):
                    with self.assertRaises(ValueError):
                        load_catalog(bad_cache)
                    with self.assertRaises(ValueError):
                        needs_catalog_refresh(bad_cache, {"nested": new_nested_sha})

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
                    _discover_fetched_skills(sources["nested"], fake_checkout, ["alpha"], new_nested_sha)
            with patch.object(Path, "is_symlink", lambda self: self == fake_skill):
                with self.assertRaisesRegex(ValueError, "symlink skill directory"):
                    _discover_fetched_skills(sources["nested"], fake_checkout, ["alpha"], new_nested_sha)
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
                        "schema_version": 2,
                        "sources": {"nested": {"commit": new_nested_sha, "skill_root": "skills", "skill_count": 1}},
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
