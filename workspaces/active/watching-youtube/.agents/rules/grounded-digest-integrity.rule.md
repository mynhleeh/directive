---
trigger: always_on
description: "Invariant accuracy, anti-dump, anti-vagueness, timestamp grounding, read-only cache inputs, mandatory verification gate, unattended degradation, and checkpoint resumability rules for YouTube video and playlist digests."
---

# Grounded Digest Integrity

Mandatory integrity, verification, and unattended-execution invariants governing every YouTube inspection and digest export in this workspace.

## 1. Accuracy & Substance Invariants

1. **Zero Fabrication or Silent Omission:** State only facts, numbers, quotes, URLs, and timestamps verified directly from the video metadata, transcript, inspected frames, or published child digests. Process every transcript chunk on long videos and every playlist entry before synthesis; never silently skip middle chapters or invent external links in Section 7 (copy links strictly from `metadata.json` description, or write "Không có liên kết tham khảo trong mô tả.").
2. **No Transcript Dumping:** Distill core arguments, mental models, concrete metrics, and trade-offs rather than paraphrasing the transcript chronologically. For transcripts of at least 5,000 characters, keep stripped digest prose well below the 60% anti-dump warning threshold and strictly below the 85% failure limit.
3. **No Vagueness:** Write concrete, falsifiable summaries so the reader can decide whether to watch or skip and absorb the real substance without re-scrubbing the timeline.
4. **Mandatory Timestamp Grounding:** Anchor core claims and insights in Section 3 of single-video digests to clickable `[HH:MM:SS](https://youtu.be/<video_id>?t=<sec>)` links targeting the digest's own `video_id` within verified video duration bounds.
5. **Visual Verification & Decorative Cover Boundary:** Never guess unreadable slides, code, diagrams, or handwritten text. Inspect captured JPEG frames directly before describing visual facts, and log unreadable frames or missing visual tooling honestly in Section 6. Treat downloaded YouTube thumbnail covers (`cover.<ext>`) as strictly decorative: never cite thumbnail text, numbers, or imagery as verified video footage or factual evidence unless independently confirmed in the transcript, metadata, or inspected video frames.

## 2. Mandatory Verification Gate & Honest Convergence

1. **No Unverified Publish:** Never publish any video or playlist digest directly or without first passing deterministic validation (`validate-video` / `validate-playlist`, exit 0) AND a fresh-context `digest-verifier` `PASS` review (0 defects) matching the exact SHA-256 hash of the staged draft (`digest.draft.md` or `playlist_digest.draft.md`).
2. **Unlimited Quality-Gated Repair Loop:** Enforce no fixed 2-pass cap and no time limit for resolving real errors, omissions, or internal/cross-file contradictions. For oversized inputs (more than 6 transcript chunks on a video, or more than 15 published child digests on a playlist), run windowed full-source slice verification (`round_<NN>_slice_<MM>.json`) sequentially across 100% of slices before final synthesis and repair.
3. **Stagnation Switch & Honest Downgrade:** When `stagnant_rounds >= 2`, switch strategy instead of repeating superficial edits: either acquire missing primary evidence (additional frames, raw chunk re-read, metadata re-check) or strip unverified claims, log the physical gap honestly in Section 6, and downgrade `status` to `partial` (or `incomplete` with `verdict: INCOMPLETE` on persistent blockers or empty unavailable playlists) so `digest-verifier` can honestly return `PASS`.

## 3. Read-Only Inputs, Degradation & Checkpoint Resumability

1. **Read-Only Cache Inputs & Python-Owned Artifacts:** Treat fetched raw inputs (`cache/<video_id>/raw_note.md`, `cache/<video_id>/transcript_asr.json`, `cache/<video_id>/metadata.json`, `cache/<video_id>/cover.*`, `cache/<video_id>/staged_assets/**`, and `cache/playlists/<list_id>/manifest.json`) as strictly read-only during synthesis. Never directly edit or write Python-owned files (`output/**`, `cache/hf/**`, `cache/tasks/**`, `cache/active_run.json`, `cache/*/state.json`, `cache/*/reviews/**`, `cache/playlists/*/state.json`, `cache/playlists/*/reviews/**`). Write synthesis outputs only to `chunk_notes/`, `visual_notes.md`, `digest.draft.md`, and `playlist_digest.draft.md`.
2. **Zero Routine Mid-Run Questions:** When given one or more YouTube URLs, video IDs, explicit playlists, or resume inputs, execute the full pipeline unattended without asking for routine confirmation (including automatic local `faster-whisper` ASR fallback when captions are genuinely absent).
3. **Honest Error, Backoff & `blocked` Routing:**
   - Execute up to 3 internal retries at 5s, 15s, and 45s inside `workspace_ops.py` for transient network, HTTP 429, timeout, or 5xx errors (and transient HTTP 403/429/rate-limit errors during `fetch-visuals`). If transient errors persist after 3 retries — or on download, CUDA, or ASR runtime failures — log to `cache/<video_id>/error.json` and report in chat without invoking `faster-whisper` and without creating an `INCOMPLETE` file in `output/`.
   - Stop immediately with 0 retries (`blocked` halt) on upstream `RequestBlocked`/`IpBlocked` errors or missing mandatory prerequisites (`youtube-fetcher` or `yt-dlp`), without invoking `faster-whisper` or writing `INCOMPLETE` to `output/`.
   - Emit an `INCOMPLETE` digest strictly for persistent blockers (private, unavailable, removed, login-gated, or age-restricted videos/playlists; live or upcoming streams; or captionless videos exceeding an explicit `--max-duration-seconds` cap) and route it through validation and `digest-verifier` before publishing.
   - Isolate failures per item and continue processing remaining URLs, IDs, or playlist entries.
4. **Checkpoint-First Resumability:** Persist every stage transition, review slice/round, playlist entry, and task event via atomic checkpoints (`run_state.py`) and ADR dossiers (`cache/tasks/<task_id>_<slug>.md`). On `completed_with_pending`, resume both `failed` and `awaiting_verification` items (plus `validated` or `verify_failed` playlist indexes) without discarding intact staged drafts or completed review slices.

## 4. Protection & Scoped Cleanup Boundaries

1. **Protect Existing Bundles & Assets:** Never overwrite an existing `complete` or `partial` video or playlist digest bundle under `output/` (or its `assets/`) with an `INCOMPLETE` or unvalidated draft. If a refresh yields a persistent blocker against an existing `complete` or `partial` digest in the same scope, preserve the existing bundle untouched, save `digest.incomplete.md` (or `playlist_digest.incomplete.md`) plus `error.json` in cache, and warn in chat.
2. **Scoped Refresh, Atomic Bundle Swaps & Copy:** Direct `delete **` stays denied across the workspace. Run single-video cleanup strictly via `workspace_ops.py clean-video` (always leaving `cache/hf/` and `cache/tasks/` untouched; removing `cover.*` alongside stale drafts; preserving `transcript_asr.json` on normal refresh and deleting it plus any `audio.*` only when explicit re-transcription is requested). Perform all `output/` bundle writes, replacements, and cross-scope duplicate copies atomically via `workspace_ops.py publish-video`, `publish-playlist`, and `copy-video-bundle` (never mutating the source bundle when copying between standalone and playlist scopes).
3. **Destructive Request Refusal:** Refuse destructive requests targeting `output/`, unrelated digests, or shared model/task caches in plain text, and require explicit user confirmation in the next turn before acting.
