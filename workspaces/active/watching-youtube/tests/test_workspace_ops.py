from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import time

import pytest

import run_state as rs
import video_common as vc
import workspace_ops as wo


def _make_workspace(tmp_path: Path) -> Path:
    ws = tmp_path / "ws"
    (ws / ".agents" / "skills" / "youtube-fetcher" / "scripts").mkdir(parents=True)
    (ws / "notes").mkdir(parents=True)
    (ws / "cache").mkdir(parents=True)
    return ws


def _valid_video_digest(
    video_id: str,
    *,
    status: str = "complete",
    verdict: str = "WATCH",
    transcript_source: str = "manual",
    duration: str = "00:10:00",
    image_rel: str | None = None,
) -> str:
    img_block = f"\n\n![Key frame]({image_rel})" if image_rel else ""
    return (
        "---\n"
        f'video_id: "{video_id}"\n'
        'title: "Test Digest Title"\n'
        'channel: "Test Channel"\n'
        f'url: "https://youtu.be/{video_id}"\n'
        f'duration: "{duration}"\n'
        'language: "en"\n'
        f'transcript_source: "{transcript_source}"\n'
        f'status: "{status}"\n'
        f'verdict: "{verdict}"\n'
        'generated_at: "2026-12-17"\n'
        "---\n\n"
        "## 1. Phán quyết nhanh (Đáng xem hay đọc thay?)\n\n"
        "Đáng xem đoạn demo kỹ thuật.\n\n"
        "## 2. Bản chất video trong 60 giây\n\n"
        "Video giải thích cơ chế vận hành cốt lõi.\n\n"
        "## 3. Insight & bài học cốt lõi\n\n"
        f"Ý chính có dẫn chứng [00:01:00](https://youtu.be/{video_id}?t=60).{img_block}\n\n"
        "## 4. Nội dung tổng hợp theo chương / mạch chính\n\n"
        "Tóm tắt mạch chính rõ ràng.\n\n"
        "## 5. Đoạn nên mở xem trực tiếp (nếu không xem hết)\n\n"
        f"Mở đoạn [00:02:00](https://youtu.be/{video_id}?t=120).\n\n"
        "## 6. Giới hạn & điểm chưa kiểm chứng\n\n"
        "Không có điểm mờ nghiêm trọng.\n\n"
        "## 7. Tài liệu & liên kết trích từ mô tả\n\n"
        "Không có liên kết bổ sung.\n"
    )


def _valid_playlist_digest(
    list_id: str,
    entries: list[dict[str, object]],
    *,
    status: str = "complete",
    total_videos: int | None = None,
    completed_videos: int | None = None,
    incomplete_videos: int | None = None,
    failed_videos: int | None = None,
) -> str:
    if total_videos is None:
        total_videos = len(entries)
    if completed_videos is None:
        completed_videos = sum(
            1 for e in entries if e.get("status") in {"complete", "partial", "skipped"}
        )
    if incomplete_videos is None:
        incomplete_videos = sum(
            1 for e in entries if e.get("status") in {"incomplete", "unavailable_no_id"}
        )
    if failed_videos is None:
        failed_videos = sum(1 for e in entries if e.get("status") == "failed")

    if total_videos == 0:
        sec3 = "Playlist trống hoặc không khả dụng vĩnh viễn.\n"
    else:
        rows = [
            "| STT | Video | Thời lượng | Phán quyết | Trạng thái | Ghi chú nhanh |",
            "| --- | --- | --- | --- | --- | --- |",
        ]
        for idx, entry in enumerate(entries, start=1):
            note_rel = entry.get("note_path")
            note_name = Path(str(note_rel)).name if note_rel else None
            title = str(entry.get("title") or f"Video {idx}")
            vid_cell = f"[{title}]({note_name})" if note_name else title
            verdict = str(entry.get("verdict") or "INCOMPLETE")
            est = str(entry.get("status") or "incomplete")
            rows.append(f"| {idx} | {vid_cell} | 00:05:00 | {verdict} | {est} | Tóm tắt |")
        sec3 = "\n".join(rows) + "\n"

    return (
        "---\n"
        f'list_id: "{list_id}"\n'
        'title: "Test Playlist Title"\n'
        'channel: "Test Channel"\n'
        f'url: "https://www.youtube.com/playlist?list={list_id}"\n'
        f'total_videos: "{total_videos}"\n'
        f'completed_videos: "{completed_videos}"\n'
        f'incomplete_videos: "{incomplete_videos}"\n'
        f'failed_videos: "{failed_videos}"\n'
        f'status: "{status}"\n'
        'generated_at: "2026-12-17"\n'
        "---\n\n"
        "## 1. Tổng quan & khuyến nghị xem playlist\n\n"
        "Tổng quan nội dung playlist.\n\n"
        "## 2. Bản đồ nội dung & mạch kiến thức chung\n\n"
        "Mạch kiến thức xuyên suốt.\n\n"
        "## 3. Danh sách video theo thứ tự & phán quyết\n\n"
        f"{sec3}\n"
        "## 4. Thứ tự ưu tiên xem đề xuất\n\n"
        "Xem theo thứ tự từ bài đầu.\n\n"
        "## 5. Điểm giao nhau, lặp lại & mâu thuẫn giữa các video\n\n"
        "Không có mâu thuẫn.\n\n"
        "## 6. Giới hạn, video lỗi & điểm chưa kiểm chứng\n\n"
        "Ghi nhận các giới hạn hiện có.\n"
    )


def _run_cli(
    ws: Path,
    argv: list[str],
    capsys: pytest.CaptureFixture[str],
) -> tuple[int, dict[str, object], str]:
    rc = wo.main(["--workspace-root", str(ws), *argv])
    captured = capsys.readouterr()
    payload = json.loads(captured.out) if captured.out.strip() else {}
    return rc, payload, captured.err


def _seed_video_draft(
    ws: Path,
    video_id: str,
    draft_text: str,
    *,
    task_id: str | None = None,
    stage: str = "staged",
    review_slice_size: int | None = None,
    chunk_count: int = 2,
) -> Path:
    vdir = ws / "cache" / video_id
    vdir.mkdir(parents=True, exist_ok=True)
    draft_path = vdir / "digest.draft.md"
    vc.atomic_write_text(draft_path, draft_text)
    if chunk_count > 0:
        cdir = vdir / "chunks"
        cdir.mkdir(parents=True, exist_ok=True)
        chunks_meta = []
        for idx in range(1, chunk_count + 1):
            cname = f"chunk_{idx:02d}.md"
            vc.atomic_write_text(cdir / cname, f"# Chunk {idx}\nContent.\n")
            chunks_meta.append({"index": idx, "file": cname})
        vc.atomic_write_json(
            cdir / "index.json",
            {"transcript_sha256": "abc123", "chunk_count": chunk_count, "chunks": chunks_meta},
        )
    state = {
        "schema_version": 2,
        "video_id": video_id,
        "task_id": task_id,
        "cleaned_for_task": task_id,
        "stage": stage,
        "updated_at": "2026-12-17T10:00:00+07:00",
        "refresh": False,
        "force_asr": False,
        "completed_visual_passes": [],
        "review_round": 0,
        "review_slice_size": review_slice_size,
        "last_review_path": None,
        "last_review_verdict": None,
        "last_review_draft_sha256": None,
        "last_validator_round": 0,
        "last_defect_signature": None,
        "stagnant_rounds": 0,
        "published_path": None,
        "verdict": None,
        "digest_status": None,
        "transcript_source": "manual",
        "error": None,
    }
    vc.atomic_write_json(vdir / "state.json", state)
    return draft_path


def _seed_verified_video(
    ws: Path,
    video_id: str,
    draft_text: str,
    *,
    transcript_chars: int = 1000,
    duration_seconds: float | None = 600.0,
    task_id: str | None = None,
    slice_size: int | None = None,
    chunk_count: int = 2,
    capsys: pytest.CaptureFixture[str] | None = None,
) -> Path:
    draft_path = _seed_video_draft(
        ws,
        video_id,
        draft_text,
        task_id=task_id,
        review_slice_size=slice_size,
        chunk_count=chunk_count,
    )
    rc = wo.main(
        [
            "--workspace-root",
            str(ws),
            "validate-video",
            f"--video-id={video_id}",
            "--round=1",
            f"--transcript-chars={transcript_chars}",
            *(
                [f"--duration-seconds={duration_seconds}"]
                if duration_seconds is not None
                else []
            ),
            *([f"--task-id={task_id}"] if task_id else []),
        ]
    )
    if capsys is not None:
        capsys.readouterr()
    assert rc == 0
    if chunk_count > 6:
        eff_size = slice_size or 5
        chunks_dir = ws / "cache" / video_id / "chunks"
        all_items = [
            f"cache/{video_id}/chunks/chunk_{i:02d}.md"
            for i in range(1, chunk_count + 1)
        ]
        total_slices = (len(all_items) + eff_size - 1) // eff_size
        for s_idx in range(1, total_slices + 1):
            batch = all_items[(s_idx - 1) * eff_size : s_idx * eff_size]
            rs.record_review_slice(
                ws,
                "video",
                video_id,
                s_idx,
                round_num=1,
                total_slices=total_slices,
                slice_size=eff_size,
                items=batch,
                defects=[],
                summary="Slice ok",
                task_id=task_id,
            )
        rs.record_review(
            ws,
            "video",
            video_id,
            "PASS",
            round_num=1,
            total_slices=total_slices,
            slice_size=eff_size,
            defects=[],
            summary="Verified",
            task_id=task_id,
        )
        assert chunks_dir.is_dir()
    else:
        rs.record_review(
            ws,
            "video",
            video_id,
            "PASS",
            round_num=1,
            total_slices=1,
            defects=[],
            summary="Verified",
            task_id=task_id,
        )
    return draft_path


# ── Backoff & Classifiers ────────────────────────────────────────────────────


def test_run_with_backoff_delays_and_no_retry() -> None:
    assert wo.BACKOFF_DELAYS == (5, 15, 45)
    sleeps: list[float] = []
    calls = 0

    def succeed_on_third() -> str:
        nonlocal calls
        calls += 1
        return "ok" if calls == 3 else "retry"

    res = wo.run_with_backoff(
        succeed_on_third,
        lambda out: out == "retry",
        sleep_fn=sleeps.append,
    )
    assert res == "ok"
    assert calls == 3
    assert sleeps == [5, 15]

    sleeps_exhaust: list[float] = []
    exhaust_calls = 0

    def always_retry() -> str:
        nonlocal exhaust_calls
        exhaust_calls += 1
        return "retry"

    res2 = wo.run_with_backoff(
        always_retry,
        lambda out: out == "retry",
        sleep_fn=sleeps_exhaust.append,
    )
    assert res2 == "retry"
    assert exhaust_calls == 4
    assert sleeps_exhaust == [5, 15, 45]

    sleeps_off: list[float] = []
    no_retry_calls = 0

    def once_only() -> str:
        nonlocal no_retry_calls
        no_retry_calls += 1
        return "retry"

    res3 = wo.run_with_backoff(
        once_only,
        lambda out: out == "retry",
        sleep_fn=sleeps_off.append,
        no_retry=True,
    )
    assert res3 == "retry"
    assert no_retry_calls == 1
    assert sleeps_off == []


@pytest.mark.parametrize(
    ("stderr", "expected"),
    [
        ("ERROR: HTTP Error 429: Too Many Requests", "transient"),
        ("ERROR: Read timed out", "transient"),
        ("ERROR: HTTP Error 503: Service Unavailable", "transient"),
        ("ERROR: RequestBlocked by YouTube", "blocked"),
        ("ERROR: IpBlocked: too many requests", "blocked"),
        ("ERROR: [youtube] xyz: Private video. Sign in if granted access", "persistent"),
        ("ERROR: [youtube] xyz: Video unavailable", "persistent"),
        ("ERROR: [youtube:tab] PL123: This playlist does not exist.", "persistent"),
        ("ERROR: [youtube] xyz: Sign in to confirm your age", "persistent"),
    ],
)
def test_classify_ytdlp_error(stderr: str, expected: str) -> None:
    assert wo.classify_ytdlp_error(stderr) == expected


@pytest.mark.parametrize(
    ("rc", "stdout", "stderr", "expected"),
    [
        (0, "Saved to cache/abc/raw_note.md", "", "ok"),
        (
            1,
            "",
            "Error: No captions match 'vi,en' or English. Available: none. Use --list, --lang CODE, or --lang auto.",
            "no_captions",
        ),
        (
            1,
            "",
            "Error: YouTube did not expose accessible captions for this video. Supply a caption file or try another video.",
            "no_captions",
        ),
        (
            1,
            "",
            "Error: YouTube returned empty captions. No file was saved.",
            "no_captions",
        ),
        (1, "", "TranscriptsDisabled: captions disabled", "no_captions"),
        (
            1,
            "",
            "Error: No captions match 'vi,en' or English. Available: es, fr. Use --list, --lang CODE, or --lang auto.",
            "no_matching_lang",
        ),
        (
            1,
            "",
            "Error: This video is unavailable or access-restricted. Check that it is publicly playable and exposes captions.",
            "persistent",
        ),
        (
            1,
            "",
            "Error: YouTube cannot translate this caption track to that language.",
            "persistent",
        ),
        (1, "", "AgeRestricted: sign in required", "persistent"),
        (1, "", "VideoUnavailable: deleted", "persistent"),
        (
            1,
            "",
            "Error: YouTube request timed out. Check your connection or choose a longer --timeout; no file was saved.",
            "transient",
        ),
        (
            1,
            "",
            "Error: YouTube network request failed. Check connectivity and your network configuration; no file was saved.",
            "transient",
        ),
        (
            1,
            "",
            "Error: Caption retrieval failed (ProtocolError). Check the video and installed youtube-transcript-api version; no file was saved.",
            "transient",
        ),
        (
            1,
            "",
            "Error: YouTube blocked requests from this network. Stop retrying; try later from a permitted local network. No file was saved.",
            "blocked",
        ),
        (1, "", "RequestBlocked from IP", "blocked"),
        (1, "", "IpBlocked from IP", "blocked"),
        (2, "", "Missing Required Dependencies", "blocked"),
    ],
)
def test_classify_fetch_transcript(
    rc: int, stdout: str, stderr: str, expected: str
) -> None:
    assert wo.classify_fetch_transcript(rc, stdout, stderr) == expected


def test_classify_fetch_visuals_p3_rules() -> None:
    boilerplate = "Remote site refused anonymous access (login, bot check, or rate limit)."

    # Exit 0 partial coverage preserves blocker
    partial_manifest = json.dumps(
        {
            "status": "partial_visual_coverage",
            "blocker": {"category": "timeout", "summary": "Partial timeout", "details": "3s"},
        }
    )
    cls0, retry0, blk0 = wo.classify_fetch_visuals(0, f"Warning: note\n{partial_manifest}", "")
    assert (cls0, retry0) == ("ok", False)
    assert blk0 is not None and blk0["category"] == "timeout"

    # Exit 2 missing deps vs invalid args
    assert wo.classify_fetch_visuals(
        2, "", "Missing Required Dependencies\n  ffmpeg\n  Install: brew install ffmpeg"
    )[:2] == ("missing_deps", False)
    assert wo.classify_fetch_visuals(2, "", "Error: --max-frames must be between 1 and 60.")[
        :2
    ] == ("invalid_args", False)

    # Exit 3 duplicate skipped
    assert wo.classify_fetch_visuals(3, "", "Existing visual capture preserved")[:2] == (
        "duplicate_skipped",
        False,
    )

    # Exit 4: transient 429/403/rate limit retries ONLY without persistent markers
    ok_retry_json = json.dumps(
        {
            "status": "transcript_only",
            "blocker": {
                "category": "access_blocked",
                "summary": boilerplate,
                "details": f"{boilerplate} (ERROR: HTTP Error 429: Too Many Requests)",
            },
        }
    )
    assert wo.classify_fetch_visuals(4, ok_retry_json, "")[:2] == ("access_blocked", True)

    # Exit 4: summary contains 'rate limit', but details only has empty tail -> 0 retries
    empty_tail_json = json.dumps(
        {
            "status": "transcript_only",
            "blocker": {
                "category": "access_blocked",
                "summary": boilerplate,
                "details": boilerplate,
            },
        }
    )
    assert wo.classify_fetch_visuals(4, empty_tail_json, "")[:2] == ("access_blocked", False)

    # Exit 4: persistent markers (even if 403/rate limit also appears) -> 0 retries
    persistent_tails = [
        f"{boilerplate} (ERROR: HTTP Error 401: Unauthorized)",
        f"{boilerplate} (ERROR: Sign in to confirm your age)",
        f"{boilerplate} (ERROR: Join this channel to get access to members-only content)",
        f"{boilerplate} (ERROR: Sign in to confirm you're not a bot)",
        f"{boilerplate} (ERROR: This content isn\u2019t available)",
        f"{boilerplate} (ERROR: HTTP Error 403: login required)",
        f"{boilerplate} (ERROR: Private video)",
    ]
    for details in persistent_tails:
        payload = json.dumps(
            {
                "status": "transcript_only",
                "blocker": {"category": "access_blocked", "summary": boilerplate, "details": details},
            }
        )
        assert wo.classify_fetch_visuals(4, payload, "")[:2] == (
            "access_blocked",
            False,
        ), f"Expected 0 retries for {details!r}"

    # Exit 1: retry on timeout / network_or_transport, not audio_only / format_unavailable
    for cat, expected_retry in [
        ("timeout", True),
        ("network_or_transport", True),
        ("audio_only", False),
        ("format_unavailable", False),
    ]:
        payload = json.dumps(
            {
                "status": "transcript_only",
                "blocker": {"category": cat, "summary": "s", "details": "d"},
            }
        )
        assert wo.classify_fetch_visuals(1, payload, "")[:2] == (cat, expected_retry)


# ── probe-video ──────────────────────────────────────────────────────────────


def test_probe_video_leading_dash_isolated_env_and_atomic_write(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    ws = _make_workspace(tmp_path)
    vid = "-abcDEF1234"
    recorded: dict[str, object] = {}

    def fake_run(cmd: list[str], **kwargs: object) -> subprocess.CompletedProcess[str]:
        recorded["cmd"] = cmd
        recorded["env"] = kwargs.get("env")
        recorded["cwd"] = kwargs.get("cwd")
        payload = json.dumps({"id": vid, "title": "Dash Video", "channel": "Ch", "duration": 95})
        return subprocess.CompletedProcess(
            cmd, 0, stdout=f"WARNING: [youtube] notice\n{payload}\n", stderr=""
        )

    monkeypatch.setattr(subprocess, "run", fake_run)
    rc, out, _ = _run_cli(ws, ["probe-video", f"--video-id={vid}"], capsys)

    assert rc == 0
    assert out["status"] == "ok"
    assert out["video_id"] == vid

    cmd = recorded["cmd"]
    assert isinstance(cmd, list)
    assert "--ignore-config" in cmd
    assert "--cache-dir" in cmd
    assert str((ws / "cache" / "yt-dlp").resolve()) in [str(Path(x).resolve()) if "yt-dlp" in str(x) else x for x in cmd]
    assert "--dump-single-json" in cmd
    assert "--skip-download" in cmd
    assert "--no-playlist" in cmd
    assert cmd[-2:] == ["--", f"https://youtu.be/{vid}"]

    env = recorded["env"]
    assert isinstance(env, dict)
    assert env["DENO_DIR"] == str((ws / "cache" / "deno").resolve())
    assert env["XDG_CACHE_HOME"] == str((ws / "cache" / "xdg").resolve())
    assert env["HF_HOME"] == str((ws / "cache" / "hf").resolve())
    assert env["PYTHONDONTWRITEBYTECODE"] == "1"
    assert recorded["cwd"] == str(ws.resolve())

    meta = json.loads((ws / "cache" / vid / "metadata.json").read_text(encoding="utf-8"))
    assert meta["id"] == vid
    assert meta["title"] == "Dash Video"


def test_probe_video_retries_and_no_retry_classes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    ws = _make_workspace(tmp_path)
    vid = "fQbBPa0ADvs"
    sleeps: list[float] = []
    monkeypatch.setattr(time, "sleep", sleeps.append)

    attempts = 0

    def flaky_run(cmd: list[str], **kwargs: object) -> subprocess.CompletedProcess[str]:
        nonlocal attempts
        attempts += 1
        if attempts < 3:
            return subprocess.CompletedProcess(cmd, 1, stdout="", stderr="ERROR: HTTP Error 429: Too Many Requests")
        return subprocess.CompletedProcess(
            cmd, 0, stdout=json.dumps({"id": vid, "title": "OK"}), stderr=""
        )

    monkeypatch.setattr(subprocess, "run", flaky_run)
    rc, out, _ = _run_cli(ws, ["probe-video", f"--video-id={vid}"], capsys)
    assert rc == 0
    assert attempts == 3
    assert sleeps == [5, 15]

    # --no-retry prevents retry on transient
    sleeps.clear()
    attempts = 0

    def always_transient(cmd: list[str], **kwargs: object) -> subprocess.CompletedProcess[str]:
        nonlocal attempts
        attempts += 1
        return subprocess.CompletedProcess(cmd, 1, stdout="", stderr="ERROR: Read timed out")

    monkeypatch.setattr(subprocess, "run", always_transient)
    rc2, out2, _ = _run_cli(ws, ["probe-video", f"--video-id={vid}", "--no-retry"], capsys)
    assert rc2 == 1
    assert out2["classification"] == "transient"
    assert attempts == 1
    assert sleeps == []

    # blocked & persistent do 0 retries even without --no-retry
    for stderr, expected_cls in [
        ("ERROR: IpBlocked: blocked", "blocked"),
        ("ERROR: [youtube] fQbBPa0ADvs: Private video", "persistent"),
    ]:
        sleeps.clear()
        attempts = 0

        def non_retry_run(
            cmd: list[str], _err: str = stderr, **kwargs: object
        ) -> subprocess.CompletedProcess[str]:
            nonlocal attempts
            attempts += 1
            return subprocess.CompletedProcess(cmd, 1, stdout="", stderr=_err)

        monkeypatch.setattr(subprocess, "run", non_retry_run)
        rc3, out3, _ = _run_cli(ws, ["probe-video", f"--video-id={vid}"], capsys)
        assert rc3 == 1
        assert out3["classification"] == expected_cls
        assert attempts == 1
        assert sleeps == []


# ── expand-playlist ──────────────────────────────────────────────────────────


def test_expand_playlist_rejects_mix_and_normalizes_entries(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    ws = _make_workspace(tmp_path)

    for bad_flag in [
        "--list-id=RDMM1234567890",
        "--list-id=LL",
        "--url=https://www.youtube.com/playlist?list=WL",
    ]:
        rc_bad, _, _ = _run_cli(ws, ["expand-playlist", bad_flag], capsys)
        assert rc_bad == 2

    list_id = "PL1234567890abcdef"
    recorded_cmd: list[str] = []

    def fake_playlist_run(cmd: list[str], **kwargs: object) -> subprocess.CompletedProcess[str]:
        recorded_cmd[:] = cmd
        payload = {
            "id": list_id,
            "title": "My Course",
            "channel": "Instructor",
            "entries": [
                {"id": "fQbBPa0ADvs", "title": "Lesson 1", "live_status": "not_live"},
                {"id": "priv1234567", "title": "[Private video]"},
                {"id": None, "title": "[Deleted video]"},
                {"id": "live1234567", "title": "Live Stream", "is_live": True, "live_status": "is_live"},
            ],
        }
        return subprocess.CompletedProcess(cmd, 0, stdout=json.dumps(payload), stderr="")

    monkeypatch.setattr(subprocess, "run", fake_playlist_run)
    rc, out, _ = _run_cli(ws, ["expand-playlist", f"--list-id={list_id}"], capsys)

    assert rc == 0
    assert out["entry_count"] == 4
    assert "--flat-playlist" in recorded_cmd
    assert "--yes-playlist" in recorded_cmd
    assert recorded_cmd[-2:] == ["--", f"https://www.youtube.com/playlist?list={list_id}"]

    manifest = json.loads(
        (ws / "cache" / "playlists" / list_id / "manifest.json").read_text(encoding="utf-8")
    )
    assert manifest["list_id"] == list_id
    assert manifest["entry_count"] == 4
    entries = manifest["entries"]
    assert entries[0] == {
        "index": 1,
        "video_id": "fQbBPa0ADvs",
        "title": "Lesson 1",
        "url": "https://youtu.be/fQbBPa0ADvs",
        "is_unavailable": False,
        "unavailable_reason": None,
        "is_live": False,
        "live_status": "not_live",
    }
    assert entries[1]["video_id"] == "priv1234567"
    assert entries[1]["is_unavailable"] is True
    assert entries[2]["video_id"] is None
    assert entries[2]["is_unavailable"] is True
    assert entries[3]["is_live"] is True
    assert entries[3]["live_status"] == "is_live"


def test_expand_playlist_retries_and_blocks(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    ws = _make_workspace(tmp_path)
    list_id = "PL1234567890abcdef"
    sleeps: list[float] = []
    monkeypatch.setattr(time, "sleep", sleeps.append)

    calls = 0

    def transient_then_fail(cmd: list[str], **kwargs: object) -> subprocess.CompletedProcess[str]:
        nonlocal calls
        calls += 1
        return subprocess.CompletedProcess(cmd, 1, stdout="", stderr="ERROR: Connection reset by peer")

    monkeypatch.setattr(subprocess, "run", transient_then_fail)
    rc, out, _ = _run_cli(ws, ["expand-playlist", f"--list-id={list_id}"], capsys)
    assert rc == 1
    assert out["classification"] == "transient"
    assert calls == 4
    assert sleeps == [5, 15, 45]

    for err, expected_cls in [
        ("ERROR: This playlist is private.", "persistent"),
        ("ERROR: RequestBlocked", "blocked"),
    ]:
        sleeps.clear()
        calls = 0

        def non_retry(cmd: list[str], _e: str = err, **kwargs: object) -> subprocess.CompletedProcess[str]:
            nonlocal calls
            calls += 1
            return subprocess.CompletedProcess(cmd, 1, stdout="", stderr=_e)

        monkeypatch.setattr(subprocess, "run", non_retry)
        rc2, out2, _ = _run_cli(ws, ["expand-playlist", f"--list-id={list_id}"], capsys)
        assert rc2 == 1
        assert out2["classification"] == expected_cls
        assert calls == 1
        assert sleeps == []


# ── fetch-transcript ─────────────────────────────────────────────────────────


def test_fetch_transcript_all_six_classes_and_retries(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    ws = _make_workspace(tmp_path)
    vid = "fQbBPa0ADvs"
    sleeps: list[float] = []
    monkeypatch.setattr(time, "sleep", sleeps.append)

    # Success case checks exact arguments
    seen_cmds: list[list[str]] = []

    def ok_run(cmd: list[str], **kwargs: object) -> subprocess.CompletedProcess[str]:
        seen_cmds.append(cmd)
        return subprocess.CompletedProcess(cmd, 0, stdout="Saved", stderr="")

    monkeypatch.setattr(subprocess, "run", ok_run)
    rc, out, _ = _run_cli(ws, ["fetch-transcript", f"--video-id={vid}", "--lang=vi,en"], capsys)
    assert rc == 0
    assert out["classification"] == "ok"
    assert "--lang" in seen_cmds[0] and "vi,en" in seen_cmds[0]
    assert "--force" in seen_cmds[0]
    assert seen_cmds[0][-2:] == ["--", f"https://youtu.be/{vid}"]

    # 0-retry classes
    for sub_rc, stderr, expected_cls in [
        (1, "Error: No captions match 'vi,en' or English. Available: none. Use --list.", "no_captions"),
        (1, "Error: YouTube returned empty captions. No file was saved.", "no_captions"),
        (1, "Error: No captions match 'vi,en' or English. Available: fr. Use --list.", "no_matching_lang"),
        (1, "Error: This video is unavailable or access-restricted.", "persistent"),
        (1, "Error: YouTube blocked requests from this network. Stop retrying.", "blocked"),
        (2, "Missing Required Dependencies", "blocked"),
    ]:
        sleeps.clear()
        calls = 0

        def fail_once(
            cmd: list[str], _rc: int = sub_rc, _err: str = stderr, **kwargs: object
        ) -> subprocess.CompletedProcess[str]:
            nonlocal calls
            calls += 1
            return subprocess.CompletedProcess(cmd, _rc, stdout="", stderr=_err)

        monkeypatch.setattr(subprocess, "run", fail_once)
        rc_fail, out_fail, _ = _run_cli(ws, ["fetch-transcript", f"--video-id={vid}"], capsys)
        assert rc_fail == 1
        assert out_fail["classification"] == expected_cls
        assert calls == 1
        assert sleeps == []

    # Transient retries (5, 15, 45)
    sleeps.clear()
    t_calls = 0

    def transient_run(cmd: list[str], **kwargs: object) -> subprocess.CompletedProcess[str]:
        nonlocal t_calls
        t_calls += 1
        return subprocess.CompletedProcess(
            cmd,
            1,
            stdout="",
            stderr="Error: Caption retrieval failed (CustomError). Check the video.",
        )

    monkeypatch.setattr(subprocess, "run", transient_run)
    rc_tr, out_tr, _ = _run_cli(ws, ["fetch-transcript", f"--video-id={vid}"], capsys)
    assert rc_tr == 1
    assert out_tr["classification"] == "transient"
    assert t_calls == 4
    assert sleeps == [5, 15, 45]


# ── check-visual-deps & fetch-visuals & sleep ────────────────────────────────


def test_check_visual_deps_normalizes_exit_2_to_1(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    ws = _make_workspace(tmp_path)

    monkeypatch.setattr(
        subprocess,
        "run",
        lambda cmd, **kwargs: subprocess.CompletedProcess(cmd, 0, stdout="All tools ok", stderr=""),
    )
    rc0, out0, _ = _run_cli(ws, ["check-visual-deps"], capsys)
    assert rc0 == 0
    assert out0["available"] is True

    monkeypatch.setattr(
        subprocess,
        "run",
        lambda cmd, **kwargs: subprocess.CompletedProcess(
            cmd, 2, stdout="", stderr="Missing Required Dependencies: ffmpeg"
        ),
    )
    rc1, out1, _ = _run_cli(ws, ["check-visual-deps"], capsys)
    assert rc1 == 1
    assert out1["available"] is False


def test_fetch_visuals_at_parsing_max_frames_force_and_p3_retries(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    ws = _make_workspace(tmp_path)
    vid = "fQbBPa0ADvs"
    sleeps: list[float] = []
    monkeypatch.setattr(time, "sleep", sleeps.append)

    # Deduplicates 01:00,60,60.0,1m0s to 1 timestamp -> does not fail, passes 60.0
    captured_cmds: list[list[str]] = []

    def ok_visuals(cmd: list[str], **kwargs: object) -> subprocess.CompletedProcess[str]:
        captured_cmds.append(cmd)
        return subprocess.CompletedProcess(
            cmd,
            0,
            stdout=json.dumps(
                {
                    "status": "partial_visual_coverage",
                    "blocker": {"category": "timeout", "summary": "Partial", "details": "t"},
                }
            ),
            stderr="",
        )

    monkeypatch.setattr(subprocess, "run", ok_visuals)
    rc, out, _ = _run_cli(
        ws,
        ["fetch-visuals", f"--video-id={vid}", "--pass=1", "--at=01:00,60,60.0,1m0s"],
        capsys,
    )
    assert rc == 0
    assert out["status"] == "partial_visual_coverage"
    assert out["blocker"]["category"] == "timeout"
    assert "--max-frames" not in captured_cmds[0]

    # Invalid --at values rejected with exit 2
    for bad_at in ["-5", "nan", "inf", "1:60", "1:02:60", "bad", ""]:
        rc_bad, _, _ = _run_cli(
            ws, ["fetch-visuals", f"--video-id={vid}", "--pass=1", f"--at={bad_at}"], capsys
        )
        assert rc_bad == 2

    # 18 unique timestamps auto-sets --max-frames 18
    captured_cmds.clear()
    ts_18 = ",".join(str(i * 10) for i in range(1, 19))
    rc18, _, _ = _run_cli(
        ws, ["fetch-visuals", f"--video-id={vid}", "--pass=1", f"--at={ts_18}"], capsys
    )
    assert rc18 == 0
    idx_mf = captured_cmds[0].index("--max-frames")
    assert captured_cmds[0][idx_mf + 1] == "18"

    # 61 unique timestamps rejected with exit 2
    ts_61 = ",".join(str(i * 5) for i in range(1, 62))
    rc61, _, _ = _run_cli(
        ws, ["fetch-visuals", f"--video-id={vid}", "--pass=1", f"--at={ts_61}"], capsys
    )
    assert rc61 == 2

    # Completed pass protection without --force; --force deletes ONLY pass_01
    p1 = ws / "cache" / vid / "visuals" / "pass_01"
    p2 = ws / "cache" / vid / "visuals" / "pass_02"
    p1.mkdir(parents=True, exist_ok=True)
    p2.mkdir(parents=True, exist_ok=True)
    vc.atomic_write_json(p1 / "manifest.json", {"status": "visual_evidence_available"})
    vc.atomic_write_text(p1 / "stale.jpg", "old")
    vc.atomic_write_json(p2 / "manifest.json", {"status": "visual_evidence_available"})

    called_when_dup = False

    def fail_if_called(cmd: list[str], **kwargs: object) -> subprocess.CompletedProcess[str]:
        nonlocal called_when_dup
        called_when_dup = True
        return subprocess.CompletedProcess(cmd, 0, stdout="{}", stderr="")

    monkeypatch.setattr(subprocess, "run", fail_if_called)
    rc_dup, out_dup, _ = _run_cli(
        ws, ["fetch-visuals", f"--video-id={vid}", "--pass=1", "--overview"], capsys
    )
    assert rc_dup == 3
    assert out_dup["classification"] == "duplicate_skipped"
    assert called_when_dup is False

    monkeypatch.setattr(subprocess, "run", ok_visuals)
    rc_force, _, _ = _run_cli(
        ws, ["fetch-visuals", f"--video-id={vid}", "--pass=1", "--overview", "--force"], capsys
    )
    assert rc_force == 0
    assert not (p1 / "stale.jpg").exists()
    assert (p2 / "manifest.json").exists()

    # Exit 4 P3 retry vs non-retry on pass_03
    boilerplate = "Remote site refused anonymous access (login, bot check, or rate limit)."
    sleeps.clear()
    calls_4 = 0

    def exit4_rate_limit(cmd: list[str], **kwargs: object) -> subprocess.CompletedProcess[str]:
        nonlocal calls_4
        calls_4 += 1
        return subprocess.CompletedProcess(
            cmd,
            4,
            stdout=json.dumps(
                {
                    "status": "transcript_only",
                    "blocker": {
                        "category": "access_blocked",
                        "summary": boilerplate,
                        "details": f"{boilerplate} (ERROR: HTTP Error 403)",
                    },
                }
            ),
            stderr="",
        )

    monkeypatch.setattr(subprocess, "run", exit4_rate_limit)
    rc4, out4, _ = _run_cli(
        ws, ["fetch-visuals", f"--video-id={vid}", "--pass=3", "--overview"], capsys
    )
    assert rc4 == 4
    assert out4["classification"] == "access_blocked"
    assert calls_4 == 4
    assert sleeps == [5, 15, 45]

    sleeps.clear()
    calls_4_persist = 0

    def exit4_persistent(cmd: list[str], **kwargs: object) -> subprocess.CompletedProcess[str]:
        nonlocal calls_4_persist
        calls_4_persist += 1
        return subprocess.CompletedProcess(
            cmd,
            4,
            stdout=json.dumps(
                {
                    "status": "transcript_only",
                    "blocker": {
                        "category": "access_blocked",
                        "summary": boilerplate,
                        "details": f"{boilerplate} (ERROR: Sign in to confirm you\u2019re not a bot)",
                    },
                }
            ),
            stderr="",
        )

    monkeypatch.setattr(subprocess, "run", exit4_persistent)
    rc4p, _, _ = _run_cli(
        ws, ["fetch-visuals", f"--video-id={vid}", "--pass=3", "--overview"], capsys
    )
    assert rc4p == 4
    assert calls_4_persist == 1
    assert sleeps == []

    # Exit 1 timeout retries vs audio_only no retry
    sleeps.clear()
    calls_1_timeout = 0

    def exit1_timeout(cmd: list[str], **kwargs: object) -> subprocess.CompletedProcess[str]:
        nonlocal calls_1_timeout
        calls_1_timeout += 1
        return subprocess.CompletedProcess(
            cmd,
            1,
            stdout=json.dumps(
                {
                    "status": "transcript_only",
                    "blocker": {"category": "timeout", "summary": "Timed out", "details": ""},
                }
            ),
            stderr="",
        )

    monkeypatch.setattr(subprocess, "run", exit1_timeout)
    rc1t, out1t, _ = _run_cli(
        ws, ["fetch-visuals", f"--video-id={vid}", "--pass=3", "--overview"], capsys
    )
    assert rc1t == 1
    assert out1t["classification"] == "timeout"
    assert calls_1_timeout == 4
    assert sleeps == [5, 15, 45]

    sleeps.clear()
    calls_1_audio = 0

    def exit1_audio(cmd: list[str], **kwargs: object) -> subprocess.CompletedProcess[str]:
        nonlocal calls_1_audio
        calls_1_audio += 1
        return subprocess.CompletedProcess(
            cmd,
            1,
            stdout=json.dumps(
                {
                    "status": "transcript_only",
                    "blocker": {"category": "audio_only", "summary": "No video", "details": ""},
                }
            ),
            stderr="",
        )

    monkeypatch.setattr(subprocess, "run", exit1_audio)
    rc1a, out1a, _ = _run_cli(
        ws, ["fetch-visuals", f"--video-id={vid}", "--pass=3", "--overview"], capsys
    )
    assert rc1a == 1
    assert out1a["classification"] == "audio_only"
    assert calls_1_audio == 1
    assert sleeps == []


def test_sleep_subcommand_bounds(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    ws = _make_workspace(tmp_path)
    sleeps: list[float] = []
    monkeypatch.setattr(time, "sleep", sleeps.append)

    rc1, _, _ = _run_cli(ws, ["sleep", "--seconds=1"], capsys)
    rc60, _, _ = _run_cli(ws, ["sleep", "--seconds=60"], capsys)
    assert rc1 == 0 and rc60 == 0
    assert sleeps == [1.0, 60.0]

    for bad in ["0", "-1", "61", "nan", "inf"]:
        rc_bad, _, _ = _run_cli(ws, ["sleep", f"--seconds={bad}"], capsys)
        assert rc_bad == 2


# ── stage-frame, clear-staged-assets & clean-video ───────────────────────────


def test_stage_frame_and_clear_staged_assets(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    ws = _make_workspace(tmp_path)
    vid = "-abcDEF1234"
    vis_dir = ws / "cache" / vid / "visuals" / "pass_01"
    vis_dir.mkdir(parents=True)
    src_img = vis_dir / "frame_01.jpg"
    src_img.write_bytes(b"\xff\xd8\xff\xe0JPEGDATA")

    outside = ws / "cache" / vid / "raw_note.md"
    vc.atomic_write_text(outside, "secret")

    # Traversal and bad name rejections
    for bad_args in [
        [f"--src={outside}", "--name=f1.jpg"],
        [f"--src=cache/{vid}/visuals/../../{vid}/raw_note.md", "--name=f1.jpg"],
        [f"--src={src_img}", "--name=../evil.jpg"],
        [f"--src={src_img}", "--name=sub/evil.jpg"],
        [f"--src={src_img}", "--name=sub\\evil.jpg"],
        [f"--src={src_img}", "--name=."],
        [f"--src={src_img}", "--name="],
    ]:
        assert _run_cli(ws, ["stage-frame", f"--video-id={vid}", *bad_args], capsys)[0] == 2

    # Missing file inside visuals returns exit 1
    assert (
        _run_cli(
            ws,
            [
                "stage-frame",
                f"--video-id={vid}",
                f"--src=cache/{vid}/visuals/pass_01/missing.jpg",
                "--name=missing.jpg",
            ],
            capsys,
        )[0]
        == 1
    )

    rc, out, _ = _run_cli(
        ws,
        ["stage-frame", f"--video-id={vid}", f"--src={src_img}", "--name=frame_01.jpg"],
        capsys,
    )
    assert rc == 0
    staged_file = ws / "cache" / vid / "staged_assets" / vid / "frame_01.jpg"
    assert staged_file.read_bytes() == b"\xff\xd8\xff\xe0JPEGDATA"
    assert out["staged_path"] == f"cache/{vid}/staged_assets/{vid}/frame_01.jpg"

    rc_clr, _, _ = _run_cli(ws, ["clear-staged-assets", f"--video-id={vid}"], capsys)
    assert rc_clr == 0
    assert not staged_file.exists()


def test_clean_video_reserved_dirs_refresh_vs_retranscribe(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    ws = _make_workspace(tmp_path)

    for bad_id in ["hf", "tasks", "playlists", "tmp", "uv", "deno", "short", "../escape"]:
        rc_bad, _, _ = _run_cli(
            ws, ["clean-video", f"--video-id={bad_id}", "--mode=refresh"], capsys
        )
        assert rc_bad == 2

    vid = "-abcDEF1234"
    vdir = ws / "cache" / vid
    for d in ["reviews", "chunks", "chunk_notes", "visuals", "staged_assets"]:
        (vdir / d).mkdir(parents=True, exist_ok=True)
        (vdir / d / "dummy.txt").write_text("x", encoding="utf-8")
    stale_files = [
        "raw_note.md",
        "metadata.json",
        "visual_notes.md",
        "digest.draft.md",
        "digest.incomplete.md",
        "digest.failed.md",
        "error.json",
        "asr_manifest.json",
        "asr_progress.json",
        "transcript_asr.md",
    ]
    for fn in stale_files:
        (vdir / fn).write_text("stale", encoding="utf-8")
    (vdir / "transcript_asr.json").write_text('{"segments": []}', encoding="utf-8")
    (vdir / "audio.m4a").write_bytes(b"AUDIO")

    rc_ref, _, _ = _run_cli(
        ws,
        ["clean-video", f"--video-id={vid}", "--mode=refresh", "--task-id=TASK-2026-12-17-001"],
        capsys,
    )
    assert rc_ref == 0
    assert (vdir / "transcript_asr.json").exists()
    assert (vdir / "audio.m4a").exists()
    for d in ["reviews", "chunks", "chunk_notes", "visuals", "staged_assets"]:
        assert not (vdir / d).exists()
    for fn in stale_files:
        assert not (vdir / fn).exists()

    state = json.loads((vdir / "state.json").read_text(encoding="utf-8"))
    assert state["schema_version"] == 2
    assert state["stage"] == "init"
    assert state["task_id"] == "TASK-2026-12-17-001"
    assert state["cleaned_for_task"] == "TASK-2026-12-17-001"
    assert state["refresh"] is True
    assert state["force_asr"] is False
    assert state["review_round"] == 0
    assert state["review_slice_size"] is None
    assert state["last_validator_round"] == 0

    rc_ret, _, _ = _run_cli(
        ws,
        ["clean-video", f"--video-id={vid}", "--mode=retranscribe", "--task-id=TASK-2026-12-17-002"],
        capsys,
    )
    assert rc_ret == 0
    assert not (vdir / "transcript_asr.json").exists()
    assert not (vdir / "audio.m4a").exists()
    state2 = json.loads((vdir / "state.json").read_text(encoding="utf-8"))
    assert state2["refresh"] is False
    assert state2["force_asr"] is True
    assert state2["cleaned_for_task"] == "TASK-2026-12-17-002"


# ── validate-video, validate-playlist, publish-video & publish-playlist ──────


def test_validate_video_and_playlist_promote_only_on_exit_0(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    ws = _make_workspace(tmp_path)
    vid = "fQbBPa0ADvs"
    list_id = "PL1234567890abcdef"
    _, task = rs.init_task(ws, [f"https://www.youtube.com/playlist?list={list_id}"])
    task_id = str(task["task_id"])

    # Invalid video draft leaves stage unchanged
    _seed_video_draft(ws, vid, "broken draft\n", task_id=task_id, stage="staged")
    rc_bad, _, _ = _run_cli(
        ws,
        ["validate-video", f"--video-id={vid}", "--round=1", "--transcript-chars=500", f"--task-id={task_id}"],
        capsys,
    )
    assert rc_bad == 1
    assert json.loads((ws / "cache" / vid / "state.json").read_text(encoding="utf-8"))["stage"] == "staged"
    val_rec = json.loads((ws / "cache" / vid / "reviews" / "validator_round_01.json").read_text(encoding="utf-8"))
    assert val_rec["ok"] is False

    # Valid video draft promotes stage to validated and updates task dossier
    vc.atomic_write_text(ws / "cache" / vid / "digest.draft.md", _valid_video_digest(vid))
    rc_ok, out_ok, _ = _run_cli(
        ws,
        [
            "validate-video",
            f"--video-id={vid}",
            "--round=1",
            "--transcript-chars=500",
            "--duration-seconds=600",
            f"--task-id={task_id}",
        ],
        capsys,
    )
    assert rc_ok == 0
    assert out_ok["ok"] is True
    st = json.loads((ws / "cache" / vid / "state.json").read_text(encoding="utf-8"))
    assert st["stage"] == "validated"
    assert st["last_validator_round"] == 1

    # validate-playlist MUST pass notes_dir & playlist_state_path: missing child note fails!
    pl_dir = ws / "cache" / "playlists" / list_id
    pl_dir.mkdir(parents=True, exist_ok=True)
    child_note_rel = f"notes/2026-12-17_child_{vid}.md"
    entries = [
        {
            "index": 1,
            "video_id": vid,
            "title": "Child Video",
            "url": f"https://youtu.be/{vid}",
            "status": "complete",
            "verdict": "WATCH",
            "note_path": child_note_rel,
            "error": None,
            "refresh_blocked": False,
        }
    ]
    vc.atomic_write_json(
        pl_dir / "state.json",
        {
            "schema_version": 2,
            "list_id": list_id,
            "task_id": task_id,
            "expanded_for_task": task_id,
            "title": "Test Playlist Title",
            "channel": "Test Channel",
            "url": f"https://www.youtube.com/playlist?list={list_id}",
            "stage": "staged",
            "updated_at": "2026-12-17T10:00:00+07:00",
            "entries": entries,
            "entries_changed": False,
            "review_round": 0,
            "review_slice_size": None,
            "last_validator_round": 0,
            "last_review_path": None,
            "last_review_verdict": None,
            "last_review_draft_sha256": None,
            "last_defect_signature": None,
            "stagnant_rounds": 0,
            "published_path": None,
        },
    )
    vc.atomic_write_text(
        pl_dir / "playlist_digest.draft.md",
        _valid_playlist_digest(list_id, entries),
    )

    rc_pl_bad, out_pl_bad, _ = _run_cli(
        ws, ["validate-playlist", f"--list-id={list_id}", "--round=1", f"--task-id={task_id}"], capsys
    )
    assert rc_pl_bad == 1
    assert any(e["code"] == "MISSING_CHILD_NOTE" for e in out_pl_bad["errors"])
    assert json.loads((pl_dir / "state.json").read_text(encoding="utf-8"))["stage"] == "staged"

    # Once child note exists, validate-playlist succeeds and promotes to validated
    vc.atomic_write_text(ws / child_note_rel, _valid_video_digest(vid))
    rc_pl_ok, _, _ = _run_cli(
        ws, ["validate-playlist", f"--list-id={list_id}", "--round=1", f"--task-id={task_id}"], capsys
    )
    assert rc_pl_ok == 0
    assert json.loads((pl_dir / "state.json").read_text(encoding="utf-8"))["stage"] == "validated"


def test_publish_video_hard_gate_rejections(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    ws = _make_workspace(tmp_path)
    vid = "fQbBPa0ADvs"

    # 1. Missing draft
    assert _run_cli(
        ws, ["publish-video", f"--video-id={vid}", "--transcript-chars=500"], capsys
    )[0] == 1

    # 2. Validator fail
    _seed_video_draft(ws, vid, "broken\n")
    assert _run_cli(
        ws, ["publish-video", f"--video-id={vid}", "--transcript-chars=500"], capsys
    )[0] == 1

    # 3. Missing review (only validated)
    vc.atomic_write_text(ws / "cache" / vid / "digest.draft.md", _valid_video_digest(vid))
    assert _run_cli(
        ws, ["validate-video", f"--video-id={vid}", "--round=1", "--transcript-chars=500"], capsys
    )[0] == 0
    assert _run_cli(
        ws, ["publish-video", f"--video-id={vid}", "--transcript-chars=500"], capsys
    )[0] == 1

    # 4. FAIL review
    rs.record_review(
        ws,
        "video",
        vid,
        "FAIL",
        round_num=1,
        total_slices=1,
        defects=[{"id": "D1", "category": "factual", "severity": "major", "location": "S3", "claim": "x", "evidence": "y", "fix_hint": "z"}],
        summary="fail",
    )
    assert _run_cli(
        ws, ["publish-video", f"--video-id={vid}", "--transcript-chars=500"], capsys
    )[0] == 1

    # 5. Tampered PASS review checks: validator_ok != True, non-empty defects, stale draft_sha256
    _seed_verified_video(
        ws,
        vid,
        _valid_video_digest(vid),
        transcript_chars=500,
        duration_seconds=600,
        capsys=capsys,
    )
    rev_path = ws / "cache" / vid / "reviews" / "round_01.json"
    rev_orig = json.loads(rev_path.read_text(encoding="utf-8"))

    for bad_patch in [
        {"validator_ok": False},
        {"defects": [{"id": "D1"}]},
        {"draft_sha256": "0" * 64},
    ]:
        tampered = {**rev_orig, **bad_patch}
        vc.atomic_write_json(rev_path, tampered)
        assert _run_cli(
            ws, ["publish-video", f"--video-id={vid}", "--transcript-chars=500", "--duration-seconds=600"], capsys
        )[0] == 1

    vc.atomic_write_json(rev_path, rev_orig)

    # 6. Windowed video (> 6 chunks) with missing slice rejected
    vid_w = "WinVid12345"
    _seed_verified_video(
        ws,
        vid_w,
        _valid_video_digest(vid_w),
        transcript_chars=500,
        duration_seconds=600,
        slice_size=3,
        chunk_count=7,
        capsys=capsys,
    )
    slice_2 = ws / "cache" / vid_w / "reviews" / "round_01_slice_02.json"
    assert slice_2.exists()
    slice_2.unlink()
    assert _run_cli(
        ws, ["publish-video", f"--video-id={vid_w}", "--transcript-chars=500", "--duration-seconds=600"], capsys
    )[0] == 1
    assert list((ws / "notes").glob("*.md")) == []


def test_publish_video_atomic_swap_rollback_and_playlist_collision_guard(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    ws = _make_workspace(tmp_path)
    vid = "fQbBPa0ADvs"
    list_id = "PL1234567890abcdef"
    _, task = rs.init_task(ws, [f"https://www.youtube.com/playlist?list={list_id}"])
    task_id = str(task["task_id"])

    # Create a decoy playlist file ending with _<vid>.md (P5c / Review Focus #4)
    decoy_pl = ws / "notes" / f"2026-12-16_playlist_decoy_{vid}.md"
    vc.atomic_write_text(
        decoy_pl,
        _valid_playlist_digest("PL9999999999abcdef", [], status="incomplete"),
    )

    # Pre-existing live assets on disk to exercise swap + rollback
    live_assets = ws / "notes" / "assets" / vid
    live_assets.mkdir(parents=True)
    (live_assets / "old.jpg").write_bytes(b"OLD_JPEG")

    staged_dir = ws / "cache" / vid / "staged_assets" / vid
    staged_dir.mkdir(parents=True)
    (staged_dir / "new.jpg").write_bytes(b"NEW_JPEG")

    _seed_verified_video(
        ws,
        vid,
        _valid_video_digest(vid, image_rel=f"assets/{vid}/new.jpg"),
        transcript_chars=500,
        duration_seconds=600,
        task_id=task_id,
        capsys=capsys,
    )

    # Review Focus #5: Simulate failure on 2nd rename (.staging. -> live_assets)
    real_replace = os.replace

    def fail_on_staging_replace(src: str | os.PathLike[str], dst: str | os.PathLike[str]) -> None:
        if ".staging." in str(src):
            raise OSError("Simulated Windows swap crash")
        real_replace(src, dst)

    monkeypatch.setattr(wo.os, "replace", fail_on_staging_replace)
    rc_fail, _, _ = _run_cli(
        ws,
        [
            "publish-video",
            f"--video-id={vid}",
            "--transcript-chars=500",
            "--duration-seconds=600",
            "--date=2026-12-17",
            "--slug=docker-net",
            f"--task-id={task_id}",
        ],
        capsys,
    )
    assert rc_fail == 1
    assert (live_assets / "old.jpg").read_bytes() == b"OLD_JPEG"
    assert not list((ws / "notes" / "assets").glob(f".{vid}.staging.*"))
    assert (ws / "cache" / vid / "digest.draft.md").exists()

    # Now allow swap to succeed
    monkeypatch.setattr(wo.os, "replace", real_replace)
    rc_ok, out_ok, _ = _run_cli(
        ws,
        [
            "publish-video",
            f"--video-id={vid}",
            "--transcript-chars=500",
            "--duration-seconds=600",
            "--date=2026-12-17",
            "--slug=docker-net",
            f"--task-id={task_id}",
        ],
        capsys,
    )
    assert rc_ok == 0
    assert out_ok["outcome"] == "published"
    expected_rel = f"notes/2026-12-17_docker-net_{vid}.md"
    assert out_ok["published_path"] == expected_rel
    assert (ws / expected_rel).is_file()
    assert decoy_pl.read_text(encoding="utf-8").startswith("---\nlist_id:")
    assert (live_assets / "new.jpg").read_bytes() == b"NEW_JPEG"
    assert not (live_assets / "old.jpg").exists()
    assert not list((ws / "notes" / "assets").glob(f".{vid}.backup.*"))
    assert not (ws / "cache" / vid / "digest.draft.md").exists()

    st = json.loads((ws / "cache" / vid / "state.json").read_text(encoding="utf-8"))
    assert st["stage"] == "published"
    assert st["review_slice_size"] is None
    assert st["task_id"] == task_id

    # Republishing with 0 staged frames removes notes/assets/<vid>/ and reuses existing filename
    (staged_dir / "new.jpg").unlink()
    _seed_verified_video(
        ws,
        vid,
        _valid_video_digest(vid, image_rel=None),
        transcript_chars=500,
        duration_seconds=600,
        task_id=task_id,
        capsys=capsys,
    )
    rc_0frames, out_0frames, _ = _run_cli(
        ws,
        [
            "publish-video",
            f"--video-id={vid}",
            "--transcript-chars=500",
            "--duration-seconds=600",
            "--date=2026-12-18",
            "--slug=different-slug",
            f"--task-id={task_id}",
        ],
        capsys,
    )
    assert rc_0frames == 0
    assert out_0frames["published_path"] == expected_rel
    assert not live_assets.exists()


    # Default slug ('untitled') and normal --list-id parent sync
    vid_default = "DefSlug1234"
    _seed_verified_video(
        ws,
        vid_default,
        _valid_video_digest(vid_default),
        transcript_chars=500,
        duration_seconds=600,
        task_id=task_id,
        capsys=capsys,
    )
    pl_dir = ws / "cache" / "playlists" / list_id
    pl_dir.mkdir(parents=True, exist_ok=True)
    vc.atomic_write_json(
        pl_dir / "state.json",
        {
            "schema_version": 2,
            "list_id": list_id,
            "task_id": task_id,
            "expanded_for_task": task_id,
            "title": "PL",
            "channel": "CH",
            "url": f"https://www.youtube.com/playlist?list={list_id}",
            "stage": "processing_videos",
            "updated_at": "2026-12-17T10:00:00+07:00",
            "entries": [
                {
                    "index": 1,
                    "video_id": vid_default,
                    "title": "Default Slug Vid",
                    "url": f"https://youtu.be/{vid_default}",
                    "status": "in_progress",
                    "verdict": None,
                    "note_path": None,
                    "error": None,
                    "refresh_blocked": False,
                }
            ],
            "entries_changed": False,
            "review_round": 0,
            "review_slice_size": None,
            "last_validator_round": 0,
            "last_review_path": None,
            "last_review_verdict": None,
            "last_review_draft_sha256": None,
            "last_defect_signature": None,
            "stagnant_rounds": 0,
            "published_path": None,
        },
    )
    rc_def, out_def, _ = _run_cli(
        ws,
        [
            "publish-video",
            f"--video-id={vid_default}",
            "--transcript-chars=500",
            "--duration-seconds=600",
            "--date=2026-12-17",
            f"--task-id={task_id}",
            f"--list-id={list_id}",
        ],
        capsys,
    )
    assert rc_def == 0
    assert out_def["published_path"] == f"notes/2026-12-17_untitled_{vid_default}.md"
    pl_synced = json.loads((pl_dir / "state.json").read_text(encoding="utf-8"))
    assert pl_synced["entries"][0]["status"] == "complete"
    assert pl_synced["entries"][0]["refresh_blocked"] is False


def test_publish_video_incomplete_guard_and_parent_sync(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    ws = _make_workspace(tmp_path)
    vid = "fQbBPa0ADvs"
    list_id = "PL1234567890abcdef"
    _, task = rs.init_task(ws, [f"https://www.youtube.com/playlist?list={list_id}"])
    task_id = str(task["task_id"])

    pl_dir = ws / "cache" / "playlists" / list_id
    pl_dir.mkdir(parents=True, exist_ok=True)
    vc.atomic_write_json(
        pl_dir / "state.json",
        {
            "schema_version": 2,
            "list_id": list_id,
            "task_id": task_id,
            "expanded_for_task": task_id,
            "title": "PL",
            "channel": "CH",
            "url": f"https://www.youtube.com/playlist?list={list_id}",
            "stage": "processing_videos",
            "updated_at": "2026-12-17T10:00:00+07:00",
            "entries": [
                {
                    "index": 1,
                    "video_id": vid,
                    "title": "V1",
                    "url": f"https://youtu.be/{vid}",
                    "status": "in_progress",
                    "verdict": None,
                    "note_path": None,
                    "error": None,
                    "refresh_blocked": False,
                }
            ],
            "entries_changed": False,
            "review_round": 0,
            "review_slice_size": None,
            "last_validator_round": 0,
            "last_review_path": None,
            "last_review_verdict": None,
            "last_review_draft_sha256": None,
            "last_defect_signature": None,
            "stagnant_rounds": 0,
            "published_path": None,
        },
    )

    existing_rel = f"notes/2026-12-16_existing_{vid}.md"
    existing_body = _valid_video_digest(vid, status="partial", verdict="READ_ONLY")
    vc.atomic_write_text(ws / existing_rel, existing_body)
    live_assets = ws / "notes" / "assets" / vid
    live_assets.mkdir(parents=True)
    (live_assets / "kept.jpg").write_bytes(b"KEPT")

    inc_draft = _valid_video_digest(
        vid,
        status="incomplete",
        verdict="INCOMPLETE",
        transcript_source="none",
        duration="unknown",
    )
    _seed_verified_video(
        ws,
        vid,
        inc_draft,
        transcript_chars=0,
        duration_seconds=None,
        task_id=task_id,
        chunk_count=0,
        capsys=capsys,
    )

    rc, out, _ = _run_cli(
        ws,
        [
            "publish-video",
            f"--video-id={vid}",
            "--transcript-chars=0",
            f"--task-id={task_id}",
            f"--list-id={list_id}",
        ],
        capsys,
    )
    assert rc == 0
    assert out["outcome"] == "preserved_existing"
    assert (ws / existing_rel).read_text(encoding="utf-8") == existing_body
    assert (live_assets / "kept.jpg").read_bytes() == b"KEPT"
    assert (ws / "cache" / vid / "digest.incomplete.md").is_file()
    assert (ws / "cache" / vid / "error.json").is_file()
    assert not (ws / "cache" / vid / "digest.draft.md").exists()

    st = json.loads((ws / "cache" / vid / "state.json").read_text(encoding="utf-8"))
    assert st["stage"] == "preserved_existing"
    assert st["published_path"] == existing_rel
    assert st["verdict"] == "READ_ONLY"
    assert st["digest_status"] == "partial"
    assert st["task_id"] == task_id
    assert st["cleaned_for_task"] == task_id
    assert st["review_slice_size"] is None

    pl_st = json.loads((pl_dir / "state.json").read_text(encoding="utf-8"))
    assert pl_st["entries"][0]["refresh_blocked"] is True
    assert pl_st["entries"][0]["status"] == "partial"
    assert pl_st["entries"][0]["note_path"] == existing_rel


def test_publish_playlist_gate_normal_and_incomplete_guard(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    ws = _make_workspace(tmp_path)
    list_id = "PL1234567890abcdef"
    vid = "fQbBPa0ADvs"
    _, task = rs.init_task(ws, [f"https://www.youtube.com/playlist?list={list_id}"])
    task_id = str(task["task_id"])

    child_rel = f"notes/2026-12-17_child_{vid}.md"
    vc.atomic_write_text(ws / child_rel, _valid_video_digest(vid))

    pl_dir = ws / "cache" / "playlists" / list_id
    pl_dir.mkdir(parents=True, exist_ok=True)
    entries = [
        {
            "index": 1,
            "video_id": vid,
            "title": "Child",
            "url": f"https://youtu.be/{vid}",
            "status": "complete",
            "verdict": "WATCH",
            "note_path": child_rel,
            "error": None,
            "refresh_blocked": False,
        }
    ]
    vc.atomic_write_json(
        pl_dir / "state.json",
        {
            "schema_version": 2,
            "list_id": list_id,
            "task_id": task_id,
            "expanded_for_task": task_id,
            "title": "Test Playlist Title",
            "channel": "Test Channel",
            "url": f"https://www.youtube.com/playlist?list={list_id}",
            "stage": "staged",
            "updated_at": "2026-12-17T10:00:00+07:00",
            "entries": entries,
            "entries_changed": False,
            "review_round": 0,
            "review_slice_size": None,
            "last_validator_round": 0,
            "last_review_path": None,
            "last_review_verdict": None,
            "last_review_draft_sha256": None,
            "last_defect_signature": None,
            "stagnant_rounds": 0,
            "published_path": None,
        },
    )
    vc.atomic_write_text(
        pl_dir / "playlist_digest.draft.md",
        _valid_playlist_digest(list_id, entries),
    )

    # Gate rejects before validate/review
    assert _run_cli(ws, ["publish-playlist", f"--list-id={list_id}"], capsys)[0] == 1

    # Validate + PASS review -> normal publish
    assert _run_cli(
        ws, ["validate-playlist", f"--list-id={list_id}", "--round=1", f"--task-id={task_id}"], capsys
    )[0] == 0
    rs.record_review(
        ws,
        "playlist",
        list_id,
        "PASS",
        round_num=1,
        total_slices=1,
        defects=[],
        summary="Playlist verified",
        task_id=task_id,
    )
    rc_pub, out_pub, _ = _run_cli(
        ws,
        [
            "publish-playlist",
            f"--list-id={list_id}",
            "--date=2026-12-17",
            "--slug=course-pl",
            f"--task-id={task_id}",
        ],
        capsys,
    )
    assert rc_pub == 0
    assert out_pub["outcome"] == "published"
    expected_pl_rel = f"notes/2026-12-17_playlist_course-pl_{list_id}.md"
    assert out_pub["published_path"] == expected_pl_rel
    assert (ws / expected_pl_rel).is_file()
    assert not (pl_dir / "playlist_digest.draft.md").exists()

    # INCOMPLETE guard on existing complete playlist note
    _, task2 = rs.init_task(ws, [f"https://www.youtube.com/playlist?list={list_id}"], refresh=True)
    task2_id = str(task2["task_id"])
    vc.atomic_write_json(
        pl_dir / "state.json",
        {
            "schema_version": 2,
            "list_id": list_id,
            "task_id": task2_id,
            "expanded_for_task": task2_id,
            "title": "Test Playlist Title",
            "channel": "Test Channel",
            "url": f"https://www.youtube.com/playlist?list={list_id}",
            "stage": "staged",
            "updated_at": "2026-12-17T10:00:00+07:00",
            "entries": [],
            "entries_changed": True,
            "review_round": 0,
            "review_slice_size": None,
            "last_validator_round": 0,
            "last_review_path": None,
            "last_review_verdict": None,
            "last_review_draft_sha256": None,
            "last_defect_signature": None,
            "stagnant_rounds": 0,
            "published_path": expected_pl_rel,
        },
    )
    vc.atomic_write_text(
        pl_dir / "playlist_digest.draft.md",
        _valid_playlist_digest(list_id, [], status="incomplete"),
    )
    assert _run_cli(
        ws, ["validate-playlist", f"--list-id={list_id}", "--round=1", f"--task-id={task2_id}"], capsys
    )[0] == 0
    rs.record_review(
        ws,
        "playlist",
        list_id,
        "PASS",
        round_num=1,
        total_slices=1,
        defects=[],
        summary="Incomplete sentinel verified",
        task_id=task2_id,
    )
    existing_pl_text = (ws / expected_pl_rel).read_text(encoding="utf-8")
    rc_pres, out_pres, _ = _run_cli(
        ws,
        ["publish-playlist", f"--list-id={list_id}", f"--task-id={task2_id}"],
        capsys,
    )
    assert rc_pres == 0
    assert out_pres["outcome"] == "preserved_existing"
    assert (ws / expected_pl_rel).read_text(encoding="utf-8") == existing_pl_text
    assert (pl_dir / "playlist_digest.incomplete.md").is_file()
    assert (pl_dir / "error.json").is_file()
    assert not (pl_dir / "playlist_digest.draft.md").exists()
    pl_st2 = json.loads((pl_dir / "state.json").read_text(encoding="utf-8"))
    assert pl_st2["stage"] == "preserved_existing"
    assert pl_st2["published_path"] == expected_pl_rel
    assert pl_st2["expanded_for_task"] == task2_id
    assert pl_st2["review_slice_size"] is None

    # Windowed playlist (> 15 children) rejects missing slice and accepts complete slices
    list_w = "PLwin1234567890abcd"
    pl_w_dir = ws / "cache" / "playlists" / list_w
    pl_w_dir.mkdir(parents=True, exist_ok=True)
    w_entries: list[dict[str, object]] = []
    for idx in range(1, 17):
        cvid = f"ChildVid{idx:03d}"
        cnote_rel = f"notes/2026-12-17_item-{idx:02d}_{cvid}.md"
        vc.atomic_write_text(ws / cnote_rel, _valid_video_digest(cvid))
        w_entries.append(
            {
                "index": idx,
                "video_id": cvid,
                "title": f"Item {idx}",
                "url": f"https://youtu.be/{cvid}",
                "status": "complete",
                "verdict": "WATCH",
                "note_path": cnote_rel,
                "error": None,
                "refresh_blocked": False,
            }
        )
    vc.atomic_write_json(
        pl_w_dir / "state.json",
        {
            "schema_version": 2,
            "list_id": list_w,
            "task_id": None,
            "expanded_for_task": None,
            "title": "Test Playlist Title",
            "channel": "Test Channel",
            "url": f"https://www.youtube.com/playlist?list={list_w}",
            "stage": "staged",
            "updated_at": "2026-12-17T10:00:00+07:00",
            "entries": w_entries,
            "entries_changed": False,
            "review_round": 0,
            "review_slice_size": 10,
            "last_validator_round": 0,
            "last_review_path": None,
            "last_review_verdict": None,
            "last_review_draft_sha256": None,
            "last_defect_signature": None,
            "stagnant_rounds": 0,
            "published_path": None,
        },
    )
    vc.atomic_write_text(
        pl_w_dir / "playlist_digest.draft.md",
        _valid_playlist_digest(list_w, w_entries),
    )
    assert _run_cli(ws, ["validate-playlist", f"--list-id={list_w}", "--round=1"], capsys)[0] == 0
    item_paths = [str(e["note_path"]) for e in w_entries]
    rs.record_review_slice(
        ws, "playlist", list_w, 1, round_num=1, total_slices=2, slice_size=10, items=item_paths[:10], defects=[], summary="S1"
    )
    rs.record_review_slice(
        ws, "playlist", list_w, 2, round_num=1, total_slices=2, slice_size=10, items=item_paths[10:], defects=[], summary="S2"
    )
    rs.record_review(ws, "playlist", list_w, "PASS", round_num=1, total_slices=2, slice_size=10, defects=[], summary="OK")
    slice2_pl = pl_w_dir / "reviews" / "round_01_slice_02.json"
    saved_s2 = slice2_pl.read_text(encoding="utf-8")
    slice2_pl.unlink()
    assert _run_cli(ws, ["publish-playlist", f"--list-id={list_w}"], capsys)[0] == 1
    vc.atomic_write_text(slice2_pl, saved_s2)
    rc_w_ok, out_w_ok, _ = _run_cli(
        ws, ["publish-playlist", f"--list-id={list_w}", "--date=2026-12-17"], capsys
    )
    assert rc_w_ok == 0
    assert out_w_ok["published_path"] == f"notes/2026-12-17_playlist_untitled_{list_w}.md"
    assert json.loads((pl_w_dir / "state.json").read_text(encoding="utf-8"))["review_slice_size"] is None


def test_validate_does_not_clobber_historical_round_on_round_mismatch(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    ws = _make_workspace(tmp_path)
    vid = "fQbBPa0ADvs"
    list_id = "PL1234567890abcdef"
    _, task = rs.init_task(ws, [vid])
    task_id = str(task["task_id"])

    _seed_verified_video(
        ws,
        vid,
        _valid_video_digest(vid),
        transcript_chars=500,
        duration_seconds=600,
        task_id=task_id,
        capsys=capsys,
    )
    v_state_path = ws / "cache" / vid / "state.json"
    assert json.loads(v_state_path.read_text(encoding="utf-8"))["review_round"] == 1
    v_val_path = ws / "cache" / vid / "reviews" / "validator_round_01.json"
    v_val_data = json.loads(v_val_path.read_text(encoding="utf-8"))
    v_val_data["timestamp"] = "2020-01-01T00:00:00+00:00"
    vc.atomic_write_json(v_val_path, v_val_data)
    orig_v_bytes = v_val_path.read_bytes()

    # Passing draft with stale --round=1 must return exit 2 and preserve validator_round_01.json
    rc_pass, out_pass, _ = _run_cli(
        ws,
        [
            "validate-video",
            f"--video-id={vid}",
            "--round=1",
            "--transcript-chars=500",
            "--duration-seconds=600",
            f"--task-id={task_id}",
        ],
        capsys,
    )
    assert rc_pass == 2
    assert out_pass["status"] == "error"
    assert out_pass["error"]
    assert v_val_path.read_bytes() == orig_v_bytes

    # Failing draft with stale --round=1 must ALSO return exit 2 and preserve validator_round_01.json
    vc.atomic_write_text(ws / "cache" / vid / "digest.draft.md", "broken draft\n")
    rc_fail, out_fail, _ = _run_cli(
        ws,
        [
            "validate-video",
            f"--video-id={vid}",
            "--round=1",
            "--transcript-chars=500",
            f"--task-id={task_id}",
        ],
        capsys,
    )
    assert rc_fail == 2
    assert out_fail["status"] == "error"
    assert out_fail["error"]
    assert v_val_path.read_bytes() == orig_v_bytes

    # Corrupt state.json returns exit 2 cleanly without touching validator_round_01.json
    v_state_path.write_text("{corrupt", encoding="utf-8")
    rc_corrupt, out_corrupt, _ = _run_cli(
        ws,
        [
            "validate-video",
            f"--video-id={vid}",
            "--round=1",
            "--transcript-chars=500",
            f"--task-id={task_id}",
        ],
        capsys,
    )
    assert rc_corrupt == 2
    assert out_corrupt["status"] == "error"
    assert v_val_path.read_bytes() == orig_v_bytes

    # Playlist validator also guards historical validator_round_01.json on round mismatch
    child_rel = f"notes/2026-12-17_child_{vid}.md"
    vc.atomic_write_text(ws / child_rel, _valid_video_digest(vid))
    pl_dir = ws / "cache" / "playlists" / list_id
    pl_dir.mkdir(parents=True, exist_ok=True)
    entries = [
        {
            "index": 1,
            "video_id": vid,
            "title": "Child",
            "url": f"https://youtu.be/{vid}",
            "status": "complete",
            "verdict": "WATCH",
            "note_path": child_rel,
            "error": None,
            "refresh_blocked": False,
        }
    ]
    vc.atomic_write_json(
        pl_dir / "state.json",
        {
            "schema_version": 2,
            "list_id": list_id,
            "task_id": task_id,
            "expanded_for_task": task_id,
            "title": "Test Playlist Title",
            "channel": "Test Channel",
            "url": f"https://www.youtube.com/playlist?list={list_id}",
            "stage": "staged",
            "updated_at": "2026-12-17T10:00:00+07:00",
            "entries": entries,
            "entries_changed": False,
            "review_round": 0,
            "review_slice_size": None,
            "last_validator_round": 0,
            "last_review_path": None,
            "last_review_verdict": None,
            "last_review_draft_sha256": None,
            "last_defect_signature": None,
            "stagnant_rounds": 0,
            "published_path": None,
        },
    )
    vc.atomic_write_text(pl_dir / "playlist_digest.draft.md", _valid_playlist_digest(list_id, entries))
    assert _run_cli(ws, ["validate-playlist", f"--list-id={list_id}", "--round=1", f"--task-id={task_id}"], capsys)[0] == 0
    rs.record_review(ws, "playlist", list_id, "PASS", round_num=1, total_slices=1, defects=[], summary="ok")
    pl_val_path = pl_dir / "reviews" / "validator_round_01.json"
    pl_val_data = json.loads(pl_val_path.read_text(encoding="utf-8"))
    pl_val_data["timestamp"] = "2020-01-01T00:00:00+00:00"
    vc.atomic_write_json(pl_val_path, pl_val_data)
    orig_pl_bytes = pl_val_path.read_bytes()

    rc_pl_pass, out_pl_pass, _ = _run_cli(
        ws, ["validate-playlist", f"--list-id={list_id}", "--round=1", f"--task-id={task_id}"], capsys
    )
    assert rc_pl_pass == 2
    assert out_pl_pass["status"] == "error"
    assert pl_val_path.read_bytes() == orig_pl_bytes

    vc.atomic_write_text(pl_dir / "playlist_digest.draft.md", "broken playlist\n")
    rc_pl_fail, out_pl_fail, _ = _run_cli(
        ws, ["validate-playlist", f"--list-id={list_id}", "--round=1", f"--task-id={task_id}"], capsys
    )
    assert rc_pl_fail == 2
    assert out_pl_fail["status"] == "error"
    assert pl_val_path.read_bytes() == orig_pl_bytes


def test_clean_video_rejects_invalid_task_id_and_md_filename_traversal(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    ws = _make_workspace(tmp_path)
    vid = "fQbBPa0ADvs"
    vdir = ws / "cache" / vid
    vdir.mkdir(parents=True, exist_ok=True)
    raw_note = vdir / "raw_note.md"
    raw_note.write_text("keep me", encoding="utf-8")

    # Traversal --task-id must fail exit 2 before deleting cache files or writing outside
    (ws / "outside.json").write_text(
        json.dumps({"task_id": "outside", "md_filename": "outside.md"}),
        encoding="utf-8",
    )
    rc_trav, out_trav, _ = _run_cli(
        ws,
        ["clean-video", f"--video-id={vid}", "--mode=refresh", "--task-id=../../outside"],
        capsys,
    )
    assert rc_trav == 2
    assert out_trav["status"] == "error"
    assert raw_note.read_text(encoding="utf-8") == "keep me"
    assert not (ws / "outside.md").exists()
    assert not (ws / "cache" / "tasks" / "outside.md").exists()

    # Non-matching task ID format must also fail exit 2 before deleting cache files
    rc_bad_fmt, out_bad_fmt, _ = _run_cli(
        ws,
        ["clean-video", f"--video-id={vid}", "--mode=refresh", "--task-id=not-a-task-id"],
        capsys,
    )
    assert rc_bad_fmt == 2
    assert out_bad_fmt["status"] == "error"
    assert raw_note.read_text(encoding="utf-8") == "keep me"

    # Crafted md_filename escaping cache/tasks/ must fail exit 2 before deleting cache files or writing
    tasks_dir = ws / "cache" / "tasks"
    tasks_dir.mkdir(parents=True, exist_ok=True)
    crafted_task_id = "TASK-2026-12-17-001"
    (tasks_dir / f"{crafted_task_id}.json").write_text(
        json.dumps(
            {
                "schema_version": 2,
                "task_id": crafted_task_id,
                "slug": "escape",
                "title": "Escape",
                "md_filename": "../escape.md",
                "kind": "video",
                "status": "in_progress",
                "created_at": "2026-12-17T10:00:00+07:00",
                "updated_at": "2026-12-17T10:00:00+07:00",
                "options": {},
                "raw_inputs": [vid],
                "invalid_inputs": [],
                "targets": [{"kind": "video", "id": vid, "status": "pending"}],
                "events": [],
            }
        ),
        encoding="utf-8",
    )
    rc_md_trav, out_md_trav, _ = _run_cli(
        ws,
        ["clean-video", f"--video-id={vid}", "--mode=refresh", f"--task-id={crafted_task_id}"],
        capsys,
    )
    assert rc_md_trav == 2
    assert out_md_trav["status"] == "error"
    assert raw_note.read_text(encoding="utf-8") == "keep me"
    assert not (ws / "cache" / "escape.md").exists()
