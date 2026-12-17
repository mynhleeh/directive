import json
import os
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest
import transcribe_audio as ta


def test_reuses_valid_cached_asr_without_force(tmp_path, monkeypatch):
    out = tmp_path / "cache" / "fQbBPa0ADvs"
    out.mkdir(parents=True)
    (out / "transcript_asr.json").write_text(
        json.dumps({"model": "large-v3-turbo", "segments": []}),
        encoding="utf-8",
    )
    monkeypatch.setattr(
        ta,
        "probe_media",
        lambda *a, **k: (_ for _ in ()).throw(AssertionError("should not probe")),
    )
    rc = ta.main(
        [
            "--url",
            "https://youtu.be/fQbBPa0ADvs",
            "--video-id",
            "fQbBPa0ADvs",
            "--out-dir",
            str(out),
            "--hf-home",
            str(tmp_path / "hf"),
        ]
    )
    assert rc == 0


def test_corrupt_cached_asr_json_is_not_reused(tmp_path, monkeypatch):
    p = tmp_path / "transcript_asr.json"
    p.write_text('{"segments": [', encoding="utf-8")
    assert ta.load_valid_asr_cache(p) is None
    p.write_text('{"other": 1}', encoding="utf-8")
    assert ta.load_valid_asr_cache(p) is None
    p.write_text("[]", encoding="utf-8")
    assert ta.load_valid_asr_cache(p) is None

    out = tmp_path / "out_corrupt"
    out.mkdir(parents=True)
    (out / "transcript_asr.json").write_text('{"segments": [', encoding="utf-8")
    probed = []
    monkeypatch.setattr(
        ta,
        "probe_media",
        lambda *a, **k: probed.append(a[0]) or {"is_live": False, "duration": 2.0},
    )
    monkeypatch.setattr(
        ta,
        "download_audio",
        lambda *a, **k: (out / "audio.m4a").write_bytes(b"x") and (out / "audio.m4a") or (out / "audio.m4a"),
    )
    monkeypatch.setattr(
        ta,
        "transcribe_with_fallback",
        lambda *a, **k: (
            [{"start": 0.0, "end": 2.0, "text": "recovered"}],
            {
                "detected_language": "en",
                "language_probability": 0.98,
                "model": "large-v3-turbo",
                "device": "cuda",
                "compute_type": "int8_float16",
                "batch_size": 1,
                "beam_size": 5,
                "duration_seconds": 2.0,
            },
        ),
    )
    rc = ta.main(
        [
            "--url",
            "https://youtu.be/fQbBPa0ADvs",
            "--video-id",
            "fQbBPa0ADvs",
            "--out-dir",
            str(out),
            "--hf-home",
            str(tmp_path / "hf"),
        ]
    )
    assert rc == 0
    assert probed == ["https://youtu.be/fQbBPa0ADvs"]
    repaired = json.loads((out / "transcript_asr.json").read_text(encoding="utf-8"))
    assert repaired["segments"][0]["text"] == "recovered"


def test_live_stream_and_explicit_duration_cap_exit_3(tmp_path, monkeypatch):
    out = tmp_path / "out"
    monkeypatch.setattr(
        ta,
        "download_audio",
        lambda *a, **k: (_ for _ in ()).throw(AssertionError("should not download")),
    )

    monkeypatch.setattr(ta, "probe_media", lambda *a, **k: {"is_live": True, "duration": 100})
    assert (
        ta.main(
            [
                "--url",
                "https://youtu.be/fQbBPa0ADvs",
                "--video-id",
                "fQbBPa0ADvs",
                "--out-dir",
                str(out),
                "--hf-home",
                str(tmp_path / "hf"),
            ]
        )
        == 3
    )
    assert json.loads((out / "asr_manifest.json").read_text(encoding="utf-8"))["status"] == "skipped_live"

    monkeypatch.setattr(
        ta,
        "probe_media",
        lambda *a, **k: {"is_live": False, "live_status": "is_upcoming", "duration": None},
    )
    assert (
        ta.main(
            [
                "--url",
                "https://youtu.be/fQbBPa0ADvs",
                "--video-id",
                "fQbBPa0ADvs",
                "--out-dir",
                str(out),
                "--hf-home",
                str(tmp_path / "hf"),
            ]
        )
        == 3
    )
    assert json.loads((out / "asr_manifest.json").read_text(encoding="utf-8"))["status"] == "skipped_live"

    monkeypatch.setattr(
        ta,
        "probe_media",
        lambda *a, **k: {"is_live": False, "live_status": "not_live", "duration": 500},
    )
    assert (
        ta.main(
            [
                "--url",
                "https://youtu.be/fQbBPa0ADvs",
                "--video-id",
                "fQbBPa0ADvs",
                "--out-dir",
                str(out),
                "--hf-home",
                str(tmp_path / "hf"),
                "--max-duration-seconds",
                "300",
            ]
        )
        == 3
    )
    assert json.loads((out / "asr_manifest.json").read_text(encoding="utf-8"))["status"] == "skipped_duration"

    monkeypatch.setattr(
        ta,
        "probe_media",
        lambda *a, **k: {"is_live": False, "live_status": "not_live", "duration": 43200},
    )
    monkeypatch.setattr(
        ta,
        "download_audio",
        lambda *a, **k: (out / "audio.m4a").write_bytes(b"x") and (out / "audio.m4a") or (out / "audio.m4a"),
    )
    monkeypatch.setattr(
        ta,
        "transcribe_with_fallback",
        lambda *a, **k: (
            [],
            {
                "detected_language": "en",
                "language_probability": 0.9,
                "model": "large-v3-turbo",
                "device": "cuda",
                "compute_type": "int8",
                "batch_size": 1,
                "beam_size": 5,
                "duration_seconds": 43200.0,
            },
        ),
    )
    assert (
        ta.main(
            [
                "--url",
                "https://youtu.be/fQbBPa0ADvs",
                "--video-id",
                "fQbBPa0ADvs",
                "--out-dir",
                str(out),
                "--hf-home",
                str(tmp_path / "hf"),
            ]
        )
        == 0
    )


def test_cuda_fallback_wraps_iteration_resets_segments_and_no_silent_cpu(tmp_path, monkeypatch, capsys):
    calls = []
    progress_path = tmp_path / "prog.json"
    progress_snapshots = []
    orig_atomic_write = ta.atomic_write_text

    def spy_atomic_write(path, content):
        if Path(path) == progress_path:
            progress_snapshots.append(json.loads(content))
        return orig_atomic_write(path, content)

    monkeypatch.setattr(ta, "atomic_write_text", spy_atomic_write)

    class FakeModel:
        def __init__(self, name, device, compute_type, download_root):
            calls.append((device, compute_type))
            self.ct = compute_type

        def transcribe(self, path, **kw):
            assert kw["vad_filter"] is True and kw["language"] is None
            info = SimpleNamespace(duration=10.0, language="vi", language_probability=0.95)

            def gen():
                yield SimpleNamespace(start=0.0, end=5.0, text="part1")
                if self.ct == "int8_float16":
                    raise RuntimeError("CUDA OOM mid-stream")
                yield SimpleNamespace(start=5.0, end=10.0, text="part2")

            return gen(), info

    monkeypatch.setattr(ta, "_import_faster_whisper", lambda: (FakeModel, None))
    segs, meta = ta.transcribe_with_fallback(
        tmp_path / "a.wav",
        "large-v3-turbo",
        None,
        "cuda",
        "auto",
        False,
        1,
        5,
        tmp_path / "hf",
        progress_path,
    )
    assert calls == [("cuda", "int8_float16"), ("cuda", "int8")]
    assert [s["text"] for s in segs] == ["part1", "part2"]
    stderr_text = capsys.readouterr().err
    assert meta["compute_type"] == "int8" and "100%" in stderr_text
    assert "\r" not in stderr_text
    assert any(snap["pct"] == 0.0 and snap["compute_type"] == "int8" for snap in progress_snapshots)
    final_prog = json.loads(progress_path.read_text(encoding="utf-8"))
    assert final_prog["pct"] == 100.0
    assert final_prog["device"] == "cuda"
    assert final_prog["compute_type"] == "int8"


def test_gpu_strict_failure_vs_allow_cpu_fallback(tmp_path, monkeypatch):
    class FailCuda:
        def __init__(self, name, device, compute_type, download_root):
            if device == "cuda":
                raise RuntimeError("no cublas")

        def transcribe(self, path, **kw):
            return iter([SimpleNamespace(start=0.0, end=1.0, text="ok")]), SimpleNamespace(
                duration=1.0, language="vi", language_probability=0.9
            )

    monkeypatch.setattr(ta, "_import_faster_whisper", lambda: (FailCuda, None))
    with pytest.raises(RuntimeError):
        ta.transcribe_with_fallback(
            tmp_path / "a.wav",
            "large-v3-turbo",
            None,
            "cuda",
            "auto",
            False,
            1,
            5,
            tmp_path / "hf",
            tmp_path / "p.json",
        )
    segs, meta = ta.transcribe_with_fallback(
        tmp_path / "a.wav",
        "large-v3-turbo",
        None,
        "cuda",
        "auto",
        True,
        1,
        5,
        tmp_path / "hf",
        tmp_path / "p.json",
    )
    assert meta["device"] == "cpu" and meta["compute_type"] == "int8" and len(segs) == 1


def test_batched_pipeline_passes_without_timestamps_false(tmp_path, monkeypatch):
    seen = {}

    class FakeBatched:
        def __init__(self, model):
            pass

        def transcribe(self, path, **kw):
            seen.update(kw)
            return iter([]), SimpleNamespace(duration=1.0, language="en", language_probability=0.99)

    monkeypatch.setattr(ta, "_import_faster_whisper", lambda: (lambda *a, **k: object(), FakeBatched))
    ta.transcribe_with_fallback(
        tmp_path / "a.wav",
        "large-v3-turbo",
        "en",
        "cpu",
        "int8",
        False,
        4,
        3,
        tmp_path / "hf",
        tmp_path / "p.json",
    )
    assert (
        seen["batch_size"] == 4
        and seen["beam_size"] == 3
        and seen["vad_filter"] is True
        and seen["without_timestamps"] is False
    )


def test_local_input_audio_is_never_deleted(tmp_path, monkeypatch):
    local_audio = tmp_path / "my_clip.mp3"
    local_audio.write_bytes(b"mp3")
    out = tmp_path / "out"
    seen_probe_cmd = []

    def fake_run(cmd, **kw):
        seen_probe_cmd.extend(cmd)
        return SimpleNamespace(returncode=0, stdout=json.dumps({"format": {"duration": "2.5"}}), stderr="")

    monkeypatch.setattr(subprocess, "run", fake_run)
    monkeypatch.setattr(
        ta,
        "download_audio",
        lambda *a, **k: (_ for _ in ()).throw(AssertionError("should not download local audio")),
    )
    seen_lang = []

    def fake_transcribe(audio_path, model_name, language, *rest):
        seen_lang.append(language)
        return (
            [{"start": 0.0, "end": 2.5, "text": "hi"}],
            {
                "detected_language": "vi",
                "language_probability": 0.9,
                "model": "m",
                "device": "cuda",
                "compute_type": "int8",
                "batch_size": 1,
                "beam_size": 5,
                "duration_seconds": 2.5,
            },
        )

    monkeypatch.setattr(ta, "transcribe_with_fallback", fake_transcribe)
    assert (
        ta.main(
            [
                "--url",
                str(local_audio),
                "--video-id",
                "fQbBPa0ADvs",
                "--out-dir",
                str(out),
                "--hf-home",
                str(tmp_path / "hf"),
            ]
        )
        == 0
    )
    assert seen_probe_cmd[0] == "ffprobe"
    assert seen_probe_cmd[-1] == str(local_audio.resolve())
    assert seen_lang == [None]
    assert local_audio.exists()
    transcript_data = json.loads((out / "transcript_asr.json").read_text(encoding="utf-8"))
    assert transcript_data["video_id"] == "fQbBPa0ADvs"
    assert transcript_data["segments"][0]["text"] == "hi"
    assert (out / "transcript_asr.md").read_text(encoding="utf-8") == "[00:00:00] hi\n"
    manifest_data = json.loads((out / "asr_manifest.json").read_text(encoding="utf-8"))
    assert manifest_data["status"] == "ok"
    assert manifest_data["segment_count"] == 1


def test_download_audio_force_removes_stale_and_cleans_temp_unless_keep_audio(tmp_path, monkeypatch):
    out = tmp_path / "out"
    out.mkdir()
    stale = out / "audio.webm"
    stale.write_bytes(b"old")
    seen_cmd = []

    def fake_run(cmd, **kw):
        seen_cmd.extend(cmd)
        assert not stale.exists()
        (out / "audio.m4a").write_bytes(b"new")
        return SimpleNamespace(returncode=0, stdout="", stderr="")

    monkeypatch.setattr(subprocess, "run", fake_run)
    got = ta.download_audio("https://youtu.be/fQbBPa0ADvs", out, tmp_path / "ytc", force=True)
    assert got == out / "audio.m4a"
    assert "--ignore-config" in seen_cmd
    assert "--force-overwrites" in seen_cmd and any("audio.%(ext)s" in c for c in seen_cmd)
    assert seen_cmd[-2:] == ["--", "https://youtu.be/fQbBPa0ADvs"]

    # Without force, a single cached audio.* (ignoring *.part / *.tmp) is reused without calling subprocess.run.
    (out / "audio.m4a.part").write_bytes(b"partial")
    (out / "audio.m4a.tmp").write_bytes(b"tmp")
    monkeypatch.setattr(
        subprocess,
        "run",
        lambda *a, **k: (_ for _ in ()).throw(AssertionError("should reuse single cached audio")),
    )
    reused = ta.download_audio("https://youtu.be/fQbBPa0ADvs", out, tmp_path / "ytc", force=False)
    assert reused == out / "audio.m4a"

    monkeypatch.setattr(ta, "probe_media", lambda *a, **k: {"is_live": False, "duration": 1.0})
    monkeypatch.setattr(
        ta,
        "transcribe_with_fallback",
        lambda *a, **k: (
            [],
            {
                "detected_language": "vi",
                "language_probability": 1.0,
                "model": "m",
                "device": "cuda",
                "compute_type": "int8",
                "batch_size": 1,
                "beam_size": 5,
                "duration_seconds": 1.0,
            },
        ),
    )
    # Reused cached audio inside out_dir is still cleaned up after transcription when keep_audio is False.
    assert (
        ta.main(
            [
                "--url",
                "https://youtu.be/fQbBPa0ADvs",
                "--video-id",
                "fQbBPa0ADvs",
                "--out-dir",
                str(out),
                "--hf-home",
                str(tmp_path / "hf"),
            ]
        )
        == 0
    )
    assert not (out / "audio.m4a").exists()

    monkeypatch.setattr(
        ta,
        "download_audio",
        lambda *a, **k: (out / "audio.m4a").write_bytes(b"x") and (out / "audio.m4a") or (out / "audio.m4a"),
    )
    assert (
        ta.main(
            [
                "--url",
                "https://youtu.be/fQbBPa0ADvs",
                "--video-id",
                "fQbBPa0ADvs",
                "--out-dir",
                str(out),
                "--hf-home",
                str(tmp_path / "hf"),
                "--force",
            ]
        )
        == 0
    )
    assert not (out / "audio.m4a").exists()
    assert (
        ta.main(
            [
                "--url",
                "https://youtu.be/fQbBPa0ADvs",
                "--video-id",
                "fQbBPa0ADvs",
                "--out-dir",
                str(out),
                "--hf-home",
                str(tmp_path / "hf"),
                "--force",
                "--keep-audio",
            ]
        )
        == 0
    )
    assert (out / "audio.m4a").exists()


def test_missing_faster_whisper_exits_2_and_register_cuda_dll_dirs(tmp_path, monkeypatch):
    ws = tmp_path / "ws"
    sp = tmp_path / "sp"
    cublas = sp / "nvidia" / "cublas" / "bin"
    cudnn = sp / "nvidia" / "cudnn" / "bin"
    tools = ws / ".tools" / "cuda"
    for d in (cublas, cudnn, tools):
        d.mkdir(parents=True)
    added = []
    monkeypatch.setattr(sys, "path", [str(sp), str(sp)])
    monkeypatch.setenv("PATH", "")
    monkeypatch.setattr(os, "add_dll_directory", lambda p: added.append(str(p)) or object(), raising=False)
    res = ta.register_cuda_dll_dirs(ws)
    assert res == [str(cublas), str(cudnn), str(tools)] and added == res

    out = tmp_path / "out"
    monkeypatch.setattr(ta, "probe_media", lambda *a, **k: {"is_live": False, "duration": 1.0})
    monkeypatch.setattr(
        ta,
        "download_audio",
        lambda *a, **k: (out.mkdir(exist_ok=True), (out / "audio.m4a").write_bytes(b"x"))[1] and out / "audio.m4a",
    )
    monkeypatch.setattr(
        ta,
        "_import_faster_whisper",
        lambda: (_ for _ in ()).throw(ImportError("no faster_whisper")),
    )
    assert (
        ta.main(
            [
                "--url",
                "https://youtu.be/fQbBPa0ADvs",
                "--video-id",
                "fQbBPa0ADvs",
                "--out-dir",
                str(out),
                "--hf-home",
                str(tmp_path / "hf"),
            ]
        )
        == 2
    )
    assert (out / "audio.m4a").exists()


def test_runtime_error_writes_error_manifest_and_cleans_temp_audio(tmp_path, monkeypatch, capsys):
    out = tmp_path / "out"
    monkeypatch.setattr(ta, "probe_media", lambda *a, **k: {"is_live": False, "duration": 10.0})
    monkeypatch.setattr(
        ta,
        "download_audio",
        lambda *a, **k: (out.mkdir(exist_ok=True), (out / "audio.m4a").write_bytes(b"x"))[1] and out / "audio.m4a",
    )
    monkeypatch.setattr(
        ta,
        "transcribe_with_fallback",
        lambda *a, **k: (_ for _ in ()).throw(RuntimeError("CUDA cublas64_12.dll load failed")),
    )
    rc = ta.main(
        [
            "--url",
            "https://youtu.be/fQbBPa0ADvs",
            "--video-id",
            "fQbBPa0ADvs",
            "--out-dir",
            str(out),
            "--hf-home",
            str(tmp_path / "hf"),
        ]
    )
    assert rc == 1
    assert (out / "audio.m4a").exists()
    err_out = capsys.readouterr().err
    assert "CUDA cublas64_12.dll load failed" in err_out
    manifest = json.loads((out / "asr_manifest.json").read_text(encoding="utf-8"))
    assert manifest["status"] == "error"
    assert manifest["video_id"] == "fQbBPa0ADvs"
    assert manifest["model"] == "large-v3-turbo"
    assert manifest["device"] == "cuda"
    assert manifest["compute_type"] == "auto"
    assert "CUDA cublas64_12.dll load failed" in manifest["error"]


@pytest.mark.parametrize(
    "extra_args",
    [
        ["--batch-size", "0"],
        ["--beam-size", "0"],
        ["--max-duration-seconds", "-1"],
        ["--device", "tpu"],
        ["--video-id", "not-valid-id"],
    ],
)
def test_invalid_cli_args_exit_2(tmp_path, extra_args):
    base = {
        "--url": "https://youtu.be/fQbBPa0ADvs",
        "--video-id": "fQbBPa0ADvs",
        "--out-dir": str(tmp_path / "out"),
        "--hf-home": str(tmp_path / "hf"),
    }
    for i in range(0, len(extra_args), 2):
        base[extra_args[i]] = extra_args[i + 1]
    argv = []
    for k, v in base.items():
        argv.extend([k, v])
    assert ta.main(argv) == 2


def test_probe_media_remote_and_pythonsafepath(tmp_path, monkeypatch, scripts_dir):
    seen_cmd = []

    def fake_run(cmd, **kw):
        seen_cmd.extend(cmd)
        return SimpleNamespace(
            returncode=0,
            stdout=json.dumps({"is_live": False, "live_status": "not_live", "duration": 123}),
            stderr="",
        )

    monkeypatch.setattr(subprocess, "run", fake_run)
    info = ta.probe_media("https://youtu.be/fQbBPa0ADvs", tmp_path / "ytc")
    assert info["duration"] == 123
    assert "--ignore-config" in seen_cmd
    assert "--dump-single-json" in seen_cmd and "--skip-download" in seen_cmd and "--no-playlist" in seen_cmd
    assert seen_cmd[-2:] == ["--", "https://youtu.be/fQbBPa0ADvs"]

    env = os.environ.copy()
    env["PYTHONSAFEPATH"] = "1"
    proc = subprocess.run(
        [sys.executable, "-B", str(scripts_dir / "transcribe_audio.py"), "--help"],
        capture_output=True,
        text=True,
        env=env,
    )
    assert proc.returncode == 0


def test_explicit_compute_type_cpu_auto_and_time_based_progress(tmp_path, monkeypatch, capsys):
    calls = []

    class FakeModel:
        def __init__(self, name, device, compute_type, download_root):
            calls.append((device, compute_type))
            if device == "cuda":
                raise RuntimeError("cuda init error")

        def transcribe(self, path, **kw):
            assert kw["language"] == "vi"
            info = SimpleNamespace(duration=100.0, language="vi", language_probability=0.92)

            def gen():
                yield SimpleNamespace(start=0.0, end=2.0, text="line1\ncont")
                yield SimpleNamespace(start=2.0, end=4.0, text="line2")

            return gen(), info

    monkeypatch.setattr(ta, "_import_faster_whisper", lambda: (FakeModel, None))
    with pytest.raises(RuntimeError, match="cuda init error"):
        ta.transcribe_with_fallback(
            tmp_path / "a.wav",
            "large-v3-turbo",
            "vi",
            "cuda",
            "float16",
            False,
            1,
            5,
            tmp_path / "hf",
            tmp_path / "p1.json",
        )
    assert calls == [("cuda", "float16")]

    calls.clear()
    ticks = iter([0.0, 1.0, 17.0, 18.0])
    monkeypatch.setattr(ta.time, "monotonic", lambda: next(ticks))
    segs, meta = ta.transcribe_with_fallback(
        tmp_path / "a.wav",
        "large-v3-turbo",
        "vi",
        "cpu",
        "auto",
        False,
        1,
        5,
        tmp_path / "hf",
        tmp_path / "p2.json",
    )
    assert calls == [("cpu", "int8")]
    assert meta["device"] == "cpu" and meta["compute_type"] == "int8"
    assert [s["text"] for s in segs] == ["line1 cont", "line2"]
    err_lines = [line for line in capsys.readouterr().err.splitlines() if line.strip()]
    assert len(err_lines) == 3
    assert "2%" in err_lines[0] and "4%" in err_lines[1] and "100%" in err_lines[2]


def test_probe_failure_writes_error_manifest_and_exits_1(tmp_path, monkeypatch):
    out = tmp_path / "out_probe_fail"
    monkeypatch.setattr(
        subprocess,
        "run",
        lambda *a, **k: SimpleNamespace(returncode=1, stdout="", stderr="HTTP Error 404"),
    )
    rc = ta.main(
        [
            "--url",
            "https://youtu.be/fQbBPa0ADvs",
            "--video-id",
            "fQbBPa0ADvs",
            "--out-dir",
            str(out),
            "--hf-home",
            str(tmp_path / "hf"),
        ]
    )
    assert rc == 1
    manifest = json.loads((out / "asr_manifest.json").read_text(encoding="utf-8"))
    assert manifest["status"] == "error"
    assert "HTTP Error 404" in manifest["error"]


def test_cuda_retry_releases_failed_model_and_iterator_before_next_init(tmp_path, monkeypatch):
    import weakref

    model_refs = []
    iter_refs = []
    closed = []
    seen_on_second_init = {}

    class FakeIter:
        def __init__(self, owner):
            self.owner = owner
            self.step = 0

        def __iter__(self):
            return self

        def __next__(self):
            if self.step == 0:
                self.step += 1
                return SimpleNamespace(start=0.0, end=5.0, text="part1")
            raise RuntimeError("CUDA OOM mid-stream")

        def close(self):
            closed.append(True)

    class FakeModel:
        def __init__(self, name, device, compute_type, download_root):
            if len(model_refs) == 1:
                seen_on_second_init["first_model"] = model_refs[0]()
                seen_on_second_init["first_iter"] = iter_refs[0]()
            self.ct = compute_type
            model_refs.append(weakref.ref(self))

        def transcribe(self, path, **kw):
            info = SimpleNamespace(duration=10.0, language="vi", language_probability=0.95)
            if self.ct == "int8_float16":
                it = FakeIter(self)
                iter_refs.append(weakref.ref(it))
                return it, info
            return iter([SimpleNamespace(start=5.0, end=10.0, text="part2")]), info

    monkeypatch.setattr(ta, "_import_faster_whisper", lambda: (FakeModel, None))
    segs, meta = ta.transcribe_with_fallback(
        tmp_path / "a.wav",
        "large-v3-turbo",
        None,
        "cuda",
        "auto",
        False,
        1,
        5,
        tmp_path / "hf",
        tmp_path / "prog.json",
    )
    assert seen_on_second_init == {"first_model": None, "first_iter": None}
    assert closed == [True]
    assert model_refs[0]() is None
    assert iter_refs[0]() is None
    assert meta["compute_type"] == "int8"
    assert [s["text"] for s in segs] == ["part2"]


def test_probe_media_leading_dash_local_file_and_ytdlp_separator(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    dash_audio = tmp_path / "-clip.mp3"
    dash_audio.write_bytes(b"mp3")
    seen_cmds = []

    def fake_run(cmd, **kw):
        seen_cmds.append(list(cmd))
        if cmd[0] == "ffprobe":
            return SimpleNamespace(returncode=0, stdout=json.dumps({"format": {"duration": "3.0"}}), stderr="")
        if "--dump-single-json" in cmd:
            return SimpleNamespace(returncode=0, stdout=json.dumps({"is_live": False, "duration": 3.0}), stderr="")
        dl_dir = Path(cmd[cmd.index("-o") + 1]).parent
        (dl_dir / "audio.m4a").write_bytes(b"x")
        return SimpleNamespace(returncode=0, stdout="", stderr="")

    monkeypatch.setattr(subprocess, "run", fake_run)
    local_info = ta.probe_media("-clip.mp3", tmp_path / "ytc")
    assert local_info["duration"] == 3.0
    assert seen_cmds[0][0] == "ffprobe"
    assert seen_cmds[0][-1] == str(dash_audio.resolve())

    ta.probe_media("-weird-id", tmp_path / "ytc")
    assert seen_cmds[1][-2:] == ["--", "-weird-id"]

    ta.download_audio("-weird-id", tmp_path / "dl", tmp_path / "ytc", force=True)
    assert seen_cmds[2][-2:] == ["--", "-weird-id"]


def test_register_cuda_dll_dirs_converts_relative_paths_to_abspath(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "sp" / "nvidia" / "cublas" / "bin").mkdir(parents=True)
    (tmp_path / "ws" / ".tools" / "cuda").mkdir(parents=True)
    added = []
    monkeypatch.setattr(sys, "path", ["sp"])
    monkeypatch.setenv("PATH", "")
    monkeypatch.setattr(os, "add_dll_directory", lambda p: added.append(p) or object(), raising=False)

    res = ta.register_cuda_dll_dirs(Path("ws"))
    expected = [
        os.path.abspath("sp/nvidia/cublas/bin"),
        os.path.abspath("ws/.tools/cuda"),
    ]
    assert res == expected and added == expected
    assert all(Path(p).is_absolute() for p in res)


def test_transcribe_sets_hf_home_before_importing_faster_whisper(tmp_path, monkeypatch):
    monkeypatch.delenv("HF_HOME", raising=False)
    hf_home = tmp_path / "isolated_hf"
    seen_hf_home = []

    class FakeModel:
        def __init__(self, name, device, compute_type, download_root):
            pass

        def transcribe(self, path, **kw):
            return iter([]), SimpleNamespace(duration=1.0, language="vi", language_probability=0.9)

    def fake_import():
        seen_hf_home.append(os.environ.get("HF_HOME"))
        return FakeModel, None

    monkeypatch.setattr(ta, "_import_faster_whisper", fake_import)
    ta.transcribe_with_fallback(
        tmp_path / "a.wav",
        "large-v3-turbo",
        "vi",
        "cpu",
        "int8",
        False,
        1,
        5,
        hf_home,
        tmp_path / "prog.json",
    )
    assert seen_hf_home == [str(hf_home.resolve())]


def test_register_cuda_dll_dirs_prepends_path_without_duplicates(tmp_path, monkeypatch):
    ws = tmp_path / "ws"
    sp = tmp_path / "sp"
    cublas = sp / "nvidia" / "cublas" / "bin"
    cudnn = sp / "nvidia" / "cudnn" / "bin"
    tools = ws / ".tools" / "cuda"
    for d in (cublas, cudnn, tools):
        d.mkdir(parents=True)

    monkeypatch.setattr(sys, "path", [str(sp)])
    monkeypatch.setattr(os, "add_dll_directory", lambda _p: object(), raising=False)

    # Empty PATH yields exact entries with no stray leading/trailing separators.
    monkeypatch.setenv("PATH", "")
    ta.register_cuda_dll_dirs(ws)
    assert os.environ["PATH"] == os.pathsep.join([str(cublas), str(cudnn), str(tools)])

    # Repeated call does not duplicate entries.
    first_path = os.environ["PATH"]
    ta.register_cuda_dll_dirs(ws)
    assert os.environ["PATH"] == first_path

    # Existing entry with different case and trailing separator (on Windows) is not duplicated.
    existing_cudnn = (str(cudnn).upper() if os.name == "nt" else str(cudnn)) + os.sep
    other = str(tmp_path / "other" / "bin")
    monkeypatch.setenv("PATH", os.pathsep.join([existing_cudnn, other]))
    ta.register_cuda_dll_dirs(ws)
    assert os.environ["PATH"] == os.pathsep.join([str(cublas), str(tools), existing_cudnn, other])

    # When os.add_dll_directory is unavailable, returns [] without mutating PATH.
    monkeypatch.delattr(os, "add_dll_directory", raising=False)
    monkeypatch.setenv("PATH", other)
    assert ta.register_cuda_dll_dirs(ws) == []
    assert os.environ["PATH"] == other


def test_ytdlp_env_prepends_scripts_sets_deno_dir_and_preserves_parent(tmp_path, monkeypatch):
    ws = tmp_path / "ws"
    ws.mkdir()
    scripts_dir = tmp_path / "fake_venv" / "Scripts"
    scripts_dir.mkdir(parents=True)
    fake_py = scripts_dir / "python.exe"
    other = str(tmp_path / "sys" / "bin")
    expected_deno_dir = str((ws / "cache" / "deno").resolve())
    expected_scripts = str(scripts_dir.resolve())

    monkeypatch.setattr(ta, "find_workspace_root", lambda _p: ws)
    monkeypatch.setattr(sys, "executable", str(fake_py))
    monkeypatch.setenv("PATH", other)
    monkeypatch.delenv("DENO_DIR", raising=False)

    captured_envs: list[dict[str, str] | None] = []

    def fake_run(cmd, **kw):
        captured_envs.append(kw.get("env"))
        if "-o" in cmd:
            dl_dir = Path(cmd[cmd.index("-o") + 1]).parent
            (dl_dir / "audio.m4a").write_bytes(b"ok")
            return SimpleNamespace(returncode=0, stdout="", stderr="")
        return SimpleNamespace(returncode=0, stdout=json.dumps({"duration": 5}), stderr="")

    monkeypatch.setattr(subprocess, "run", fake_run)

    # Remote probe_media defaults DENO_DIR (and creates it) and prepends scripts_dir.
    ta.probe_media("https://youtu.be/fQbBPa0ADvs", tmp_path / "ytc")
    assert captured_envs[-1] is not None
    assert captured_envs[-1]["PATH"] == os.pathsep.join([expected_scripts, other])
    assert captured_envs[-1]["DENO_DIR"] == expected_deno_dir
    assert (ws / "cache" / "deno").is_dir()
    assert os.environ["PATH"] == other
    assert "DENO_DIR" not in os.environ

    # Whitespace-only DENO_DIR is treated as unset for download_audio.
    monkeypatch.setenv("DENO_DIR", "   ")
    ta.download_audio("https://youtu.be/fQbBPa0ADvs", tmp_path / "dl", tmp_path / "ytc", force=True)
    assert captured_envs[-1] is not None
    assert captured_envs[-1]["PATH"] == os.pathsep.join([expected_scripts, other])
    assert captured_envs[-1]["DENO_DIR"] == expected_deno_dir
    assert os.environ["DENO_DIR"] == "   "

    # Existing non-empty DENO_DIR is unconditionally overridden in child env while parent env is preserved; non-existent scripts dir is not prepended.
    custom_deno = str(tmp_path / "custom_deno")
    monkeypatch.setenv("DENO_DIR", custom_deno)
    monkeypatch.setattr(sys, "executable", str(tmp_path / "missing_venv" / "Scripts" / "python.exe"))
    ta.probe_media("https://youtu.be/fQbBPa0ADvs", tmp_path / "ytc")
    assert captured_envs[-1] is not None
    assert captured_envs[-1]["PATH"] == other
    assert captured_envs[-1]["DENO_DIR"] == expected_deno_dir
    assert os.environ["DENO_DIR"] == custom_deno
    assert captured_envs[-1]["XDG_CACHE_HOME"] == str((ws / "cache" / "xdg").resolve())
    assert captured_envs[-1]["HF_HOME"] == str((ws / "cache" / "hf").resolve())
    assert captured_envs[-1]["TEMP"] == str((ws / "cache" / "tmp").resolve())
    assert captured_envs[-1]["PYTHONDONTWRITEBYTECODE"] == "1"


def test_probe_media_local_does_not_create_deno_dir(tmp_path, monkeypatch):
    ws = tmp_path / "ws"
    ws.mkdir()
    clip = tmp_path / "clip.wav"
    clip.write_bytes(b"RIFF")
    monkeypatch.setattr(ta, "find_workspace_root", lambda _p: ws)
    monkeypatch.delenv("DENO_DIR", raising=False)
    monkeypatch.setattr(
        subprocess,
        "run",
        lambda cmd, **kw: SimpleNamespace(
            returncode=0, stdout=json.dumps({"format": {"duration": "1.0"}}), stderr=""
        ),
    )

    info = ta.probe_media(str(clip), tmp_path / "ytc")
    assert info["duration"] == 1.0
    assert not (ws / "cache" / "deno").exists()


def test_keyboard_interrupt_retains_downloaded_audio(tmp_path, monkeypatch):
    out = tmp_path / "out"
    monkeypatch.setattr(ta, "probe_media", lambda *a, **k: {"is_live": False, "duration": 10.0})
    monkeypatch.setattr(
        ta,
        "download_audio",
        lambda *a, **k: (out.mkdir(exist_ok=True), (out / "audio.m4a").write_bytes(b"x"))[1]
        and out / "audio.m4a",
    )
    monkeypatch.setattr(
        ta,
        "transcribe_with_fallback",
        lambda *a, **k: (_ for _ in ()).throw(KeyboardInterrupt()),
    )
    with pytest.raises(KeyboardInterrupt):
        ta.main(
            [
                "--url",
                "https://youtu.be/fQbBPa0ADvs",
                "--video-id",
                "fQbBPa0ADvs",
                "--out-dir",
                str(out),
                "--hf-home",
                str(tmp_path / "hf"),
            ]
        )
    assert (out / "audio.m4a").exists()
