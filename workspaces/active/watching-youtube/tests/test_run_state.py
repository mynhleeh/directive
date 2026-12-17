import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

import run_state as rs
import video_common as vc


def _init_workspace(tmp_path: Path) -> Path:
    ws = tmp_path / "ws"
    (ws / ".agents" / "skills" / "youtube-watch" / "scripts").mkdir(parents=True)
    (ws / "pyproject.toml").write_text('[project]\nname = "watching-youtube"\n', encoding="utf-8")
    (ws / "output").mkdir(parents=True)
    (ws / "cache" / "tasks").mkdir(parents=True)
    return ws


def _write_video_draft(ws: Path, video_id: str, text: str = "# Draft\n") -> tuple[Path, str]:
    draft = ws / "cache" / video_id / "digest.draft.md"
    vc.atomic_write_text(draft, text)
    return draft, vc.sha256_file(draft)


def _write_playlist_draft(ws: Path, list_id: str, text: str = "# Playlist Draft\n") -> tuple[Path, str]:
    draft = ws / "cache" / "playlists" / list_id / "playlist_digest.draft.md"
    vc.atomic_write_text(draft, text)
    return draft, vc.sha256_file(draft)


def _write_validator_ok(
    reviews_dir: Path,
    round_num: int,
    draft_sha256: str,
    ok: bool = True,
) -> Path:
    path = reviews_dir / f"validator_round_{round_num:02d}.json"
    vc.atomic_write_json(
        path,
        {
            "round": round_num,
            "ok": ok,
            "draft_sha256": draft_sha256,
            "errors": [] if ok else [{"code": "ERR"}],
            "warnings": [],
        },
    )
    return path


def _setup_chunks(ws: Path, video_id: str, count: int) -> list[str]:
    vdir = ws / "cache" / video_id
    transcript = vdir / "raw_note.md"
    vc.atomic_write_text(transcript, "00:00:01 hello world\n")
    t_sha = vc.sha256_file(transcript)
    chunks_dir = vdir / "chunks"
    chunks_dir.mkdir(parents=True, exist_ok=True)
    pad = max(2, len(str(count)))
    entries = []
    expected_items: list[str] = []
    for i in range(1, count + 1):
        fname = f"chunk_{i:0{pad}d}.md"
        vc.atomic_write_text(chunks_dir / fname, f"chunk {i}\n")
        entries.append({"file": fname, "start": i * 10, "end": i * 10 + 9, "chars": 7, "chapter": None})
        expected_items.append(f"cache/{video_id}/chunks/{fname}")
    vc.atomic_write_json(
        chunks_dir / "index.json",
        {
            "video_id": video_id,
            "transcript_path": f"cache/{video_id}/raw_note.md",
            "transcript_sha256": t_sha,
            "chunk_count": count,
            "chunks": entries,
        },
    )
    return expected_items


def _setup_published_playlist(
    ws: Path,
    list_id: str,
    published_count: int,
    *,
    task_id: str | None = None,
    stage: str = "validated",
) -> list[str]:
    pl_slug = list_id.lower()
    pl_folder = f"2026_12_17-10_00-playlist-{pl_slug}"
    bundle_dir = f"output/{pl_folder}"
    entries = []
    expected_items: list[str] = []
    for idx in range(1, published_count + 1):
        vid = f"vid{idx:08d}"
        note_rel = f"{bundle_dir}/2026_12_17-10_{idx:02d}-video_{idx}/video_{idx}.md"
        vc.atomic_write_text(
            ws / note_rel,
            f'---\nvideo_id: "{vid}"\nstatus: "complete"\nverdict: "WATCH"\n---\n\nBody\n',
        )
        entries.append(
            {
                "index": idx,
                "video_id": vid,
                "title": f"Video {idx}",
                "url": f"https://youtu.be/{vid}",
                "status": "complete",
                "verdict": "WATCH",
                "note_path": note_rel,
                "error": None,
                "refresh_blocked": False,
            }
        )
        expected_items.append(note_rel)
    vc.atomic_write_json(
        ws / "cache" / "playlists" / list_id / "state.json",
        {
            "schema_version": 2,
            "list_id": list_id,
            "task_id": task_id,
            "expanded_for_task": task_id,
            "title": "Demo Playlist",
            "channel": "Demo",
            "url": f"https://www.youtube.com/playlist?list={list_id}",
            "bundle_dir": bundle_dir,
            "bundle_slug": pl_slug,
            "stage": stage,
            "updated_at": "2026-12-17T10:00:00+07:00",
            "entries": entries,
            "entries_changed": False,
            "review_round": 0,
            "review_slice_size": None,
            "last_validator_round": 1 if stage == "validated" else 0,
            "last_review_path": None,
            "last_review_verdict": None,
            "last_review_draft_sha256": None,
            "last_defect_signature": None,
            "stagnant_rounds": 0,
            "published_path": None,
        },
    )
    return expected_items


def _setup_video_state(
    ws: Path,
    video_id: str,
    *,
    task_id: str | None = None,
    cleaned_for_task: str | None = None,
    stage: str = "init",
    review_round: int = 0,
    review_slice_size: int | None = None,
) -> Path:
    path = ws / "cache" / video_id / "state.json"
    vc.atomic_write_json(
        path,
        {
            "schema_version": 2,
            "video_id": video_id,
            "task_id": task_id,
            "cleaned_for_task": cleaned_for_task,
            "stage": stage,
            "updated_at": "2026-12-17T10:00:00+07:00",
            "refresh": False,
            "force_asr": False,
            "completed_visual_passes": [],
            "review_round": review_round,
            "review_slice_size": review_slice_size,
            "last_review_path": None,
            "last_review_verdict": None,
            "last_review_draft_sha256": None,
            "last_validator_round": 1 if stage == "validated" else 0,
            "last_defect_signature": None,
            "stagnant_rounds": 0,
            "published_path": None,
            "verdict": None,
            "digest_status": None,
            "transcript_source": None,
            "error": None,
        },
    )
    return path


def _run_cli(ws: Path, *args: str, safepath: bool = False) -> subprocess.CompletedProcess[str]:
    script = Path(rs.__file__).resolve()
    env = dict(os.environ)
    if safepath:
        env["PYTHONSAFEPATH"] = "1"
    return subprocess.run(
        [sys.executable, "-B", str(script), "--workspace-root", str(ws), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        env=env,
        check=False,
    )


# ---------------------------------------------------------------------------
# 1. init-task: sequential IDs, invalid_input guard, deduplication, supersede
# ---------------------------------------------------------------------------


def test_init_task_sequential_ids_dedup_reuse_and_supersede(tmp_path):
    ws = _init_workspace(tmp_path)

    r1 = _run_cli(
        ws,
        "init-task",
        "--input=https://youtu.be/fQbBPa0ADvs",
        "--input=fQbBPa0ADvs",
        "--input=-abcDEF1234",
    )
    assert r1.returncode == 0, r1.stderr
    d1 = json.loads(r1.stdout)
    assert d1["task_id"].endswith("-001")
    assert d1["kind"] == "batch"
    assert [t["id"] for t in d1["targets"]] == ["fQbBPa0ADvs", "-abcDEF1234"]
    assert d1["reused"] is False

    # Same normalized set (different order) + same options reuses existing task
    r_reuse = _run_cli(
        ws,
        "init-task",
        "--input=-abcDEF1234",
        "--input=https://www.youtube.com/watch?v=fQbBPa0ADvs",
    )
    assert r_reuse.returncode == 0, r_reuse.stderr
    d_reuse = json.loads(r_reuse.stdout)
    assert d_reuse["task_id"] == d1["task_id"]
    assert d_reuse["reused"] is True

    # Changed options (--refresh) supersedes prior task and allocates -002
    r2 = _run_cli(
        ws,
        "init-task",
        "--input=fQbBPa0ADvs",
        "--input=-abcDEF1234",
        "--refresh",
    )
    assert r2.returncode == 0, r2.stderr
    d2 = json.loads(r2.stdout)
    assert d2["task_id"].endswith("-002")
    assert d2["reused"] is False
    assert d1["task_id"] in d2["superseded_task_ids"]

    old_task = json.loads((ws / "cache" / "tasks" / f"{d1['task_id']}.json").read_text(encoding="utf-8"))
    assert old_task["status"] == "superseded"
    old_md = (ws / "cache" / "tasks" / old_task["md_filename"]).read_text(encoding="utf-8")
    assert 'status: "superseded"' in old_md

    active = json.loads((ws / "cache" / "active_run.json").read_text(encoding="utf-8"))
    assert active["active_task_id"] == d2["task_id"]


def test_init_task_zero_valid_targets_leaves_active_run_untouched(tmp_path):
    ws = _init_workspace(tmp_path)
    seed_active = {
        "schema_version": 2,
        "active_task_id": "TASK-2026-12-17-001",
        "active_task_md": "cache/tasks/TASK-2026-12-17-001_demo.md",
        "active_task_json": "cache/tasks/TASK-2026-12-17-001.json",
        "last_completed_task_id": None,
        "updated_at": "2026-12-17T09:00:00+07:00",
    }
    vc.atomic_write_json(ws / "cache" / "active_run.json", seed_active)

    res = _run_cli(
        ws,
        "init-task",
        "--input=https://www.youtube.com/@somechannel",
        "--input=https://www.youtube.com/playlist?list=RD1234567890",
    )
    assert res.returncode == 2
    payload = json.loads(res.stdout)
    assert payload["status"] == "invalid_input"
    assert payload["task_id"] is None
    assert len(payload["invalid_inputs"]) == 2
    assert list((ws / "cache" / "tasks").iterdir()) == []
    assert json.loads((ws / "cache" / "active_run.json").read_text(encoding="utf-8")) == seed_active


def test_init_task_expand_watch_playlist_creates_playlist_kind(tmp_path):
    ws = _init_workspace(tmp_path)
    res = _run_cli(
        ws,
        "init-task",
        "--input=https://www.youtube.com/watch?v=fQbBPa0ADvs&list=PL1234567890",
        "--expand-watch-playlist",
    )
    assert res.returncode == 0, res.stderr
    data = json.loads(res.stdout)
    assert data["kind"] == "playlist"
    assert data["targets"][0]["kind"] == "playlist"
    assert data["targets"][0]["id"] == "PL1234567890"


# ---------------------------------------------------------------------------
# 2. compute_review_expectation & windowed slice naming / slice-size checks
# ---------------------------------------------------------------------------


def test_compute_review_expectation_thresholds_and_bounds(tmp_path):
    ws = _init_workspace(tmp_path)
    vid = "fQbBPa0ADvs"

    # Missing chunks/index.json (INCOMPLETE) -> ([], 1, 5)
    assert rs.compute_review_expectation(ws, "video", vid) == ([], 1, 5)

    # 6 chunks -> single-call (1 slice)
    items_6 = _setup_chunks(ws, vid, 6)
    assert rs.compute_review_expectation(ws, "video", vid) == (items_6, 1, 5)

    # 7 chunks -> 2 slices ([5, 2])
    items_7 = _setup_chunks(ws, vid, 7)
    assert rs.compute_review_expectation(ws, "video", vid) == (items_7, 2, 5)

    # 12 chunks with slice_size=3 -> 4 slices
    items_12 = _setup_chunks(ws, vid, 12)
    assert rs.compute_review_expectation(ws, "video", vid, slice_size=3) == (items_12, 4, 3)

    # Out-of-bounds slice sizes
    with pytest.raises(ValueError):
        rs.compute_review_expectation(ws, "video", vid, slice_size=0)
    with pytest.raises(ValueError):
        rs.compute_review_expectation(ws, "video", vid, slice_size=6)

    list_id = "PL1234567890"
    items_15 = _setup_published_playlist(ws, list_id, 15)
    assert rs.compute_review_expectation(ws, "playlist", list_id) == (items_15, 1, 12)

    items_16 = _setup_published_playlist(ws, list_id, 16)
    assert rs.compute_review_expectation(ws, "playlist", list_id) == (items_16, 2, 12)

    with pytest.raises(ValueError):
        rs.compute_review_expectation(ws, "playlist", list_id, slice_size=13)


def test_105_slices_padding_and_persisted_slice_size_across_resume_and_pass(tmp_path):
    ws = _init_workspace(tmp_path)
    r_init = _run_cli(ws, "init-task", "--input=fQbBPa0ADvs")
    task_id = json.loads(r_init.stdout)["task_id"]

    vid = "fQbBPa0ADvs"
    items_12 = _setup_chunks(ws, vid, 12)
    draft_path, draft_sha = _write_video_draft(ws, vid, "# Valid 12-chunk draft\n")
    _setup_video_state(ws, vid, task_id=task_id, stage="staged")
    rs.mark_validated(ws, "video", vid, round_num=1, task_id=task_id)
    _write_validator_ok(ws / "cache" / vid / "reviews", 1, draft_sha)

    # First resolve-resume with --slice-size=3 persists review_slice_size=3
    res1 = rs.resolve_resume(ws, slice_size=3)
    assert res1["next_action"] == "verify_video_slice"
    assert res1["slice"] == 1
    assert res1["total_slices"] == 4
    assert res1["slice_size"] == 3
    assert res1["slice_items"] == items_12[0:3]

    state_after_res1 = json.loads((ws / "cache" / vid / "state.json").read_text(encoding="utf-8"))
    assert state_after_res1["review_slice_size"] == 3

    # Record slices 1 and 2 via CLI (slice 2 omits --slice-size, reusing persisted 3)
    for s_num in (1, 2):
        chunk_slice = items_12[(s_num - 1) * 3 : s_num * 3]
        r_slice = _run_cli(
            ws,
            "record-review-slice",
            f"--target-id={vid}",
            f"--slice={s_num}",
            f"--items-json={json.dumps(chunk_slice)}",
            "--summary=ok",
        )
        assert r_slice.returncode == 0, r_slice.stderr

    # Conflicting mid-round --slice-size=4 must exit 2
    r_conflict = _run_cli(
        ws,
        "record-review-slice",
        f"--target-id={vid}",
        "--slice=3",
        "--slice-size=4",
        f"--items-json={json.dumps(items_12[6:9])}",
    )
    assert r_conflict.returncode == 2

    # Resume after crash (without --slice-size) still knows 4 slices and schedules slice 3
    res2 = rs.resolve_resume(ws)
    assert res2["next_action"] == "verify_video_slice"
    assert res2["slice"] == 3
    assert res2["total_slices"] == 4
    assert res2["slice_size"] == 3

    # Finish slices 3 and 4
    for s_num in (3, 4):
        chunk_slice = items_12[(s_num - 1) * 3 : s_num * 3]
        r_slice = _run_cli(
            ws,
            "record-review-slice",
            f"--target-id={vid}",
            f"--slice={s_num}",
            f"--items-json={json.dumps(chunk_slice)}",
            "--summary=ok",
        )
        assert r_slice.returncode == 0, r_slice.stderr

    res_final = rs.resolve_resume(ws)
    assert res_final["next_action"] == "verify_video"
    assert res_final["total_slices"] == 4
    assert len(res_final["slice_files"]) == 4

    # Record PASS: MUST keep review_slice_size == 3 intact so verify_publish_gate passes!
    r_pass = _run_cli(
        ws,
        "record-review",
        f"--target-id={vid}",
        "--verdict=PASS",
        "--total-slices=4",
        "--summary=clean",
    )
    assert r_pass.returncode == 0, r_pass.stderr

    state_verified = json.loads((ws / "cache" / vid / "state.json").read_text(encoding="utf-8"))
    assert state_verified["stage"] == "verified"
    assert state_verified["review_round"] == 1
    assert state_verified["review_slice_size"] == 3

    gate_ok, gate_reasons, gate_review = rs.verify_publish_gate(ws, "video", vid, draft_path)
    assert gate_ok is True, gate_reasons
    assert gate_reasons == []
    assert gate_review is not None and gate_review["total_slices"] == 4

    # Pre-publish crash recovery still computes 4 slices and schedules publish_video (round == 1)
    res_pub = rs.resolve_resume(ws)
    assert res_pub["next_action"] == "publish_video"
    assert res_pub["round"] == 1

    # sync_parent_after_publish resets review_slice_size once committed to published
    state_verified["stage"] = "published"
    state_verified["published_path"] = "output/2026_12_17-10_00-demo/demo.md"
    vc.atomic_write_json(ws / "cache" / vid / "state.json", state_verified)
    rs.sync_parent_after_publish(
        ws,
        "video",
        vid,
        "published",
        "output/2026_12_17-10_00-demo/demo.md",
        "WATCH",
        "complete",
        task_id=task_id,
    )
    state_published = json.loads((ws / "cache" / vid / "state.json").read_text(encoding="utf-8"))
    assert state_published["review_slice_size"] is None

    # 105 slices zero-padding (P5d / Review Focus #3)
    vid_105 = "abc123XYZ01"
    _setup_chunks(ws, vid_105, 105)
    _, sha_105 = _write_video_draft(ws, vid_105, "# 105 chunks\n")
    _setup_video_state(ws, vid_105, stage="validated", review_slice_size=1)
    _write_validator_ok(ws / "cache" / vid_105 / "reviews", 1, sha_105)
    r_105 = _run_cli(ws, "record-review-slice", f"--target-id={vid_105}", "--slice=4", "--slice-size=1")
    assert r_105.returncode == 0, r_105.stderr
    assert (ws / "cache" / vid_105 / "reviews" / "round_01_slice_004.json").is_file()


# ---------------------------------------------------------------------------
# 3. record-review validation, defect merge, round counter & stagnation
# ---------------------------------------------------------------------------


def test_record_review_rejects_bad_rounds_validators_slices_and_pass_with_defects(tmp_path):
    ws = _init_workspace(tmp_path)
    vid = "fQbBPa0ADvs"
    items = _setup_chunks(ws, vid, 7)  # threshold 6 -> 2 slices ([5, 2])
    draft_path, draft_sha = _write_video_draft(ws, vid, "# Draft\n")
    _setup_video_state(ws, vid, stage="validated")
    reviews_dir = ws / "cache" / vid / "reviews"

    # Missing validator JSON rejects record-review-slice and record-review
    assert _run_cli(ws, "record-review-slice", f"--target-id={vid}", "--slice=1").returncode == 2
    assert _run_cli(ws, "record-review", f"--target-id={vid}", "--verdict=PASS").returncode == 2

    # Failed validator JSON (ok=False) rejects
    _write_validator_ok(reviews_dir, 1, draft_sha, ok=False)
    assert _run_cli(ws, "record-review-slice", f"--target-id={vid}", "--slice=1").returncode == 2

    # Valid validator for round 1
    _write_validator_ok(reviews_dir, 1, draft_sha, ok=True)

    # Wrong --round (e.g. 2 when review_round == 0 -> expected 1) exits 2
    assert _run_cli(ws, "record-review-slice", f"--target-id={vid}", "--slice=1", "--round=2").returncode == 2

    # Record slice 1 with duplicate/missing item and verify record-review catches it
    assert _run_cli(
        ws,
        "record-review-slice",
        f"--target-id={vid}",
        "--slice=1",
        f"--items-json={json.dumps(items[0:4] + [items[0]])}",
    ).returncode == 0
    assert _run_cli(
        ws,
        "record-review-slice",
        f"--target-id={vid}",
        "--slice=2",
        f"--items-json={json.dumps(items[5:7])}",
    ).returncode == 0
    # Under-reported --total-slices rejected
    assert _run_cli(ws, "record-review", f"--target-id={vid}", "--verdict=PASS", "--total-slices=1").returncode == 2
    # Missing/duplicate combined items rejected
    assert _run_cli(ws, "record-review", f"--target-id={vid}", "--verdict=PASS", "--total-slices=2").returncode == 2

    # Fix slice 1 items, but put a defect in slice 2 -> PASS must be rejected!
    assert _run_cli(
        ws,
        "record-review-slice",
        f"--target-id={vid}",
        "--slice=1",
        f"--items-json={json.dumps(items[0:5])}",
    ).returncode == 0
    defect_a = {
        "id": "D1",
        "category": "factual",
        "severity": "major",
        "location": "Section 3",
        "claim": "Wrong flag",
        "evidence": "Chunk 6 says --foo",
        "fix_hint": "Change to --foo",
    }
    assert _run_cli(
        ws,
        "record-review-slice",
        f"--target-id={vid}",
        "--slice=2",
        f"--items-json={json.dumps(items[5:7])}",
        f"--defects-json={json.dumps([defect_a])}",
    ).returncode == 0

    assert _run_cli(ws, "record-review", f"--target-id={vid}", "--verdict=PASS").returncode == 2

    # Passing --round=2 when review_round == 0 must be rejected
    assert _run_cli(ws, "record-review", f"--target-id={vid}", "--verdict=FAIL", "--round=2").returncode == 2


def test_record_review_fail_merges_slice_defects_and_tracks_stagnation_and_rounds(tmp_path):
    ws = _init_workspace(tmp_path)
    vid = "fQbBPa0ADvs"
    items = _setup_chunks(ws, vid, 7)
    _write_video_draft(ws, vid, "# Round 1\n")
    _setup_video_state(ws, vid, stage="staged", review_slice_size=4)
    reviews_dir = ws / "cache" / vid / "reviews"

    # Repeated mark_validated keeps review_round == 0 (active round 1)
    s_val1 = rs.mark_validated(ws, "video", vid, round_num=1)
    s_val2 = rs.mark_validated(ws, "video", vid, round_num=1)
    assert s_val1["review_round"] == 0 and s_val2["review_round"] == 0

    _, sha1 = _write_video_draft(ws, vid, "# Round 1\n")
    _write_validator_ok(reviews_dir, 1, sha1, ok=True)

    d1 = {
        "id": "D1",
        "category": "factual",
        "severity": "major",
        "location": "Section 3",
        "claim": "Wrong number",
        "evidence": "Chunk 2 says 42",
        "fix_hint": "Use 42",
    }
    d2 = {
        "id": "D2",
        "category": "coverage",
        "severity": "minor",
        "location": "Section 4",
        "claim": "Missing benchmark",
        "evidence": "Chunk 7 covers bench",
        "fix_hint": "Add bench",
    }
    assert _run_cli(
        ws,
        "record-review-slice",
        f"--target-id={vid}",
        "--slice=1",
        f"--items-json={json.dumps(items[0:4])}",
        f"--defects-json={json.dumps([d1])}",
    ).returncode == 0
    assert _run_cli(
        ws,
        "record-review-slice",
        f"--target-id={vid}",
        "--slice=2",
        f"--items-json={json.dumps(items[4:7])}",
        f"--defects-json={json.dumps([d2])}",
    ).returncode == 0

    # Caller repeats d1 (duplicate tuple) on FAIL -> merged & deduplicated to [d1, d2]
    r_fail1 = _run_cli(
        ws,
        "record-review",
        f"--target-id={vid}",
        "--verdict=FAIL",
        f"--defects-json={json.dumps([d1])}",
        "--summary=2 defects",
    )
    assert r_fail1.returncode == 0, r_fail1.stderr
    round1 = json.loads((reviews_dir / "round_01.json").read_text(encoding="utf-8"))
    assert len(round1["defects"]) == 2
    sig1 = round1["defect_signature"]
    assert len(sig1) == 64

    st1 = json.loads((ws / "cache" / vid / "state.json").read_text(encoding="utf-8"))
    assert st1["review_round"] == 1
    assert st1["stagnant_rounds"] == 0
    assert st1["review_slice_size"] is None  # reset on FAIL so round 2 can pick new size!

    # Round 2: cosmetic edit changes draft_sha256, same defect signature repeats -> stagnant_rounds == 1
    _, sha2 = _write_video_draft(ws, vid, "# Round 2 cosmetic\n")
    rs.mark_validated(ws, "video", vid, round_num=2)
    _write_validator_ok(reviews_dir, 2, sha2, ok=True)
    # Round 2 uses default slice size 5 (since FAIL reset review_slice_size to null!)
    assert _run_cli(
        ws,
        "record-review-slice",
        f"--target-id={vid}",
        "--slice=1",
        f"--items-json={json.dumps(items[0:5])}",
        f"--defects-json={json.dumps([d1])}",
    ).returncode == 0
    assert _run_cli(
        ws,
        "record-review-slice",
        f"--target-id={vid}",
        "--slice=2",
        f"--items-json={json.dumps(items[5:7])}",
        f"--defects-json={json.dumps([d2])}",
    ).returncode == 0
    assert _run_cli(ws, "record-review", f"--target-id={vid}", "--verdict=FAIL").returncode == 0
    st2 = json.loads((ws / "cache" / vid / "state.json").read_text(encoding="utf-8"))
    assert st2["review_round"] == 2
    assert st2["stagnant_rounds"] == 1

    # Round 3: same signature again -> stagnant_rounds == 2
    _, sha3 = _write_video_draft(ws, vid, "# Round 3 cosmetic\n")
    rs.mark_validated(ws, "video", vid, round_num=3)
    _write_validator_ok(reviews_dir, 3, sha3, ok=True)
    assert _run_cli(
        ws,
        "record-review-slice",
        f"--target-id={vid}",
        "--slice=1",
        f"--items-json={json.dumps(items[0:5])}",
        f"--defects-json={json.dumps([d1, d2])}",
    ).returncode == 0
    assert _run_cli(
        ws,
        "record-review-slice",
        f"--target-id={vid}",
        "--slice=2",
        f"--items-json={json.dumps(items[5:7])}",
    ).returncode == 0
    assert _run_cli(ws, "record-review", f"--target-id={vid}", "--verdict=FAIL").returncode == 0
    st3 = json.loads((ws / "cache" / vid / "state.json").read_text(encoding="utf-8"))
    assert st3["stagnant_rounds"] == 2

    # Round 4: new defect signature resets stagnant_rounds to 0
    d3 = {
        "id": "D3",
        "category": "visual",
        "severity": "major",
        "location": "Section 2",
        "claim": "Chart misread",
        "evidence": "Frame shows 90%",
        "fix_hint": "Fix to 90%",
    }
    _, sha4 = _write_video_draft(ws, vid, "# Round 4 fixed d1 d2\n")
    rs.mark_validated(ws, "video", vid, round_num=4)
    _write_validator_ok(reviews_dir, 4, sha4, ok=True)
    assert _run_cli(
        ws,
        "record-review-slice",
        f"--target-id={vid}",
        "--slice=1",
        f"--items-json={json.dumps(items[0:5])}",
        f"--defects-json={json.dumps([d3])}",
    ).returncode == 0
    assert _run_cli(
        ws,
        "record-review-slice",
        f"--target-id={vid}",
        "--slice=2",
        f"--items-json={json.dumps(items[5:7])}",
    ).returncode == 0
    assert _run_cli(ws, "record-review", f"--target-id={vid}", "--verdict=FAIL").returncode == 0
    st4 = json.loads((ws / "cache" / vid / "state.json").read_text(encoding="utf-8"))
    assert st4["stagnant_rounds"] == 0

    # Trying to overwrite round 1 fails with exit 2
    assert _run_cli(ws, "record-review", f"--target-id={vid}", "--verdict=PASS", "--round=1").returncode == 2


def test_single_call_incomplete_draft_accepts_total_slices_0_or_1_or_omitted(tmp_path):
    ws = _init_workspace(tmp_path)
    vid = "fQbBPa0ADvs"
    draft_path, draft_sha = _write_video_draft(ws, vid, "# INCOMPLETE draft\n")
    _setup_video_state(ws, vid, stage="validated")
    _write_validator_ok(ws / "cache" / vid / "reviews", 1, draft_sha, ok=True)

    r_pass = _run_cli(
        ws,
        "record-review",
        f"--target-id={vid}",
        "--verdict=PASS",
        "--total-slices=0",
        "--summary=incomplete sentinel verified",
    )
    assert r_pass.returncode == 0, r_pass.stderr
    ok, reasons, review = rs.verify_publish_gate(ws, "video", vid, draft_path)
    assert ok is True, reasons
    assert review["total_slices"] == 0


# ---------------------------------------------------------------------------
# 4. resolve-resume, crash recovery, reconciliation, clean-first & playlists
# ---------------------------------------------------------------------------


def test_resolve_resume_precedence_and_blocked_retry(tmp_path):
    ws = _init_workspace(tmp_path)
    t1 = json.loads(_run_cli(ws, "init-task", "--input=fQbBPa0ADvs").stdout)
    t2 = json.loads(_run_cli(ws, "init-task", "--input=-abcDEF1234").stdout)

    # Mark t1 blocked via finalize-task
    r_blk = _run_cli(
        ws,
        "finalize-task",
        f"--task-id={t1['task_id']}",
        "--status=blocked",
        "--reason=IpBlocked from YouTube",
    )
    assert r_blk.returncode == 0, r_blk.stderr

    # Precedence 1: --task (full md path, basename, ID, ID prefix) wins over active_run.json (t1)
    res_md = rs.resolve_resume(ws, task_ref=str(ws / t2["task_md"]))
    assert res_md["task_id"] == t2["task_id"]
    assert res_md["next_action"] == "process_video"

    res_basename = rs.resolve_resume(ws, task_ref=Path(t2["task_md"]).name)
    assert res_basename["task_id"] == t2["task_id"]

    res_id = rs.resolve_resume(ws, task_ref=t2["task_id"])
    assert res_id["task_id"] == t2["task_id"]

    # Unique ID/slug prefix also resolves unambiguously
    res_prefix = rs.resolve_resume(ws, task_ref=f"{t2['task_id']}_")
    assert res_prefix["task_id"] == t2["task_id"]

    # Precedence 2: --input matches blocked t1
    res_inp = rs.resolve_resume(ws, input_ref="https://youtu.be/fQbBPa0ADvs")
    assert res_inp["task_id"] == t1["task_id"]
    assert res_inp["next_action"] == "blocked_task"
    assert "IpBlocked" in str(res_inp["blocked_reason"])

    # Precedence 3: bare active_run.json (currently points to t1 blocked)
    res_bare = rs.resolve_resume(ws)
    assert res_bare["task_id"] == t1["task_id"]
    assert res_bare["next_action"] == "blocked_task"

    # --retry-blocked unblocks t1 and schedules process_video
    res_retry = rs.resolve_resume(ws, retry_blocked=True)
    assert res_retry["task_id"] == t1["task_id"]
    assert res_retry["status"] == "in_progress"
    assert res_retry["next_action"] == "process_video"


def test_resolve_resume_crash_recovery_tmp_assets_and_slices(tmp_path):
    ws = _init_workspace(tmp_path)
    t = json.loads(_run_cli(ws, "init-task", "--input=fQbBPa0ADvs").stdout)
    task_id = t["task_id"]
    vid = "fQbBPa0ADvs"

    # Orphan .tmp in cache/ vs protected cache/hf/ and cache/uv/
    (ws / "cache" / "hf").mkdir(parents=True, exist_ok=True)
    (ws / "cache" / "uv").mkdir(parents=True, exist_ok=True)
    hf_tmp = ws / "cache" / "hf" / "keep.tmp"
    uv_tmp = ws / "cache" / "uv" / "keep.tmp"
    stray_tmp = ws / "cache" / vid / ".state.json.deadbeef.tmp"
    stray_tmp.parent.mkdir(parents=True, exist_ok=True)
    hf_tmp.write_text("hf", encoding="utf-8")
    uv_tmp.write_text("uv", encoding="utf-8")
    stray_tmp.write_text("corrupt", encoding="utf-8")

    # Windows mid-swap bundle crash: output/<bundle> missing, .backup.<32hex> and .staging.<32hex> present
    hex_b = "0" * 32
    hex_s = "a" * 32
    bundle_name = "2026_12_17-10_00-demo"
    backup_dir = ws / "output" / f".{bundle_name}.backup.{hex_b}"
    staging_dir = ws / "output" / f".{bundle_name}.staging.{hex_s}"
    (backup_dir / "assets").mkdir(parents=True)
    staging_dir.mkdir(parents=True)
    (backup_dir / "assets" / "frame_01.jpg").write_bytes(b"jpgdata")
    (staging_dir / "partial.jpg").write_bytes(b"partial")

    # 7 chunks, slices 1..5 at slice_size=1, corrupt slice 4 while slice 5 intact
    items = _setup_chunks(ws, vid, 7)
    _, draft_sha = _write_video_draft(ws, vid, "# Draft v1\n")
    _setup_video_state(ws, vid, task_id=task_id, stage="validated", review_slice_size=1)
    reviews_dir = ws / "cache" / vid / "reviews"
    _write_validator_ok(reviews_dir, 1, draft_sha, ok=True)
    for s in (1, 2, 3, 5):
        vc.atomic_write_json(
            reviews_dir / rs.slice_filename(1, s, 7),
            {
                "round": 1,
                "slice": s,
                "total_slices": 7,
                "timestamp": "2026-12-17T10:00:00+07:00",
                "draft_sha256": draft_sha,
                "items": [items[s - 1]],
                "defects": [],
                "summary": "ok",
            },
        )
    slice_4_path = reviews_dir / rs.slice_filename(1, 4, 7)
    slice_4_path.write_text("{corrupt", encoding="utf-8")

    res = rs.resolve_resume(ws)
    assert res["next_action"] == "verify_video_slice"
    assert res["slice"] == 4
    assert (reviews_dir / rs.slice_filename(1, 5, 7)).is_file()  # slice 5 NOT deleted!
    assert not stray_tmp.exists()
    assert hf_tmp.is_file() and uv_tmp.is_file()
    assert (ws / "output" / bundle_name / "assets" / "frame_01.jpg").is_file()
    assert not backup_dir.exists()
    assert not staging_dir.exists()

    # Modifying digest.draft.md invalidates slices 1-5 and routes back to validate_video
    _write_video_draft(ws, vid, "# Draft v2 modified\n")
    res_mod = rs.resolve_resume(ws)
    assert res_mod["next_action"] == "validate_video"
    assert res_mod["round"] == 1


def test_clean_first_guard_and_corrupt_state_reconstruction_and_playlist_collision(tmp_path):
    ws = _init_workspace(tmp_path)
    vid = "fQbBPa0ADvs"

    # Playlist note matching list_id and mismatched video_id note must be ignored
    vc.atomic_write_text(
        ws / "output" / "2026_12_17-10_00-playlist-demo" / "playlist-demo.md",
        f'---\nlist_id: "{vid}"\nstatus: "complete"\n---\n\nPlaylist\n',
    )
    vc.atomic_write_text(
        ws / "output" / "2026_12_17-10_00-wrong" / "wrong.md",
        '---\nvideo_id: "OTHERVIDEO1"\nstatus: "complete"\n---\n\nWrong\n',
    )

    # Refresh task with stale PASS state (cleaned_for_task != task_id) -> clean_video
    t_ref = json.loads(_run_cli(ws, "init-task", f"--input={vid}", "--refresh").stdout)
    _setup_video_state(ws, vid, task_id="OLD-TASK", cleaned_for_task="OLD-TASK", stage="verified", review_round=1)
    res_ref = rs.resolve_resume(ws)
    assert res_ref["next_action"] == "clean_video"
    assert res_ref["mode"] == "refresh"

    # Force-asr task -> clean_video with mode retranscribe
    t_asr = json.loads(_run_cli(ws, "init-task", f"--input={vid}", "--force-asr").stdout)
    res_asr = rs.resolve_resume(ws)
    assert res_asr["next_action"] == "clean_video"
    assert res_asr["mode"] == "retranscribe"
    assert res_asr["task_id"] == t_asr["task_id"]

    # Incomplete note on normal task -> clean_video (--mode refresh)
    t_norm = json.loads(_run_cli(ws, "init-task", f"--input={vid}").stdout)
    vc.atomic_write_text(
        ws / "output" / "2026_12_17-10_01-inc" / "inc.md",
        f'---\nvideo_id: "{vid}"\nstatus: "incomplete"\nverdict: "INCOMPLETE"\n---\n\nInc\n',
    )
    res_inc = rs.resolve_resume(ws)
    assert res_inc["next_action"] == "clean_video"
    assert res_inc["mode"] == "refresh"

    # Corrupt state reconstruction rules (Spec L251 / Brief L73):
    # 1. Without valid metadata.json, preserved transcript_asr.json / chunks cannot promote past init
    vid2 = "-abcDEF1234"
    vc.atomic_write_json(ws / "cache" / vid2 / "transcript_asr.json", {"segments": [{"text": "hi"}]})
    assert rs.reconstruct_video_state(ws, vid2)["stage"] == "init"

    # 2. With valid metadata.json + preserved transcript_asr.json:
    #    - Normal run promotes to transcript
    #    - Refresh or incomplete_retry refuses to promote transcript_asr.json alone (stays metadata)
    #    - Force ASR allows promotion to transcript
    vc.atomic_write_json(ws / "cache" / vid2 / "metadata.json", {"id": vid2, "title": "Demo"})
    assert rs.reconstruct_video_state(ws, vid2, refresh=False, incomplete_retry=False)["stage"] == "transcript"
    assert rs.reconstruct_video_state(ws, vid2, refresh=True)["stage"] == "metadata"
    assert rs.reconstruct_video_state(ws, vid2, incomplete_retry=True)["stage"] == "metadata"
    assert rs.reconstruct_video_state(ws, vid2, force_asr=True)["stage"] == "transcript"

    # 3. With non-empty raw_note.md + matching chunks/index.json -> chunked
    items2 = _setup_chunks(ws, vid2, 2)
    assert len(items2) == 2
    assert rs.reconstruct_video_state(ws, vid2, refresh=True)["stage"] == "chunked"

    # 4. Complete existing note (ignoring _playlist_ collision) -> skipped_existing
    t_skip = json.loads(_run_cli(ws, "init-task", f"--input={vid2}").stdout)
    vc.atomic_write_text(
        ws / "output" / "2026_12_17-10_02-ok" / "ok.md",
        f'---\nvideo_id: "{vid2}"\nstatus: "complete"\nverdict: "WATCH"\n---\n\nOK\n',
    )
    res_skip = rs.resolve_resume(ws, task_ref=t_skip["task_id"])
    assert res_skip["next_action"] == "finalize_task"
    st_skip = json.loads((ws / "cache" / vid2 / "state.json").read_text(encoding="utf-8"))
    assert st_skip["stage"] == "skipped_existing"


def test_parent_child_reconciliation_playlist_resync_and_awaiting_verification(tmp_path):
    ws = _init_workspace(tmp_path)
    list_id = "PL1234567890"
    vid1 = "fQbBPa0ADvs"
    vid2 = "-abcDEF1234"
    vid3 = "xyz987ABC12"

    # Existing published playlist with 1 video (vid1) from an old task
    _setup_published_playlist(ws, list_id, 1, task_id="TASK-2026-12-16-001", stage="published")
    pl_state_path = ws / "cache" / "playlists" / list_id / "state.json"
    pl_data = json.loads(pl_state_path.read_text(encoding="utf-8"))
    pl_bundle = pl_data["bundle_dir"]
    v1_rel = f"{pl_bundle}/2026_12_16-10_00-v1/v1.md"
    v2_rel = f"{pl_bundle}/2026_12_17-10_05-v2/v2.md"
    pl_data["entries"][0]["video_id"] = vid1
    pl_data["entries"][0]["note_path"] = v1_rel
    vc.atomic_write_text(
        ws / v1_rel,
        f'---\nvideo_id: "{vid1}"\nstatus: "complete"\nverdict: "WATCH"\n---\n\nV1\n',
    )
    vc.atomic_write_json(pl_state_path, pl_data)

    # New task targeting already-published playlist -> expand_playlist
    t_new = json.loads(
        _run_cli(ws, "init-task", f"--input=https://www.youtube.com/playlist?list={list_id}").stdout
    )
    task_id = t_new["task_id"]
    res_exp = rs.resolve_resume(ws)
    assert res_exp["next_action"] == "expand_playlist"

    # playlist-sync merges new video vid2 and vid3, preserving vid1 and setting entries_changed=True
    manifest_path = ws / "cache" / "playlists" / list_id / "manifest.json"
    vc.atomic_write_json(
        manifest_path,
        {
            "list_id": list_id,
            "title": "Updated Playlist",
            "channel": "Demo",
            "url": f"https://www.youtube.com/playlist?list={list_id}",
            "entry_count": 3,
            "entries": [
                {"index": 1, "video_id": vid1, "title": "V1", "url": f"https://youtu.be/{vid1}", "is_unavailable": False},
                {"index": 2, "video_id": vid2, "title": "V2", "url": f"https://youtu.be/{vid2}", "is_unavailable": False},
                {"index": 3, "video_id": vid3, "title": "V3", "url": f"https://youtu.be/{vid3}", "is_unavailable": False},
            ],
        },
    )
    r_sync = _run_cli(ws, "playlist-sync", f"--list-id={list_id}", f"--task-id={task_id}")
    assert r_sync.returncode == 0, r_sync.stderr
    synced = json.loads(r_sync.stdout)
    assert synced["entries_changed"] is True
    assert synced["entries"][0]["status"] == "complete"
    assert synced["entries"][1]["status"] == "pending"

    # Parent-child reconciliation: vid2 child state published for task_id while playlist entry stayed in_progress
    _setup_video_state(ws, vid2, task_id=task_id, stage="published")
    v2_state = json.loads((ws / "cache" / vid2 / "state.json").read_text(encoding="utf-8"))
    v2_state["published_path"] = v2_rel
    v2_state["verdict"] = "READ_ONLY"
    v2_state["digest_status"] = "partial"
    vc.atomic_write_json(ws / "cache" / vid2 / "state.json", v2_state)
    _run_cli(ws, "playlist-update-item", f"--list-id={list_id}", f"--video-id={vid2}", "--status=in_progress")

    # vid3 is awaiting_verification with staged+validated draft -> delays draft_playlist
    _run_cli(ws, "playlist-update-item", f"--list-id={list_id}", f"--video-id={vid3}", "--status=awaiting_verification")
    _, sha3 = _write_video_draft(ws, vid3, "# V3 draft\n")
    _setup_chunks(ws, vid3, 3)
    _setup_video_state(ws, vid3, task_id=task_id, stage="validated")
    _write_validator_ok(ws / "cache" / vid3 / "reviews", 1, sha3, ok=True)

    # First resolve-resume reconciles vid2 AND schedules verify_video on vid3 (not draft_playlist!)
    res_rec = rs.resolve_resume(ws)
    assert any(vid2 in note for note in res_rec["recovered_notes"])
    assert res_rec["next_action"] == "verify_video"
    assert res_rec["target_id"] == vid3

    pl_after = json.loads(pl_state_path.read_text(encoding="utf-8"))
    assert pl_after["entries"][1]["status"] == "partial"
    assert pl_after["entries"][1]["verdict"] == "READ_ONLY"
    assert pl_after["entries"][1]["note_path"] == v2_rel

    # Finalize while vid3 is awaiting_verification -> completed_with_pending, active_task_id preserved!
    r_fin = _run_cli(ws, "finalize-task", f"--task-id={task_id}")
    assert r_fin.returncode == 0, r_fin.stderr
    fin_data = json.loads(r_fin.stdout)
    assert fin_data["status"] == "completed_with_pending"
    active = json.loads((ws / "cache" / "active_run.json").read_text(encoding="utf-8"))
    assert active["active_task_id"] == task_id

    # Resuming completed_with_pending goes directly to verify_video on vid3
    res_cwp = rs.resolve_resume(ws)
    assert res_cwp["status"] == "in_progress"
    assert res_cwp["next_action"] == "verify_video"
    assert res_cwp["target_id"] == vid3


def test_completed_with_pending_retries_failed_and_finalize_clears_active_run_on_completed(tmp_path):
    ws = _init_workspace(tmp_path)
    t = json.loads(_run_cli(ws, "init-task", "--input=fQbBPa0ADvs").stdout)
    task_id = t["task_id"]
    vid = "fQbBPa0ADvs"

    _setup_video_state(ws, vid, task_id=task_id, stage="failed")
    _run_cli(
        ws,
        "target-set",
        f"--task-id={task_id}",
        "--target-type=video",
        f"--target-id={vid}",
        "--status=failed",
        "--error=transient 429",
    )
    r_fin1 = _run_cli(ws, "finalize-task", f"--task-id={task_id}")
    assert r_fin1.returncode == 0
    assert json.loads(r_fin1.stdout)["status"] == "completed_with_pending"
    assert json.loads((ws / "cache" / "active_run.json").read_text(encoding="utf-8"))["active_task_id"] == task_id

    # Resuming retries failed -> process_video
    res_retry = rs.resolve_resume(ws)
    assert res_retry["next_action"] == "process_video"

    # Mark done and finalize -> completed clears active_task_id and records last_completed_task_id
    _run_cli(
        ws,
        "target-set",
        f"--task-id={task_id}",
        "--target-type=video",
        f"--target-id={vid}",
        "--status=done",
        "--note-path=output/2026_12_17-10_00-ok/ok.md",
    )
    r_fin2 = _run_cli(ws, "finalize-task", f"--task-id={task_id}")
    assert r_fin2.returncode == 0, r_fin2.stderr
    assert json.loads(r_fin2.stdout)["status"] == "completed"
    active_done = json.loads((ws / "cache" / "active_run.json").read_text(encoding="utf-8"))
    assert active_done["active_task_id"] is None
    assert active_done["last_completed_task_id"] == task_id

    res_done = rs.resolve_resume(ws)
    assert res_done["next_action"] == "no_active_task"
    res_explicit = rs.resolve_resume(ws, task_ref=task_id)
    assert res_explicit["next_action"] == "already_completed"


def test_windowed_playlist_verification_slices_and_gate(tmp_path):
    ws = _init_workspace(tmp_path)
    list_id = "PL9988776655"
    t = json.loads(
        _run_cli(ws, "init-task", f"--input=https://www.youtube.com/playlist?list={list_id}").stdout
    )
    task_id = t["task_id"]
    items = _setup_published_playlist(ws, list_id, 16, task_id=task_id, stage="staged")
    draft_path, draft_sha = _write_playlist_draft(ws, list_id, "# 16-video playlist\n")
    rs.mark_validated(ws, "playlist", list_id, round_num=1, task_id=task_id)
    _write_validator_ok(ws / "cache" / "playlists" / list_id / "reviews", 1, draft_sha, ok=True)

    res1 = rs.resolve_resume(ws, slice_size=10)
    assert res1["next_action"] == "verify_playlist_slice"
    assert res1["slice"] == 1
    assert res1["total_slices"] == 2
    assert len(res1["slice_items"]) == 10

    assert _run_cli(
        ws,
        "record-review-slice",
        "--target-type=playlist",
        f"--target-id={list_id}",
        "--slice=1",
        f"--items-json={json.dumps(items[0:10])}",
        "--summary=ok1",
    ).returncode == 0
    assert _run_cli(
        ws,
        "record-review-slice",
        "--target-type=playlist",
        f"--target-id={list_id}",
        "--slice=2",
        f"--items-json={json.dumps(items[10:16])}",
        "--summary=ok2",
    ).returncode == 0

    res2 = rs.resolve_resume(ws)
    assert res2["next_action"] == "verify_playlist"
    assert len(res2["slice_files"]) == 2

    assert _run_cli(
        ws,
        "record-review",
        "--target-type=playlist",
        f"--target-id={list_id}",
        "--verdict=PASS",
        "--total-slices=2",
        "--summary=clean playlist",
    ).returncode == 0

    ok, reasons, review = rs.verify_publish_gate(ws, "playlist", list_id, draft_path)
    assert ok is True, reasons
    assert review["total_slices"] == 2


# ---------------------------------------------------------------------------
# 5. render_task_md formatting, remaining CLI subcommands & PYTHONSAFEPATH=1
# ---------------------------------------------------------------------------


def test_render_task_md_matches_adr_contract_and_cli_mutations_rerender(tmp_path):
    ws = _init_workspace(tmp_path)
    r_init = _run_cli(ws, "init-task", "--input=fQbBPa0ADvs", safepath=True)
    assert r_init.returncode == 0, r_init.stderr
    init_data = json.loads(r_init.stdout)
    task_id = init_data["task_id"]
    md_path = ws / init_data["task_md"]

    # Mutate via video-set, log-event, video-status, list-tasks under PYTHONSAFEPATH=1
    assert _run_cli(
        ws,
        "video-set",
        "--video-id=fQbBPa0ADvs",
        f"--task-id={task_id}",
        "--stage=metadata",
        "--add-visual-pass=1",
        safepath=True,
    ).returncode == 0
    assert _run_cli(
        ws,
        "log-event",
        f"--task-id={task_id}",
        "--item=fQbBPa0ADvs",
        "--event=probe_ok",
        "--detail=Probed duration 120s.",
        safepath=True,
    ).returncode == 0
    r_vs = _run_cli(ws, "video-status", "--video-id=fQbBPa0ADvs", safepath=True)
    assert r_vs.returncode == 0
    assert json.loads(r_vs.stdout)["completed_visual_passes"] == [1]

    r_list = _run_cli(ws, "list-tasks", safepath=True)
    assert r_list.returncode == 0
    assert len(json.loads(r_list.stdout)["tasks"]) == 1

    raw = md_path.read_bytes()
    assert not raw.startswith(b"\xef\xbb\xbf")
    assert b"\r\n" not in raw
    text = raw.decode("utf-8")
    assert text.endswith("\n") and not text.endswith("\n\n")

    meta, body = vc.split_frontmatter(text)
    expected_keys = [
        "task_id",
        "kind",
        "status",
        "created_at",
        "updated_at",
        "refresh",
        "force_asr",
        "active_item",
        "active_stage",
        "state_file",
    ]
    assert list(meta.keys()) == expected_keys
    assert all(isinstance(meta[k], str) and meta[k] != "" for k in expected_keys)
    for heading in (
        "## 1. Context & Inputs",
        "## 2. Progress Checklist",
        "## 3. Exact Next Step (Auto-Generated)",
        "## 4. Decisions & Event Log (ADR)",
    ):
        assert heading in body
    assert "\n---\n" not in body
    assert all(not ln.endswith((" ", "\t")) for ln in text.splitlines())
    assert "`0`" not in body
    assert "probe_ok" in body


def test_post_pass_draft_edit_invalidates_verified_and_allows_new_slice_size(tmp_path):
    ws = _init_workspace(tmp_path)
    vid = "fQbBPa0ADvs"
    r_init = _run_cli(ws, "init-task", f"--input={vid}")
    task_id = json.loads(r_init.stdout)["task_id"]
    items = _setup_chunks(ws, vid, 7)
    draft_path, sha1 = _write_video_draft(ws, vid, "# Round 1\n")
    _setup_video_state(ws, vid, task_id=task_id, stage="staged")
    rs.mark_validated(ws, "video", vid, round_num=1, task_id=task_id)
    _write_validator_ok(ws / "cache" / vid / "reviews", 1, sha1, ok=True)

    # Record slices with slice_size=3 (3 slices: [3, 3, 1]) and PASS
    assert rs.resolve_resume(ws, slice_size=3)["next_action"] == "verify_video_slice"
    for s_num, slice_items in ((1, items[0:3]), (2, items[3:6]), (3, items[6:7])):
        assert (
            _run_cli(
                ws,
                "record-review-slice",
                f"--video-id={vid}",
                f"--slice={s_num}",
                f"--items-json={json.dumps(slice_items)}",
            ).returncode
            == 0
        )
    assert _run_cli(ws, "record-review", f"--video-id={vid}", "--verdict=PASS", "--total-slices=3").returncode == 0

    # Edit draft AFTER PASS -> publish gate fails and resolve-resume routes back to validate_video round 2
    _, sha2 = _write_video_draft(ws, vid, "# Edited after PASS\n")
    gate_ok, reasons, _ = rs.verify_publish_gate(ws, "video", vid, draft_path)
    assert gate_ok is False and reasons
    res_post = rs.resolve_resume(ws)
    assert res_post["next_action"] == "validate_video"
    assert res_post["round"] == 2

    # Round 2 allows new --slice-size=4 since round 2 has 0 intact slices
    rs.mark_validated(ws, "video", vid, round_num=2, task_id=task_id)
    _write_validator_ok(ws / "cache" / vid / "reviews", 2, sha2, ok=True)
    res_r2 = rs.resolve_resume(ws, slice_size=4)
    assert res_r2["next_action"] == "verify_video_slice"
    assert res_r2["round"] == 2
    assert res_r2["total_slices"] == 2
    assert res_r2["slice_size"] == 4


def test_file_payload_aliases_and_plain_number_invalid_input_md_safety(tmp_path):
    ws = _init_workspace(tmp_path)
    r_init = _run_cli(ws, "init-task", "--input=123", "--input=fQbBPa0ADvs")
    assert r_init.returncode == 0, r_init.stderr
    init_data = json.loads(r_init.stdout)
    md_text = (ws / init_data["task_md"]).read_text(encoding="utf-8")
    assert "`123`" not in md_text
    assert "Invalid input: 123" in md_text

    vid = "fQbBPa0ADvs"
    items = _setup_chunks(ws, vid, 7)
    _, sha = _write_video_draft(ws, vid, "# Draft\n")
    _setup_video_state(ws, vid, task_id=init_data["task_id"], stage="validated")
    _write_validator_ok(ws / "cache" / vid / "reviews", 1, sha, ok=True)

    items_file = tmp_path / "items.json"
    defects_file = tmp_path / "defects.json"
    items_file.write_text(json.dumps(items[0:5]), encoding="utf-8")
    defects_file.write_text(
        json.dumps([{"id": "D1", "category": "factual", "severity": "major", "location": "Sec 1", "claim": "x", "evidence": "y", "fix_hint": "z"}]),
        encoding="utf-8",
    )
    r_s1 = _run_cli(
        ws,
        "record-review-slice",
        f"--video-id={vid}",
        "--slice=1",
        f"--items-file={items_file}",
        f"--defects-file={defects_file}",
    )
    assert r_s1.returncode == 0, r_s1.stderr
    assert len(json.loads(r_s1.stdout)["defects"]) == 1


# ---------------------------------------------------------------------------
# 6. Fix Round 1 regressions
# ---------------------------------------------------------------------------


def test_completed_with_pending_playlist_with_failed_child_retries_on_resume(tmp_path):
    ws = _init_workspace(tmp_path)
    list_id = "PL1122334455"
    vid1 = "fQbBPa0ADvs"
    vid2 = "-abcDEF1234"
    t = json.loads(_run_cli(ws, "init-task", f"--input=https://www.youtube.com/playlist?list={list_id}").stdout)
    task_id = t["task_id"]

    vc.atomic_write_json(
        ws / "cache" / "playlists" / list_id / "manifest.json",
        {
            "list_id": list_id,
            "title": "Demo",
            "channel": "Demo",
            "url": f"https://www.youtube.com/playlist?list={list_id}",
            "entries": [
                {"index": 1, "video_id": vid1, "title": "V1", "url": f"https://youtu.be/{vid1}"},
                {"index": 2, "video_id": vid2, "title": "V2", "url": f"https://youtu.be/{vid2}"},
            ],
        },
    )
    assert _run_cli(ws, "playlist-sync", f"--list-id={list_id}", f"--task-id={task_id}").returncode == 0
    pl_bundle = "output/2026_12_17-10_00-playlist-demo"
    v1_rel = f"{pl_bundle}/2026_12_17-10_01-v1/v1.md"
    vc.atomic_write_text(
        ws / v1_rel,
        f'---\nvideo_id: "{vid1}"\nstatus: "complete"\nverdict: "WATCH"\n---\n\nV1\n',
    )
    assert _run_cli(
        ws,
        "playlist-update-item",
        f"--list-id={list_id}",
        f"--video-id={vid1}",
        "--status=complete",
        "--verdict=WATCH",
        f"--note-path={v1_rel}",
    ).returncode == 0
    assert _run_cli(
        ws,
        "playlist-update-item",
        f"--list-id={list_id}",
        f"--video-id={vid2}",
        "--status=failed",
        "--error=transient 429",
    ).returncode == 0

    # Playlist advances past failed vid2 -> draft/validate/verify/publish -> target marked done
    assert rs.resolve_resume(ws)["next_action"] == "draft_playlist"
    _, pl_sha = _write_playlist_draft(ws, list_id, "# Partial playlist\n")
    rs.mark_validated(ws, "playlist", list_id, round_num=1, task_id=task_id)
    _write_validator_ok(ws / "cache" / "playlists" / list_id / "reviews", 1, pl_sha, ok=True)
    assert _run_cli(
        ws,
        "record-review",
        "--target-type=playlist",
        f"--target-id={list_id}",
        "--verdict=PASS",
        "--total-slices=1",
    ).returncode == 0
    pl_note = f"{pl_bundle}/playlist-demo.md"
    vc.atomic_write_text(ws / pl_note, f'---\nlist_id: "{list_id}"\nstatus: "partial"\n---\n\n# Published playlist\n')
    assert _run_cli(
        ws,
        "playlist-update-item",
        f"--list-id={list_id}",
        "--stage=published",
        f"--published-path={pl_note}",
    ).returncode == 0
    rs.sync_parent_after_publish(ws, "playlist", list_id, "published", pl_note, None, "partial", task_id=task_id)

    # Finalize sees failed entry vid2 and records completed_with_pending
    fin = json.loads(_run_cli(ws, "finalize-task", f"--task-id={task_id}").stdout)
    assert fin["status"] == "completed_with_pending"

    # Resume MUST reset playlist target status from done and schedule vid2 for retry (not finalize_task!)
    res = rs.resolve_resume(ws)
    assert res["next_action"] == "process_video"
    assert res["target_id"] == vid2
    task_after = json.loads((ws / "cache" / "tasks" / f"{task_id}.json").read_text(encoding="utf-8"))
    assert task_after["targets"][0]["status"] == "in_progress"


def test_conflicting_mid_round_slice_size_rejected_even_when_initial_slice_used_default(tmp_path):
    ws = _init_workspace(tmp_path)
    vid = "fQbBPa0ADvs"
    t = json.loads(_run_cli(ws, "init-task", f"--input={vid}").stdout)
    task_id = t["task_id"]
    items = _setup_chunks(ws, vid, 7)
    _, sha = _write_video_draft(ws, vid, "# 7-chunk draft\n")
    _setup_video_state(ws, vid, task_id=task_id, stage="staged", review_slice_size=None)
    rs.mark_validated(ws, "video", vid, round_num=1, task_id=task_id)
    _write_validator_ok(ws / "cache" / vid / "reviews", 1, sha, ok=True)

    # Slice 1 recorded with implicit default (slice_size omitted, review_slice_size stays null)
    assert _run_cli(
        ws,
        "record-review-slice",
        f"--video-id={vid}",
        "--slice=1",
        f"--items-json={json.dumps(items[0:5])}",
    ).returncode == 0
    assert json.loads((ws / "cache" / vid / "state.json").read_text(encoding="utf-8"))["review_slice_size"] is None

    # Switching to explicit --slice-size=3 mid-round must fail across API and CLI
    with pytest.raises(ValueError, match="Conflicting slice_size"):
        rs.compute_review_expectation(ws, "video", vid, slice_size=3)
    assert _run_cli(ws, "resolve-resume", "--slice-size=3").returncode == 2
    assert (
        _run_cli(
            ws,
            "record-review-slice",
            f"--video-id={vid}",
            "--slice=2",
            "--slice-size=3",
            f"--items-json={json.dumps(items[3:6])}",
        ).returncode
        == 2
    )


def test_render_task_md_single_escape_pipe_blank_title_and_empty_detail(tmp_path):
    ws = _init_workspace(tmp_path)
    r_init = _run_cli(ws, "init-task", "--input=fQbBPa0ADvs", "--title=   ")
    assert r_init.returncode == 0, r_init.stderr
    task_id = json.loads(r_init.stdout)["task_id"]

    assert _run_cli(ws, "log-event", f"--task-id={task_id}", "--item=fQbBPa0ADvs", "--event=note", "--detail=").returncode == 0
    assert _run_cli(ws, "log-event", f"--task-id={task_id}", "--item=fQbBPa0ADvs", "--event=blank", "--detail=   ").returncode == 0

    task_data = json.loads((ws / "cache" / "tasks" / f"{task_id}.json").read_text(encoding="utf-8"))
    task_data["title"] = "   "
    task_data["slug"] = "   "
    task_data["targets"][0]["note_path"] = "output/a|b.md"
    rendered = rs.render_task_md(ws, task_data)

    lines = rendered.splitlines()
    assert all(not ln.endswith((" ", "\t")) for ln in lines)
    assert f"# Task {task_id}" in lines
    assert f"# Task {task_id}: " not in rendered
    assert "`output/a\\|b.md`" in rendered
    assert "`output/a\\\\|b.md`" not in rendered
    assert f"[`fQbBPa0ADvs`] `note`:" not in rendered
    assert f"[`fQbBPa0ADvs`] `blank`:" not in rendered


def test_evaluate_playlist_target_preserves_verdict_aware_status_without_digest_status(tmp_path):
    ws = _init_workspace(tmp_path)
    list_id = "PL2233445566"
    vid_inc = "fQbBPa0ADvs"
    vid_ok = "-abcDEF1234"
    vid_next = "xyz987ABC12"
    t = json.loads(_run_cli(ws, "init-task", f"--input=https://www.youtube.com/playlist?list={list_id}").stdout)
    task_id = t["task_id"]

    pl_bundle = "output/2026_12_17-10_00-playlist-verdict_fallback"
    vc.atomic_write_json(
        ws / "cache" / "playlists" / list_id / "state.json",
        {
            "schema_version": 2,
            "list_id": list_id,
            "task_id": task_id,
            "expanded_for_task": task_id,
            "title": "Verdict Fallback",
            "channel": "Demo",
            "url": f"https://www.youtube.com/playlist?list={list_id}",
            "bundle_dir": pl_bundle,
            "bundle_slug": "verdict_fallback",
            "stage": "processing_videos",
            "updated_at": "2026-12-17T10:00:00+07:00",
            "entries": [
                {"index": 1, "video_id": vid_inc, "title": "Inc", "url": f"https://youtu.be/{vid_inc}", "status": "in_progress", "verdict": None, "note_path": None, "error": None, "refresh_blocked": False},
                {"index": 2, "video_id": vid_ok, "title": "Ok", "url": f"https://youtu.be/{vid_ok}", "status": "in_progress", "verdict": None, "note_path": None, "error": None, "refresh_blocked": False},
                {"index": 3, "video_id": vid_next, "title": "Next", "url": f"https://youtu.be/{vid_next}", "status": "pending", "verdict": None, "note_path": None, "error": None, "refresh_blocked": False},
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

    inc_rel = f"{pl_bundle}/2026_12_17-10_01-inc/inc.md"
    vc.atomic_write_text(ws / inc_rel, f'---\nvideo_id: "{vid_inc}"\nstatus: "incomplete"\nverdict: "INCOMPLETE"\n---\n\nInc\n')
    _setup_video_state(ws, vid_inc, task_id=task_id, stage="published")
    st_inc = json.loads((ws / "cache" / vid_inc / "state.json").read_text(encoding="utf-8"))
    st_inc["verdict"] = "INCOMPLETE"
    st_inc["digest_status"] = None
    st_inc["published_path"] = inc_rel
    vc.atomic_write_json(ws / "cache" / vid_inc / "state.json", st_inc)

    ok_rel = f"{pl_bundle}/2026_12_17-10_02-ok/ok.md"
    vc.atomic_write_text(ws / ok_rel, f'---\nvideo_id: "{vid_ok}"\nstatus: "complete"\nverdict: "WATCH"\n---\n\nOk\n')
    _setup_video_state(ws, vid_ok, task_id=task_id, stage="preserved_existing")
    st_ok = json.loads((ws / "cache" / vid_ok / "state.json").read_text(encoding="utf-8"))
    st_ok["verdict"] = "WATCH"
    st_ok["digest_status"] = None
    st_ok["published_path"] = ok_rel
    vc.atomic_write_json(ws / "cache" / vid_ok / "state.json", st_ok)

    task_data = json.loads((ws / "cache" / "tasks" / f"{task_id}.json").read_text(encoding="utf-8"))
    plan = rs._evaluate_playlist_target(ws, task_data, list_id, slice_size=None, mutate=True)
    assert plan is not None and plan["target_id"] == vid_next

    pl_after = json.loads((ws / "cache" / "playlists" / list_id / "state.json").read_text(encoding="utf-8"))
    assert pl_after["entries"][0]["status"] == "incomplete"
    assert pl_after["entries"][1]["status"] == "complete"
    assert pl_after["entries"][1]["refresh_blocked"] is True


def test_playlist_sync_rebuilds_corrupt_state_from_manifest(tmp_path):
    ws = _init_workspace(tmp_path)
    list_id = "PL3344556677"
    vid1 = "fQbBPa0ADvs"
    vid2 = "-abcDEF1234"

    _, init_data = rs.init_task(ws, [f"https://www.youtube.com/playlist?list={list_id}"])
    task_id = init_data["task_id"]

    pl_dir = ws / "cache" / "playlists" / list_id
    pl_dir.mkdir(parents=True, exist_ok=True)
    (pl_dir / "state.json").write_text("{corrupt", encoding="utf-8")

    # resolve-resume sees corrupt playlist state.json and routes to expand_playlist
    assert rs.resolve_resume(ws)["next_action"] == "expand_playlist"

    pl_bundle = "output/2026_12_17-10_00-playlist-rebuilt_playlist"
    vc.atomic_write_text(
        ws / pl_bundle / "playlist-rebuilt_playlist.md",
        f'---\nlist_id: "{list_id}"\nstatus: "partial"\n---\n\nPL\n',
    )
    vc.atomic_write_text(
        ws / pl_bundle / "2026_12_17-10_01-v1" / "v1.md",
        f'---\nvideo_id: "{vid1}"\nstatus: "complete"\nverdict: "WATCH"\n---\n\nV1\n',
    )
    vc.atomic_write_json(
        pl_dir / "manifest.json",
        {
            "list_id": list_id,
            "title": "Rebuilt Playlist",
            "channel": "Demo",
            "url": f"https://www.youtube.com/playlist?list={list_id}",
            "entries": [
                {"index": 1, "video_id": vid1, "title": "V1", "url": f"https://youtu.be/{vid1}"},
                {"index": 2, "video_id": vid2, "title": "V2", "url": f"https://youtu.be/{vid2}"},
            ],
        },
    )

    rebuilt = rs._playlist_sync(ws, list_id, task_id=task_id)
    assert rebuilt["schema_version"] == 2
    assert rebuilt["expanded_for_task"] == task_id
    assert [e["status"] for e in rebuilt["entries"]] == ["skipped", "pending"]
    assert rebuilt["entries"][0]["verdict"] == "WATCH"
    assert rs.resolve_resume(ws)["next_action"] == "process_video"
    assert rs.resolve_resume(ws)["target_id"] == vid2


def test_windowed_playlist_duplicate_video_ids_sync_dedup_and_review(tmp_path):
    ws = _init_workspace(tmp_path)
    list_id = "PL8877665544"
    vid_dup = "fQbBPa0ADvs"
    t = json.loads(
        _run_cli(ws, "init-task", f"--input=https://www.youtube.com/playlist?list={list_id}").stdout
    )
    task_id = t["task_id"]

    pl_bundle = "output/2026_12_17-10_00-playlist-dup_playlist"
    vc.atomic_write_text(
        ws / pl_bundle / "playlist-dup_playlist.md",
        f'---\nlist_id: "{list_id}"\nstatus: "partial"\n---\n\nPL\n',
    )
    manifest_entries = [
        {"index": 1, "video_id": vid_dup, "title": "Dup 1", "url": f"https://youtu.be/{vid_dup}"}
    ]
    unique_notes: list[str] = []
    for idx in range(2, 17):
        cvid = f"ChildVid{idx:03d}"
        cnote_rel = f"{pl_bundle}/2026_12_17-10_{idx:02d}-item_{idx:02d}/item_{idx:02d}.md"
        vc.atomic_write_text(
            ws / cnote_rel,
            f'---\nvideo_id: "{cvid}"\nstatus: "complete"\nverdict: "WATCH"\n---\n\nItem {idx}\n',
        )
        unique_notes.append(cnote_rel)
        manifest_entries.append(
            {"index": idx, "video_id": cvid, "title": f"Item {idx}", "url": f"https://youtu.be/{cvid}"}
        )
    manifest_entries.append(
        {"index": 17, "video_id": vid_dup, "title": "Dup 2", "url": f"https://youtu.be/{vid_dup}"}
    )

    vc.atomic_write_json(
        ws / "cache" / "playlists" / list_id / "manifest.json",
        {
            "list_id": list_id,
            "title": "Dup Playlist",
            "channel": "Demo",
            "url": f"https://www.youtube.com/playlist?list={list_id}",
            "entries": manifest_entries,
        },
    )
    assert _run_cli(ws, "playlist-sync", f"--list-id={list_id}", f"--task-id={task_id}").returncode == 0

    # Targeting by --index updates ONLY that entry; targeting by --video-id updates ALL matching entries
    r_idx = _run_cli(
        ws,
        "playlist-update-item",
        f"--list-id={list_id}",
        "--index=17",
        "--status=awaiting_verification",
    )
    assert r_idx.returncode == 0, r_idx.stderr
    pl_after_idx = json.loads(r_idx.stdout)
    assert pl_after_idx["entries"][0]["status"] == "pending"
    assert pl_after_idx["entries"][16]["status"] == "awaiting_verification"

    r_vid = _run_cli(
        ws,
        "playlist-update-item",
        f"--list-id={list_id}",
        f"--video-id={vid_dup}",
        "--status=in_progress",
    )
    assert r_vid.returncode == 0, r_vid.stderr
    pl_after_vid = json.loads(r_vid.stdout)
    assert pl_after_vid["entries"][0]["status"] == "in_progress"
    assert pl_after_vid["entries"][16]["status"] == "in_progress"

    # sync_parent_after_publish updates ALL duplicate video_id entries
    dup_note_rel = f"{pl_bundle}/2026_12_17-10_01-dup/dup.md"
    vc.atomic_write_text(
        ws / dup_note_rel,
        f'---\nvideo_id: "{vid_dup}"\nstatus: "complete"\nverdict: "WATCH"\n---\n\nDup\n',
    )
    _setup_video_state(ws, vid_dup, task_id=task_id, stage="published")
    rs.sync_parent_after_publish(
        ws, "video", vid_dup, "published", dup_note_rel, "WATCH", "complete", task_id=task_id, list_id=list_id
    )
    pl_synced = json.loads((ws / "cache" / "playlists" / list_id / "state.json").read_text(encoding="utf-8"))
    assert pl_synced["entries"][0]["status"] == "complete"
    assert pl_synced["entries"][0]["note_path"] == dup_note_rel
    assert pl_synced["entries"][16]["status"] == "complete"
    assert pl_synced["entries"][16]["note_path"] == dup_note_rel

    assert rs.resolve_resume(ws)["next_action"] == "draft_playlist"

    draft_path, draft_sha = _write_playlist_draft(ws, list_id, "# 17-entry 16-unique playlist\n")
    assert _run_cli(ws, "playlist-update-item", f"--list-id={list_id}", "--stage=staged").returncode == 0
    rs.mark_validated(ws, "playlist", list_id, round_num=1, task_id=task_id)
    _write_validator_ok(ws / "cache" / "playlists" / list_id / "reviews", 1, draft_sha, ok=True)

    expected_items, total_slices, eff_size = rs.compute_review_expectation(ws, "playlist", list_id, slice_size=10)
    assert expected_items == [dup_note_rel, *unique_notes]
    assert len(expected_items) == 16
    assert total_slices == 2
    assert eff_size == 10

    res1 = rs.resolve_resume(ws, slice_size=10)
    assert res1["next_action"] == "verify_playlist_slice"
    assert res1["slice"] == 1
    assert res1["total_slices"] == 2
    assert len(res1["slice_items"]) == 10
    assert _run_cli(
        ws,
        "record-review-slice",
        "--target-type=playlist",
        f"--target-id={list_id}",
        "--slice=1",
        f"--items-json={json.dumps(res1['slice_items'])}",
        "--summary=s1",
    ).returncode == 0

    res2 = rs.resolve_resume(ws)
    assert res2["next_action"] == "verify_playlist_slice"
    assert res2["slice"] == 2
    assert len(res2["slice_items"]) == 6
    assert _run_cli(
        ws,
        "record-review-slice",
        "--target-type=playlist",
        f"--target-id={list_id}",
        "--slice=2",
        f"--items-json={json.dumps(res2['slice_items'])}",
        "--summary=s2",
    ).returncode == 0

    res3 = rs.resolve_resume(ws)
    assert res3["next_action"] == "verify_playlist"
    assert len(res3["slice_files"]) == 2

    r_pass = _run_cli(
        ws,
        "record-review",
        "--target-type=playlist",
        f"--target-id={list_id}",
        "--verdict=PASS",
        "--total-slices=2",
        "--summary=clean dup playlist",
    )
    assert r_pass.returncode == 0, r_pass.stderr

    ok, reasons, _ = rs.verify_publish_gate(ws, "playlist", list_id, draft_path)
    assert ok is True, reasons


def test_published_empty_playlist_rebuilds_when_cached_video_added(tmp_path):
    ws = _init_workspace(tmp_path)
    list_id = "PL0011223344"
    vid1 = "fQbBPa0ADvs"

    # Initial expansion before first publish (stage=init, entries=[]) keeps entries_changed=False
    list_init = "PL0011223399"
    t_init = json.loads(
        _run_cli(ws, "init-task", f"--input=https://www.youtube.com/playlist?list={list_init}").stdout
    )["task_id"]
    vc.atomic_write_text(
        ws / "output" / "2026_12_17-10_00-v1" / "v1.md",
        f'---\nvideo_id: "{vid1}"\nstatus: "complete"\nverdict: "WATCH"\n---\n\nCached\n',
    )
    vc.atomic_write_json(
        ws / "cache" / "playlists" / list_init / "manifest.json",
        {
            "list_id": list_init,
            "title": "First Expand",
            "channel": "Demo",
            "url": f"https://www.youtube.com/playlist?list={list_init}",
            "entries": [{"index": 1, "video_id": vid1, "title": "V1", "url": f"https://youtu.be/{vid1}"}],
        },
    )
    first_sync = json.loads(
        _run_cli(ws, "playlist-sync", f"--list-id={list_init}", f"--task-id={t_init}").stdout
    )
    assert first_sync["entries_changed"] is False
    assert first_sync["stage"] == "expanded"

    # Previously published empty playlist (entries=[], total_videos="0") later gains already-noted vid1 inside its bundle
    pl_bundle = "output/2026_12_16-10_00-playlist-empty"
    stale_pl_note = f"{pl_bundle}/playlist-empty.md"
    vc.atomic_write_text(ws / stale_pl_note, '---\nlist_id: "PL0011223344"\ntotal_videos: "0"\n---\n\nEmpty\n')
    vc.atomic_write_text(
        ws / pl_bundle / "2026_12_17-10_00-v1" / "v1.md",
        f'---\nvideo_id: "{vid1}"\nstatus: "complete"\nverdict: "WATCH"\n---\n\nCached in PL\n',
    )
    vc.atomic_write_json(
        ws / "cache" / "playlists" / list_id / "state.json",
        {
            "schema_version": 2,
            "list_id": list_id,
            "task_id": "TASK-2026-12-16-001",
            "expanded_for_task": "TASK-2026-12-16-001",
            "title": "Previously Empty",
            "channel": "Demo",
            "url": f"https://www.youtube.com/playlist?list={list_id}",
            "bundle_dir": pl_bundle,
            "bundle_slug": "empty",
            "stage": "published",
            "updated_at": "2026-12-16T10:00:00+07:00",
            "entries": [],
            "entries_changed": False,
            "review_round": 1,
            "review_slice_size": None,
            "last_validator_round": 1,
            "last_review_path": f"cache/playlists/{list_id}/reviews/round_01.json",
            "last_review_verdict": "PASS",
            "last_review_draft_sha256": "deadbeef",
            "last_defect_signature": None,
            "stagnant_rounds": 0,
            "published_path": stale_pl_note,
        },
    )
    t_new = json.loads(
        _run_cli(ws, "init-task", f"--input=https://www.youtube.com/playlist?list={list_id}").stdout
    )["task_id"]
    vc.atomic_write_json(
        ws / "cache" / "playlists" / list_id / "manifest.json",
        {
            "list_id": list_id,
            "title": "Now Populated",
            "channel": "Demo",
            "url": f"https://www.youtube.com/playlist?list={list_id}",
            "entries": [{"index": 1, "video_id": vid1, "title": "V1", "url": f"https://youtu.be/{vid1}"}],
        },
    )
    r_sync = _run_cli(ws, "playlist-sync", f"--list-id={list_id}", f"--task-id={t_new}")
    assert r_sync.returncode == 0, r_sync.stderr
    synced = json.loads(r_sync.stdout)
    assert synced["entries_changed"] is True
    assert synced["stage"] != "published"
    assert synced["entries"][0]["status"] == "skipped"

    res = rs.resolve_resume(ws)
    assert res["next_action"] == "draft_playlist"


def test_resolve_task_by_ref_rejects_non_task_json_and_finalize_preserves_newer_active_run(tmp_path):
    ws = _init_workspace(tmp_path)
    vid1 = "fQbBPa0ADvs"
    vid2 = "-abcDEF1234"

    t1 = json.loads(_run_cli(ws, "init-task", f"--input={vid1}").stdout)
    task1_id = t1["task_id"]
    _setup_video_state(ws, vid1, task_id=task1_id, stage="init")

    # (a) resolve-resume --task=<path-to-state.json> exits cleanly non-zero without traceback
    r_bad = _run_cli(ws, "resolve-resume", f"--task=cache/{vid1}/state.json")
    assert r_bad.returncode != 0
    assert "Traceback" not in r_bad.stderr
    err_payload = json.loads(r_bad.stderr)
    assert isinstance(err_payload.get("error"), str) and err_payload["error"]

    # (b) Finalizing task 1 as completed while active_run.json points to task 2 preserves task 2
    t2 = json.loads(_run_cli(ws, "init-task", f"--input={vid2}").stdout)
    task2_id = t2["task_id"]
    assert json.loads((ws / "cache" / "active_run.json").read_text(encoding="utf-8"))["active_task_id"] == task2_id

    assert _run_cli(
        ws,
        "target-set",
        f"--task-id={task1_id}",
        "--target-type=video",
        f"--target-id={vid1}",
        "--status=done",
        "--note-path=output/2026_12_17-10_00-ok/ok.md",
    ).returncode == 0
    r_fin1 = _run_cli(ws, "finalize-task", f"--task-id={task1_id}")
    assert r_fin1.returncode == 0, r_fin1.stderr
    assert json.loads(r_fin1.stdout)["status"] == "completed"

    active_after = json.loads((ws / "cache" / "active_run.json").read_text(encoding="utf-8"))
    assert active_after["active_task_id"] == task2_id
    assert active_after["active_task_md"] == t2["task_md"]
    assert active_after["active_task_json"] == t2["task_json"]
    assert rs.resolve_resume(ws)["task_id"] == task2_id


# ---------------------------------------------------------------------------
# 7. Output bundles, 2-level crash recovery & bidirectional copy routing
# ---------------------------------------------------------------------------


def _write_note(path: Path, video_id: str, status: str = "complete", verdict: str = "WATCH") -> None:
    vc.atomic_write_text(
        path,
        f'---\nvideo_id: "{video_id}"\nstatus: "{status}"\nverdict: "{verdict}"\n---\n\nBody\n',
    )


def test_cleanup_crash_artifacts_recovers_output_and_nested_playlist_bundles(tmp_path, monkeypatch):
    ws = _init_workspace(tmp_path)
    out = ws / "output"
    h1 = "0123456789abcdef" * 2
    h2 = "fedcba9876543210" * 2

    # Top-level backup restore
    b_top = out / f".2026_12_17-16_55-demo.backup.{h1}"
    b_top.mkdir()
    (b_top / "demo.md").write_text("restored", encoding="utf-8")

    # Top-level leftover backup when live dir exists
    live_top = out / "2026_12_17-16_56-live"
    live_top.mkdir()
    (live_top / "live.md").write_text("live", encoding="utf-8")
    b_left = out / f".2026_12_17-16_56-live.backup.{h2}"
    b_left.mkdir()
    (b_left / "live.md").write_text("old", encoding="utf-8")

    # Top-level orphan staging
    s_top = out / f".2026_12_17-16_57-tmp.staging.{h1}"
    s_top.mkdir()

    # Nested playlist child backup restore + orphan staging
    pl_dir = out / "2026_12_17-18_00-playlist-pl"
    pl_dir.mkdir()
    b_child = pl_dir / f".2026_12_17-17_55-v1.backup.{h1}"
    b_child.mkdir()
    (b_child / "v1.md").write_text("child", encoding="utf-8")
    s_child = pl_dir / f".2026_12_17-17_56-v2.staging.{h2}"
    s_child.mkdir()

    # Unrelated dotfiles must stay untouched
    keep = out / ".keep"
    keep.write_text("keep", encoding="utf-8")
    weird = out / f"..weird.backup.{h1}"
    weird.mkdir()

    # Symlinked immediate subdir must be skipped
    sym_dir = out / "2026_12_17-18_01-playlist-sym"
    sym_dir.mkdir()
    sym_staging = sym_dir / f".2026_12_17-18_02-x.staging.{h1}"
    sym_staging.mkdir()
    orig_is_symlink = Path.is_symlink
    monkeypatch.setattr(Path, "is_symlink", lambda self: True if self == sym_dir else orig_is_symlink(self))

    recovered = rs._cleanup_crash_artifacts(ws)
    assert recovered
    assert (out / "2026_12_17-16_55-demo" / "demo.md").read_text(encoding="utf-8") == "restored"
    assert not b_top.exists()
    assert (live_top / "live.md").read_text(encoding="utf-8") == "live"
    assert not b_left.exists()
    assert not s_top.exists()
    assert (pl_dir / "2026_12_17-17_55-v1" / "v1.md").read_text(encoding="utf-8") == "child"
    assert not b_child.exists()
    assert not s_child.exists()
    assert keep.is_file()
    assert weird.is_dir()
    assert sym_staging.is_dir()


def test_inspect_task_evaluates_standalone_videos_before_playlists(tmp_path):
    ws = _init_workspace(tmp_path)
    vid = "fQbBPa0ADvs"
    lid = "PL1234567890"
    _, init_data = rs.init_task(ws, [f"https://www.youtube.com/playlist?list={lid}", vid])
    assert [t["kind"] for t in init_data["targets"]] == ["playlist", "video"]
    plan = rs.resolve_resume(ws, task_ref=init_data["task_id"])
    assert plan["next_action"] == "process_video"
    assert plan["target_id"] == vid
    assert "list_id" not in plan


def test_playlist_sync_and_eval_emit_copy_existing_video_without_external_links(tmp_path):
    ws = _init_workspace(tmp_path)
    lid = "PL1234567890"
    v_ext = "fQbBPa0ADvs"
    v_in = "-abcDEF1234"
    v_await = "xyz987ABC12"
    v_inc = "IncVid12345"
    v_leg = "LegVid12345"
    v_only_leg = "OnlyLeg1234"
    pl_bundle = "output/2026_12_17-18_00-playlist-demo"

    # Existing playlist state with stale external note_paths
    st_init = rs._default_playlist_state(lid, task_id="OLD")
    st_init["bundle_dir"] = pl_bundle
    st_init["entries"] = [
        {"index": 1, "video_id": v_ext, "status": "complete", "note_path": "output/2026_12_17-10_00-ext/ext.md"},
        {"index": 2, "video_id": v_await, "status": "awaiting_verification", "note_path": "output/2026_12_17-10_00-stale/stale.md"},
    ]
    vc.atomic_write_json(ws / "cache" / "playlists" / lid / "state.json", st_init)

    ext_note = ws / "output" / "2026_12_17-10_00-ext" / "ext.md"
    _write_note(ext_note, v_ext)
    in_note = ws / pl_bundle / "2026_12_17-10_01-in" / "in.md"
    _write_note(in_note, v_in)
    inc_note = ws / pl_bundle / "2026_12_17-10_02-inc" / "inc.md"
    _write_note(inc_note, v_inc, status="incomplete", verdict="INCOMPLETE")
    _write_note(ws / "output" / "2026_12_17-10_03-inc_src" / "inc_src.md", v_inc, status="partial", verdict="READ_ONLY")

    # Legacy depth-1 must be skipped in favor of depth-3 bundle (bundles_only=True)
    _write_note(ws / "output" / "legacy_leg.md", v_leg)
    other_pl_note = ws / "output" / "2026_12_17-12_00-playlist-other" / "2026_12_17-12_01-leg" / "leg.md"
    _write_note(other_pl_note, v_leg)
    # Only legacy depth-1 -> process_video (not copy_existing_video)
    _write_note(ws / "output" / "only_legacy.md", v_only_leg)

    _, init_data = rs.init_task(ws, [f"https://www.youtube.com/playlist?list={lid}"])
    tid = init_data["task_id"]
    vc.atomic_write_json(
        ws / "cache" / "playlists" / lid / "manifest.json",
        {
            "list_id": lid,
            "title": "Demo",
            "entries": [
                {"index": 1, "video_id": v_ext, "title": "Ext"},
                {"index": 2, "video_id": v_in, "title": "In"},
                {"index": 3, "video_id": v_await, "title": "Await"},
                {"index": 4, "video_id": v_inc, "title": "Inc"},
                {"index": 5, "video_id": v_leg, "title": "Leg"},
                {"index": 6, "video_id": v_only_leg, "title": "OnlyLeg"},
            ],
        },
    )
    synced = rs._playlist_sync(ws, lid, task_id=tid)
    assert synced["entries"][0]["status"] == "pending" and synced["entries"][0]["note_path"] is None
    assert synced["entries"][1]["status"] == "skipped" and synced["entries"][1]["note_path"] == f"{pl_bundle}/2026_12_17-10_01-in/in.md"
    assert synced["entries"][2]["status"] == "awaiting_verification" and synced["entries"][2]["note_path"] is None

    # 1. v_ext -> copy_existing_video (overwrite=False)
    p1 = rs.resolve_resume(ws, task_ref=tid)
    assert p1["next_action"] == "copy_existing_video"
    assert p1["target_id"] == v_ext and p1["list_id"] == lid
    assert p1["source_note_path"] == "output/2026_12_17-10_00-ext/ext.md"
    assert p1["overwrite"] is False and p1["refresh_blocked"] is False

    # Mark v_ext and v_await done to reach v_inc -> copy_existing_video (overwrite=True)
    pl_st = json.loads((ws / "cache" / "playlists" / lid / "state.json").read_text(encoding="utf-8"))
    pl_st["entries"][0]["status"] = "skipped"
    pl_st["entries"][2]["status"] = "complete"
    vc.atomic_write_json(ws / "cache" / "playlists" / lid / "state.json", pl_st)
    p4 = rs.resolve_resume(ws, task_ref=tid)
    assert p4["next_action"] == "copy_existing_video" and p4["target_id"] == v_inc and p4["overwrite"] is True

    # Mark v_inc done -> v_leg skips legacy depth-1 and picks depth-3 other_pl_note
    pl_st["entries"][3]["status"] = "skipped"
    vc.atomic_write_json(ws / "cache" / "playlists" / lid / "state.json", pl_st)
    p5 = rs.resolve_resume(ws, task_ref=tid)
    assert p5["next_action"] == "copy_existing_video" and p5["target_id"] == v_leg
    assert p5["source_note_path"] == "output/2026_12_17-12_00-playlist-other/2026_12_17-12_01-leg/leg.md"

    # Mark v_leg done -> v_only_leg has only legacy depth-1 -> process_video
    pl_st["entries"][4]["status"] = "skipped"
    vc.atomic_write_json(ws / "cache" / "playlists" / lid / "state.json", pl_st)
    p6 = rs.resolve_resume(ws, task_ref=tid)
    assert p6["next_action"] == "process_video" and p6["target_id"] == v_only_leg


def test_same_task_overlap_refresh_and_preserved_existing(tmp_path):
    ws = _init_workspace(tmp_path)
    vid = "fQbBPa0ADvs"
    lid = "PL1234567890"
    pl_bundle = "output/2026_12_17-18_00-playlist-demo"

    _, init_data = rs.init_task(ws, [vid, f"https://www.youtube.com/playlist?list={lid}"], refresh=True)
    tid = init_data["task_id"]
    task_path = ws / "cache" / "tasks" / f"{tid}.json"
    td = json.loads(task_path.read_text(encoding="utf-8"))
    td["targets"][0]["status"] = "done"
    vc.atomic_write_json(task_path, td)

    st_rel = "output/2026_12_17-16_00-v/v.md"
    _write_note(ws / st_rel, vid, status="complete", verdict="WATCH")
    pl_st = rs._default_playlist_state(lid, task_id=tid, expanded_for_task=tid, stage="expanded")
    pl_st["bundle_dir"] = pl_bundle
    pl_st["entries"] = [{"index": 1, "video_id": vid, "status": "pending", "note_path": None, "verdict": None, "error": None, "refresh_blocked": False}]
    vc.atomic_write_json(ws / "cache" / "playlists" / lid / "state.json", pl_st)

    # Case 1: standalone published complete, P has NO bundle -> copy_existing_video overwrite=False
    _setup_video_state(ws, vid, task_id=tid, cleaned_for_task=tid, stage="published")
    vst = json.loads((ws / "cache" / vid / "state.json").read_text(encoding="utf-8"))
    vst.update(published_path=st_rel, digest_status="complete", verdict="WATCH")
    vc.atomic_write_json(ws / "cache" / vid / "state.json", vst)
    p1 = rs.resolve_resume(ws, task_ref=tid)
    assert p1["next_action"] == "copy_existing_video" and p1["overwrite"] is False and p1["refresh_blocked"] is False

    # Case 2: P already has an older bundle -> overwrite=True
    in_pl_rel = f"{pl_bundle}/2026_12_16-10_00-v/v.md"
    _write_note(ws / in_pl_rel, vid, status="complete", verdict="READ_ONLY")
    p2 = rs.resolve_resume(ws, task_ref=tid)
    assert p2["next_action"] == "copy_existing_video" and p2["overwrite"] is True

    # Case 3: standalone published incomplete -> does NOT emit copy_existing_video
    vst.update(digest_status="incomplete", verdict="INCOMPLETE")
    vc.atomic_write_json(ws / "cache" / vid / "state.json", vst)
    p3 = rs.resolve_resume(ws, task_ref=tid)
    assert p3["next_action"] == "process_video"

    # Case 4: standalone preserved_existing with P having its own complete bundle -> keep P's bundle with refresh_blocked=True
    vst.update(stage="preserved_existing", digest_status="complete", verdict="WATCH")
    vc.atomic_write_json(ws / "cache" / vid / "state.json", vst)
    p4 = rs.resolve_resume(ws, task_ref=tid)
    assert p4["next_action"] == "draft_playlist"
    pl_after = json.loads((ws / "cache" / "playlists" / lid / "state.json").read_text(encoding="utf-8"))
    assert pl_after["entries"][0]["note_path"] == in_pl_rel
    assert pl_after["entries"][0]["verdict"] == "READ_ONLY"
    assert pl_after["entries"][0]["refresh_blocked"] is True

    # Case 5: standalone preserved_existing WITHOUT P having its own bundle -> copy_existing_video refresh_blocked=True
    (ws / in_pl_rel).unlink()
    pl_after["entries"][0].update(status="pending", note_path=None, refresh_blocked=False)
    vc.atomic_write_json(ws / "cache" / "playlists" / lid / "state.json", pl_after)
    p5 = rs.resolve_resume(ws, task_ref=tid)
    assert p5["next_action"] == "copy_existing_video" and p5["refresh_blocked"] is True and p5["overwrite"] is False


def test_standalone_reverse_copy_and_preserved_existing_mutate_guard(tmp_path):
    ws = _init_workspace(tmp_path)
    vid = "fQbBPa0ADvs"
    pl_note_rel = "output/2026_12_17-12_00-playlist-pl/2026_12_17-12_01-v/v.md"
    _write_note(ws / pl_note_rel, vid, status="partial", verdict="READ_ONLY")

    # 1. Later standalone run copies from playlist bundle (list_id=None, overwrite=False)
    _, t1 = rs.init_task(ws, [vid])
    p_rev = rs.resolve_resume(ws, task_ref=t1["task_id"])
    assert p_rev["next_action"] == "copy_existing_video"
    assert p_rev["list_id"] is None and p_rev["overwrite"] is False and p_rev["source_note_path"] == pl_note_rel

    # 2. Cross-scope state.json pointing to missing path or incomplete bundle inside playlist never falls through to validated/verify
    _, t_ref = rs.init_task(ws, [vid], refresh=True)
    tid = t_ref["task_id"]
    _setup_video_state(ws, vid, task_id=tid, cleaned_for_task=tid, stage="published")
    vst_path = ws / "cache" / vid / "state.json"
    vst = json.loads(vst_path.read_text(encoding="utf-8"))
    vst.update(published_path="output/2026_12_17-12_00-playlist-pl/2026_12_17-12_99-missing/missing.md", digest_status="complete")
    vc.atomic_write_json(vst_path, vst)
    p_miss = rs.resolve_resume(ws, task_ref=tid)
    assert p_miss["next_action"] == "process_video"

    # 3. preserved_existing pointing to depth-3 playlist bundle while complete standalone bundle exists: mutate=False vs True
    st_note_rel = "output/2026_12_16-09_00-v/v.md"
    _write_note(ws / st_note_rel, vid, status="complete", verdict="WATCH")
    vst.update(
        stage="preserved_existing",
        published_path=pl_note_rel,
        digest_status="partial",
        verdict="READ_ONLY",
        review_slice_size=3,
        error="old err",
    )
    vc.atomic_write_json(vst_path, vst)
    task_path = ws / "cache" / "tasks" / f"{tid}.json"
    td_before = json.loads(task_path.read_text(encoding="utf-8"))
    td_copy = json.loads(json.dumps(td_before))

    plan_ro = rs._inspect_task_next_step(ws, td_copy, mutate=False)
    assert plan_ro["next_action"] == "finalize_task"
    assert json.loads(vst_path.read_text(encoding="utf-8")) == vst
    assert td_copy == td_before

    plan_rw = rs._inspect_task_next_step(ws, td_copy, mutate=True)
    assert plan_rw["next_action"] == "finalize_task"
    vst_after = json.loads(vst_path.read_text(encoding="utf-8"))
    assert vst_after["stage"] == "preserved_existing"
    assert vst_after["published_path"] == st_note_rel
    assert vst_after["verdict"] == "WATCH" and vst_after["digest_status"] == "complete"
    assert vst_after["review_slice_size"] is None and vst_after["error"] is None
    tgt_after = td_copy["targets"][0]
    assert tgt_after["status"] == "done" and tgt_after["note_path"] == st_note_rel
    assert "refresh_blocked" not in tgt_after
    assert "refresh_blocked=true" in td_copy["events"][-1]["detail"]


def test_sync_parent_after_publish_copied_existing_and_reconcile_scoping(tmp_path):
    ws = _init_workspace(tmp_path)
    vid = "fQbBPa0ADvs"
    lid = "PL1234567890"
    new_lid = "PL9999888877"

    # Reject copied_existing for playlist
    with pytest.raises(ValueError):
        rs.sync_parent_after_publish(ws, "playlist", lid, "copied_existing", None, None, "complete")

    # Old standalone task + child state (must NOT be read or modified by playlist copied_existing!)
    _, old_t = rs.init_task(ws, [vid])
    old_tid = old_t["task_id"]
    old_task_path = ws / "cache" / "tasks" / f"{old_tid}.json"
    old_events_before = list(json.loads(old_task_path.read_text(encoding="utf-8"))["events"])
    _setup_video_state(ws, vid, task_id=old_tid, stage="published", review_slice_size=4)
    vst_path = ws / "cache" / vid / "state.json"
    vst = json.loads(vst_path.read_text(encoding="utf-8"))
    vst["published_path"] = "output/2026_12_17-09_00-v/v.md"
    vc.atomic_write_json(vst_path, vst)
    old_child_before = json.loads(vst_path.read_text(encoding="utf-8"))

    # Batch task with both standalone vid (already done) and playlist lid
    _, batch_t = rs.init_task(ws, [vid, f"https://www.youtube.com/playlist?list={lid}"])
    btid = batch_t["task_id"]
    bt_path = ws / "cache" / "tasks" / f"{btid}.json"
    btd = json.loads(bt_path.read_text(encoding="utf-8"))
    btd["targets"][0].update(status="done", note_path="output/2026_12_17-09_00-v/v.md")
    vc.atomic_write_json(bt_path, btd)

    pl_bundle = "output/2026_12_17-18_00-playlist-demo"
    pl_st = rs._default_playlist_state(lid, task_id=btid, expanded_for_task=btid, stage="processing_videos")
    pl_st["bundle_dir"] = pl_bundle
    pl_st["entries"] = [{"index": 1, "video_id": vid, "status": "pending", "note_path": None, "verdict": None, "error": None, "refresh_blocked": False}]
    vc.atomic_write_json(ws / "cache" / "playlists" / lid / "state.json", pl_st)

    copied_pl_rel = f"{pl_bundle}/2026_12_17-09_00-v/v.md"
    rs.sync_parent_after_publish(
        ws,
        "video",
        vid,
        "copied_existing",
        copied_pl_rel,
        "READ_ONLY",
        "partial",
        task_id=None,
        list_id=lid,
        refresh_blocked=True,
    )
    assert json.loads(vst_path.read_text(encoding="utf-8")) == old_child_before
    assert json.loads(old_task_path.read_text(encoding="utf-8"))["events"] == old_events_before
    pl_after = json.loads((ws / "cache" / "playlists" / lid / "state.json").read_text(encoding="utf-8"))
    assert pl_after["entries"][0]["status"] == "skipped"
    assert pl_after["entries"][0]["refresh_blocked"] is True
    assert pl_after["entries"][0]["note_path"] == copied_pl_rel
    btd_after = json.loads(bt_path.read_text(encoding="utf-8"))
    assert btd_after["targets"][0]["status"] == "done"
    assert btd_after["targets"][0]["note_path"] == "output/2026_12_17-09_00-v/v.md"
    assert "refresh_blocked=true" in btd_after["events"][-1]["detail"]

    # Standalone copied_existing updates state.json to skipped_existing with actual digest_status ("partial")
    _, rev_t = rs.init_task(ws, [vid])
    rtid = rev_t["task_id"]
    rs.sync_parent_after_publish(
        ws,
        "video",
        vid,
        "copied_existing",
        "output/2026_12_17-09_00-v/v.md",
        "READ_ONLY",
        "partial",
        task_id=rtid,
        list_id=None,
    )
    vst_rev = json.loads(vst_path.read_text(encoding="utf-8"))
    assert vst_rev["stage"] == "skipped_existing" and vst_rev["digest_status"] == "partial"
    rt_after = json.loads((ws / "cache" / "tasks" / f"{rtid}.json").read_text(encoding="utf-8"))
    assert rt_after["targets"][0]["status"] == "skipped"
    assert "refresh_blocked" not in rt_after["targets"][0]

    # _reconcile_parent_children ignores cross-scope published_path
    vid_rec = "RecVid12345"
    _, rec_t = rs.init_task(ws, [vid_rec, f"https://www.youtube.com/playlist?list={lid}"])
    rec_tid = rec_t["task_id"]
    vst_rec_path = ws / "cache" / vid_rec / "state.json"
    _setup_video_state(ws, vid_rec, task_id=rec_tid, stage="published")
    vst_r = json.loads(vst_rec_path.read_text(encoding="utf-8"))
    vst_r["published_path"] = f"{pl_bundle}/2026_12_17-09_00-vr/vr.md"
    vc.atomic_write_json(vst_rec_path, vst_r)
    rec_td = json.loads((ws / "cache" / "tasks" / f"{rec_tid}.json").read_text(encoding="utf-8"))
    assert rs._reconcile_parent_children(ws, rec_td, []) is False
    assert rec_td["targets"][0]["status"] == "pending"

    # Also ignores standalone/other-playlist published_path for playlist entry
    pl_after["entries"].append({"index": 2, "video_id": vid_rec, "status": "pending", "note_path": None, "verdict": None, "error": None, "refresh_blocked": False})
    vc.atomic_write_json(ws / "cache" / "playlists" / lid / "state.json", pl_after)
    vst_r["published_path"] = "output/2026_12_17-09_00-vr/vr.md"
    vc.atomic_write_json(vst_rec_path, vst_r)
    assert rs._reconcile_parent_children(ws, rec_td, []) is True  # standalone target reconciled
    pl_check = json.loads((ws / "cache" / "playlists" / lid / "state.json").read_text(encoding="utf-8"))
    assert pl_check["entries"][1]["status"] == "pending"

    # reconstruct_video_state with list_id whose bundle_dir is None returns init (does not adopt standalone bundle)
    vid_new = "NewVid12345"
    _write_note(ws / "output" / "2026_12_17-09_00-nv" / "nv.md", vid_new)
    assert rs.reconstruct_video_state(ws, vid_new, list_id=new_lid)["stage"] == "init"

    # _describe_next_step formats copy_existing_video and output/
    act, detail = rs._describe_next_step({"next_action": "copy_existing_video", "target_id": vid, "source_note_path": copied_pl_rel})
    assert act == "copy_existing_video" and "copy-video-bundle" in detail
    _, pub_detail = rs._describe_next_step({"next_action": "publish_video", "target_id": vid, "round": 1})
    assert "`output/`" in pub_detail and "notes/" not in pub_detail


def test_playlist_sync_recovers_bundle_dir_and_cleanup_skips_symlink_backup(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import validate_playlist as vp

    ws = _init_workspace(tmp_path)
    lid = "PLrecBundle12"
    vid = "RecChild123"
    pl_folder = "2026_12_17-12_00-playlist-recovered"
    child_folder = "2026_12_17-11_55-child_one"
    pl_dir_out = ws / "output" / pl_folder
    child_note = pl_dir_out / child_folder / "child_one.md"
    _write_note(child_note, vid, status="complete", verdict="READ_ONLY")
    vc.atomic_write_text(
        pl_dir_out / "playlist-recovered.md",
        f'---\nlist_id: "{lid}"\ntitle: "Recovered"\nstatus: "complete"\ngenerated_at: "2026-12-17T12:00:00+07:00"\n---\n\n# Recovered\n',
    )

    # Missing/corrupt cache/playlists/<lid>/state.json with valid manifest
    pl_cache = ws / "cache" / "playlists" / lid
    pl_cache.mkdir(parents=True)
    vc.atomic_write_json(
        pl_cache / "manifest.json",
        {
            "list_id": lid,
            "title": "Recovered",
            "channel": "CH",
            "url": f"https://www.youtube.com/playlist?list={lid}",
            "entries": [{"index": 1, "video_id": vid, "title": "Child One", "url": f"https://youtu.be/{vid}"}],
        },
    )
    _, task = rs.init_task(ws, [f"https://www.youtube.com/playlist?list={lid}"])
    tid = str(task["task_id"])
    synced = rs._playlist_sync(ws, lid, task_id=tid)
    assert synced["bundle_dir"] == f"output/{pl_folder}"
    assert synced["entries"][0]["status"] == "skipped"

    draft_path = pl_cache / "playlist_digest.draft.md"
    draft_text = "\n".join([
        "---",
        f'list_id: "{lid}"',
        'title: "Recovered"',
        'channel: "CH"',
        f'url: "https://www.youtube.com/playlist?list={lid}"',
        'total_videos: "1"',
        'completed_videos: "1"',
        'incomplete_videos: "0"',
        'failed_videos: "0"',
        'status: "complete"',
        'generated_at: "2026-12-17T12:00:00+07:00"',
        "---",
        "",
        "# Recovered",
        "",
        "## 1. Tổng quan & khuyến nghị xem playlist",
        "",
        "Tóm tắt ngắn gọn.",
        "",
        "## 2. Bản đồ nội dung & mạch kiến thức chung",
        "",
        "Mạch chung.",
        "",
        "## 3. Danh sách video theo thứ tự & phán quyết",
        "",
        "| STT | Video | Thời lượng | Phán quyết | Trạng thái | Ghi chú nhanh |",
        "| --- | --- | --- | --- | --- | --- |",
        f"| 1 | [Child One]({child_folder}/child_one.md) | 00:10:00 | `READ_ONLY` | `complete` | OK |",
        "",
        "## 4. Thứ tự ưu tiên xem đề xuất",
        "",
        "1. Đọc mục 1.",
        "",
        "## 5. Điểm giao nhau, lặp lại & mâu thuẫn giữa các video",
        "",
        "Không có.",
        "",
        "## 6. Giới hạn, video lỗi & điểm chưa kiểm chứng",
        "",
        "Không có.",
        "",
    ])
    vc.atomic_write_text(draft_path, draft_text)
    vres = vp.validate_playlist(draft_path, playlist_state_path=pl_cache / "state.json", output_dir=ws / "output")
    assert vres["ok"] is True, vres["errors"]

    # Symlinked .backup.<32hex> must NOT be promoted to live_dir during cleanup
    fake_backup = ws / "output" / f".2026_12_17-12_05-sym.backup.{'a' * 32}"
    fake_backup.write_text("link-target", encoding="utf-8")
    live_dir = ws / "output" / "2026_12_17-12_05-sym"
    orig_is_symlink = Path.is_symlink
    monkeypatch.setattr(Path, "is_symlink", lambda self: True if self == fake_backup else orig_is_symlink(self))
    recovered = rs._cleanup_crash_artifacts(ws)
    assert not live_dir.exists() and not fake_backup.exists() and recovered
    assert rs._resolve_published_path_obj(ws, "output/a\x00b/c.md") is None
    assert rs._resolve_published_path_obj(ws, "output/a/../b/c.md") is None
