import json
import os
import subprocess
import sys
from pathlib import Path

import validate_playlist as vp


def _make_child_digest(
    video_id: str,
    title: str = "Video mẫu",
    status: str = "complete",
    verdict: str = "WATCH",
) -> str:
    return (
        "---\n"
        f'video_id: "{video_id}"\n'
        f'title: "{title}"\n'
        'channel: "Kênh mẫu"\n'
        f'url: "https://youtu.be/{video_id}"\n'
        'duration: "00:10:00"\n'
        'language: "vi"\n'
        'transcript_source: "manual"\n'
        f'status: "{status}"\n'
        f'verdict: "{verdict}"\n'
        'generated_at: "2026-12-17"\n'
        "---\n\n"
        f"# {title}\n"
    )


def _make_playlist_digest(
    overrides: dict[str, str] | None = None,
    s1: str = "Playlist 2 video chất lượng cao về mạng máy tính.",
    s2: str = "- Mạch kiến thức đi từ giao thức tầng vận chuyển đến ứng dụng.",
    s3: str | None = None,
    s4: str = "1. Xem Video 1 trước để nắm nền tảng.",
    s5: str = "- Cả hai video đều nhấn mạnh cách đọc gói tin thực tế.",
    s6: str = "Video 2 có `refresh_blocked: true` nên giữ nguyên bản ghi cũ.",
) -> str:
    meta: dict[str, str] = {
        "list_id": '"PL1234567890"',
        "title": '"Mạng máy tính căn bản"',
        "channel": '"Kshitij"',
        "url": '"https://www.youtube.com/playlist?list=PL1234567890"',
        "total_videos": '"2"',
        "completed_videos": '"2"',
        "incomplete_videos": '"0"',
        "failed_videos": '"0"',
        "status": '"complete"',
        "generated_at": '"2026-12-17"',
    }
    if overrides:
        meta.update(overrides)
    fm = "\n".join(f"{k}: {v}" for k, v in meta.items())
    if s3 is None:
        s3 = (
            "| STT | Video | Thời lượng | Phán quyết | Trạng thái | Ghi chú nhanh |\n"
            "| --- | --- | --- | --- | --- | --- |\n"
            "| 1 | [Bài 1](2026-12-17_bai-1_fQbBPa0ADvs.md) | 00:10:00 | `WATCH` | `complete` | Demo trực quan |\n"
            "| 2 | [Bài 2](2026-12-17_bai-2_abc123XYZ01.md) | 00:12:00 | `READ_ONLY` | `partial` | Bản ghi cũ được giữ lại |"
        )
    return (
        f"---\n{fm}\n---\n\n# Mạng máy tính căn bản\n\n"
        f"## 1. Tổng quan & khuyến nghị xem playlist\n\n{s1}\n\n"
        f"## 2. Bản đồ nội dung & mạch kiến thức chung\n\n{s2}\n\n"
        f"## 3. Danh sách video theo thứ tự & phán quyết\n\n{s3}\n\n"
        f"## 4. Thứ tự ưu tiên xem đề xuất\n\n{s4}\n\n"
        f"## 5. Điểm giao nhau, lặp lại & mâu thuẫn giữa các video\n\n{s5}\n\n"
        f"## 6. Giới hạn, video lỗi & điểm chưa kiểm chứng\n\n{s6}\n"
    )


def _write_two_video_workspace(tmp_path: Path) -> tuple[Path, Path, Path]:
    notes_dir = tmp_path / "notes"
    notes_dir.mkdir(parents=True, exist_ok=True)
    child1 = notes_dir / "2026-12-17_bai-1_fQbBPa0ADvs.md"
    child2 = notes_dir / "2026-12-17_bai-2_abc123XYZ01.md"
    child1.write_text(
        _make_child_digest("fQbBPa0ADvs", "Bài 1", status="complete", verdict="WATCH"),
        encoding="utf-8",
        newline="\n",
    )
    child2.write_text(
        _make_child_digest("abc123XYZ01", "Bài 2", status="partial", verdict="READ_ONLY"),
        encoding="utf-8",
        newline="\n",
    )

    state_path = tmp_path / "state.json"
    state_data = {
        "schema_version": 1,
        "list_id": "PL1234567890",
        "entries": [
            {
                "index": 1,
                "video_id": "fQbBPa0ADvs",
                "title": "Bài 1",
                "url": "https://youtu.be/fQbBPa0ADvs",
                "status": "complete",
                "verdict": "WATCH",
                "note_path": "notes/2026-12-17_bai-1_fQbBPa0ADvs.md",
                "error": None,
                "refresh_blocked": False,
            },
            {
                "index": 2,
                "video_id": "abc123XYZ01",
                "title": "Bài 2",
                "url": "https://youtu.be/abc123XYZ01",
                "status": "partial",
                "verdict": "READ_ONLY",
                "note_path": "notes/2026-12-17_bai-2_abc123XYZ01.md",
                "error": None,
                "refresh_blocked": True,
            },
        ],
    }
    state_path.write_text(json.dumps(state_data, ensure_ascii=False, indent=2), encoding="utf-8", newline="\n")

    digest_path = notes_dir / "2026-12-17_playlist_mang-may-tinh_PL1234567890.md"
    digest_path.write_text(_make_playlist_digest(), encoding="utf-8", newline="\n")
    return digest_path, state_path, notes_dir


def test_valid_two_video_playlist_with_state_and_refresh_blocked_child_passes(tmp_path: Path):
    digest_path, state_path, notes_dir = _write_two_video_workspace(tmp_path)
    res = vp.validate_playlist(digest_path, playlist_state_path=state_path, notes_dir=notes_dir)
    assert res["ok"] is True
    assert res["errors"] == []
    assert res["metrics"] == {"row_count": 2, "total_videos": 2}

    # Omitting explicit notes_dir when playlist_state_path is provided defaults notes_dir to digest_path.parent
    res_default = vp.validate_playlist(digest_path, playlist_state_path=state_path)
    assert res_default["ok"] is True
    assert res_default["errors"] == []


def test_frontmatter_missing_empty_unquoted_and_invalid_dates_fail(tmp_path: Path):
    p = tmp_path / "p.md"
    p.write_text(
        _make_playlist_digest(
            {
                "total_videos": "2",
                "generated_at": "2026-12-17",
                "channel": "null",
                "title": "true",
            }
        ),
        encoding="utf-8",
        newline="\n",
    )
    res = vp.validate_playlist(p)
    assert res["ok"] is False
    msgs = " | ".join(str(e["message"]) for e in res["errors"])
    for key in ("total_videos", "generated_at", "channel", "title"):
        assert key in msgs

    # Empty string value and missing key
    p.write_text(_make_playlist_digest({"channel": '""'}), encoding="utf-8", newline="\n")
    assert vp.validate_playlist(p)["ok"] is False

    missing_key_text = _make_playlist_digest().replace('list_id: "PL1234567890"\n', "")
    p.write_text(missing_key_text, encoding="utf-8", newline="\n")
    assert vp.validate_playlist(p)["ok"] is False

    # Invalid dates
    for bad_date in ['"2026/12/17"', '"2026-02-30"', '"2026-13-01"']:
        p.write_text(_make_playlist_digest({"generated_at": bad_date}), encoding="utf-8", newline="\n")
        res_d = vp.validate_playlist(p)
        assert res_d["ok"] is False
        assert any(e["code"] == "INVALID_GENERATED_AT" for e in res_d["errors"])

    # Malformed / missing frontmatter
    p.write_text("# No frontmatter\n", encoding="utf-8", newline="\n")
    assert vp.validate_playlist(p)["ok"] is False

    p.write_text("---\ntitle: [unclosed\n---\n\n# Body\n", encoding="utf-8", newline="\n")
    assert vp.validate_playlist(p)["ok"] is False


def test_count_sums_and_status_consistency_rules(tmp_path: Path):
    p = tmp_path / "p.md"

    # Sum mismatch: 1 + 0 + 0 != 2
    p.write_text(_make_playlist_digest({"completed_videos": '"1"'}), encoding="utf-8", newline="\n")
    assert vp.validate_playlist(p)["ok"] is False

    # Non-integer / negative count string
    for bad_num in ['"-1"', '"2.0"', '"abc"']:
        p.write_text(_make_playlist_digest({"completed_videos": bad_num}), encoding="utf-8", newline="\n")
        assert vp.validate_playlist(p)["ok"] is False

    # total_videos == "0" must reject status complete or partial
    for bad_zero_status in ['"complete"', '"partial"']:
        p.write_text(
            _make_playlist_digest(
                {
                    "total_videos": '"0"',
                    "completed_videos": '"0"',
                    "incomplete_videos": '"0"',
                    "failed_videos": '"0"',
                    "status": bad_zero_status,
                },
                s3="Playlist trống hoặc đã bị xóa.",
            ),
            encoding="utf-8",
            newline="\n",
        )
        assert vp.validate_playlist(p)["ok"] is False

    # total_videos == "0" with status "incomplete" and 1-line explanation passes
    p.write_text(
        _make_playlist_digest(
            {
                "total_videos": '"0"',
                "completed_videos": '"0"',
                "incomplete_videos": '"0"',
                "failed_videos": '"0"',
                "status": '"incomplete"',
            },
            s3="Playlist không có video khả dụng (riêng tư hoặc đã bị xóa).",
        ),
        encoding="utf-8",
        newline="\n",
    )
    res_zero = vp.validate_playlist(p)
    assert res_zero["ok"] is True
    assert res_zero["metrics"] == {"row_count": 0, "total_videos": 0}

    # total_videos == "0" with status "incomplete" and only a fenced code block (no explanation prose) fails
    p.write_text(
        _make_playlist_digest(
            {
                "total_videos": '"0"',
                "completed_videos": '"0"',
                "incomplete_videos": '"0"',
                "failed_videos": '"0"',
                "status": '"incomplete"',
            },
            s3="```text\nno prose explanation\n```",
        ),
        encoding="utf-8",
        newline="\n",
    )
    res_fence_only = vp.validate_playlist(p)
    assert res_fence_only["ok"] is False
    assert any(e["code"] == "MISSING_SECTION3_EXPLANATION" for e in res_fence_only["errors"])

    # total_videos == "0" with status "incomplete" and a Section 3 table fails
    p.write_text(
        _make_playlist_digest(
            {
                "total_videos": '"0"',
                "completed_videos": '"0"',
                "incomplete_videos": '"0"',
                "failed_videos": '"0"',
                "status": '"incomplete"',
            },
            s3=(
                "| STT | Video | Thời lượng | Phán quyết | Trạng thái | Ghi chú nhanh |\n"
                "| --- | --- | --- | --- | --- | --- |"
            ),
        ),
        encoding="utf-8",
        newline="\n",
    )
    assert vp.validate_playlist(p)["ok"] is False

    # complete forbids failed_videos > 0 or incomplete_videos > 0
    p.write_text(
        _make_playlist_digest(
            {
                "total_videos": '"2"',
                "completed_videos": '"1"',
                "incomplete_videos": '"0"',
                "failed_videos": '"1"',
                "status": '"complete"',
            }
        ),
        encoding="utf-8",
        newline="\n",
    )
    assert vp.validate_playlist(p)["ok"] is False

    p.write_text(
        _make_playlist_digest(
            {
                "total_videos": '"2"',
                "completed_videos": '"1"',
                "incomplete_videos": '"1"',
                "failed_videos": '"0"',
                "status": '"complete"',
            }
        ),
        encoding="utf-8",
        newline="\n",
    )
    assert vp.validate_playlist(p)["ok"] is False

    # incomplete requires completed_videos == 0 when total_videos > 0
    p.write_text(
        _make_playlist_digest(
            {
                "total_videos": '"2"',
                "completed_videos": '"1"',
                "incomplete_videos": '"1"',
                "failed_videos": '"0"',
                "status": '"incomplete"',
            }
        ),
        encoding="utf-8",
        newline="\n",
    )
    assert vp.validate_playlist(p)["ok"] is False


def test_state_counts_including_skipped_and_unavailable_no_id(tmp_path: Path):
    notes_dir = tmp_path / "notes"
    notes_dir.mkdir()
    (notes_dir / "2026-12-17_bai-1_fQbBPa0ADvs.md").write_text(
        _make_child_digest("fQbBPa0ADvs", "Bài 1", status="complete", verdict="WATCH"),
        encoding="utf-8",
        newline="\n",
    )
    state_path = tmp_path / "state.json"
    state_data = {
        "schema_version": 1,
        "list_id": "PL1234567890",
        "entries": [
            {
                "index": 1,
                "video_id": "fQbBPa0ADvs",
                "status": "skipped",
                "verdict": "WATCH",
                "note_path": "notes/2026-12-17_bai-1_fQbBPa0ADvs.md",
            },
            {
                "index": 2,
                "video_id": None,
                "status": "unavailable_no_id",
                "verdict": "INCOMPLETE",
                "note_path": None,
            },
            {
                "index": 3,
                "video_id": "xyz987ABC12",
                "status": "failed",
                "verdict": "FAILED",
                "note_path": None,
            },
        ],
    }
    state_path.write_text(json.dumps(state_data), encoding="utf-8", newline="\n")

    s3 = (
        "| STT | Video | Thời lượng | Phán quyết | Trạng thái | Ghi chú nhanh |\n"
        "| --- | --- | --- | --- | --- | --- |\n"
        "| 1 | [Bài 1](2026-12-17_bai-1_fQbBPa0ADvs.md) | 00:10:00 | `WATCH` | `complete` | Đã có sẵn |\n"
        "| 2 | Video bị ẩn (không có ID) | unknown | `INCOMPLETE` | `unavailable_no_id` | Không có ID |\n"
        "| 3 | Video lỗi mạng | unknown | `FAILED` | `failed` | Lỗi tạm thời |"
    )
    p = notes_dir / "playlist.md"
    p.write_text(
        _make_playlist_digest(
            {
                "total_videos": '"3"',
                "completed_videos": '"1"',
                "incomplete_videos": '"1"',
                "failed_videos": '"1"',
                "status": '"partial"',
            },
            s3=s3,
        ),
        encoding="utf-8",
        newline="\n",
    )
    assert vp.validate_playlist(p, playlist_state_path=state_path, notes_dir=notes_dir)["ok"] is True

    # Mismatch against state counts (e.g. claim completed_videos=2, incomplete_videos=0)
    p.write_text(
        _make_playlist_digest(
            {
                "total_videos": '"3"',
                "completed_videos": '"2"',
                "incomplete_videos": '"0"',
                "failed_videos": '"1"',
                "status": '"partial"',
            },
            s3=s3,
        ),
        encoding="utf-8",
        newline="\n",
    )
    assert vp.validate_playlist(p, playlist_state_path=state_path, notes_dir=notes_dir)["ok"] is False


def test_missing_unexpected_out_of_order_and_empty_headings(tmp_path: Path):
    p = tmp_path / "p.md"
    base = _make_playlist_digest()

    # Missing H2
    p.write_text(
        base.replace("## 5. Điểm giao nhau, lặp lại & mâu thuẫn giữa các video\n\n- Cả hai video đều nhấn mạnh cách đọc gói tin thực tế.\n\n", ""),
        encoding="utf-8",
        newline="\n",
    )
    assert vp.validate_playlist(p)["ok"] is False

    # Unexpected H2
    p.write_text(
        base + "\n## 7. Mục dư thừa\n\nNội dung.\n",
        encoding="utf-8",
        newline="\n",
    )
    assert vp.validate_playlist(p)["ok"] is False

    # Out of order H2 (swap 4 and 5)
    swapped = base.replace(
        "## 4. Thứ tự ưu tiên xem đề xuất\n\n1. Xem Video 1 trước để nắm nền tảng.\n\n"
        "## 5. Điểm giao nhau, lặp lại & mâu thuẫn giữa các video\n\n- Cả hai video đều nhấn mạnh cách đọc gói tin thực tế.\n\n",
        "## 5. Điểm giao nhau, lặp lại & mâu thuẫn giữa các video\n\n- Cả hai video đều nhấn mạnh cách đọc gói tin thực tế.\n\n"
        "## 4. Thứ tự ưu tiên xem đề xuất\n\n1. Xem Video 1 trước để nắm nền tảng.\n\n",
    )
    p.write_text(swapped, encoding="utf-8", newline="\n")
    assert vp.validate_playlist(p)["ok"] is False

    # Empty section body
    p.write_text(
        base.replace(
            "## 6. Giới hạn, video lỗi & điểm chưa kiểm chứng\n\nVideo 2 có `refresh_blocked: true` nên giữ nguyên bản ghi cũ.\n",
            "## 6. Giới hạn, video lỗi & điểm chưa kiểm chứng\n",
        ),
        encoding="utf-8",
        newline="\n",
    )
    assert vp.validate_playlist(p)["ok"] is False


def test_section3_table_links_and_child_crosscheck_failures(tmp_path: Path):
    digest_path, state_path, notes_dir = _write_two_video_workspace(tmp_path)

    # Standalone call without --playlist-state or --notes-dir passes even if child files do not exist
    standalone = tmp_path / "standalone.md"
    standalone.write_text(_make_playlist_digest(), encoding="utf-8", newline="\n")
    assert vp.validate_playlist(standalone)["ok"] is True

    # Unsafe links fail unconditionally (even without state/notes_dir)
    for bad_link in [
        "[Bài 1](../secret.md)",
        "[Bài 1](/abs/secret.md)",
        "[Bài 1](C:\\notes\\bai-1.md)",
        "[Bài 1](C:/notes/bai-1.md)",
        "[Bài 1](sub\\bai-1.md)",
        "[Bài 1](sub/bai-1.md)",
        "[Bài 1](https://example.com/bai-1.md)",
    ]:
        bad_s3 = (
            "| STT | Video | Thời lượng | Phán quyết | Trạng thái | Ghi chú nhanh |\n"
            "| --- | --- | --- | --- | --- | --- |\n"
            f"| 1 | {bad_link} | 00:10:00 | `WATCH` | `complete` | Lỗi |\n"
            "| 2 | [Bài 2](2026-12-17_bai-2_abc123XYZ01.md) | 00:12:00 | `READ_ONLY` | `partial` | Ok |"
        )
        standalone.write_text(_make_playlist_digest(s3=bad_s3), encoding="utf-8", newline="\n")
        assert vp.validate_playlist(standalone)["ok"] is False, bad_link

    # Broken relative link fails when --notes-dir or --playlist-state is supplied
    broken_s3 = (
        "| STT | Video | Thời lượng | Phán quyết | Trạng thái | Ghi chú nhanh |\n"
        "| --- | --- | --- | --- | --- | --- |\n"
        "| 1 | [Bài 1](missing_child.md) | 00:10:00 | `WATCH` | `complete` | Lỗi |\n"
        "| 2 | [Bài 2](2026-12-17_bai-2_abc123XYZ01.md) | 00:12:00 | `READ_ONLY` | `partial` | Ok |"
    )
    digest_path.write_text(_make_playlist_digest(s3=broken_s3), encoding="utf-8", newline="\n")
    assert vp.validate_playlist(digest_path, notes_dir=notes_dir)["ok"] is False
    assert vp.validate_playlist(digest_path, playlist_state_path=state_path)["ok"] is False

    # Wrong column count (5 columns)
    five_col_s3 = (
        "| STT | Video | Thời lượng | Phán quyết | Trạng thái |\n"
        "| --- | --- | --- | --- | --- |\n"
        "| 1 | [Bài 1](2026-12-17_bai-1_fQbBPa0ADvs.md) | 00:10:00 | `WATCH` | `complete` |\n"
        "| 2 | [Bài 2](2026-12-17_bai-2_abc123XYZ01.md) | 00:12:00 | `READ_ONLY` | `partial` |"
    )
    digest_path.write_text(_make_playlist_digest(s3=five_col_s3), encoding="utf-8", newline="\n")
    assert vp.validate_playlist(digest_path, playlist_state_path=state_path, notes_dir=notes_dir)["ok"] is False

    # Wrong row count (1 row when total_videos is "2")
    one_row_s3 = (
        "| STT | Video | Thời lượng | Phán quyết | Trạng thái | Ghi chú nhanh |\n"
        "| --- | --- | --- | --- | --- | --- |\n"
        "| 1 | [Bài 1](2026-12-17_bai-1_fQbBPa0ADvs.md) | 00:10:00 | `WATCH` | `complete` | Ok |"
    )
    digest_path.write_text(_make_playlist_digest(s3=one_row_s3), encoding="utf-8", newline="\n")
    assert vp.validate_playlist(digest_path, playlist_state_path=state_path, notes_dir=notes_dir)["ok"] is False

    # Non-sequential STT
    bad_stt_s3 = (
        "| STT | Video | Thời lượng | Phán quyết | Trạng thái | Ghi chú nhanh |\n"
        "| --- | --- | --- | --- | --- | --- |\n"
        "| 1 | [Bài 1](2026-12-17_bai-1_fQbBPa0ADvs.md) | 00:10:00 | `WATCH` | `complete` | Ok |\n"
        "| 3 | [Bài 2](2026-12-17_bai-2_abc123XYZ01.md) | 00:12:00 | `READ_ONLY` | `partial` | Sai STT |"
    )
    digest_path.write_text(_make_playlist_digest(s3=bad_stt_s3), encoding="utf-8", newline="\n")
    assert vp.validate_playlist(digest_path, playlist_state_path=state_path, notes_dir=notes_dir)["ok"] is False

    # Child verdict mismatch
    bad_verdict_s3 = (
        "| STT | Video | Thời lượng | Phán quyết | Trạng thái | Ghi chú nhanh |\n"
        "| --- | --- | --- | --- | --- | --- |\n"
        "| 1 | [Bài 1](2026-12-17_bai-1_fQbBPa0ADvs.md) | 00:10:00 | `READ_ONLY` | `complete` | Sai verdict |\n"
        "| 2 | [Bài 2](2026-12-17_bai-2_abc123XYZ01.md) | 00:12:00 | `READ_ONLY` | `partial` | Ok |"
    )
    digest_path.write_text(_make_playlist_digest(s3=bad_verdict_s3), encoding="utf-8", newline="\n")
    assert vp.validate_playlist(digest_path, playlist_state_path=state_path, notes_dir=notes_dir)["ok"] is False

    # Child status mismatch
    bad_status_s3 = (
        "| STT | Video | Thời lượng | Phán quyết | Trạng thái | Ghi chú nhanh |\n"
        "| --- | --- | --- | --- | --- | --- |\n"
        "| 1 | [Bài 1](2026-12-17_bai-1_fQbBPa0ADvs.md) | 00:10:00 | `WATCH` | `complete` | Ok |\n"
        "| 2 | [Bài 2](2026-12-17_bai-2_abc123XYZ01.md) | 00:12:00 | `READ_ONLY` | `complete` | Sai status |"
    )
    digest_path.write_text(_make_playlist_digest(s3=bad_status_s3), encoding="utf-8", newline="\n")
    assert vp.validate_playlist(digest_path, playlist_state_path=state_path, notes_dir=notes_dir)["ok"] is False


def test_failed_and_unavailable_no_id_row_constraints(tmp_path: Path):
    notes_dir = tmp_path / "notes"
    notes_dir.mkdir()
    state_path = tmp_path / "state.json"
    state_data = {
        "schema_version": 1,
        "list_id": "PL1234567890",
        "entries": [
            {"index": 1, "video_id": "fQbBPa0ADvs", "status": "failed", "note_path": None},
            {"index": 2, "video_id": None, "status": "unavailable_no_id", "note_path": None},
        ],
    }
    state_path.write_text(json.dumps(state_data), encoding="utf-8", newline="\n")
    overrides = {
        "total_videos": '"2"',
        "completed_videos": '"0"',
        "incomplete_videos": '"1"',
        "failed_videos": '"1"',
        "status": '"incomplete"',
    }

    # Verdict outside {FAILED, INCOMPLETE} fails
    p = notes_dir / "playlist.md"
    bad_verdict_s3 = (
        "| STT | Video | Thời lượng | Phán quyết | Trạng thái | Ghi chú nhanh |\n"
        "| --- | --- | --- | --- | --- | --- |\n"
        "| 1 | Video lỗi | unknown | `WATCH` | `failed` | Sai verdict |\n"
        "| 2 | Video ẩn | unknown | `INCOMPLETE` | `unavailable_no_id` | Không có ID |"
    )
    p.write_text(_make_playlist_digest(overrides, s3=bad_verdict_s3), encoding="utf-8", newline="\n")
    assert vp.validate_playlist(p, playlist_state_path=state_path, notes_dir=notes_dir)["ok"] is False

    # Broken Markdown link on failed/unavailable row fails
    broken_link_s3 = (
        "| STT | Video | Thời lượng | Phán quyết | Trạng thái | Ghi chú nhanh |\n"
        "| --- | --- | --- | --- | --- | --- |\n"
        "| 1 | [Video lỗi](does_not_exist.md) | unknown | `FAILED` | `failed` | Link hỏng |\n"
        "| 2 | Video ẩn | unknown | `INCOMPLETE` | `unavailable_no_id` | Không có ID |"
    )
    p.write_text(_make_playlist_digest(overrides, s3=broken_link_s3), encoding="utf-8", newline="\n")
    assert vp.validate_playlist(p, playlist_state_path=state_path, notes_dir=notes_dir)["ok"] is False

    # Trạng thái mismatch on failed or unavailable_no_id rows fails
    for bad_status_s3 in [
        (
            "| STT | Video | Thời lượng | Phán quyết | Trạng thái | Ghi chú nhanh |\n"
            "| --- | --- | --- | --- | --- | --- |\n"
            "| 1 | Video lỗi | unknown | `FAILED` | `complete` | Sai status |\n"
            "| 2 | Video ẩn | unknown | `INCOMPLETE` | `unavailable_no_id` | Không có ID |"
        ),
        (
            "| STT | Video | Thời lượng | Phán quyết | Trạng thái | Ghi chú nhanh |\n"
            "| --- | --- | --- | --- | --- | --- |\n"
            "| 1 | Video lỗi | unknown | `FAILED` | `failed` | Lỗi |\n"
            "| 2 | Video ẩn | unknown | `INCOMPLETE` | `complete` | Sai status |"
        ),
    ]:
        p.write_text(_make_playlist_digest(overrides, s3=bad_status_s3), encoding="utf-8", newline="\n")
        res_bad_status = vp.validate_playlist(p, playlist_state_path=state_path, notes_dir=notes_dir)
        assert res_bad_status["ok"] is False
        assert any(e["code"] == "ENTRY_STATUS_MISMATCH" for e in res_bad_status["errors"])


def test_hygiene_defects_and_code_span_exclusions(tmp_path: Path):
    p = tmp_path / "p.md"

    # Stubs, arrows, entities, fake headings inside backticks or code fences pass
    p.write_text(
        _make_playlist_digest(
            s4=(
                "Code:\n\n```text\nTODO: ok\n<list_id>\na -> b\n## Fake\n```\n\n"
                "Và `<list_id>`, `TODO:`, ``a &amp; b``, với a < b."
            )
        ),
        encoding="utf-8",
        newline="\n",
    )
    assert vp.validate_playlist(p)["ok"] is True

    # BOM
    p.write_bytes(b"\xef\xbb\xbf" + _make_playlist_digest().encode("utf-8"))
    assert vp.validate_playlist(p)["ok"] is False

    # CRLF
    p.write_bytes(_make_playlist_digest().replace("\n", "\r\n").encode("utf-8"))
    assert vp.validate_playlist(p)["ok"] is False

    # Missing trailing newline
    p.write_bytes(_make_playlist_digest().rstrip("\n").encode("utf-8"))
    assert vp.validate_playlist(p)["ok"] is False

    # Double trailing newline
    p.write_bytes((_make_playlist_digest() + "\n").encode("utf-8"))
    assert vp.validate_playlist(p)["ok"] is False

    for bad_s4 in [
        "Thiếu <list_id> ở đây.",
        "Còn [TBD] ở đây.",
        "Xem [TODO] sau.",
        "TODO: bổ sung",
        "Link <URL> lỗi.",
        "trailing   ",
        "a\t b",
        "a\n\n\nb",
        "a\n\n---\n\nb",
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
        p.write_text(_make_playlist_digest(s4=bad_s4), encoding="utf-8", newline="\n")
        assert vp.validate_playlist(p)["ok"] is False, bad_s4


def test_cli_formats_exit_codes_and_safepath(tmp_path: Path, scripts_dir: Path, capsys):
    digest_path, state_path, notes_dir = _write_two_video_workspace(tmp_path)

    rc_json = vp.main(
        [
            str(digest_path),
            "--playlist-state",
            str(state_path),
            "--notes-dir",
            str(notes_dir),
            "--format",
            "json",
        ]
    )
    assert rc_json == 0
    out_json = json.loads(capsys.readouterr().out)
    assert out_json["ok"] is True
    assert out_json["metrics"] == {"row_count": 2, "total_videos": 2}

    rc_text = vp.main([str(digest_path)])
    assert rc_text == 0
    assert "OK:" in capsys.readouterr().out

    bad_path = tmp_path / "bad.md"
    bad_path.write_text(_make_playlist_digest(s4="Thiếu <list_id>"), encoding="utf-8", newline="\n")
    rc_fail = vp.main([str(bad_path), "--format", "json"])
    assert rc_fail == 1
    out_fail = json.loads(capsys.readouterr().out)
    assert out_fail["ok"] is False
    assert out_fail["errors"]

    rc_missing = vp.main([str(tmp_path / "missing.md"), "--format", "json"])
    assert rc_missing == 1
    assert json.loads(capsys.readouterr().out)["ok"] is False

    rc_bad_flag = vp.main([str(digest_path), "--unknown-flag"])
    assert rc_bad_flag == 2

    # Standalone execution under PYTHONSAFEPATH=1 without --playlist-state or --notes-dir
    standalone = tmp_path / "standalone.md"
    standalone.write_text(_make_playlist_digest(), encoding="utf-8", newline="\n")
    env = dict(os.environ, PYTHONSAFEPATH="1")
    proc = subprocess.run(
        [
            sys.executable,
            "-B",
            str(scripts_dir / "validate_playlist.py"),
            str(standalone),
            "--format",
            "json",
        ],
        capture_output=True,
        text=True,
        env=env,
    )
    assert proc.returncode == 0
    assert json.loads(proc.stdout)["ok"] is True


def test_section3_bracketed_and_escaped_child_titles_pass(tmp_path: Path):
    notes_dir = tmp_path / "notes"
    notes_dir.mkdir(parents=True, exist_ok=True)
    child1_name = "2026-12-17_bai-1_fQbBPa0ADvs.md"
    child2_name = "2026-12-17_bai-2_abc123XYZ01.md"
    (notes_dir / child1_name).write_text(
        _make_child_digest("fQbBPa0ADvs", "Bài 1 [Part 1]", status="complete", verdict="WATCH"),
        encoding="utf-8",
        newline="\n",
    )
    (notes_dir / child2_name).write_text(
        _make_child_digest("abc123XYZ01", "Bài 2 [Vietsub]", status="partial", verdict="READ_ONLY"),
        encoding="utf-8",
        newline="\n",
    )

    state_path = tmp_path / "state.json"
    state_data = {
        "schema_version": 1,
        "list_id": "PL1234567890",
        "entries": [
            {
                "index": 1,
                "video_id": "fQbBPa0ADvs",
                "title": "Bài 1 [Part 1]",
                "url": "https://youtu.be/fQbBPa0ADvs",
                "status": "complete",
                "verdict": "WATCH",
                "note_path": f"notes/{child1_name}",
                "error": None,
                "refresh_blocked": False,
            },
            {
                "index": 2,
                "video_id": "abc123XYZ01",
                "title": "Bài 2 [Vietsub]",
                "url": "https://youtu.be/abc123XYZ01",
                "status": "partial",
                "verdict": "READ_ONLY",
                "note_path": f"notes/{child2_name}",
                "error": None,
                "refresh_blocked": True,
            },
        ],
    }
    state_path.write_text(json.dumps(state_data, ensure_ascii=False, indent=2), encoding="utf-8", newline="\n")

    cell1 = f"[Bài 1 [Part 1]]({child1_name})"
    cell2 = rf"[Bài 2 \[Vietsub\]]({child2_name})"
    assert vp._extract_markdown_links(cell1) == [("Bài 1 [Part 1]", child1_name)]
    assert vp._extract_markdown_links(cell2) == [(r"Bài 2 \[Vietsub\]", child2_name)]
    assert vp._extract_markdown_links("![img [Part 1]](assets/v/img.jpg)") == []
    assert vp._extract_markdown_links(r"\[escaped](file.md)") == []

    s3 = (
        "| STT | Video | Thời lượng | Phán quyết | Trạng thái | Ghi chú nhanh |\n"
        "| --- | --- | --- | --- | --- | --- |\n"
        f"| 1 | {cell1} | 00:10:00 | `WATCH` | `complete` | Phần 1 |\n"
        f"| 2 | {cell2} | 00:12:00 | `READ_ONLY` | `partial` | Bản vietsub |"
    )
    digest_path = notes_dir / "2026-12-17_playlist_mang-may-tinh_PL1234567890.md"
    digest_path.write_text(_make_playlist_digest(s3=s3), encoding="utf-8", newline="\n")

    res = vp.validate_playlist(digest_path, playlist_state_path=state_path, notes_dir=notes_dir)
    assert res["ok"] is True, res["errors"]
    assert res["errors"] == []
    assert res["metrics"] == {"row_count": 2, "total_videos": 2}
