import datetime as dt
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


def test_slugify_content_title_and_windows_reserved_names():
    assert vc.slugify_title("Hướng dẫn Docker & Đường đi Đúng!") == "huong-dan-docker-duong-di-dung"
    assert (
        vc.slugify_content_title("XÂY DỰNG MỘT CUỘC ĐỜI ĐÁNG SỐNG (kiểm chứng bằng nghiên cứu)")
        == "xay_dung_mot_cuoc_doi_dang_song_kiem_chung_bang_nghien_cuu"
    )
    assert (
        vc.slugify_content_title("XÂY DỰNG MỘT CUỘC ĐỜI ĐÁNG SỐNG (kiểm chứng bằng nghiên cứu khoa học)")
        == "xay_dung_mot_cuoc_doi_dang_song_kiem_chung_bang_nghien_cuu_k"
    )
    reserved_cases = [
        ("Con", "con"),
        ("Còn", "con"),
        ("Cơn", "con"),
        ("NUL", "nul"),
        ("aux", "aux"),
        ("PRN", "prn"),
        ("com1", "com1"),
        ("COM9", "com9"),
        ("lpt1", "lpt1"),
        ("LPT9", "lpt9"),
    ]
    for raw, stem in reserved_cases:
        assert vc.slugify_content_title(raw) == f"{stem}_1", raw
        assert vc.slugify_title(raw) == f"{stem}-1", raw
    assert vc.slugify_content_title("con cá") == "con_ca"
    assert vc.slugify_content_title("   ") == "untitled"
    assert vc.slugify_content_title(None) == "untitled"
    long_slug = vc.slugify_content_title("a " * 50, max_len=60)
    assert len(long_slug) <= 60 and not long_slug.endswith("_")


def test_parse_iso_datetime_and_stamp_generated_at():
    parsed_vn = vc.parse_iso_datetime("2026-12-17T16:55:08+07:00")
    assert parsed_vn.utcoffset() == dt.timedelta(hours=7)
    assert parsed_vn.hour == 16 and parsed_vn.minute == 55 and parsed_vn.second == 8
    parsed_z = vc.parse_iso_datetime("2026-12-17T09:55:08Z")
    assert parsed_z.utcoffset() == dt.timedelta(0)
    for bad in (
        "2026-12-17",
        "2026-12-17T16:55:08",
        "2026-12-17T16:55:08.123+07:00",
        "2026-02-30T00:00:00Z",
        "2026/12/17T00:00:00Z",
        "",
    ):
        with pytest.raises(ValueError, match="."):
            vc.parse_iso_datetime(bad)

    original_body = '# Title\n\nQuote: generated_at: "2026-12-17T00:00:00Z"\ngenerated_at: "2026-12-17T00:00:00Z"\n'
    draft = (
        '---\nvideo_id: "fQbBPa0ADvs"\ntitle: "Demo"\n'
        'generated_at: "2026-12-17T16:00:00+07:00"\n---\n\n'
        + original_body
    )
    stamped = vc.stamp_generated_at(draft, "2026-12-17T16:55:08+07:00")
    assert 'generated_at: "2026-12-17T16:55:08+07:00"' in stamped
    stamped_meta, stamped_body = vc.split_frontmatter(stamped)
    assert stamped_meta == {"video_id": "fQbBPa0ADvs", "title": "Demo", "generated_at": "2026-12-17T16:55:08+07:00"}
    assert stamped_body == original_body

    # Also accepts date-only prior value during backfill
    legacy_draft = '---\nvideo_id: "fQbBPa0ADvs"\ngenerated_at: "2026-12-17"\n---\n\nBody\n'
    assert 'generated_at: "2026-12-17T16:55:08+07:00"' in vc.stamp_generated_at(
        legacy_draft, "2026-12-17T16:55:08+07:00"
    )

    with pytest.raises(ValueError):
        vc.stamp_generated_at('---\nvideo_id: "fQbBPa0ADvs"\n---\n\nBody\n', "2026-12-17T16:55:08+07:00")
    with pytest.raises(ValueError):
        vc.stamp_generated_at(
            '---\ngenerated_at: "2026-12-17T16:00:00Z"\ngenerated_at: "2026-12-17T16:01:00Z"\n---\n\nBody\n',
            "2026-12-17T16:55:08+07:00",
        )
    with pytest.raises(ValueError):
        vc.stamp_generated_at(draft, "2026-12-17")
    with pytest.raises(ValueError, match="YAML"):
        vc.stamp_generated_at(
            '---\nvideo_id: "fQbBPa0ADvs"\ngenerated_at: |-\n  2026-12-17T00:00:00Z\n---\n\nBody\n',
            "2026-12-17T16:55:08+07:00",
        )


def test_find_video_note_excludes_playlist_and_mismatched_frontmatter(tmp_path):
    out = tmp_path / vc.OUTPUT_DIR_NAME
    assert vc.OUTPUT_DIR_NAME == "output"
    assert vc.find_video_note(out, "fQbBPa0ADvs") is None
    out.mkdir()
    (out / "2026_12_17-00_00-corrupt").mkdir()
    (out / "2026_12_17-00_00-corrupt" / "corrupt.md").write_text("---\n: bad: [yaml\n---\n", encoding="utf-8")
    pl_dir = out / "2026_12_17-10_00-playlist-demo"
    pl_dir.mkdir()
    (pl_dir / "playlist-demo.md").write_text('---\nlist_id: "fQbBPa0ADvs"\n---\n', encoding="utf-8")
    both_dir = out / "2026_12_17-10_01-both"
    both_dir.mkdir()
    (both_dir / "both.md").write_text('---\nvideo_id: "fQbBPa0ADvs"\nlist_id: "PL1234567890"\n---\n', encoding="utf-8")
    wrong_dir = out / "2026_12_17-10_02-wrong"
    wrong_dir.mkdir()
    (wrong_dir / "wrong.md").write_text('---\nvideo_id: "OTHERVIDEO1"\n---\n', encoding="utf-8")
    assert vc.find_video_note(out, "fQbBPa0ADvs") is None

    real_dir = out / "2026_12_17-10_03-real"
    real_dir.mkdir()
    real = real_dir / "real.md"
    real.write_text('---\nvideo_id: "fQbBPa0ADvs"\nstatus: "complete"\n---\n', encoding="utf-8")
    assert vc.find_video_note(out, "fQbBPa0ADvs") == real

    # Title literally containing "playlist" is still a video via frontmatter
    pl_title_dir = tmp_path / "out2" / "2026_12_17-10_04-my_playlist_app"
    pl_title_dir.mkdir(parents=True)
    pl_title_note = pl_title_dir / "my_playlist_app.md"
    pl_title_note.write_text('---\nvideo_id: "fQbBPa0ADvs"\n---\n', encoding="utf-8")
    assert vc.find_video_note(tmp_path / "out2", "fQbBPa0ADvs") == pl_title_note


def test_find_video_note_scopes_bundles_only_and_hidden_dirs(tmp_path, monkeypatch):
    out = tmp_path / "output"
    out.mkdir()
    vid = "fQbBPa0ADvs"

    # Hidden staging/backup and symlinked entries must be ignored
    staging = out / ".2026_12_17-16_55-x.staging.0123456789abcdef0123456789abcdef"
    staging.mkdir()
    (staging / "x.md").write_text(f'---\nvideo_id: "{vid}"\nstatus: "complete"\n---\n', encoding="utf-8")
    backup = out / ".2026_12_17-16_55-x.backup.0123456789abcdef0123456789abcdef"
    backup.mkdir()
    (backup / "x.md").write_text(f'---\nvideo_id: "{vid}"\nstatus: "complete"\n---\n', encoding="utf-8")
    sym_dir = out / "2026_12_17-01_00-symdir"
    sym_dir.mkdir()
    (sym_dir / "symdir.md").write_text(f'---\nvideo_id: "{vid}"\nstatus: "complete"\n---\n', encoding="utf-8")
    sym_file_dir = out / "2026_12_17-01_01-symfile"
    sym_file_dir.mkdir()
    sym_file = sym_file_dir / "symfile.md"
    sym_file.write_text(f'---\nvideo_id: "{vid}"\nstatus: "complete"\n---\n', encoding="utf-8")

    fake_symlinks = {sym_dir, sym_file}
    real_is_symlink = Path.is_symlink
    monkeypatch.setattr(Path, "is_symlink", lambda self: True if self in fake_symlinks else real_is_symlink(self))

    assert vc.find_video_note(out, vid, scope="any") is None

    # Depth-3 playlist child and legacy depth-1 flat note
    pl_bundle = out / "2026_12_17-18_00-playlist-demo"
    depth3_dir = pl_bundle / "2026_12_17-17_00-child"
    depth3_dir.mkdir(parents=True)
    depth3_bundle = depth3_dir / "child.md"
    depth3_bundle.write_text(f'---\nvideo_id: "{vid}"\nstatus: "complete"\n---\n', encoding="utf-8")

    legacy_flat = out / "2026-12-17_legacy_fQbBPa0ADvs.md"
    legacy_flat.write_text(f'---\nvideo_id: "{vid}"\nstatus: "complete"\n---\n', encoding="utf-8")

    assert vc.find_video_note(out, vid, scope="standalone") == legacy_flat
    assert vc.find_video_note(out, vid, scope="any", bundles_only=True) == depth3_bundle
    assert vc.find_video_note(pl_bundle, vid, scope="direct") == depth3_bundle
    assert vc.find_video_note(out, vid, scope="direct") is None

    # Incomplete depth-2 standalone loses to complete depth-3 under scope="any", bundles_only=True
    depth2_dir = out / "2026_12_17-16_55-demo"
    depth2_dir.mkdir()
    depth2_bundle = depth2_dir / "demo.md"
    depth2_bundle.write_text(f'---\nvideo_id: "{vid}"\nstatus: "incomplete"\n---\n', encoding="utf-8")
    assert vc.find_video_note(out, vid, scope="standalone") == depth2_bundle
    assert vc.find_video_note(out, vid, scope="any", bundles_only=True) == depth3_bundle
    assert vc.find_video_note(out, vid, scope="any") == legacy_flat

    # Depth-2 complete beats legacy depth-1 and depth-3
    depth2_bundle.write_text(f'---\nvideo_id: "{vid}"\nstatus: "complete"\n---\n', encoding="utf-8")
    assert vc.find_video_note(out, vid, scope="any") == depth2_bundle
    assert vc.find_video_note(out, vid, scope="any", bundles_only=True) == depth2_bundle

    # Predicates
    assert vc.is_standalone_bundle_note(out, depth2_bundle) is True
    assert vc.is_standalone_bundle_note(out, legacy_flat) is False
    assert vc.is_standalone_bundle_note(out, depth3_bundle) is False
    assert vc.is_standalone_bundle_note(out, staging / "x.md") is False
    assert vc.is_standalone_bundle_note(out, sym_file) is False
    assert vc.is_standalone_bundle_note(out, sym_dir / "symdir.md") is False
    assert vc.is_note_inside_bundle_dir(pl_bundle, depth3_bundle) is True
    assert vc.is_note_inside_bundle_dir(pl_bundle, depth2_bundle) is False
    assert vc.is_note_inside_bundle_dir(pl_bundle, pl_bundle / "playlist-demo.md") is False


def test_find_playlist_note_depth2_and_legacy_depth1(tmp_path):
    out = tmp_path / "output"
    assert vc.find_playlist_note(out, "PL1234567890") is None
    out.mkdir()
    bad_dir = out / "2026_12_17-00_00-corrupt"
    bad_dir.mkdir()
    (bad_dir / "corrupt.md").write_text("---\n: bad: [yaml\n---\n", encoding="utf-8")
    vid_dir = out / "2026_12_17-01_00-both"
    vid_dir.mkdir()
    (vid_dir / "both.md").write_text('---\nlist_id: "PL1234567890"\nvideo_id: "fQbBPa0ADvs"\n---\n', encoding="utf-8")
    hidden = out / ".hidden"
    hidden.mkdir()
    (hidden / "hidden.md").write_text('---\nlist_id: "PL1234567890"\n---\n', encoding="utf-8")
    assert vc.find_playlist_note(out, "PL1234567890") is None

    legacy = out / "2026-12-17_old_PL1234567890.md"
    legacy.write_text('---\nlist_id: "PL1234567890"\n---\n', encoding="utf-8")
    assert vc.find_playlist_note(out, "PL1234567890") == legacy

    # Depth-2 beats legacy depth-1 even without "_playlist_" substring
    bundle_dir = out / "2026_12_17-18_00-playlist-demo"
    bundle_dir.mkdir()
    bundle_note = bundle_dir / "playlist-demo.md"
    bundle_note.write_text('---\nlist_id: "PL1234567890"\n---\n', encoding="utf-8")
    assert vc.find_playlist_note(out, "PL1234567890") == bundle_note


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


def test_is_standalone_bundle_note_rejects_dotdot_nul_and_symlink_grandparent(tmp_path, monkeypatch):
    out = tmp_path / "output"
    sub = out / "2026_12_17-16_00-demo"
    sub.mkdir(parents=True)
    note = sub / "demo.md"
    note.write_text("# Demo\n", encoding="utf-8")

    assert vc.is_standalone_bundle_note(out, out / "a" / ".." / "2026_12_17-16_00-demo" / "demo.md") is False
    assert vc.is_standalone_bundle_note(out, Path(str(note) + "\x00")) is False

    out_link = tmp_path / "output_link"
    linked_note = out_link / "2026_12_17-16_00-demo" / "demo.md"
    orig_is_symlink = Path.is_symlink
    monkeypatch.setattr(Path, "is_symlink", lambda self: True if self == out_link else orig_is_symlink(self))
    orig_resolve = Path.resolve
    monkeypatch.setattr(Path, "resolve", lambda self, *a, **kw: out if self == out_link else orig_resolve(self, *a, **kw))
    assert vc.is_standalone_bundle_note(out, linked_note) is False
