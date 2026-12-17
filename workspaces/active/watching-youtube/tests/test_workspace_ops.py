from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import time

import pytest
import requests

import run_state as rs
import video_common as vc
import workspace_ops as wo


def _make_workspace(tmp_path: Path) -> Path:
    ws = tmp_path / "ws"
    (ws / ".agents" / "skills" / "youtube-fetcher" / "scripts").mkdir(parents=True)
    (ws / "output").mkdir(parents=True)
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
    generated_at: str = "2026-12-17T16:55:08+07:00",
    extra_s4: str = "",
) -> str:
    img_block = f"\n\n![Key frame]({image_rel})" if image_rel else ""
    extra_block = f"\n\n{extra_s4}" if extra_s4 else ""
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
        f'generated_at: "{generated_at}"\n'
        "---\n\n"
        "## 1. Phán quyết nhanh (Đáng xem hay đọc thay?)\n\n"
        "Đáng xem đoạn demo kỹ thuật.\n\n"
        "## 2. Bản chất video trong 60 giây\n\n"
        "Video giải thích cơ chế vận hành cốt lõi.\n\n"
        "## 3. Insight & bài học cốt lõi\n\n"
        f"Ý chính có dẫn chứng [00:01:00](https://youtu.be/{video_id}?t=60).{img_block}\n\n"
        "## 4. Nội dung tổng hợp theo chương / mạch chính\n\n"
        f"Tóm tắt mạch chính rõ ràng.{extra_block}\n\n"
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
            note_name = "/".join(Path(str(note_rel)).parts[-2:]) if note_rel else None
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
        'generated_at: "2026-12-17T16:55:08+07:00"\n'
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

    monkeypatch.setattr(requests, "get", lambda *a, **kw: (_ for _ in ()).throw(AssertionError("unexpected network")))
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

    monkeypatch.setattr(requests, "get", lambda *a, **kw: (_ for _ in ()).throw(AssertionError("unexpected network")))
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

    # validate-playlist MUST pass output_dir & playlist_state_path: missing child note fails!
    pl_dir = ws / "cache" / "playlists" / list_id
    pl_dir.mkdir(parents=True, exist_ok=True)
    pl_bundle = "output/2026_12_17-16_55-playlist-test_playlist_title"
    child_note_rel = f"{pl_bundle}/2026_12_17-16_55-child/child.md"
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
            "bundle_dir": pl_bundle,
            "bundle_slug": "test_playlist_title",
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
    assert list((ws / "output").iterdir()) == []


def test_publish_video_atomic_swap_rollback_and_playlist_collision_guard(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    ws = _make_workspace(tmp_path)
    vid = "fQbBPa0ADvs"
    list_id = "PL1234567890abcdef"
    _, task = rs.init_task(ws, [f"https://www.youtube.com/playlist?list={list_id}"])
    task_id = str(task["task_id"])

    # Create a decoy playlist bundle (must be ignored by find_video_note)
    decoy_pl = ws / "output" / "2026_12_16-10_00-playlist-decoy" / "playlist-decoy.md"
    vc.atomic_write_text(
        decoy_pl,
        _valid_playlist_digest("PL9999999999abcdef", [], status="incomplete"),
    )

    # Pre-existing live bundle on disk to exercise swap + rollback
    bundle_name = "2026_12_17-16_55-docker_net"
    live_bundle = ws / "output" / bundle_name
    live_assets = live_bundle / "assets"
    live_assets.mkdir(parents=True)
    vc.atomic_write_text(live_bundle / "docker_net.md", _valid_video_digest(vid))
    (live_assets / "old.jpg").write_bytes(b"OLD_JPEG")

    staged_dir = ws / "cache" / vid / "staged_assets" / vid
    staged_dir.mkdir(parents=True)
    (staged_dir / "new.jpg").write_bytes(b"NEW_JPEG")

    _seed_verified_video(
        ws,
        vid,
        _valid_video_digest(vid, image_rel="assets/new.jpg"),
        transcript_chars=500,
        duration_seconds=600,
        task_id=task_id,
        capsys=capsys,
    )

    # Simulate failure on 2nd rename (.staging. -> live_bundle)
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
            "--published-at=2026-12-17T16:55:00+07:00",
            "--slug=docker-net",
            f"--task-id={task_id}",
        ],
        capsys,
    )
    assert rc_fail == 1
    assert (live_assets / "old.jpg").read_bytes() == b"OLD_JPEG"
    assert not list((ws / "output").glob(f".{bundle_name}.staging.*"))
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
            "--published-at=2026-12-17T16:55:00+07:00",
            "--slug=docker-net",
            f"--task-id={task_id}",
        ],
        capsys,
    )
    assert rc_ok == 0
    assert out_ok["outcome"] == "published"
    expected_rel = f"output/{bundle_name}/docker_net.md"
    assert out_ok["published_path"] == expected_rel
    assert (ws / expected_rel).is_file()
    assert decoy_pl.read_text(encoding="utf-8").startswith("---\nlist_id:")
    assert (live_assets / "new.jpg").read_bytes() == b"NEW_JPEG"
    assert not (live_assets / "old.jpg").exists()
    assert not list((ws / "output").glob(f".{bundle_name}.backup.*"))
    assert not (ws / "cache" / vid / "digest.draft.md").exists()

    st = json.loads((ws / "cache" / vid / "state.json").read_text(encoding="utf-8"))
    assert st["stage"] == "published"
    assert st["review_slice_size"] is None
    assert st["task_id"] == task_id

    # Republishing with 0 staged frames omits assets/ and reuses existing bundle folder & filename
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
            "--published-at=2026-12-18T09:00:00+07:00",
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
    pl_bundle = "output/2026_12_16-10_00-playlist-pl"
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
            "bundle_dir": pl_bundle,
            "bundle_slug": "pl",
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
            "--published-at=2026-12-17T16:55:00+07:00",
            f"--task-id={task_id}",
            f"--list-id={list_id}",
        ],
        capsys,
    )
    assert rc_def == 0
    assert out_def["published_path"] == f"{pl_bundle}/2026_12_17-16_55-untitled/untitled.md"
    pl_synced = json.loads((pl_dir / "state.json").read_text(encoding="utf-8"))
    assert pl_synced["bundle_dir"] == pl_bundle
    assert pl_synced["bundle_slug"] == "pl"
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

    pl_bundle = "output/2026_12_16-10_00-playlist-pl"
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
            "bundle_dir": pl_bundle,
            "bundle_slug": "pl",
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

    existing_rel = f"{pl_bundle}/2026_12_16-10_01-existing/existing.md"
    existing_body = _valid_video_digest(vid, status="partial", verdict="READ_ONLY")
    vc.atomic_write_text(ws / existing_rel, existing_body)
    live_assets = (ws / existing_rel).parent / "assets"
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

    pl_bundle = "output/2026_12_17-18_00-playlist-course_pl"
    child_rel = f"{pl_bundle}/2026_12_17-17_55-child/child.md"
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
            "bundle_dir": pl_bundle,
            "bundle_slug": "course_pl",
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
            "--published-at=2026-12-17T18:00:00+07:00",
            "--slug=course-pl",
            f"--task-id={task_id}",
        ],
        capsys,
    )
    assert rc_pub == 0
    assert out_pub["outcome"] == "published"
    expected_pl_rel = f"{pl_bundle}/playlist-course_pl.md"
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
            "bundle_dir": pl_bundle,
            "bundle_slug": "course_pl",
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
    pl_w_bundle = "output/2026_12_17-18_00-playlist-untitled"
    pl_w_dir = ws / "cache" / "playlists" / list_w
    pl_w_dir.mkdir(parents=True, exist_ok=True)
    w_entries: list[dict[str, object]] = []
    for idx in range(1, 17):
        cvid = f"ChildVid{idx:03d}"
        cnote_rel = f"{pl_w_bundle}/2026_12_17-18_{idx:02d}-item_{idx:02d}/item_{idx:02d}.md"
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
            "bundle_dir": pl_w_bundle,
            "bundle_slug": "untitled",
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
        ws, ["publish-playlist", f"--list-id={list_w}", "--published-at=2026-12-17T18:00:00+07:00"], capsys
    )
    assert rc_w_ok == 0
    assert out_w_ok["published_path"] == f"{pl_w_bundle}/playlist-untitled.md"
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
    pl_g_bundle = "output/2026_12_17-10_00-playlist-test_playlist_title"
    child_rel = f"{pl_g_bundle}/2026_12_17-10_01-child/child.md"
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
            "bundle_dir": pl_g_bundle,
            "bundle_slug": "test_playlist_title",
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


# ── Cover Download, Bundle Publishing & Copy-Video-Bundle ────────────────────


_JPG_BYTES = b"\xff\xd8\xff\xe0" + b"J" * 32
_PNG_BYTES = b"\x89PNG\r\n\x1a\n" + b"P" * 32
_WEBP_BYTES = b"RIFF\x20\x00\x00\x00WEBP" + b"W" * 24


class _FakeResponse:
    def __init__(self, status_code: int, body: bytes = b"", *, chunks: list[bytes] | None = None) -> None:
        self.status_code = status_code
        self._body = body
        self._chunks = chunks if chunks is not None else ([body] if body else [])
        self.closed = False

    def iter_content(self, chunk_size: int = 65536):
        yield from self._chunks

    def close(self) -> None:
        self.closed = True

    def __enter__(self) -> "_FakeResponse":
        return self

    def __exit__(self, *args: object) -> None:
        self.close()


def test_fetch_cover_ranking_allowlist_circuit_breaker_and_magic_bytes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    ws = _make_workspace(tmp_path)
    vid = "fQbBPa0ADvs"
    meta_path = ws / "cache" / vid / "metadata.json"

    thumbs = [
        {"url": "http://i.ytimg.com/vi/x/maxresdefault.jpg", "width": 1920, "height": 1080},
        {"url": "https://evil.example/maxresdefault.jpg", "width": 1920, "height": 1080},
        {"url": "https://i.ytimg.com/sb/x/storyboard3_L2/M0.jpg", "width": 1920, "height": 1080},
        {"url": "https://i.ytimg.com/vi/x/default.jpg", "width": 120, "height": 90},
        {"url": "https://i.ytimg.com/vi/x/sddefault.jpg"},
        {"url": "https://i.ytimg.com/vi/x/hq720.jpg"},
        {"url": "https://i.ytimg.com/vi/x/maxresdefault.jpg", "width": 1280, "height": 720},
        {"url": "https://i.ytimg.com/vi/x/hqdefault.jpg"},
        {"url": "https://i.ytimg.com/vi/x/mqdefault.jpg"},
        *[
            {"url": f"https://i.ytimg.com/vi/x/extra_{i}.jpg", "width": 100 - i, "height": 50}
            for i in range(6)
        ],
    ]
    vc.atomic_write_json(
        meta_path,
        {"id": vid, "thumbnails": thumbs, "thumbnail": "https://i.ytimg.com/vi/x/maxresdefault.webp"},
    )

    calls_404: list[str] = []
    sleeps: list[float] = []
    monkeypatch.setattr(wo.time, "sleep", sleeps.append)

    def fake_get_404(url: str, **kwargs: object) -> _FakeResponse:
        assert kwargs.get("allow_redirects") is False
        assert kwargs.get("stream") is True
        calls_404.append(url)
        return _FakeResponse(404)

    monkeypatch.setattr(requests, "get", fake_get_404)
    rc, out, _ = _run_cli(ws, ["fetch-cover", f"--video-id={vid}"], capsys)
    assert rc == 0 and out["status"] == "unavailable" and out["cover_path"] is None and out.get("warning")
    assert len(calls_404) == wo.COVER_MAX_CANDIDATES == 8
    assert sleeps == []
    assert calls_404[0].endswith("/maxresdefault.jpg")
    assert calls_404[1].endswith("/maxresdefault.webp")
    assert calls_404.index("https://i.ytimg.com/vi/x/hq720.jpg") < calls_404.index("https://i.ytimg.com/vi/x/sddefault.jpg")
    assert calls_404.index("https://i.ytimg.com/vi/x/sddefault.jpg") < calls_404.index("https://i.ytimg.com/vi/x/default.jpg")
    assert all("evil.example" not in u and "/sb/" not in u and u.startswith("https://") for u in calls_404)

    thumbs_cb = list(thumbs) + [{"url": "https://img.youtube.com/vi/x/default.jpg", "width": 120, "height": 90}]
    vc.atomic_write_json(
        meta_path,
        {"id": vid, "thumbnails": thumbs_cb, "thumbnail": "https://i.ytimg.com/vi/x/maxresdefault.webp"},
    )
    calls_cb: list[str] = []
    sleeps.clear()

    def fake_get_cb(url: str, **kwargs: object) -> _FakeResponse:
        calls_cb.append(url)
        if url == "https://i.ytimg.com/vi/x/maxresdefault.jpg":
            return _FakeResponse(404)
        if "img.youtube.com" in url:
            return _FakeResponse(200, _PNG_BYTES)
        return _FakeResponse(503)

    monkeypatch.setattr(requests, "get", fake_get_cb)
    rc_cb, out_cb, _ = _run_cli(ws, ["fetch-cover", f"--video-id={vid}", "--stage"], capsys)
    assert rc_cb == 0 and out_cb["cover_path"] == f"cache/{vid}/cover.png"
    ytimg_calls = [u for u in calls_cb if "i.ytimg.com" in u]
    assert len(ytimg_calls) == 4 and sleeps == [2, 5]
    assert any("img.youtube.com" in u for u in calls_cb)
    assert (ws / "cache" / vid / "cover.png").read_bytes() == _PNG_BYTES
    assert (ws / "cache" / vid / "staged_assets" / vid / "cover.png").read_bytes() == _PNG_BYTES

    vc.atomic_write_json(
        meta_path,
        {
            "id": vid,
            "thumbnails": [
                {"url": "https://i.ytimg.com/vi/x/1.jpg", "width": 2000, "height": 2000},
                {"url": "https://i.ytimg.com/vi/x/2.jpg", "width": 1900, "height": 1900},
                {"url": "https://i.ytimg.com/vi/x/3.jpg", "width": 1800, "height": 1800},
                {"url": "https://i.ytimg.com/vi/x/4.jpg", "width": 1700, "height": 1700},
            ],
        },
    )

    def fake_get_magic(url: str, **kwargs: object) -> _FakeResponse:
        if url.endswith("/1.jpg"):
            return _FakeResponse(302)
        if url.endswith("/2.jpg"):
            return _FakeResponse(200, b"<html>error</html>")
        if url.endswith("/3.jpg"):
            return _FakeResponse(200, chunks=[b"\xff\xd8\xff" + b"x" * (1024 * 1024)] * 16)
        return _FakeResponse(200, _WEBP_BYTES)

    monkeypatch.setattr(requests, "get", fake_get_magic)
    rc_m, out_m, _ = _run_cli(ws, ["fetch-cover", f"--video-id={vid}", "--force", "--stage"], capsys)
    assert rc_m == 0 and out_m["cover_path"] == f"cache/{vid}/cover.webp"
    assert not (ws / "cache" / vid / "cover.png").exists()
    assert not (ws / "cache" / vid / "staged_assets" / vid / "cover.png").exists()
    assert (ws / "cache" / vid / "cover.webp").read_bytes() == _WEBP_BYTES

    # Malformed URLs (CRLF, backslash-userinfo, userinfo, non-443 port, invalid IPv6) rejected without raising or fetching
    bad_meta = {
        "id": vid,
        "thumbnails": [
            {"url": "https://i.ytimg.com/vi/x/maxresdefault.jpg\r\nX-Test: 1", "width": 1920, "height": 1080},
            {"url": "https://evil.example\\@i.ytimg.com/vi/x/maxresdefault.jpg", "width": 1920, "height": 1080},
            {"url": "https://user:pass@i.ytimg.com/vi/x/maxresdefault.jpg", "width": 1920, "height": 1080},
            {"url": "https://i.ytimg.com:8443/vi/x/maxresdefault.jpg", "width": 1920, "height": 1080},
            {"url": "https://[bad/maxresdefault.jpg", "width": 1920, "height": 1080},
            {"url": "https://i.ytimg.com:notaport/maxresdefault.jpg", "width": 1920, "height": 1080},
            {"url": "https://i.ytimg.com/vi/x/ok space.jpg", "width": 1920, "height": 1080},
        ],
    }
    assert wo._collect_cover_candidates(bad_meta) == []
    assert len(wo._collect_cover_candidates({"thumbnails": [{"url": "https://i.ytimg.com:443/vi/x/maxresdefault.jpg"}]})) == 1


def test_fetch_cover_reuse_validation_probe_nonfatal_and_stage_frame_guard(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    ws = _make_workspace(tmp_path)
    vid = "fQbBPa0ADvs"
    vdir = ws / "cache" / vid
    vdir.mkdir(parents=True)

    cover_jpg = vdir / "cover.jpg"
    cover_jpg.write_bytes(_JPG_BYTES)
    rc_no_meta, _, _ = _run_cli(ws, ["fetch-cover", f"--video-id={vid}"], capsys)
    assert rc_no_meta == 1

    vc.atomic_write_json(vdir / "metadata.json", {"id": vid, "thumbnail": "https://i.ytimg.com/vi/x/maxresdefault.jpg"})
    monkeypatch.setattr(requests, "get", lambda *a, **kw: (_ for _ in ()).throw(AssertionError("should not fetch")))
    rc_reuse, out_reuse, _ = _run_cli(ws, ["fetch-cover", f"--video-id={vid}", "--stage"], capsys)
    assert rc_reuse == 0 and out_reuse["cover_path"] == f"cache/{vid}/cover.jpg"
    assert (vdir / "staged_assets" / vid / "cover.jpg").read_bytes() == _JPG_BYTES

    cover_jpg.write_bytes(_PNG_BYTES)
    assert _run_cli(ws, ["fetch-cover", f"--video-id={vid}"], capsys)[0] == 1

    cover_jpg.write_bytes(_JPG_BYTES)
    orig_is_symlink = Path.is_symlink
    with monkeypatch.context() as mp:
        mp.setattr(Path, "is_symlink", lambda self: True if self == cover_jpg else orig_is_symlink(self))
        assert _run_cli(ws, ["fetch-cover", f"--video-id={vid}"], capsys)[0] == 1

    orig_stat = Path.stat
    class _BigStat:
        def __init__(self, real):
            self.st_size = wo.COVER_MAX_BYTES + 1
            self.st_mode = real.st_mode
    with monkeypatch.context() as mp:
        mp.setattr(Path, "stat", lambda self, *a, **kw: _BigStat(orig_stat(self, *a, **kw)) if self == cover_jpg else orig_stat(self, *a, **kw))
        assert _run_cli(ws, ["fetch-cover", f"--video-id={vid}"], capsys)[0] == 1

    # Multi-dot cover.backup.jpg must NOT match _validate_cached_cover, and normcase must protect cover.JPG on Windows
    (vdir / "cover.backup.jpg").write_bytes(b"corrupt")
    assert wo._validate_cached_cover(vdir) == cover_jpg
    (vdir / "cover.backup.jpg").unlink()
    case_dir = tmp_path / "case_cov"
    case_dir.mkdir()
    upper_cov = case_dir / "cover.JPG"
    upper_cov.write_bytes(_JPG_BYTES)
    wo._remove_other_covers(case_dir, "cover.jpg")
    assert upper_cov.is_file()

    # OSError while staging cached cover returns exit 1 instead of traceback
    with monkeypatch.context() as mp:
        mp.setattr(wo, "_stage_cover_file", lambda *a, **kw: (_ for _ in ()).throw(PermissionError("locked")))
        rc_stg_err, _, err_stg = _run_cli(ws, ["fetch-cover", f"--video-id={vid}", "--stage"], capsys)
        assert rc_stg_err == 1 and "locked" in err_stg

    vid2 = "-abcDEF1234"
    monkeypatch.setattr(
        subprocess,
        "run",
        lambda cmd, **kw: subprocess.CompletedProcess(
            cmd, 0, stdout=json.dumps({"id": vid2, "title": "T", "thumbnail": "https://i.ytimg.com/vi/y/maxresdefault.jpg"}), stderr=""
        ),
    )
    monkeypatch.setattr(requests, "get", lambda *a, **kw: _FakeResponse(404))
    rc_p1, out_p1, _ = _run_cli(ws, ["probe-video", f"--video-id={vid2}", "--no-retry"], capsys)
    assert rc_p1 == 0 and out_p1["cover_path"] is None and out_p1.get("cover_warning")
    assert (ws / "cache" / vid2 / "metadata.json").is_file()

    monkeypatch.setattr(requests, "get", lambda *a, **kw: _FakeResponse(200, _JPG_BYTES))
    rc_p2, out_p2, _ = _run_cli(ws, ["probe-video", f"--video-id={vid2}", "--no-retry"], capsys)
    assert rc_p2 == 0 and out_p2["cover_path"] == f"cache/{vid2}/cover.jpg"
    assert (ws / "cache" / vid2 / "staged_assets" / vid2 / "cover.jpg").is_file()

    assert _run_cli(ws, ["clean-video", f"--video-id={vid2}", "--mode=refresh"], capsys)[0] == 0
    assert not list((ws / "cache" / vid2).glob("cover.*"))
    (ws / "cache" / vid2 / "cover.webp").write_bytes(_WEBP_BYTES)
    assert _run_cli(ws, ["clean-video", f"--video-id={vid2}", "--mode=retranscribe"], capsys)[0] == 0
    assert not list((ws / "cache" / vid2).glob("cover.*"))

    src_f = vdir / "visuals" / "pass_01" / "f.jpg"
    src_f.parent.mkdir(parents=True)
    src_f.write_bytes(_JPG_BYTES)
    for bad_name in ("cover.jpg", "cover.PNG", "COVER.webp"):
        rc_sf, _, _ = _run_cli(ws, ["stage-frame", f"--video-id={vid}", f"--src={src_f}", f"--name={bad_name}"], capsys)
        assert rc_sf == 2


def test_publish_video_bundle_stamping_collision_refresh_and_permission_error(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    ws = _make_workspace(tmp_path)
    vid1 = "VidOne12345"
    vid2 = "VidTwo12345"
    vid3 = "VidThr12345"
    prose_line = 'Ví dụ: generated_at: "2026-12-17T00:00:00Z" trong nội dung.'
    draft_text = (
        _valid_video_digest(vid1, generated_at="2026-12-17T16:40:00+07:00", extra_s4=prose_line)
        .replace("## 1.", "# Bài 1\n\n![Ảnh bìa video](assets/cover.jpg)\n\n## 1.", 1)
    )
    staged = ws / "cache" / vid1 / "staged_assets" / vid1
    staged.mkdir(parents=True)
    (staged / "cover.jpg").write_bytes(_JPG_BYTES)
    _seed_verified_video(ws, vid1, draft_text, capsys=capsys)
    _, orig_body = vc.split_frontmatter(draft_text)

    rc, out, _ = _run_cli(
        ws,
        [
            "publish-video",
            f"--video-id={vid1}",
            "--transcript-chars=1000",
            "--duration-seconds=600",
            "--published-at=2026-12-17T16:55:08+07:00",
            "--slug=Bài 1",
        ],
        capsys,
    )
    assert rc == 0 and out["published_path"] == "output/2026_12_17-16_55-bai_1/bai_1.md"
    pub_text = (ws / out["published_path"]).read_text(encoding="utf-8")
    pub_meta, pub_body = vc.split_frontmatter(pub_text)
    assert pub_meta["generated_at"] == "2026-12-17T16:55:08+07:00"
    assert pub_body == orig_body
    assert (ws / "output/2026_12_17-16_55-bai_1/assets/cover.jpg").read_bytes() == _JPG_BYTES

    _seed_verified_video(ws, vid2, _valid_video_digest(vid2), capsys=capsys)
    rc2, out2, _ = _run_cli(
        ws,
        ["publish-video", f"--video-id={vid2}", "--transcript-chars=1000", "--published-at=2026-12-17T16:55:12+07:00", "--slug=Bài 1"],
        capsys,
    )
    assert rc2 == 0 and out2["published_path"] == f"output/2026_12_17-16_55-bai_1-{vid2}/bai_1.md"
    assert not (ws / f"output/2026_12_17-16_55-bai_1-{vid2}/assets").exists()

    (ws / f"output/2026_12_17-16_55-bai_1-{vid3}").mkdir(parents=True)
    _seed_verified_video(ws, vid3, _valid_video_digest(vid3), capsys=capsys)
    rc3, out3, _ = _run_cli(
        ws,
        ["publish-video", f"--video-id={vid3}", "--transcript-chars=1000", "--published-at=2026-12-17T16:55:59+07:00", "--slug=Bài 1"],
        capsys,
    )
    assert rc3 == 0 and out3["published_path"] == f"output/2026_12_17-16_55-bai_1-{vid3}-2/bai_1.md"

    _seed_verified_video(ws, vid1, draft_text, capsys=capsys)
    real_replace = os.replace
    def deny_staging(src, dst):
        if ".staging." in str(src):
            raise PermissionError("file locked")
        real_replace(src, dst)
    with monkeypatch.context() as mp:
        mp.setattr(wo.os, "replace", deny_staging)
        rc_perm, out_perm, _ = _run_cli(
            ws, ["publish-video", f"--video-id={vid1}", "--transcript-chars=1000", "--duration-seconds=600"], capsys
        )
        assert rc_perm == 1 and out_perm["stage"] == "bundle_swap"
        assert (ws / "cache" / vid1 / "digest.draft.md").is_file()
        assert (ws / "output/2026_12_17-16_55-bai_1/assets/cover.jpg").is_file()
        assert not list((ws / "output").glob("*.staging.*"))

    # First os.replace (existing -> backup) PermissionError must also clean .staging.*
    def deny_backup(src, dst):
        if ".backup." in str(dst):
            raise PermissionError("dir locked")
        real_replace(src, dst)
    with monkeypatch.context() as mp:
        mp.setattr(wo.os, "replace", deny_backup)
        rc_perm1, out_perm1, _ = _run_cli(
            ws, ["publish-video", f"--video-id={vid1}", "--transcript-chars=1000", "--duration-seconds=600"], capsys
        )
        assert rc_perm1 == 1 and out_perm1["stage"] == "bundle_swap"
        assert not list((ws / "output").glob("*.staging.*"))
        assert (ws / "output/2026_12_17-16_55-bai_1/assets/cover.jpg").is_file()

    # Symlinked output/ must be rejected on standalone publish-video
    orig_is_sym = Path.is_symlink
    with monkeypatch.context() as mp:
        mp.setattr(Path, "is_symlink", lambda self: True if self == (ws / "output") else orig_is_sym(self))
        rc_sym_out, out_sym_out, _ = _run_cli(
            ws, ["publish-video", f"--video-id={vid1}", "--transcript-chars=1000", "--duration-seconds=600"], capsys
        )
        assert rc_sym_out == 1 and out_sym_out["stage"] == "bundle_swap"

    vid_leg = "VidLeg12345"
    leg_md = ws / f"output/2026-12-17_old_{vid_leg}.md"
    vc.atomic_write_text(leg_md, _valid_video_digest(vid_leg))
    leg_assets = ws / f"output/assets/{vid_leg}"
    leg_assets.mkdir(parents=True)
    (leg_assets / "f.jpg").write_bytes(b"OLD")
    _seed_verified_video(ws, vid_leg, _valid_video_digest(vid_leg), capsys=capsys)
    rc_l, out_l, _ = _run_cli(
        ws, ["publish-video", f"--video-id={vid_leg}", "--transcript-chars=1000", "--published-at=2026-12-17T17:00:00+07:00", "--slug=old"], capsys
    )
    assert rc_l == 0 and out_l["published_path"] == "output/2026_12_17-17_00-old/old.md"
    assert not leg_md.exists() and not leg_assets.exists()

    lid = "PLscope123456"
    pl_st = rs._default_playlist_state(lid, stage="processing_videos")
    pl_st["title"] = "Scope PL"
    pl_st["entries"] = [{"index": 1, "video_id": vid1, "status": "in_progress", "verdict": None, "note_path": None, "error": None, "refresh_blocked": False}]
    vc.atomic_write_json(ws / "cache" / "playlists" / lid / "state.json", pl_st)
    (staged / "cover.jpg").unlink()
    _seed_verified_video(
        ws, vid1, _valid_video_digest(vid1, status="incomplete", verdict="INCOMPLETE", transcript_source="none", duration="unknown"),
        transcript_chars=0, duration_seconds=None, chunk_count=0, capsys=capsys,
    )
    rc_sc, out_sc, _ = _run_cli(
        ws, ["publish-video", f"--video-id={vid1}", "--transcript-chars=0", f"--list-id={lid}", "--published-at=2026-12-17T17:10:00+07:00", "--slug=inc"], capsys
    )
    assert rc_sc == 0 and out_sc["outcome"] == "published"
    assert out_sc["published_path"] == "output/2026_12_17-17_10-playlist-scope_pl/2026_12_17-17_10-inc/inc.md"


def test_publish_playlist_bundle_slug_and_collision(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    ws = _make_workspace(tmp_path)
    lid1 = "PLdemo1111111"
    lid2 = "PLdemo2222222"
    (ws / "output/2026_12_17-18_00-playlist-demo").mkdir(parents=True)

    pl_dir = ws / "cache" / "playlists" / lid2
    pl_st = rs._default_playlist_state(lid2, stage="staged")
    pl_st["title"] = "Demo"
    vc.atomic_write_json(pl_dir / "state.json", pl_st)
    vc.atomic_write_text(pl_dir / "playlist_digest.draft.md", _valid_playlist_digest(lid2, [], status="incomplete"))
    assert _run_cli(ws, ["validate-playlist", f"--list-id={lid2}", "--round=1"], capsys)[0] == 0
    rs.record_review(ws, "playlist", lid2, "PASS", round_num=1, total_slices=1, defects=[], summary="ok")

    rc, out, _ = _run_cli(
        ws, ["publish-playlist", f"--list-id={lid2}", "--published-at=2026-12-17T18:00:00+07:00", "--slug=demo"], capsys
    )
    assert rc == 0 and out["published_path"] == f"output/2026_12_17-18_00-playlist-demo-{lid2}/playlist-demo.md"

    vid = "ChildOne123"
    pl1_dir = ws / "cache" / "playlists" / lid1
    pl1_st = rs._default_playlist_state(lid1, stage="processing_videos")
    pl1_st["title"] = "Pinned"
    pl1_st["entries"] = [{"index": 1, "video_id": vid, "status": "in_progress", "verdict": None, "note_path": None, "error": None, "refresh_blocked": False}]
    vc.atomic_write_json(pl1_dir / "state.json", pl1_st)
    _seed_verified_video(ws, vid, _valid_video_digest(vid), capsys=capsys)
    rc_c, out_c, _ = _run_cli(
        ws, ["publish-video", f"--video-id={vid}", "--transcript-chars=1000", f"--list-id={lid1}", "--published-at=2026-12-17T18:05:00+07:00", "--slug=c1"], capsys
    )
    assert rc_c == 0
    pl1_loaded = json.loads((pl1_dir / "state.json").read_text(encoding="utf-8"))
    pl1_loaded["stage"] = "staged"
    vc.atomic_write_json(pl1_dir / "state.json", pl1_loaded)
    vc.atomic_write_text(pl1_dir / "playlist_digest.draft.md", _valid_playlist_digest(lid1, pl1_loaded["entries"]))
    assert _run_cli(ws, ["validate-playlist", f"--list-id={lid1}", "--round=1"], capsys)[0] == 0
    rs.record_review(ws, "playlist", lid1, "PASS", round_num=1, total_slices=1, defects=[], summary="ok")

    rc_p, out_p, _ = _run_cli(
        ws, ["publish-playlist", f"--list-id={lid1}", "--published-at=2026-12-17T18:06:00+07:00", "--slug=other"], capsys
    )
    assert rc_p == 0 and out_p["published_path"] == "output/2026_12_17-18_05-playlist-pinned/playlist-pinned.md"
    assert (ws / out_c["published_path"]).is_file()

    # Tampered bundle_slug in state.json must be rejected (no path traversal)
    lid_bad = "PLbadSlug1234"
    pl_bad_dir = ws / "cache" / "playlists" / lid_bad
    pl_bad_st = rs._default_playlist_state(lid_bad, stage="expanded")
    pl_bad_st["bundle_dir"] = "output/2026_12_17-18_10-playlist-ok"
    pl_bad_st["bundle_slug"] = "/../../../evil"
    vc.atomic_write_json(pl_bad_dir / "state.json", pl_bad_st)
    with pytest.raises(ValueError, match="bundle_slug"):
        wo._ensure_playlist_bundle_dir(ws, lid_bad, vc.parse_iso_datetime("2026-12-17T18:10:00+07:00"))


def test_copy_video_bundle_bidirectional_idempotency_and_overwrite(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    import shutil as _shutil
    ws = _make_workspace(tmp_path)
    vid = "CopyVid1234"
    lid = "PLcopy1234567"
    _, task = rs.init_task(ws, [f"https://www.youtube.com/playlist?list={lid}"])
    tid = str(task["task_id"])
    pl_dir = ws / "cache" / "playlists" / lid
    pl_st = rs._default_playlist_state(lid, task_id=tid, expanded_for_task=tid, stage="processing_videos")
    pl_st["title"] = "Copy PL"
    pl_st["entries"] = [{"index": 1, "video_id": vid, "status": "pending", "verdict": None, "note_path": None, "error": None, "refresh_blocked": False}]
    vc.atomic_write_json(pl_dir / "state.json", pl_st)

    assert _run_cli(ws, ["publish-video", f"--video-id={vid}", "--transcript-chars=100", f"--list-id={lid}"], capsys)[0] == 1
    assert _run_cli(ws, ["publish-playlist", f"--list-id={lid}"], capsys)[0] == 1
    assert _run_cli(ws, ["copy-video-bundle", f"--video-id={vid}", "--source=output/missing/x.md", f"--list-id={lid}"], capsys)[0] == 1
    assert list((ws / "output").iterdir()) == []
    assert json.loads((pl_dir / "state.json").read_text(encoding="utf-8"))["bundle_dir"] is None

    src_rel = "output/2026_12_17-16_00-src_vid/src_vid.md"
    vc.atomic_write_text(ws / src_rel, _valid_video_digest(vid, status="partial", verdict="READ_ONLY"))
    (ws / "output/2026_12_17-16_00-src_vid/assets").mkdir(parents=True)
    (ws / "output/2026_12_17-16_00-src_vid/assets/cover.jpg").write_bytes(_JPG_BYTES)
    vc.atomic_write_json(ws / "cache" / vid / "state.json", rs._default_video_state(vid, stage="published", task_id="OLD"))
    vstate_before = (ws / "cache" / vid / "state.json").read_text(encoding="utf-8")

    orig_is_symlink = Path.is_symlink
    for bad_target in (
        ws / src_rel,
        ws / "output/2026_12_17-16_00-src_vid/assets",
        ws / "output/2026_12_17-16_00-src_vid/assets/cover.jpg",
    ):
        monkeypatch.setattr(Path, "is_symlink", lambda self, _t=bad_target: True if self == _t else orig_is_symlink(self))
        assert _run_cli(ws, ["copy-video-bundle", f"--video-id={vid}", f"--source={src_rel}", f"--list-id={lid}"], capsys)[0] == 1
        monkeypatch.undo()
    assert json.loads((pl_dir / "state.json").read_text(encoding="utf-8"))["bundle_dir"] is None

    assert _run_cli(ws, ["copy-video-bundle", f"--video-id={vid}", f"--source={src_rel}"], capsys)[0] == 1
    flat = ws / "output/flat.md"
    vc.atomic_write_text(flat, _valid_video_digest(vid))
    assert _run_cli(ws, ["copy-video-bundle", f"--video-id={vid}", "--source=output/flat.md", f"--list-id={lid}"], capsys)[0] == 1
    flat.unlink()
    inc_src = "output/2026_12_17-16_01-inc/inc.md"
    vc.atomic_write_text(ws / inc_src, _valid_video_digest(vid, status="incomplete", verdict="INCOMPLETE", transcript_source="none", duration="unknown"))
    assert _run_cli(ws, ["copy-video-bundle", f"--video-id={vid}", f"--source={inc_src}", f"--list-id={lid}"], capsys)[0] == 1
    _shutil.rmtree((ws / inc_src).parent)

    rc, out, _ = _run_cli(
        ws,
        ["copy-video-bundle", f"--video-id={vid}", f"--source={src_rel}", f"--list-id={lid}", f"--task-id={tid}", "--published-at=2026-12-17T18:00:00+07:00", "--refresh-blocked"],
        capsys,
    )
    assert rc == 0
    dst_rel = "output/2026_12_17-18_00-playlist-copy_pl/2026_12_17-16_00-src_vid/src_vid.md"
    assert out["published_path"] == dst_rel
    assert (ws / dst_rel).is_file() and (ws / src_rel).is_file()
    assert (ws / "output/2026_12_17-18_00-playlist-copy_pl/2026_12_17-16_00-src_vid/assets/cover.jpg").read_bytes() == _JPG_BYTES
    assert (ws / "cache" / vid / "state.json").read_text(encoding="utf-8") == vstate_before
    pl_after = json.loads((pl_dir / "state.json").read_text(encoding="utf-8"))
    assert pl_after["entries"][0]["status"] == "skipped" and pl_after["entries"][0]["refresh_blocked"] is True
    task_after = json.loads((ws / "cache" / "tasks" / f"{tid}.json").read_text(encoding="utf-8"))
    assert "refresh_blocked=true" in task_after["events"][-1]["detail"]

    vc.atomic_write_text(ws / dst_rel, _valid_video_digest(vid, status="complete", verdict="WATCH"))
    rc_idem, out_idem, _ = _run_cli(ws, ["copy-video-bundle", f"--video-id={vid}", f"--source={src_rel}", f"--list-id={lid}"], capsys)
    assert rc_idem == 0 and out_idem["published_path"] == dst_rel
    assert 'status: "complete"' in (ws / dst_rel).read_text(encoding="utf-8")

    rc_ow, out_ow, _ = _run_cli(ws, ["copy-video-bundle", f"--video-id={vid}", f"--source={src_rel}", f"--list-id={lid}", "--overwrite"], capsys)
    assert rc_ow == 0 and out_ow["published_path"] == dst_rel
    assert 'status: "partial"' in (ws / dst_rel).read_text(encoding="utf-8")

    vc.atomic_write_text(ws / dst_rel, _valid_video_digest(vid, status="incomplete", verdict="INCOMPLETE", transcript_source="none", duration="unknown"))
    rc_inc_ow, _, _ = _run_cli(ws, ["copy-video-bundle", f"--video-id={vid}", f"--source={src_rel}", f"--list-id={lid}"], capsys)
    assert rc_inc_ow == 0 and 'status: "partial"' in (ws / dst_rel).read_text(encoding="utf-8")

    _shutil.rmtree(ws / "output/2026_12_17-16_00-src_vid")
    _, rev_t = rs.init_task(ws, [vid])
    rtid = str(rev_t["task_id"])
    rc_rev, out_rev, _ = _run_cli(ws, ["copy-video-bundle", f"--video-id={vid}", f"--source={dst_rel}", f"--task-id={rtid}"], capsys)
    assert rc_rev == 0 and out_rev["published_path"] == src_rel
    rev_state = json.loads((ws / "cache" / vid / "state.json").read_text(encoding="utf-8"))
    assert rev_state["stage"] == "skipped_existing" and rev_state["digest_status"] == "partial"
    rev_task = json.loads((ws / "cache" / "tasks" / f"{rtid}.json").read_text(encoding="utf-8"))
    assert rev_task["targets"][0]["status"] == "skipped"

    # OSError while copying into staging dir cleans .staging.* and returns structured JSON exit 1
    with monkeypatch.context() as mp:
        mp.setattr(wo, "_atomic_copy_file", lambda *a, **kw: (_ for _ in ()).throw(OSError("disk full")))
        rc_cp_err, out_cp_err, _ = _run_cli(
            ws, ["copy-video-bundle", f"--video-id={vid}", f"--source={dst_rel}", "--overwrite"], capsys
        )
        assert rc_cp_err == 1 and out_cp_err["stage"] == "bundle_swap" and "disk full" in out_cp_err["error"]
        assert not list((ws / "output").glob("*.staging.*"))
