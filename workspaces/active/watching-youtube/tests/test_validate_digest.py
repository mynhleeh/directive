import json
import os
import subprocess
import sys
from pathlib import Path

import validate_digest as vd


def _make_digest(
    overrides: dict | None = None,
    s4: str = "Nội dung chi tiết với `a < b` và `<video_id>`.",
    s3: str = "- Insight tại [00:01:05](https://youtu.be/fQbBPa0ADvs?t=65).",
) -> str:
    meta = {
        "video_id": '"fQbBPa0ADvs"',
        "title": '"Bài 1: Mạng máy tính"',
        "channel": '"Kshitij"',
        "url": '"https://youtu.be/fQbBPa0ADvs"',
        "duration": '"00:10:00"',
        "language": '"vi"',
        "transcript_source": '"manual"',
        "status": '"complete"',
        "verdict": '"READ_ONLY"',
        "generated_at": '"2026-12-17T16:55:08+07:00"',
    }
    if overrides:
        meta.update(overrides)
    fm = "\n".join(f"{k}: {v}" for k, v in meta.items())
    return (
        f"---\n{fm}\n---\n\n# Bài 1\n\n"
        "## 1. Phán quyết nhanh (Đáng xem hay đọc thay?)\n\nKết luận `READ_ONLY`.\n\n"
        "## 2. Bản chất video trong 60 giây\n\n- Điểm 1.\n\n"
        f"## 3. Insight & bài học cốt lõi\n\n{s3}\n\n"
        f"## 4. Nội dung tổng hợp theo chương / mạch chính\n\n{s4}\n\n"
        "## 5. Đoạn nên mở xem trực tiếp (nếu không xem hết)\n\n"
        "| Mốc giờ | Chủ đề | Lý do |\n| --- | --- | --- |\n| 00:01:05 | Demo | Minh họa |\n\n"
        "## 6. Giới hạn & điểm chưa kiểm chứng\n\nKhông có.\n\n"
        "## 7. Tài liệu & liên kết trích từ mô tả\n\nKhông có liên kết tham khảo trong mô tả.\n"
    )


def test_valid_digest_passes_and_missing_assets_dir_ok_when_zero_images(tmp_path):
    p = tmp_path / "d.md"
    p.write_text(_make_digest(), encoding="utf-8", newline="\n")
    res = vd.validate_digest(
        p,
        assets_root=tmp_path / "missing_assets",
        duration_seconds=600,
        transcript_chars=5000,
        check_assets=True,
    )
    assert res["ok"] and not res["errors"]


def test_rejects_unquoted_yaml_date_and_non_string_values(tmp_path):
    p = tmp_path / "d.md"
    p.write_text(
        _make_digest(
            {
                "generated_at": "2026-12-17",
                "channel": "null",
                "duration": "1:02:03",
                "title": "true",
            }
        ),
        encoding="utf-8",
        newline="\n",
    )
    res = vd.validate_digest(p)
    assert not res["ok"]
    assert any("generated_at" in e["message"] for e in res["errors"])
    assert any("channel" in e["message"] for e in res["errors"])
    assert any("duration" in e["message"] for e in res["errors"])
    assert any("title" in e["message"] for e in res["errors"])


def test_rejects_malformed_or_missing_frontmatter_without_crash(tmp_path):
    p = tmp_path / "bad_fm.md"
    p.write_text("# No frontmatter\n", encoding="utf-8", newline="\n")
    res = vd.validate_digest(p)
    assert not res["ok"] and res["errors"]

    p.write_text("---\ntitle: [unclosed\n---\n\n# Body\n", encoding="utf-8", newline="\n")
    res_yaml = vd.validate_digest(p)
    assert not res_yaml["ok"] and res_yaml["errors"]


def test_duration_and_status_consistency_rules(tmp_path):
    p = tmp_path / "d.md"
    p.write_text(_make_digest({"duration": '"unknown"'}), encoding="utf-8", newline="\n")
    assert not vd.validate_digest(p)["ok"]

    p.write_text(
        _make_digest(
            {
                "duration": '"unknown"',
                "transcript_source": '"none"',
                "status": '"incomplete"',
                "verdict": '"INCOMPLETE"',
            }
        ),
        encoding="utf-8",
        newline="\n",
    )
    assert vd.validate_digest(p)["ok"]

    p.write_text(_make_digest({"transcript_source": '"none"', "status": '"complete"'}), encoding="utf-8", newline="\n")
    assert not vd.validate_digest(p)["ok"]

    p.write_text(
        _make_digest({"status": '"incomplete"', "verdict": '"READ_ONLY"'}),
        encoding="utf-8",
        newline="\n",
    )
    assert not vd.validate_digest(p)["ok"]


def test_placeholder_excludes_inline_code_and_fences_but_catches_prose(tmp_path):
    p = tmp_path / "d.md"
    p.write_text(
        _make_digest(s4="Code:\n\n```text\nTODO: ok\n```\n\nVà `TODO:`, ``code with ` TODO:`` với a < b."),
        encoding="utf-8",
        newline="\n",
    )
    assert vd.validate_digest(p)["ok"]

    p.write_text(_make_digest({"tags": "\n  - a"}), encoding="utf-8", newline="\n")
    assert vd.validate_digest(p)["ok"]

    for stub in ["Còn thiếu [TBD] ở đây.", "Xem [TODO] sau.", "TODO: bổ sung", "Link <URL> lỗi."]:
        p.write_text(_make_digest(s4=stub), encoding="utf-8", newline="\n")
        assert not vd.validate_digest(p)["ok"], stub


def test_two_tier_anti_dump_on_stripped_prose(tmp_path):
    p = tmp_path / "d.md"
    p.write_text(_make_digest(s4="a" * 3500), encoding="utf-8", newline="\n")
    warn_res = vd.validate_digest(p, transcript_chars=5000)
    assert warn_res["ok"] and len(warn_res["warnings"]) == 1

    p.write_text(_make_digest(s4="a" * 4400), encoding="utf-8", newline="\n")
    assert not vd.validate_digest(p, transcript_chars=5000)["ok"]
    assert vd.validate_digest(p, transcript_chars=4999)["ok"]


def test_staged_assets_orphans_traversal_and_absolute_paths(tmp_path):
    assets = tmp_path / "staged" / "fQbBPa0ADvs"
    assets.mkdir(parents=True)
    (assets / "p01_frame.jpg").write_bytes(b"jpg")
    (assets / "orphan.jpg").write_bytes(b"jpg")
    p = tmp_path / "d.md"
    p.write_text(_make_digest(s4="![Hình](assets/p01_frame.jpg)"), encoding="utf-8", newline="\n")
    assert vd.validate_digest(p, assets_root=assets, check_assets=False)["ok"]
    assert not vd.validate_digest(p, assets_root=assets, check_assets=True)["ok"]

    # Default assets_root resolves to digest_path.parent / "assets"
    bundle_dir = tmp_path / "output" / "2026_12_17-16_55-bai_1"
    default_assets = bundle_dir / "assets"
    default_assets.mkdir(parents=True)
    (default_assets / "p01_frame.jpg").write_bytes(b"jpg")
    default_digest = bundle_dir / "bai_1.md"
    default_digest.write_text(_make_digest(s4="![Hình](assets/p01_frame.jpg)"), encoding="utf-8", newline="\n")
    assert vd.validate_digest(default_digest, check_assets=True)["ok"]

    # Zero images in digest but orphan file present directly under assets_root
    default_digest.write_text(_make_digest(s4="Không có hình."), encoding="utf-8", newline="\n")
    assert not vd.validate_digest(default_digest, check_assets=True)["ok"]

    for bad_img in [
        "![Bad](../secret.jpg)",
        "![Bad](/abs/secret.jpg)",
        "![Bad](C:\\secret\\frame.jpg)",
        "![Bad](assets\\p01_frame.jpg)",
        "![Bad](assets/fQbBPa0ADvs/p01_frame.jpg)",
        "![Bad](assets/OTHERVIDEO1/p01_frame.jpg)",
        "![Bad](img/p01_frame.jpg)",
        "![Bad](assets/missing.jpg)",
    ]:
        p.write_text(_make_digest(s4=bad_img), encoding="utf-8", newline="\n")
        assert not vd.validate_digest(p, assets_root=assets)["ok"], bad_img


def test_invalid_video_id_does_not_crash_image_or_timestamp_checks(tmp_path):
    p = tmp_path / "d.md"
    p.write_text(
        _make_digest({"video_id": '"short"'}, s4="![Hình](assets/short/frame.jpg)"),
        encoding="utf-8",
        newline="\n",
    )
    res = vd.validate_digest(p, assets_root=tmp_path / "staged", check_assets=True)
    assert not res["ok"]


def test_accepts_trailing_s_timestamps_and_escaped_table_pipes(tmp_path):
    p = tmp_path / "d.md"
    p.write_text(
        _make_digest(
            s3="- Xem [01:05](https://www.youtube.com/watch?v=fQbBPa0ADvs&t=65s).",
            s4="Code sample:\n\n```markdown\n## Fake heading inside fence\n```\n\n| A | B |\n| --- | --- |\n| x \\| y | z |\n| `a | b` |  |",
        ),
        encoding="utf-8",
        newline="\n",
    )
    assert vd.validate_digest(p, duration_seconds=600)["ok"]

    p.write_text(_make_digest(s3="- Sai [01:05](https://youtu.be/OTHERVIDEO1?t=65)."), encoding="utf-8", newline="\n")
    assert not vd.validate_digest(p, duration_seconds=600)["ok"]

    p.write_text(_make_digest(s3="- Quá [15:00](https://youtu.be/fQbBPa0ADvs?t=900)."), encoding="utf-8", newline="\n")
    assert not vd.validate_digest(p, duration_seconds=600)["ok"]

    p.write_text(_make_digest(s3="- Thiếu t [01:05](https://youtu.be/fQbBPa0ADvs)."), encoding="utf-8", newline="\n")
    assert not vd.validate_digest(p, duration_seconds=600)["ok"]


def test_rejects_utf8_bom_digest_and_hygiene_defects(tmp_path):
    p = tmp_path / "bom.md"
    p.write_bytes(b"\xef\xbb\xbf" + _make_digest().encode("utf-8"))
    assert not vd.validate_digest(p)["ok"]

    for bad_s4 in [
        "a -> b\n\n---\n\nc",
        "trailing   ",
        "a\t b",
        "``` \nx\n```",
        "```python extra\nx\n```",
        "~~~text\nx\n~~~",
        "```text\nunclosed",
        "a → b",
        "a &amp; b",
        "| A | B |\n| --- | --- |\n| 1 |",
        "| A | B |\n| --- | --- |\n|  1 | 2 |",
        "| A | B |\n| --- | --- |\n| 1 | |",
    ]:
        p.write_text(_make_digest(s4=bad_s4), encoding="utf-8", newline="\n")
        assert not vd.validate_digest(p)["ok"], bad_s4

    # CRLF and double trailing newline checks
    crlf_path = tmp_path / "crlf.md"
    crlf_path.write_bytes(_make_digest().replace("\n", "\r\n").encode("utf-8"))
    assert not vd.validate_digest(crlf_path)["ok"]

    no_nl = tmp_path / "no_nl.md"
    no_nl.write_bytes(_make_digest().rstrip("\n").encode("utf-8"))
    assert not vd.validate_digest(no_nl)["ok"]

    double_nl = tmp_path / "double_nl.md"
    double_nl.write_bytes((_make_digest() + "\n").encode("utf-8"))
    assert not vd.validate_digest(double_nl)["ok"]


def test_consecutive_blank_lines_after_frontmatter_caught_with_real_line_number(tmp_path):
    p = tmp_path / "blank_after_fm.md"
    content = _make_digest().replace("---\n\n# Bài 1", "---\n\n\n# Bài 1", 1)
    p.write_text(content, encoding="utf-8", newline="\n")
    res = vd.validate_digest(p)
    assert not res["ok"]
    blank_errors = [e for e in res["errors"] if e["code"] == "CONSECUTIVE_BLANK_LINES"]
    assert len(blank_errors) == 1
    assert blank_errors[0]["line"] == 14


def test_missing_out_of_order_and_empty_h2_headings(tmp_path):
    p = tmp_path / "headings.md"
    base = _make_digest()

    # Missing H2 heading
    missing = base.replace(
        "## 6. Giới hạn & điểm chưa kiểm chứng\n\nKhông có.\n\n",
        "",
    )
    p.write_text(missing, encoding="utf-8", newline="\n")
    assert not vd.validate_digest(p)["ok"]

    # Out-of-order H2 headings (swap 2 and 3)
    swapped = base.replace(
        "## 2. Bản chất video trong 60 giây\n\n- Điểm 1.\n\n"
        "## 3. Insight & bài học cốt lõi\n\n- Insight tại [00:01:05](https://youtu.be/fQbBPa0ADvs?t=65).\n\n",
        "## 3. Insight & bài học cốt lõi\n\n- Insight tại [00:01:05](https://youtu.be/fQbBPa0ADvs?t=65).\n\n"
        "## 2. Bản chất video trong 60 giây\n\n- Điểm 1.\n\n",
    )
    p.write_text(swapped, encoding="utf-8", newline="\n")
    assert not vd.validate_digest(p)["ok"]

    # Empty section body
    empty_sec = base.replace(
        "## 6. Giới hạn & điểm chưa kiểm chứng\n\nKhông có.\n\n",
        "## 6. Giới hạn & điểm chưa kiểm chứng\n\n",
    )
    p.write_text(empty_sec, encoding="utf-8", newline="\n")
    assert not vd.validate_digest(p)["ok"]


def test_cli_format_json_exit_codes_and_safepath(tmp_path, scripts_dir, capsys):
    valid_path = tmp_path / "ok.md"
    valid_path.write_text(_make_digest(s4="a" * 3500), encoding="utf-8", newline="\n")

    rc_ok = vd.main([str(valid_path), "--transcript-chars", "5000", "--format", "json"])
    assert rc_ok == 0
    out_ok = json.loads(capsys.readouterr().out)
    assert out_ok["ok"] is True and len(out_ok["warnings"]) == 1

    rc_text_ok = vd.main([str(valid_path), "--transcript-chars", "5000"])
    assert rc_text_ok == 0
    text_ok = capsys.readouterr().out
    assert "OK:" in text_ok and "[WARNING]" in text_ok

    bad_path = tmp_path / "bad.md"
    bad_path.write_text(_make_digest(s4="Thiếu [TBD]"), encoding="utf-8", newline="\n")
    rc_fail = vd.main([str(bad_path), "--format", "json"])
    assert rc_fail == 1
    out_fail = json.loads(capsys.readouterr().out)
    assert out_fail["ok"] is False and out_fail["errors"]

    rc_text_fail = vd.main([str(bad_path)])
    assert rc_text_fail == 1
    text_fail = capsys.readouterr().out
    assert "FAILED:" in text_fail and "PLACEHOLDER_STUB" in text_fail

    rc_missing = vd.main([str(tmp_path / "does_not_exist.md"), "--format", "json"])
    assert rc_missing == 1
    out_missing = json.loads(capsys.readouterr().out)
    assert out_missing["ok"] is False

    rc_bad_cli = vd.main([str(valid_path), "--format", "xml"])
    assert rc_bad_cli == 2

    rc_neg_cli = vd.main([str(valid_path), "--duration-seconds", "-1"])
    assert rc_neg_cli == 2

    # Verify standalone execution under PYTHONSAFEPATH=1
    env = dict(os.environ, PYTHONSAFEPATH="1")
    proc = subprocess.run(
        [
            sys.executable,
            "-B",
            str(scripts_dir / "validate_digest.py"),
            str(valid_path),
            "--format",
            "json",
        ],
        capture_output=True,
        text=True,
        env=env,
    )
    assert proc.returncode == 0
    assert json.loads(proc.stdout)["ok"] is True


def test_rejects_invalid_generated_at_dates(tmp_path):
    p = tmp_path / "d.md"
    for good_ts in ['"2026-12-17T16:55:08+07:00"', '"2026-12-17T09:55:08Z"']:
        p.write_text(_make_digest({"generated_at": good_ts}), encoding="utf-8", newline="\n")
        assert vd.validate_digest(p)["ok"], good_ts

    for bad_date in [
        '"2026-12-17"',
        '"2026-12-17T16:55:08"',
        '"2026-12-17T16:55:08.5+07:00"',
        '"2026-02-30T10:00:00+07:00"',
        '"2026/12/17"',
        '"2026-13-01T00:00:00Z"',
    ]:
        p.write_text(_make_digest({"generated_at": bad_date}), encoding="utf-8", newline="\n")
        res = vd.validate_digest(p)
        assert not res["ok"], bad_date
        assert any(e["code"] == "INVALID_GENERATED_AT" for e in res["errors"]), bad_date

    # Unquoted ISO-8601 datetime parses as datetime.datetime in YAML and must be rejected.
    p.write_text(_make_digest({"generated_at": "2026-12-17T16:55:08+07:00"}), encoding="utf-8", newline="\n")
    res_unquoted = vd.validate_digest(p)
    assert any(e["code"] == "INVALID_FRONTMATTER_TYPE" for e in res_unquoted["errors"])


def test_orphan_asset_reports_nested_relative_posix_path(tmp_path):
    assets = tmp_path / "staged" / "fQbBPa0ADvs"
    (assets / "subdir").mkdir(parents=True)
    (assets / "p01_frame.jpg").write_bytes(b"jpg")
    (assets / "subdir" / "extra.jpg").write_bytes(b"jpg")
    p = tmp_path / "d.md"
    p.write_text(_make_digest(s4="![Hình](assets/p01_frame.jpg)"), encoding="utf-8", newline="\n")

    res = vd.validate_digest(p, assets_root=assets, check_assets=True)
    assert not res["ok"]
    orphan_errors = [e for e in res["errors"] if e["code"] == "ORPHAN_ASSET"]
    assert len(orphan_errors) == 1
    assert "subdir/extra.jpg" in str(orphan_errors[0]["message"])


def test_rejects_legacy_video_id_image_prefix_and_checks_flat_orphans(tmp_path):
    assets = tmp_path / "assets"
    (assets / "sub").mkdir(parents=True)
    (assets / "frame.jpg").write_bytes(b"jpg")
    (assets / "cover.jpg").write_bytes(b"jpg")
    (assets / "sub" / "extra.jpg").write_bytes(b"jpg")
    p = tmp_path / "d.md"

    p.write_text(_make_digest(s4="![Hình](assets/fQbBPa0ADvs/frame.jpg)"), encoding="utf-8", newline="\n")
    legacy_res = vd.validate_digest(p, assets_root=assets)
    assert any(e["code"] in {"INVALID_IMAGE_PREFIX", "INVALID_IMAGE_PATH"} for e in legacy_res["errors"])

    p.write_text(_make_digest(s4="![Hình](images/frame.jpg)"), encoding="utf-8", newline="\n")
    bad_prefix = vd.validate_digest(p, assets_root=assets)
    assert any(e["code"] == "INVALID_IMAGE_PREFIX" for e in bad_prefix["errors"])

    p.write_text(_make_digest(s4="![Hình](assets/frame.jpg)"), encoding="utf-8", newline="\n")
    ok_res = vd.validate_digest(p, assets_root=assets, check_assets=False)
    assert ok_res["ok"] is True

    orphan_res = vd.validate_digest(p, assets_root=assets, check_assets=True)
    orphan_msgs = [str(e["message"]) for e in orphan_res["errors"] if e["code"] == "ORPHAN_ASSET"]
    assert len(orphan_msgs) == 2
    assert any("cover.jpg" in m for m in orphan_msgs)
    assert any("sub/extra.jpg" in m for m in orphan_msgs)


def test_cover_placement_rules(tmp_path):
    base = _make_digest()
    for idx, (filename, alt) in enumerate([
        ("cover.jpg", "Ảnh bìa video"),
        ("cover.jpeg", "Ảnh bìa video"),
        ("cover.png", "Ảnh bìa `Docker`"),
        ("cover.webp", "Ảnh bìa video"),
        ("cover.JPG", "Ảnh bìa"),
    ]):
        bundle = tmp_path / f"case_{idx}"
        assets = bundle / "assets"
        assets.mkdir(parents=True)
        (assets / filename).write_bytes(b"img")
        note = bundle / "d.md"
        note.write_text(
            base.replace("# Bài 1\n\n## 1.", f"# Bài 1\n\n![{alt}](assets/{filename})\n\n## 1.", 1),
            encoding="utf-8",
            newline="\n",
        )
        res = vd.validate_digest(note, assets_root=assets, check_assets=True)
        assert res["ok"] is True, (filename, res["errors"])

    # Prose chars unaffected by cover embed
    plain = tmp_path / "plain.md"
    plain.write_text(base, encoding="utf-8", newline="\n")
    assets = tmp_path / "cassets"
    assets.mkdir()
    (assets / "cover.jpg").write_bytes(b"img")
    (assets / "cover.png").write_bytes(b"img")
    with_c = tmp_path / "with_c.md"
    with_c.write_text(
        base.replace("# Bài 1\n\n## 1.", "# Bài 1\n\n![Ảnh bìa video](assets/cover.jpg)\n\n## 1.", 1),
        encoding="utf-8",
        newline="\n",
    )
    assert (
        vd.validate_digest(with_c, assets_root=assets)["metrics"]["prose_chars"]
        == vd.validate_digest(plain)["metrics"]["prose_chars"]
    )

    # Fenced code block containing cover embed is ignored
    fenced = tmp_path / "fenced.md"
    fenced.write_text(_make_digest(s4="```markdown\n![](assets/cover.jpg)\n```"), encoding="utf-8", newline="\n")
    assert vd.validate_digest(fenced)["ok"] is True

    # Missing H1 without cover is allowed (0 COVER_PLACEMENT)
    no_h1_no_cover = tmp_path / "no_h1_no_cover.md"
    no_h1_no_cover.write_text(base.replace("# Bài 1\n\n", "", 1), encoding="utf-8", newline="\n")
    res_no_h1 = vd.validate_digest(no_h1_no_cover)
    assert res_no_h1["ok"] is True
    assert not any(e["code"] == "COVER_PLACEMENT" for e in res_no_h1["errors"])

    # Invalid placements (each emits at most 1 COVER_PLACEMENT per invalid line)
    invalid_cases = [
        ("missing_h1", base.replace("# Bài 1\n\n", "![](assets/cover.jpg)\n\n", 1)),
        ("above_h1", base.replace("# Bài 1\n\n", "![](assets/cover.jpg)\n\n# Bài 1\n\n", 1)),
        ("after_h2", _make_digest(s4="![](assets/cover.jpg)")),
        ("inline_text", base.replace("# Bài 1\n\n## 1.", "# Bài 1\n\nHi ![](assets/cover.jpg)\n\n## 1.", 1)),
        ("no_blank_above", base.replace("# Bài 1\n\n## 1.", "# Bài 1\n![](assets/cover.jpg)\n\n## 1.", 1)),
        ("no_blank_below", base.replace("# Bài 1\n\n## 1.", "# Bài 1\n\n![](assets/cover.jpg)\n## 1.", 1)),
        (
            "after_h2_inline_no_blank",
            _make_digest(s4="Text\nHi ![](assets/cover.jpg) ![](assets/cover.png)\nMore"),
        ),
        (
            "duplicate_cover",
            base.replace(
                "# Bài 1\n\n## 1.",
                "# Bài 1\n\n![](assets/cover.jpg)\n\n![](assets/cover.png)\n\n## 1.",
                1,
            ),
        ),
    ]
    for label, text in invalid_cases:
        bad = tmp_path / f"{label}.md"
        bad.write_text(text, encoding="utf-8", newline="\n")
        bad_res = vd.validate_digest(bad, assets_root=assets)
        cp = [e for e in bad_res["errors"] if e["code"] == "COVER_PLACEMENT"]
        assert len(cp) == 1, (label, cp)


def test_validate_digest_rejects_symlink_assets(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    assets = tmp_path / "assets"
    assets.mkdir()
    img = assets / "frame.jpg"
    img.write_bytes(b"img")
    digest = tmp_path / "vid.md"
    digest.write_text(_make_digest(s4="![Frame](assets/frame.jpg)"), encoding="utf-8", newline="\n")

    orig_is_symlink = Path.is_symlink
    with monkeypatch.context() as mp:
        mp.setattr(Path, "is_symlink", lambda self: True if self == img else orig_is_symlink(self))
        res_file = vd.validate_digest(digest, assets_root=assets, check_assets=True)
        assert res_file["ok"] is False
        assert any(e["code"] == "INVALID_IMAGE_PATH" for e in res_file["errors"])

    with monkeypatch.context() as mp:
        mp.setattr(Path, "is_symlink", lambda self: True if self == assets else orig_is_symlink(self))
        res_dir = vd.validate_digest(digest, assets_root=assets, check_assets=True)
        assert res_dir["ok"] is False
        assert any(e["code"] == "INVALID_IMAGE_PATH" for e in res_dir["errors"])

    # Unreferenced symlink a.jpg must NOT be deduplicated away because referenced ba.jpg contains 'a.jpg'
    ba_img = assets / "ba.jpg"
    a_img = assets / "a.jpg"
    ba_img.write_bytes(b"img")
    a_img.write_bytes(b"img")
    digest_sub = tmp_path / "sub.md"
    digest_sub.write_text(_make_digest(s4="![BA](assets/ba.jpg)"), encoding="utf-8", newline="\n")
    with monkeypatch.context() as mp:
        mp.setattr(Path, "is_symlink", lambda self: True if self in {ba_img, a_img} else orig_is_symlink(self))
        res_sub = vd.validate_digest(digest_sub, assets_root=assets, check_assets=True)
        sym_errs = [e for e in res_sub["errors"] if e["code"] == "INVALID_IMAGE_PATH"]
        assert len(sym_errs) == 2, sym_errs
