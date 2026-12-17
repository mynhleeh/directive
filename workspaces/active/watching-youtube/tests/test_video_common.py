import hashlib
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest
import video_common as vc


@pytest.mark.parametrize("raw,expected", [
    ("fQbBPa0ADvs", "fQbBPa0ADvs"),
    ("https://www.youtube.com/watch?v=fQbBPa0ADvs&list=PL123", "fQbBPa0ADvs"),
    ("https://youtu.be/fQbBPa0ADvs?si=abc", "fQbBPa0ADvs"),
    ("https://youtube.com/shorts/dQw4w9WgXcQ", "dQw4w9WgXcQ"),
    ("https://m.youtube.com/embed/dQw4w9WgXcQ", "dQw4w9WgXcQ"),
    ("https://www.youtube.com/live/dQw4w9WgXcQ?t=10", "dQw4w9WgXcQ"),
    ("https://www.youtube-nocookie.com/embed/dQw4w9WgXcQ", "dQw4w9WgXcQ"),
    ("https://music.youtube.com/watch?v=dQw4w9WgXcQ", "dQw4w9WgXcQ"),
])
def test_parse_video_id_valid(raw, expected):
    assert vc.parse_video_id(raw) == expected


@pytest.mark.parametrize("raw", [
    "",
    "short",
    "https://www.youtube.com/playlist?list=PL123",
    "https://www.youtube.com/@channel",
    "https://vimeo.com/12345678901",
    "https://youtu.be/bad!id!here",
    "https://example.com/watch?v=fQbBPa0ADvs",
])
def test_parse_video_id_rejects_invalid(raw):
    with pytest.raises(ValueError):
        vc.parse_video_id(raw)


def test_slugify_title_vietnamese_and_limits():
    assert vc.slugify_title("Hướng dẫn Docker & Đường đi Đúng!") == "huong-dan-docker-duong-di-dung"
    assert vc.slugify_title(None) == "untitled"
    assert vc.slugify_title("   !!!  ") == "untitled"
    long_slug = vc.slugify_title("a " * 50, max_len=60)
    assert len(long_slug) <= 60 and not long_slug.endswith("-")


def test_format_hms():
    assert vc.format_hms(0) == "00:00:00"
    assert vc.format_hms(312.9) == "00:05:12"
    assert vc.format_hms(44106) == "12:15:06"
    assert vc.format_hms(360000) == "100:00:00"
    with pytest.raises(ValueError):
        vc.format_hms(-1)


def test_split_frontmatter_and_errors():
    meta, body = vc.split_frontmatter('---\ntitle: "A: B"\ntags:\n  - x\n---\n\n# Hi\n')
    assert meta == {"title": "A: B", "tags": ["x"]} and body == "# Hi\n"
    meta_crlf, body_crlf = vc.split_frontmatter('---\r\ntitle: "CRLF"\r\n---\r\n\r\nBody\r\n')
    assert meta_crlf == {"title": "CRLF"} and body_crlf == "Body\n"
    with pytest.raises(ValueError):
        vc.split_frontmatter("# No frontmatter\n")
    with pytest.raises(ValueError):
        vc.split_frontmatter("---\n- list\n---\nbody\n")
    with pytest.raises(ValueError):
        vc.split_frontmatter("\ufeff---\ntitle: BOM\n---\nbody\n")
    with pytest.raises(ValueError):
        vc.split_frontmatter("---\ntitle: unclosed\n")


def test_atomic_write_text_uses_lf_and_cleans_tmp(tmp_path):
    target = tmp_path / "out.json"
    vc.atomic_write_text(target, "line1\r\nline2\n")
    assert target.read_bytes() == b"line1\nline2\n"
    assert [p.name for p in tmp_path.iterdir()] == ["out.json"]


def test_atomic_write_text_cleans_tmp_on_error(tmp_path, monkeypatch):
    target = tmp_path / "fail.txt"

    def fail_replace(src, dst):
        raise OSError("simulated replace failure")

    monkeypatch.setattr(os, "replace", fail_replace)
    with pytest.raises(OSError, match="simulated replace failure"):
        vc.atomic_write_text(target, "data")
    assert list(tmp_path.iterdir()) == []


def test_ensure_workspace_tmpdir_redirects_external(tmp_path, monkeypatch):
    ext = tmp_path / "external"
    ext.mkdir()
    ws = tmp_path / "ws"
    monkeypatch.setenv("TEMP", str(ext))
    monkeypatch.setenv("TMP", str(ext))
    monkeypatch.setattr(tempfile, "tempdir", None)
    result = vc.ensure_workspace_tmpdir(ws)
    assert result == ws / "cache" / "tmp" and result.is_dir()
    assert os.environ["TEMP"] == str(result)
    assert os.environ["TMP"] == str(result)


def test_find_workspace_root(tmp_path, monkeypatch):
    ws_toml = tmp_path / "ws_toml"
    nested = ws_toml / "notes" / "sub"
    nested.mkdir(parents=True)
    (ws_toml / "pyproject.toml").write_text("[project]\nname='x'\n", encoding="utf-8")
    file_inside = nested / "note.md"
    file_inside.write_text("# hi\n", encoding="utf-8")

    assert vc.find_workspace_root(file_inside) == ws_toml.resolve()
    assert vc.find_workspace_root(nested) == ws_toml.resolve()

    ws_agents = tmp_path / "ws_agents"
    (ws_agents / ".agents").mkdir(parents=True)
    deep = ws_agents / "a" / "b"
    deep.mkdir(parents=True)
    assert vc.find_workspace_root(deep) == ws_agents.resolve()

    orphan = tmp_path / "orphan" / "child"
    orphan.mkdir(parents=True)
    orphan_file = orphan / "a.txt"
    orphan_file.write_text("x", encoding="utf-8")

    orig_exists = Path.exists
    monkeypatch.setattr(
        Path,
        "exists",
        lambda self: False if self.name in {"pyproject.toml", ".agents"} else orig_exists(self),
    )
    assert vc.find_workspace_root(orphan_file) == orphan.resolve()
    assert vc.find_workspace_root(orphan) == orphan.resolve()


def test_cli_parse_id(scripts_dir):
    script = scripts_dir / "video_common.py"
    ok = subprocess.run(
        [sys.executable, "-B", str(script), "--parse-id", "https://youtu.be/fQbBPa0ADvs"],
        capture_output=True,
        text=True,
    )
    assert ok.returncode == 0 and ok.stdout.strip() == "fQbBPa0ADvs"
    bad = subprocess.run(
        [sys.executable, "-B", str(script), "--parse-id", "https://youtube.com/playlist?list=PL1"],
        capture_output=True,
        text=True,
    )
    assert bad.returncode == 1


def test_reserved_cache_dirs_and_playlist_id_regex():
    assert vc.RESERVED_CACHE_DIRS == frozenset(
        {"hf", "tasks", "playlists", "tmp", "uv", "uv-python", "xdg", "deno", "yt-dlp", "pytest"}
    )
    assert vc.PLAYLIST_ID_RE.fullmatch("PL1234567890") is not None
    assert vc.PLAYLIST_ID_RE.fullmatch("short1234") is None


@pytest.mark.parametrize(
    "raw,expected",
    [
        ("PL1234567890", "PL1234567890"),
        ("  UU1234567890  ", "UU1234567890"),
        ("OLAK5uy_abc12345", "OLAK5uy_abc12345"),
        ("rd1234567890", "rd1234567890"),
    ],
)
def test_parse_playlist_id_valid(raw, expected):
    assert vc.parse_playlist_id(raw) == expected


@pytest.mark.parametrize(
    "raw",
    [
        "",
        "   ",
        "RD1234567890",
        "RDCM12345678",
        "LL",
        "WL",
        "LM",
        "HL",
        "PL1234567",
        "PL!bad12345",
        None,
    ],
)
def test_parse_playlist_id_rejects_invalid(raw):
    with pytest.raises(ValueError):
        vc.parse_playlist_id(raw)


def test_parse_playlist_id_error_messages():
    with pytest.raises(ValueError, match="Reserved personal"):
        vc.parse_playlist_id("LL")
    with pytest.raises(ValueError, match="'RD'"):
        vc.parse_playlist_id("RD1234567890")


def test_parse_youtube_input_video_playlist_and_errors():
    pl = vc.parse_youtube_input("https://www.youtube.com/playlist?list=PL1234567890")
    assert pl == {
        "kind": "playlist",
        "list_id": "PL1234567890",
        "url": "https://www.youtube.com/playlist?list=PL1234567890",
    }

    pl_slash = vc.parse_youtube_input("https://music.youtube.com/playlist/?list=OLAK5uy_abc12345")
    assert pl_slash == {
        "kind": "playlist",
        "list_id": "OLAK5uy_abc12345",
        "url": "https://www.youtube.com/playlist?list=OLAK5uy_abc12345",
    }

    watch_keep_video = vc.parse_youtube_input(
        "https://www.youtube.com/watch?v=fQbBPa0ADvs&list=PL1234567890",
        expand_watch_playlist=False,
    )
    assert watch_keep_video == {
        "kind": "video",
        "video_id": "fQbBPa0ADvs",
        "list_id": "PL1234567890",
        "url": "https://youtu.be/fQbBPa0ADvs",
    }

    watch_expand = vc.parse_youtube_input(
        "https://www.youtube.com/watch?v=fQbBPa0ADvs&list=PL1234567890",
        expand_watch_playlist=True,
    )
    assert watch_expand == {
        "kind": "playlist",
        "list_id": "PL1234567890",
        "url": "https://www.youtube.com/playlist?list=PL1234567890",
    }

    watch_rd_video = vc.parse_youtube_input(
        "https://www.youtube.com/watch?v=fQbBPa0ADvs&list=RD1234567890",
        expand_watch_playlist=False,
    )
    assert watch_rd_video == {
        "kind": "video",
        "video_id": "fQbBPa0ADvs",
        "list_id": "RD1234567890",
        "url": "https://youtu.be/fQbBPa0ADvs",
    }
    with pytest.raises(ValueError):
        vc.parse_youtube_input(
            "https://www.youtube.com/watch?v=fQbBPa0ADvs&list=RD1234567890",
            expand_watch_playlist=True,
        )

    watch_no_list_expand = vc.parse_youtube_input(
        "https://www.youtube.com/watch?v=fQbBPa0ADvs",
        expand_watch_playlist=True,
    )
    assert watch_no_list_expand == {
        "kind": "video",
        "video_id": "fQbBPa0ADvs",
        "list_id": None,
        "url": "https://youtu.be/fQbBPa0ADvs",
    }

    dash_id = vc.parse_youtube_input("-abcDEF1234")
    assert dash_id == {
        "kind": "video",
        "video_id": "-abcDEF1234",
        "list_id": None,
        "url": "https://youtu.be/-abcDEF1234",
    }

    shorts = vc.parse_youtube_input("https://youtube.com/shorts/dQw4w9WgXcQ")
    assert shorts == {
        "kind": "video",
        "video_id": "dQw4w9WgXcQ",
        "list_id": None,
        "url": "https://youtu.be/dQw4w9WgXcQ",
    }


@pytest.mark.parametrize(
    "raw",
    [
        "",
        "short",
        "PL1234567890",
        "https://vimeo.com/12345678901",
        "https://example.com/playlist?list=PL1234567890",
        "ftp://www.youtube.com/watch?v=fQbBPa0ADvs",
        "https://www.youtube.com/@channel",
        "https://www.youtube.com/channel/UC1234567890",
        "https://www.youtube.com/playlist",
        "https://www.youtube.com/playlist?list=RD1234567890",
        "https://www.youtube.com/playlist?list=LL",
    ],
)
def test_parse_youtube_input_rejects_invalid(raw):
    with pytest.raises(ValueError):
        vc.parse_youtube_input(raw)


def test_prepend_path_entries_strips_quotes_and_deduplicates(tmp_path):
    target = str((tmp_path / "venv" / "Scripts").resolve())
    other = str((tmp_path / "other" / "bin").resolve())
    quoted = f'"{target.upper() if os.name == "nt" else target}"'
    current = os.pathsep.join([quoted, '""', other])
    assert vc.prepend_path_entries(current, [target]) == os.pathsep.join([quoted, other])

    new_dir = str((tmp_path / "new" / "bin").resolve())
    assert vc.prepend_path_entries(current, [f'"{new_dir}"', target]) == os.pathsep.join(
        [new_dir, quoted, other]
    )


def test_ytdlp_prefix_prefers_sibling_exe(tmp_path, monkeypatch):
    scripts = tmp_path / "venv" / "Scripts"
    scripts.mkdir(parents=True)
    fake_py = scripts / "python.exe"
    exe_name = "yt-dlp.exe" if os.name == "nt" else "yt-dlp"
    fake_ytdlp = scripts / exe_name
    monkeypatch.setattr(sys, "executable", str(fake_py))

    assert vc.ytdlp_prefix() == ["yt-dlp"]
    fake_ytdlp.write_bytes(b"")
    assert vc.ytdlp_prefix() == [str(fake_ytdlp.resolve())]


def test_build_isolated_env_creates_dirs_overrides_and_preserves_parent(tmp_path, monkeypatch):
    ws = tmp_path / "ws"
    ws.mkdir()
    scripts_dir = tmp_path / "venv" / "Scripts"
    scripts_dir.mkdir(parents=True)
    fake_py = scripts_dir / "python.exe"
    other = str(tmp_path / "sys" / "bin")
    custom_deno = str(tmp_path / "outside_deno")
    custom_hf = str(tmp_path / "outside_hf")

    monkeypatch.setattr(sys, "executable", str(fake_py))
    monkeypatch.setenv("PATH", other)
    monkeypatch.setenv("DENO_DIR", custom_deno)
    monkeypatch.setenv("HF_HOME", custom_hf)
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path / "outside_xdg"))
    monkeypatch.setenv("TEMP", str(tmp_path / "outside_tmp"))
    monkeypatch.setenv("TMP", str(tmp_path / "outside_tmp"))
    monkeypatch.setenv("TMPDIR", str(tmp_path / "outside_tmp"))
    monkeypatch.delenv("PYTHONDONTWRITEBYTECODE", raising=False)

    env = vc.build_isolated_env(ws)
    expected_xdg = str((ws / "cache" / "xdg").resolve())
    expected_deno = str((ws / "cache" / "deno").resolve())
    expected_hf = str((ws / "cache" / "hf").resolve())
    expected_tmp = str((ws / "cache" / "tmp").resolve())

    for sub in ("xdg", "deno", "hf", "tmp"):
        assert (ws / "cache" / sub).is_dir()

    assert env["XDG_CACHE_HOME"] == expected_xdg
    assert env["DENO_DIR"] == expected_deno
    assert env["HF_HOME"] == expected_hf
    assert env["TEMP"] == expected_tmp
    assert env["TMP"] == expected_tmp
    assert env["TMPDIR"] == expected_tmp
    assert env["PYTHONDONTWRITEBYTECODE"] == "1"
    assert env["PATH"] == os.pathsep.join([str(scripts_dir.resolve()), other])

    # Parent environment must remain untouched.
    assert os.environ["DENO_DIR"] == custom_deno
    assert os.environ["HF_HOME"] == custom_hf
    assert os.environ["PATH"] == other
    assert "PYTHONDONTWRITEBYTECODE" not in os.environ

    # Custom base_env is copied without mutation and missing scripts dir is skipped.
    monkeypatch.setattr(sys, "executable", str(tmp_path / "missing" / "Scripts" / "python.exe"))
    base = {"PATH": other, "DENO_DIR": custom_deno}
    env2 = vc.build_isolated_env(ws, base_env=base)
    assert env2["PATH"] == other
    assert env2["DENO_DIR"] == expected_deno
    assert base["DENO_DIR"] == custom_deno


def test_atomic_write_json_and_sha256_file(tmp_path):
    target = tmp_path / "data.json"
    payload = {"title": "Xin chào", "items": [1, 2]}
    vc.atomic_write_json(target, payload)
    raw = target.read_bytes()
    assert b"\r\n" not in raw
    assert raw.endswith(b"\n")
    assert json.loads(raw.decode("utf-8")) == payload
    assert vc.sha256_file(target) == hashlib.sha256(raw).hexdigest()
    assert [p.name for p in tmp_path.iterdir()] == ["data.json"]


def test_find_video_note_excludes_playlist_and_mismatched_frontmatter(tmp_path):
    notes = tmp_path / "notes"
    assert vc.find_video_note(notes, "fQbBPa0ADvs") is None
    notes.mkdir()
    (notes / "2026-12-17_00_corrupt_fQbBPa0ADvs.md").write_text("---\n: bad: [yaml\n---\n", encoding="utf-8")
    (notes / "2026-12-17_playlist_demo_fQbBPa0ADvs.md").write_text(
        '---\nlist_id: "fQbBPa0ADvs"\n---\n', encoding="utf-8"
    )
    (notes / "2026-12-17_wrong_fQbBPa0ADvs.md").write_text(
        '---\nvideo_id: "OTHERVIDEO1"\n---\n', encoding="utf-8"
    )
    assert vc.find_video_note(notes, "fQbBPa0ADvs") is None
    real = notes / "2026-12-17_real_fQbBPa0ADvs.md"
    real.write_text('---\nvideo_id: "fQbBPa0ADvs"\n---\n', encoding="utf-8")
    assert vc.find_video_note(notes, "fQbBPa0ADvs") == real

    hyphen_dir = tmp_path / "notes_hyphen"
    hyphen_dir.mkdir()
    hyphen_note = hyphen_dir / "2026-12-17_make-a-playlist-app_fQbBPa0ADvs.md"
    hyphen_note.write_text('---\nvideo_id: "fQbBPa0ADvs"\n---\n', encoding="utf-8")
    assert vc.find_video_note(hyphen_dir, "fQbBPa0ADvs") == hyphen_note


def test_find_playlist_note_verifies_pattern_and_frontmatter(tmp_path):
    notes = tmp_path / "notes"
    assert vc.find_playlist_note(notes, "PL1234567890") is None
    notes.mkdir()
    (notes / "2026-12-17_00_corrupt_playlist_demo_PL1234567890.md").write_text(
        "---\n: bad: [yaml\n---\n", encoding="utf-8"
    )
    (notes / "2026-12-17_not-playlist_PL1234567890.md").write_text(
        '---\nlist_id: "PL1234567890"\n---\n', encoding="utf-8"
    )
    (notes / "2026-12-17_playlist_wrong_PL1234567890.md").write_text(
        '---\nlist_id: "PL0000000000"\n---\n', encoding="utf-8"
    )
    assert vc.find_playlist_note(notes, "PL1234567890") is None
    real = notes / "2026-12-17_playlist_demo_PL1234567890.md"
    real.write_text('---\nlist_id: "PL1234567890"\n---\n', encoding="utf-8")
    assert vc.find_playlist_note(notes, "PL1234567890") == real


def test_slice_filename_padding():
    assert vc.slice_filename(1, 2, 5) == "round_01_slice_02.json"
    assert vc.slice_filename(1, 4, 105) == "round_01_slice_004.json"
    assert vc.slice_filename(12, 1000, 1200) == "round_12_slice_1000.json"
    with pytest.raises(ValueError):
        vc.slice_filename(0, 1, 1)


def test_cli_parse_input_and_pythonsafepath(scripts_dir):
    script = scripts_dir / "video_common.py"
    env = os.environ.copy()
    env["PYTHONSAFEPATH"] = "1"

    dash = subprocess.run(
        [sys.executable, "-B", str(script), "--parse-input=-abcDEF1234"],
        capture_output=True,
        text=True,
        env=env,
    )
    assert dash.returncode == 0
    assert json.loads(dash.stdout) == {
        "kind": "video",
        "video_id": "-abcDEF1234",
        "list_id": None,
        "url": "https://youtu.be/-abcDEF1234",
    }

    expanded = subprocess.run(
        [
            sys.executable,
            "-B",
            str(script),
            "--parse-input=https://www.youtube.com/watch?v=fQbBPa0ADvs&list=PL1234567890",
            "--expand-watch-playlist",
        ],
        capture_output=True,
        text=True,
        env=env,
    )
    assert expanded.returncode == 0
    assert json.loads(expanded.stdout) == {
        "kind": "playlist",
        "list_id": "PL1234567890",
        "url": "https://www.youtube.com/playlist?list=PL1234567890",
    }

    bad = subprocess.run(
        [sys.executable, "-B", str(script), "--parse-input=https://www.youtube.com/@channel"],
        capture_output=True,
        text=True,
        env=env,
    )
    assert bad.returncode == 1

    conflict = subprocess.run(
        [sys.executable, "-B", str(script), "--parse-id=fQbBPa0ADvs", "--parse-input=fQbBPa0ADvs"],
        capture_output=True,
        text=True,
        env=env,
    )
    assert conflict.returncode == 2
