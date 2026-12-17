import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

import chunk_transcript as ct


def _sample_raw_note(body: str, desc: str = "Intro line") -> str:
    return (
        '---\ntitle: "Bài 1: Mạng máy tính"\nvideo_id: "fQbBPa0ADvs"\n'
        'language: "vi"\ncaption_type: "auto-generated"\nduration: "1m 30s"\ntags:\n  - yt-transcript\n---\n\n'
        f"# Bài 1: Mạng máy tính\n\n## Video Description\n\n{desc}\n\n## Transcript\n\n{body}\n"
    )


def test_parse_markdown_and_speech_only_total_chars(tmp_path):
    p = tmp_path / "raw_note.md"
    p.write_text(
        _sample_raw_note(
            "[00:05](https://www.youtube.com/watch?v=fQbBPa0ADvs&t=5s) Xin chào các bạn\n"
            "[00:20](https://www.youtube.com/watch?v=fQbBPa0ADvs&t=20s) Nhìn vào sơ đồ này",
            desc="X" * 4000,
        ),
        encoding="utf-8",
    )
    idx = ct.run_chunker(p, tmp_path / "chunks", run_date="2026-12-17")
    assert idx["total_chars"] < 100
    assert idx["output_filename"] == "2026-12-17_bai-1-mang-may-tinh_fQbBPa0ADvs.md"
    assert idx["transcript_sha256"] == hashlib.sha256(p.read_bytes()).hexdigest()
    assert idx["max_chars"] == 20000 and idx["overlap_chars"] == 500
    assert any(c["reason"] == "gap" for c in idx["visual_cues"])
    assert any(c["reason"] == "visual_phrase" for c in idx["visual_cues"])


def test_ignores_transcript_heading_inside_video_description(tmp_path):
    p = tmp_path / "raw_note.md"
    p.write_text(
        _sample_raw_note(
            "[00:01](https://www.youtube.com/watch?v=fQbBPa0ADvs&t=1s) Real spoken line",
            desc="Fake section:\n\n## Transcript\n\n[00:00](https://youtu.be/fQbBPa0ADvs?t=0) FAKE",
        ),
        encoding="utf-8",
    )
    cues, _ = ct.parse_transcript(p)
    assert [c["text"] for c in cues] == ["Real spoken line"]


def test_parse_fetch_json_and_asr_json_formats(tmp_path):
    fj = tmp_path / "raw.json"
    fj.write_text(json.dumps([{"text": "Hello", "start": 1.0, "duration": 2.0}]), encoding="utf-8")
    cues_f, _ = ct.parse_transcript(fj)
    assert cues_f[0]["start"] == 1.0 and cues_f[0]["end"] == 3.0

    aj = tmp_path / "asr.json"
    aj.write_text(
        json.dumps({"detected_language": "vi", "segments": [{"start": 0.0, "end": 4.5, "text": "Chào"}]}),
        encoding="utf-8",
    )
    cues_a, meta_a = ct.parse_transcript(aj)
    assert cues_a == [{"start": 0.0, "end": 4.5, "text": "Chào"}] and meta_a["detected_language"] == "vi"


def test_chapter_aligned_and_char_capped_overlap_chunking(tmp_path):
    p = tmp_path / "raw.json"
    cues = [{"start": float(i * 10), "duration": 9.0, "text": f"Word{i} " * 20} for i in range(12)]
    p.write_text(json.dumps(cues), encoding="utf-8")
    meta = tmp_path / "meta.json"
    meta.write_text(
        json.dumps(
            {
                "id": "fQbBPa0ADvs",
                "duration": 120,
                "chapters": [
                    {"start_time": 0, "end_time": 60, "title": "Ch1"},
                    {"start_time": 60, "end_time": 120, "title": "Ch2"},
                ],
            }
        ),
        encoding="utf-8",
    )
    idx = ct.run_chunker(p, tmp_path / "chunks", metadata_path=meta, run_date="2026-12-17", max_chars=2000)
    assert idx["chunk_count"] == 2
    assert idx["suggested_slug"] == "untitled"
    idx_small = ct.run_chunker(p, tmp_path / "chunks_s", metadata_path=meta, max_chars=300, overlap_chars=60)
    assert idx_small["chunk_count"] > 4


def test_detects_repeated_asr_tokens_and_cli_exit_codes(tmp_path, scripts_dir):
    cues = [{"start": 0.0, "end": 5.0, "text": "ừ ừ ừ ừ ừ kiểm tra"}]
    assert any(c["reason"] == "repeated_token" for c in ct.scan_visual_cues(cues))

    empty = tmp_path / "empty.json"
    empty.write_text("[]", encoding="utf-8")
    r1 = subprocess.run(
        [sys.executable, "-B", str(scripts_dir / "chunk_transcript.py"), "--transcript", str(empty), "--out-dir", str(tmp_path / "o")],
        capture_output=True,
        text=True,
    )
    assert r1.returncode == 1

    r2 = subprocess.run(
        [
            sys.executable,
            "-B",
            str(scripts_dir / "chunk_transcript.py"),
            "--transcript",
            str(empty),
            "--out-dir",
            str(tmp_path / "o"),
            "--max-chars",
            "0",
        ],
        capture_output=True,
        text=True,
    )
    assert r2.returncode == 2


def test_plain_timestamps_and_untimestamped_fallback(tmp_path):
    asr_md = tmp_path / "transcript_asr.md"
    asr_md.write_text(
        "[00:00:02] First line\n[01:02:03] Second line on screen\n",
        encoding="utf-8",
    )
    cues, _ = ct.parse_transcript(asr_md)
    assert cues == [
        {"start": 2.0, "end": None, "text": "First line"},
        {"start": 3723.0, "end": None, "text": "Second line on screen"},
    ]

    plain_md = tmp_path / "plain.md"
    plain_md.write_text("First paragraph.\n\nSecond paragraph.", encoding="utf-8")
    cues_plain, _ = ct.parse_transcript(plain_md)
    assert cues_plain == [
        {"start": 0.0, "end": None, "text": "First paragraph."},
        {"start": 0.0, "end": None, "text": "Second paragraph."},
    ]


def test_title_duration_video_id_priorities_and_stale_chunk_cleanup(tmp_path):
    video_dir = tmp_path / "dQw4w9WgXcQ"
    out_dir = video_dir / "chunks"
    out_dir.mkdir(parents=True)
    stale_chunk = out_dir / "chunk_99.md"
    stale_chunk.write_text("stale content\n", encoding="utf-8")

    transcript = tmp_path / "transcript.md"
    transcript.write_text(
        '---\ntitle: "Frontmatter Title"\n---\n\n[00:05] Hello world\n',
        encoding="utf-8",
    )
    meta = tmp_path / "metadata.json"
    meta.write_text(json.dumps({"title": "Metadata Title", "duration": 95}), encoding="utf-8")

    idx = ct.run_chunker(transcript, out_dir, metadata_path=meta, run_date="2026-12-17")
    assert idx["video_id"] == "dQw4w9WgXcQ"
    assert idx["duration_seconds"] == 95.0
    assert idx["suggested_slug"] == "metadata-title"
    assert idx["output_filename"] == "2026-12-17_metadata-title_dQw4w9WgXcQ.md"
    assert not stale_chunk.exists()
    assert (out_dir / "chunk_01.md").exists()
    assert (out_dir / "index.json").exists()


def test_cli_safepath_missing_file_and_invalid_args(tmp_path, scripts_dir):
    transcript = tmp_path / "raw.json"
    transcript.write_text(
        json.dumps([{"text": "Look at this diagram", "start": 0.0, "duration": 2.0}]),
        encoding="utf-8",
    )
    out_dir = tmp_path / "chunks"

    env = dict(os.environ)
    env["PYTHONSAFEPATH"] = "1"
    ok = subprocess.run(
        [
            sys.executable,
            "-B",
            str(scripts_dir / "chunk_transcript.py"),
            "--transcript",
            str(transcript),
            "--out-dir",
            str(out_dir),
            "--date",
            "2026-12-17",
        ],
        capture_output=True,
        text=True,
        env=env,
    )
    assert ok.returncode == 0
    raw_idx = (out_dir / "index.json").read_bytes()
    assert not raw_idx.startswith(b"\xef\xbb\xbf")
    assert b"\r\n" not in raw_idx
    assert raw_idx.endswith(b"\n")

    missing = subprocess.run(
        [
            sys.executable,
            "-B",
            str(scripts_dir / "chunk_transcript.py"),
            "--transcript",
            str(tmp_path / "missing.json"),
            "--out-dir",
            str(out_dir),
        ],
        capture_output=True,
        text=True,
    )
    assert missing.returncode == 1

    bad_overlap = subprocess.run(
        [
            sys.executable,
            "-B",
            str(scripts_dir / "chunk_transcript.py"),
            "--transcript",
            str(transcript),
            "--out-dir",
            str(out_dir),
            "--max-chars",
            "100",
            "--overlap-chars",
            "100",
        ],
        capture_output=True,
        text=True,
    )
    assert bad_overlap.returncode == 2

    bad_gap = subprocess.run(
        [
            sys.executable,
            "-B",
            str(scripts_dir / "chunk_transcript.py"),
            "--transcript",
            str(transcript),
            "--out-dir",
            str(out_dir),
            "--gap-seconds",
            "0",
        ],
        capture_output=True,
        text=True,
    )
    assert bad_gap.returncode == 2


def test_run_chunker_parses_utf8_bom_metadata_json(tmp_path):
    transcript = tmp_path / "raw.json"
    transcript.write_text(
        json.dumps([{"start": 0.0, "duration": 2.0, "text": "Xin chào"}]),
        encoding="utf-8",
    )
    meta = tmp_path / "metadata.json"
    meta.write_bytes(
        b"\xef\xbb\xbf"
        + json.dumps({"id": "fQbBPa0ADvs", "title": "Tiêu đề BOM", "duration": 42}).encode("utf-8")
    )

    idx = ct.run_chunker(transcript, tmp_path / "chunks", metadata_path=meta, run_date="2026-12-17")
    assert idx["video_id"] == "fQbBPa0ADvs"
    assert idx["suggested_slug"] == "tieu-de-bom"
    assert idx["duration_seconds"] == 42.0


def test_oversized_single_cue_split_and_zero_overlap():
    oversized = [{"start": 5.0, "end": 10.0, "text": "A" * 55}, {"start": 12.0, "end": 14.0, "text": "Tail cue"}]
    chunks = ct.build_chunks(oversized, [], max_chars=30, overlap_chars=5)
    assert len(chunks) == 4
    for slice_chunk in chunks[:3]:
        assert slice_chunk["chars"] <= 30
        assert str(slice_chunk["text"]).startswith("[00:00:05] ")
    reconstructed = "".join(str(c["text"])[len("[00:00:05] ") :] for c in chunks[:3])
    assert reconstructed == "A" * 55
    assert chunks[3]["text"] == "[00:00:12] Tail cue"

    tiny_slices = ct._split_oversized_cue(oversized[0], "[00:00:05] ABCDEF", max_chars=5, chapter="Ch1")
    assert all(s["chars"] <= 5 and s["chapter"] == "Ch1" for s in tiny_slices)
    assert "".join(str(s["text"]) for s in tiny_slices) == "[00:00:05] ABCDEF"

    seq_cues = [
        {"start": float(i * 10), "end": float(i * 10 + 5), "text": f"Cue{i}_" + ("x" * 15)}
        for i in range(4)
    ]
    no_overlap = ct.build_chunks(seq_cues, [], max_chars=70, overlap_chars=0)
    assert len(no_overlap) == 2
    lines_c0 = str(no_overlap[0]["text"]).splitlines()
    lines_c1 = str(no_overlap[1]["text"]).splitlines()
    assert len(lines_c0) == 2 and len(lines_c1) == 2
    assert set(lines_c0).isdisjoint(set(lines_c1))
