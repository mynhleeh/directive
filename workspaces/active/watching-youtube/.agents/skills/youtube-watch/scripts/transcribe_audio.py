"""Local faster-whisper ASR fallback for captionless or forced-ASR videos."""

from __future__ import annotations

import argparse
import gc
import json
import math
import os
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

_SCRIPT_DIR = str(Path(__file__).resolve().parent)
if _SCRIPT_DIR not in sys.path:
    sys.path.insert(0, _SCRIPT_DIR)

from video_common import (
    atomic_write_json,
    atomic_write_text,
    build_isolated_env,
    ensure_workspace_tmpdir,
    find_workspace_root,
    format_hms,
    parse_video_id,
    prepend_path_entries,
    ytdlp_prefix,
)

_DLL_HANDLES: list[Any] = []
_PARTIAL_SUFFIXES: frozenset[str] = frozenset({".part", ".tmp", ".ytdl"})
_prepend_path_entries = prepend_path_entries
_ytdlp_prefix = ytdlp_prefix
_ytdlp_env = build_isolated_env


def _sanitize_error_message(exc: BaseException | str, max_len: int = 500) -> str:
    """Return a bounded single-line diagnostic without user-profile path leaks."""
    if isinstance(exc, BaseException):
        raw = str(exc).strip() or type(exc).__name__
    else:
        raw = str(exc).strip()
    try:
        home = str(Path.home())
    except RuntimeError:
        home = ""
    if home:
        raw = raw.replace(home, "~")
    cleaned = " ".join(raw.split())
    if len(cleaned) > max_len:
        return cleaned[: max_len - 3] + "..."
    return cleaned or "unknown error"


def _is_partial_audio_file(path: Path) -> bool:
    """Return True for incomplete yt-dlp temp or partial audio files."""
    suffix = path.suffix.lower()
    return (
        suffix in _PARTIAL_SUFFIXES
        or suffix.startswith(".part")
        or suffix.startswith(".tmp")
    )


def _find_cached_audio_files(out_dir: Path) -> list[Path]:
    """Return completed audio.* files inside out_dir in deterministic order."""
    return sorted(
        p
        for p in out_dir.glob("audio.*")
        if p.is_file() and not _is_partial_audio_file(p)
    )


def _parse_json_dict(raw_stdout: str, label: str) -> dict[str, object]:
    """Parse a JSON object from subprocess stdout, tolerating leading non-JSON lines."""
    text = raw_stdout.strip()
    if not text:
        raise RuntimeError(f"{label} returned empty JSON output")
    try:
        parsed = json.loads(text)
        if isinstance(parsed, dict):
            return parsed
    except json.JSONDecodeError:
        for line in reversed(text.splitlines()):
            candidate = line.strip()
            if not candidate.startswith("{"):
                continue
            try:
                parsed = json.loads(candidate)
            except json.JSONDecodeError:
                continue
            if isinstance(parsed, dict):
                return parsed
    raise RuntimeError(f"{label} returned invalid JSON payload")


def _write_manifest(path: Path, payload: dict[str, object]) -> None:
    """Atomically persist an ASR manifest dictionary as UTF-8 LF JSON."""
    atomic_write_json(path, payload)


def load_valid_asr_cache(path: Path) -> dict[str, object] | None:
    """Return parsed transcript_asr.json only when it is a JSON dict with a list under segments."""
    target = Path(path)
    if not target.is_file():
        return None
    try:
        data = json.loads(target.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, ValueError):
        return None
    if isinstance(data, dict) and isinstance(data.get("segments"), list):
        return data
    return None


def register_cuda_dll_dirs(workspace_root: Path) -> list[str]:
    """Register existing CUDA cublas/cudnn/local DLL directories on Windows."""
    if not hasattr(os, "add_dll_directory"):
        return []

    base_dirs = [Path(entry) for entry in sys.path if entry]
    base_dirs.append(Path(workspace_root) / ".venv" / "Lib" / "site-packages")

    candidates = [
        *(base / "nvidia" / "cublas" / "bin" for base in base_dirs),
        *(base / "nvidia" / "cudnn" / "bin" for base in base_dirs),
        Path(workspace_root) / ".tools" / "cuda",
    ]

    seen: set[str] = set()
    registered: list[str] = []
    for candidate in candidates:
        if not candidate.is_dir():
            continue
        try:
            norm_key = os.path.normcase(str(candidate.resolve()))
        except OSError:
            norm_key = os.path.normcase(os.path.abspath(str(candidate)))
        if norm_key in seen:
            continue
        seen.add(norm_key)
        abs_dir = os.path.abspath(str(candidate))
        handle = os.add_dll_directory(abs_dir)
        if handle is not None:
            _DLL_HANDLES.append(handle)
        registered.append(abs_dir)
    if registered:
        os.environ["PATH"] = prepend_path_entries(os.environ.get("PATH", ""), registered)
    return registered


def probe_media(source: str, ytdlp_cache: Path) -> dict[str, object]:
    """Probe media metadata/duration for either a local audio file or a remote URL."""
    source_path = Path(source)
    if source_path.is_file():
        cmd = [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "json",
            str(source_path.resolve()),
        ]
        try:
            proc = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                check=False,
            )
        except OSError as exc:
            raise RuntimeError(f"ffprobe invocation failed: {_sanitize_error_message(exc)}") from exc

        if proc.returncode != 0:
            detail = _sanitize_error_message(proc.stderr or proc.stdout or f"exit {proc.returncode}")
            raise RuntimeError(f"ffprobe failed for local media: {detail}")

        payload = _parse_json_dict(proc.stdout, "ffprobe")
        fmt = payload.get("format")
        raw_duration = fmt.get("duration") if isinstance(fmt, dict) else None
        duration = 0.0
        if raw_duration is not None and str(raw_duration).strip() not in {"", "N/A"}:
            try:
                duration = float(raw_duration)
            except (TypeError, ValueError):
                duration = 0.0
        return {"is_live": False, "live_status": "not_live", "duration": duration}

    cache_dir = Path(ytdlp_cache)
    cache_dir.mkdir(parents=True, exist_ok=True)
    cmd = [
        *ytdlp_prefix(),
        "--ignore-config",
        "--cache-dir",
        str(cache_dir),
        "--dump-single-json",
        "--skip-download",
        "--no-playlist",
        "--",
        source,
    ]
    try:
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
            env=build_isolated_env(find_workspace_root(Path(__file__))),
        )
    except OSError as exc:
        raise RuntimeError(f"yt-dlp probe invocation failed: {_sanitize_error_message(exc)}") from exc

    if proc.returncode != 0:
        detail = _sanitize_error_message(proc.stderr or proc.stdout or f"exit {proc.returncode}")
        raise RuntimeError(f"yt-dlp probe failed: {detail}")

    return _parse_json_dict(proc.stdout, "yt-dlp probe")


def download_audio(url: str, out_dir: Path, ytdlp_cache: Path, force: bool) -> Path:
    """Download audio-only stream into out_dir/audio.<ext>, reusing single cached audio unless force."""
    target_dir = Path(out_dir)
    target_dir.mkdir(parents=True, exist_ok=True)
    cache_dir = Path(ytdlp_cache)
    cache_dir.mkdir(parents=True, exist_ok=True)

    if not force:
        cached = _find_cached_audio_files(target_dir)
        if len(cached) == 1:
            return cached[0]

    for stale in target_dir.glob("audio.*"):
        if stale.is_file():
            stale.unlink(missing_ok=True)

    cmd = [
        *ytdlp_prefix(),
        "--ignore-config",
        "--cache-dir",
        str(cache_dir),
        "-f",
        "bestaudio/best",
        "--no-playlist",
        "--force-overwrites",
        "-o",
        str(target_dir / "audio.%(ext)s"),
        "--",
        url,
    ]
    try:
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
            env=build_isolated_env(find_workspace_root(Path(__file__))),
        )
    except OSError as exc:
        raise RuntimeError(f"yt-dlp download invocation failed: {_sanitize_error_message(exc)}") from exc

    if proc.returncode != 0:
        detail = _sanitize_error_message(proc.stderr or proc.stdout or f"exit {proc.returncode}")
        raise RuntimeError(f"yt-dlp audio download failed: {detail}")

    produced = _find_cached_audio_files(target_dir)
    if not produced:
        raise RuntimeError("yt-dlp finished without producing an audio.* file")
    if len(produced) == 1:
        return produced[0]
    return max(produced, key=lambda p: p.stat().st_mtime_ns)


def _import_faster_whisper() -> tuple[Any, Any]:
    """Lazily import WhisperModel and BatchedInferencePipeline from faster_whisper."""
    from faster_whisper import BatchedInferencePipeline, WhisperModel

    return WhisperModel, BatchedInferencePipeline


def _build_candidates(
    device: str,
    compute_type: str,
    allow_cpu_fallback: bool,
) -> list[tuple[str, str]]:
    """Build ordered (device, compute_type) fallback attempts without silent CPU downgrades."""
    if device == "cuda":
        if compute_type == "auto":
            candidates = [("cuda", "int8_float16"), ("cuda", "int8")]
        else:
            candidates = [("cuda", compute_type)]
        if allow_cpu_fallback:
            candidates.append(("cpu", "int8"))
        return candidates
    if device == "cpu":
        return [("cpu", "int8" if compute_type == "auto" else compute_type)]
    raise ValueError(f"Unsupported device {device!r}; expected 'cuda' or 'cpu'")


def _write_progress(
    progress_path: Path,
    pct: float,
    elapsed: float,
    eta: float | None,
    processed: float,
    duration: float,
    device: str,
    compute_type: str,
) -> None:
    """Atomically write ASR progress telemetry."""
    payload = {
        "pct": round(pct, 2),
        "elapsed_seconds": round(elapsed, 2),
        "eta_seconds": round(eta, 2) if eta is not None else None,
        "processed_seconds": round(processed, 2),
        "duration_seconds": round(duration, 2),
        "device": device,
        "compute_type": compute_type,
    }
    atomic_write_text(progress_path, json.dumps(payload, ensure_ascii=False, indent=2) + "\n")


def _format_progress_line(
    processed: float,
    duration: float,
    pct: float,
    elapsed: float,
    eta: float | None,
) -> str:
    """Format a newline-friendly stderr progress line."""
    eta_text = format_hms(max(0.0, eta)) if eta is not None else "unknown"
    return (
        f"[{format_hms(max(0.0, processed))} / {format_hms(max(0.0, duration))}] "
        f"{pct:.0f}% elapsed={format_hms(max(0.0, elapsed))} ETA={eta_text}"
    )


def transcribe_with_fallback(
    audio_path: Path,
    model_name: str,
    language: str | None,
    device: str,
    compute_type: str,
    allow_cpu_fallback: bool,
    batch_size: int,
    beam_size: int,
    hf_home: Path,
    progress_path: Path,
) -> tuple[list[dict[str, object]], dict[str, object]]:
    """Transcribe audio with faster-whisper using ordered GPU compute-type fallbacks."""
    hf_dir = Path(hf_home)
    hf_dir.mkdir(parents=True, exist_ok=True)
    os.environ["HF_HOME"] = str(hf_dir.resolve())
    register_cuda_dll_dirs(find_workspace_root(Path(__file__)))

    WhisperModel, BatchedInferencePipeline = _import_faster_whisper()
    candidates = _build_candidates(device, compute_type, allow_cpu_fallback)

    last_exc: Exception | None = None
    for idx, (cand_device, cand_compute_type) in enumerate(candidates):
        collected: list[dict[str, object]] = []
        last_pct = -5.0
        last_emit = 0.0
        start_wall = time.monotonic()
        model: Any = None
        pipeline: Any = None
        segments_iter: Any = None
        info: Any = None
        seg: Any = None
        failed = False
        _write_progress(progress_path, 0.0, 0.0, None, 0.0, 0.0, cand_device, cand_compute_type)

        try:
            model = WhisperModel(
                model_name,
                device=cand_device,
                compute_type=cand_compute_type,
                download_root=str(hf_dir.resolve()),
            )
            if batch_size > 1:
                if BatchedInferencePipeline is None:
                    raise RuntimeError("BatchedInferencePipeline is unavailable")
                pipeline = BatchedInferencePipeline(model)
                segments_iter, info = pipeline.transcribe(
                    str(audio_path),
                    batch_size=batch_size,
                    beam_size=beam_size,
                    language=language,
                    vad_filter=True,
                    without_timestamps=False,
                )
            else:
                segments_iter, info = model.transcribe(
                    str(audio_path),
                    beam_size=beam_size,
                    language=language,
                    vad_filter=True,
                )

            duration_seconds = max(0.0, float(getattr(info, "duration", 0.0) or 0.0))
            for seg in segments_iter:
                start = max(0.0, float(seg.start))
                end = max(start, float(seg.end))
                text = str(seg.text).replace("\r\n", " ").replace("\n", " ").strip()
                if text:
                    collected.append(
                        {
                            "start": round(start, 3),
                            "end": round(end, 3),
                            "text": text,
                        }
                    )

                elapsed = max(0.0, time.monotonic() - start_wall)
                processed = min(duration_seconds, end) if duration_seconds > 0 else end
                pct = min(100.0, (processed / duration_seconds) * 100.0) if duration_seconds > 0 else 0.0
                if 0.0 < pct < 100.0:
                    eta: float | None = elapsed * (100.0 - pct) / pct
                elif pct >= 100.0:
                    eta = 0.0
                else:
                    eta = None

                if (pct - last_pct >= 5.0) or (elapsed - last_emit >= 15.0):
                    print(
                        _format_progress_line(processed, duration_seconds, pct, elapsed, eta),
                        file=sys.stderr,
                        flush=True,
                    )
                    _write_progress(
                        progress_path,
                        pct,
                        elapsed,
                        eta,
                        processed,
                        duration_seconds,
                        cand_device,
                        cand_compute_type,
                    )
                    last_pct = pct
                    last_emit = elapsed

            elapsed = max(0.0, time.monotonic() - start_wall)
            if last_pct < 100.0:
                print(
                    _format_progress_line(duration_seconds, duration_seconds, 100.0, elapsed, 0.0),
                    file=sys.stderr,
                    flush=True,
                )
                _write_progress(
                    progress_path,
                    100.0,
                    elapsed,
                    0.0,
                    duration_seconds,
                    duration_seconds,
                    cand_device,
                    cand_compute_type,
                )

            detected_lang = str(getattr(info, "language", "") or (language or "unknown"))
            raw_prob = getattr(info, "language_probability", None)
            lang_prob = round(float(raw_prob), 4) if raw_prob is not None else None
            meta: dict[str, object] = {
                "model": model_name,
                "device": cand_device,
                "compute_type": cand_compute_type,
                "detected_language": detected_lang,
                "language_probability": lang_prob,
                "batch_size": batch_size,
                "beam_size": beam_size,
                "duration_seconds": round(duration_seconds, 3),
            }
            return collected, meta
        except Exception as exc:
            failed = True
            last_exc = exc.with_traceback(None)
            last_exc.__cause__ = None
            last_exc.__context__ = None
            collected = []
            if idx + 1 < len(candidates):
                next_dev, next_ct = candidates[idx + 1]
                print(
                    f"ASR attempt ({cand_device}, {cand_compute_type}) failed: "
                    f"{_sanitize_error_message(exc)}; retrying with ({next_dev}, {next_ct}).",
                    file=sys.stderr,
                    flush=True,
                )
        finally:
            if failed:
                close_fn = getattr(segments_iter, "close", None)
                if callable(close_fn):
                    try:
                        close_fn()
                    except Exception:
                        pass
                close_fn = None
                seg = None
                info = None
                segments_iter = None
                pipeline = None
                model = None

        if failed:
            gc.collect()

    assert last_exc is not None
    if isinstance(last_exc, RuntimeError):
        raise last_exc
    raise RuntimeError(f"Transcription failed: {_sanitize_error_message(last_exc)}") from last_exc


def _validate_params(
    url: str,
    video_id: str,
    model: str,
    device: str,
    compute_type: str,
    batch_size: int,
    beam_size: int,
    max_duration_seconds: float,
) -> str | None:
    """Validate runtime parameters and return normalized video_id, or None after logging to stderr."""
    if not str(url).strip():
        print("Invalid arguments: --url must be non-empty.", file=sys.stderr)
        return None
    try:
        valid_video_id = parse_video_id(video_id)
    except ValueError as exc:
        print(f"Invalid arguments: {exc}", file=sys.stderr)
        return None
    if not str(model).strip():
        print("Invalid arguments: --model must be non-empty.", file=sys.stderr)
        return None
    if device not in {"cuda", "cpu"}:
        print(f"Invalid arguments: --device must be 'cuda' or 'cpu', got {device!r}.", file=sys.stderr)
        return None
    if not str(compute_type).strip():
        print("Invalid arguments: --compute-type must be non-empty.", file=sys.stderr)
        return None
    if batch_size < 1:
        print("Invalid arguments: --batch-size must be >= 1.", file=sys.stderr)
        return None
    if beam_size < 1:
        print("Invalid arguments: --beam-size must be >= 1.", file=sys.stderr)
        return None
    if not math.isfinite(max_duration_seconds) or max_duration_seconds < 0:
        print("Invalid arguments: --max-duration-seconds must be >= 0.", file=sys.stderr)
        return None
    return valid_video_id


def run_transcribe(
    url: str,
    video_id: str,
    out_dir: Path,
    hf_home: Path,
    model: str = "large-v3-turbo",
    language: str | None = "auto",
    device: str = "cuda",
    compute_type: str = "auto",
    allow_cpu_fallback: bool = False,
    batch_size: int = 1,
    beam_size: int = 5,
    max_duration_seconds: float = 0.0,
    force: bool = False,
    keep_audio: bool = False,
) -> int:
    """Execute the full ASR check, probe, download, transcription, and cleanup flow."""
    valid_video_id = _validate_params(
        url,
        video_id,
        model,
        device,
        compute_type,
        batch_size,
        beam_size,
        max_duration_seconds,
    )
    if valid_video_id is None:
        return 2

    norm_language = (
        None
        if (language is None or not str(language).strip() or str(language).strip().lower() == "auto")
        else str(language).strip()
    )
    target_dir = Path(out_dir)
    hf_dir = Path(hf_home)
    transcript_json_path = target_dir / "transcript_asr.json"

    if not force and load_valid_asr_cache(transcript_json_path) is not None:
        return 0

    ytdlp_cache = find_workspace_root(Path(__file__)) / "cache" / "yt-dlp"
    is_local = Path(url).is_file()
    downloaded_temp = False
    succeeded = False

    try:
        probe = probe_media(url, ytdlp_cache)
        is_live = bool(probe.get("is_live"))
        live_status = str(probe.get("live_status") or "").strip().lower()
        raw_dur = probe.get("duration")
        probed_duration: float | None = None
        if raw_dur is not None:
            try:
                probed_duration = float(raw_dur)
            except (TypeError, ValueError):
                probed_duration = None

        if is_live or live_status in {"is_live", "is_upcoming"}:
            _write_manifest(
                target_dir / "asr_manifest.json",
                {
                    "status": "skipped_live",
                    "video_id": valid_video_id,
                    "model": model,
                    "device": device,
                    "compute_type": compute_type,
                    "live_status": live_status or "is_live",
                    "duration_seconds": probed_duration,
                },
            )
            print(f"Skipped live/upcoming stream for {valid_video_id}.", file=sys.stderr)
            return 3

        if max_duration_seconds > 0 and probed_duration is not None and probed_duration > max_duration_seconds:
            _write_manifest(
                target_dir / "asr_manifest.json",
                {
                    "status": "skipped_duration",
                    "video_id": valid_video_id,
                    "model": model,
                    "device": device,
                    "compute_type": compute_type,
                    "duration_seconds": probed_duration,
                    "max_duration_seconds": max_duration_seconds,
                },
            )
            print(
                f"Skipped {valid_video_id}: duration {probed_duration:.1f}s exceeds cap {max_duration_seconds:.1f}s.",
                file=sys.stderr,
            )
            return 3

        if is_local:
            audio_path = Path(url)
        else:
            audio_path = download_audio(url, target_dir, ytdlp_cache, force=force)
            downloaded_temp = (
                audio_path.parent.resolve() == target_dir.resolve()
                and audio_path.name.startswith("audio.")
            )

        segments, meta = transcribe_with_fallback(
            audio_path,
            model,
            norm_language,
            device,
            compute_type,
            allow_cpu_fallback,
            batch_size,
            beam_size,
            hf_dir,
            target_dir / "asr_progress.json",
        )

        transcript_payload = {
            "video_id": valid_video_id,
            "model": meta["model"],
            "device": meta["device"],
            "compute_type": meta["compute_type"],
            "detected_language": meta["detected_language"],
            "language_probability": meta["language_probability"],
            "batch_size": meta["batch_size"],
            "beam_size": meta["beam_size"],
            "duration_seconds": meta["duration_seconds"],
            "segments": segments,
        }
        atomic_write_json(transcript_json_path, transcript_payload)

        md_lines = [
            f"[{format_hms(max(0.0, float(seg['start'])))}] {seg['text']}"
            for seg in segments
        ]
        md_content = ("\n".join(md_lines) + "\n") if md_lines else ""
        atomic_write_text(target_dir / "transcript_asr.md", md_content)

        _write_manifest(
            target_dir / "asr_manifest.json",
            {
                "status": "ok",
                "video_id": valid_video_id,
                "model": meta["model"],
                "device": meta["device"],
                "compute_type": meta["compute_type"],
                "detected_language": meta["detected_language"],
                "language_probability": meta["language_probability"],
                "batch_size": meta["batch_size"],
                "beam_size": meta["beam_size"],
                "duration_seconds": meta["duration_seconds"],
                "segment_count": len(segments),
            },
        )
        succeeded = True
        return 0
    except ImportError as exc:
        print(f"Missing dependency: {_sanitize_error_message(exc)}", file=sys.stderr)
        return 2
    except Exception as exc:
        msg = _sanitize_error_message(exc)
        print(f"Error during transcription for {valid_video_id}: {msg}", file=sys.stderr)
        try:
            _write_manifest(
                target_dir / "asr_manifest.json",
                {
                    "status": "error",
                    "error": msg,
                    "video_id": valid_video_id,
                    "model": model,
                    "device": device,
                    "compute_type": compute_type,
                },
            )
        except OSError:
            pass
        return 1
    finally:
        if downloaded_temp and succeeded and not keep_audio:
            for temp_file in target_dir.glob("audio.*"):
                if temp_file.is_file():
                    temp_file.unlink(missing_ok=True)


def build_parser() -> argparse.ArgumentParser:
    """Construct the CLI argument parser for transcribe_audio.py."""
    parser = argparse.ArgumentParser(
        description="Local faster-whisper ASR fallback for YouTube videos or local audio."
    )
    parser.add_argument("--url", required=True, help="YouTube URL or local audio file path.")
    parser.add_argument("--video-id", required=True, help="11-character YouTube video ID.")
    parser.add_argument("--out-dir", required=True, help="Cache output directory for ASR artifacts.")
    parser.add_argument("--hf-home", required=True, help="Local Hugging Face cache directory.")
    parser.add_argument("--model", default="large-v3-turbo", help="faster-whisper model name.")
    parser.add_argument("--language", default="auto", help="Language code or 'auto' for detection.")
    parser.add_argument("--device", default="cuda", choices=("cuda", "cpu"), help="Inference device.")
    parser.add_argument("--compute-type", default="auto", help="CTranslate2 compute type or 'auto'.")
    parser.add_argument(
        "--allow-cpu-fallback",
        action="store_true",
        help="Explicitly allow falling back to CPU int8 if CUDA attempts fail.",
    )
    parser.add_argument("--batch-size", type=int, default=1, help="Batch size (>= 1).")
    parser.add_argument("--beam-size", type=int, default=5, help="Beam search width (>= 1).")
    parser.add_argument(
        "--max-duration-seconds",
        type=float,
        default=0.0,
        help="Optional duration cap in seconds (0 means unlimited).",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Force re-download (if remote) and re-transcribe even if valid cache exists.",
    )
    parser.add_argument(
        "--keep-audio",
        action="store_true",
        help="Retain temporary downloaded audio inside --out-dir after transcription.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    """CLI entrypoint for transcribe_audio.py."""
    parser = build_parser()
    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:
        return int(exc.code) if isinstance(exc.code, int) else 2

    ensure_workspace_tmpdir(find_workspace_root(Path(__file__)))
    return run_transcribe(
        url=args.url,
        video_id=args.video_id,
        out_dir=Path(args.out_dir),
        hf_home=Path(args.hf_home),
        model=args.model,
        language=args.language,
        device=args.device,
        compute_type=args.compute_type,
        allow_cpu_fallback=args.allow_cpu_fallback,
        batch_size=args.batch_size,
        beam_size=args.beam_size,
        max_duration_seconds=args.max_duration_seconds,
        force=args.force,
        keep_audio=args.keep_audio,
    )


if __name__ == "__main__":
    raise SystemExit(main())
