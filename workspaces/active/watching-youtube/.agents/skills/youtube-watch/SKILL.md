---
name: youtube-watch
description: "Use when given one or more YouTube URLs or 11-character video IDs, an explicit YouTube playlist, or a resume request (such as 'tiếp tục', an attached task dossier, or TASK-... ID) to watch, triage (WATCH, READ_ONLY, SKIP, INCOMPLETE), verify via a read-only subagent loop, and synthesize crash-safe Vietnamese Markdown digests in notes/, including captionless videos needing faster-whisper, noisy captions needing forced re-transcription, and refreshes or retries."
---

# YouTube Watch & Synthesis

Turn YouTube videos, multi-URL batches, and explicit playlists into verified Vietnamese Markdown digests under `notes/` plus deduplicated key frames in `notes/assets/<video_id>/`. Drive every step unattended via atomic JSON checkpoints and a fresh-context read-only `digest-verifier` loop.

**When NOT to use:** Standalone raw transcript/frame/media archiving without synthesis, channel crawls, endless/personal playlists (`RD*`, `LL`, `WL`, `LM`, `HL`), general Q&A, local non-YouTube media, or destructive workspace deletion requests.

## Hard Execution & Boundary Prohibitions

1. **Restricted script entrypoint only:** Execute every helper command strictly as a single `.venv\Scripts\python.exe -B .agents/skills/youtube-watch/scripts/<script>.py ...` invocation (never a leading dot-backslash prefix, matching the narrowed 4-slash-variant `shell` allowlist; never bare `python`, inline `-c` snippets, semicolon environment-variable chains, shell copy/move/delete cmdlets, or raw `yt-dlp`/`faster-whisper` CLI).
2. **Leading-dash ID safety:** Always pass `--flag=<value>` (for example `--video-id=<video_id>` and `--parse-input=<input>`) so leading-dash IDs like `-abcDEF1234` parse cleanly on Windows PowerShell 5.1.
3. **Never touch `youtube-fetcher` directly:** Never open `.agents/skills/youtube-fetcher/SKILL.md` and never invoke `fetch_media.py`, `fetch_transcript.py`, or `fetch_visuals.py` directly; call `workspace_ops.py` instead (which enforces local cache isolation, `--ignore-config`, and `--`).
4. **Python-owned & read-only paths:** Direct `delete **` is denied across the workspace. Never directly edit, write, or delete `notes/**`, `cache/hf/**`, `cache/tasks/**`, `cache/active_run.json`, `**/state.json`, `**/reviews/**`, or read-only inputs (`metadata.json`, `raw_note.md`, `transcript_asr.json`, `staged_assets/**`, `manifest.json`). Write synthesis files only to `chunk_notes/`, `visual_notes.md`, `digest.draft.md`, and `playlist_digest.draft.md`; never manually delete `.tmp`, slice JSONs, or `audio.*`.
5. **Unattended execution:** Never pause mid-run for routine confirmation (such as `faster-whisper` fallback, playlist index creation, or slice schema questions) and never ask the user for screenshots. Refuse destructive requests targeting `notes/` or shared caches in plain text.
6. **No unverified publish or fabrication:** Never write directly to `notes/`, never invent unseen facts, numbers, labels, links, timestamps, or invalid verdicts (`WATCH`, `READ_ONLY`, `SKIP`, `INCOMPLETE` only), and never skip `digest-verifier` or re-use a `PASS` after any edit to a staged draft.
7. **Single-level verifier fallback:** Run sequentially in one primary session and dispatch `digest-verifier` strictly as a 1-level read-only subagent with fresh context on every call. If `digest-verifier` is not listed among registered subagents, register a read-only subagent using the exact Markdown body of `.agents/agents/digest-verifier/agent.md` before dispatching it.

## Task Initialization & Crash-Safe Resume Loop

### Input Classification & New Tasks

Expand full playlists strictly for `/playlist?list=...` URLs or `watch?v=<vid>&list=...` when the user explicitly requests the full playlist (`--expand-watch-playlist`); otherwise `watch?v=<vid>&list=...` (including `list=RD...`) targets `<vid>` alone. Reject channel URLs and `RD*`, `LL`, `WL`, `LM`, `HL` playlist targets. Use `video_common.py --parse-input=<raw>` when pre-checking input classification, and start new requests with:

```powershell
.venv\Scripts\python.exe -B .agents/skills/youtube-watch/scripts/run_state.py init-task --input=<url_or_id>
```

Append repeatable `--input=<url_or_id>` and optional `--refresh`, `--force-asr`, `--expand-watch-playlist`, `--max-duration-seconds=<int>`, or `--title=<str>` flags. If `init-task` exits 2 with `status` equal to `invalid_input` (0 valid targets), report invalid inputs concisely in Vietnamese and stop without touching `active_run.json`.

### Resuming & Advancing the Loop

On any resume prompt (bare `tiếp tục`, attached ADR dossier `cache/tasks/TASK-...md`, `TASK-...` ID/prefix, or re-pasted URL) and at every loop iteration, run:

```powershell
.venv\Scripts\python.exe -B .agents/skills/youtube-watch/scripts/run_state.py resolve-resume
```

Pass `--task=<path_or_id>` (attached dossier or `TASK-...`), `--input=<url_or_id>` (re-pasted URL/ID), optional `--slice-size=<int>` (bounded 1–5 videos / 1–12 playlists; never alter mid-round once active slices match the current `draft_sha256`), or `--retry-blocked` (only on explicit user request to retry a `blocked` task). `resolve-resume` cleans orphan `*.tmp`, restores `.backup.*` assets, removes corrupt middle slices while keeping intact slices, invalidates slices if the draft changed, and resumes `completed_with_pending` across **both** `failed` and `awaiting_verification` items (plus `validated`/`verify_failed` playlist indexes). Inspect state anytime via `run_state.py video-status --video-id=<video_id>` or `list-tasks`, and record supplemental ADR notes via `log-event`.

## Dispatching All 18 `next_action` Values

### Terminal & Halted Actions (Exit Loop)

| `next_action` | Required Action & Vietnamese Output |
| --- | --- |
| `already_completed` | Exit loop cleanly; summarize `task_id`, `task_md`, and published paths in Vietnamese |
| `blocked_task` | Exit loop without retrying; report `blocked_reason`, `task_id`, `task_md`, and `--retry-blocked` option |
| `no_active_task` | Exit loop; explain no unfinished task exists and ask which URL, ID, or `TASK-...` dossier to process |

### Active Pipeline Actions (Loop Until `finalize_task`)

1. **`clean_video`:** Run `.venv\Scripts\python.exe -B .agents/skills/youtube-watch/scripts/workspace_ops.py clean-video --video-id=<video_id> --mode=<mode> --task-id=<task_id>` (`refresh` preserves `transcript_asr.json` and `audio.*`; `retranscribe` deletes them and sets `cleaned_for_task` so later `transcribe_audio.py` runs once without `--force`).
2. **`expand_playlist`:** Run `.venv\Scripts\python.exe -B .agents/skills/youtube-watch/scripts/workspace_ops.py expand-playlist --list-id=<list_id>`.
   - Exit 0: run `.venv\Scripts\python.exe -B .agents/skills/youtube-watch/scripts/run_state.py playlist-sync --list-id=<list_id> --task-id=<task_id>`.
   - `classification` equal to `blocked`: halt via `.venv\Scripts\python.exe -B .agents/skills/youtube-watch/scripts/run_state.py finalize-task --task-id=<task_id> --status=blocked --reason=<detail>`.
   - `classification` equal to `transient` (retries exhausted): write `cache/playlists/<list_id>/error.json` and mark `run_state.py target-set --task-id=<task_id> --target-type=playlist --target-id=<list_id> --status=failed --error=<detail>`.
   - `classification` equal to `persistent` (private/deleted playlist): write sentinel JSON (`entry_count` 0, empty `entries`, `title` `Untitled Playlist (<list_id>)`, `channel` `unknown`) to `cache/playlists/<list_id>/sentinel_manifest.json` and run `run_state.py playlist-sync --list-id=<list_id> --manifest=cache/playlists/<list_id>/sentinel_manifest.json --task-id=<task_id>` so the pipeline emits an `INCOMPLETE` sentinel playlist digest.
3. **`process_video`:** Resume from current `stage`, updating `.venv\Scripts\python.exe -B .agents/skills/youtube-watch/scripts/run_state.py video-set --video-id=<video_id> --task-id=<task_id> --stage=<stage>`:
   - **Probe (`init`):** Run `workspace_ops.py probe-video --video-id=<video_id>`.
     - `blocked` (`RequestBlocked`/`IpBlocked`) or missing mandatory runtime dep: 0 retries, 0 ASR, halt via `finalize-task --status=blocked`.
     - Exhausted `transient`: write `cache/<video_id>/error.json`, mark `video-set --stage=failed` (plus `playlist-update-item --status=failed` or `target-set --status=failed`), and continue remaining items (0 ASR, 0 `INCOMPLETE` in `notes/`).
     - `persistent` (private, removed, login/age gate) or `is_live`/`live_status` in `{is_live, is_upcoming}`: skip captions/ASR/chunking, stage an `INCOMPLETE` sentinel draft per `references/digest-template.md`, and set `stage=staged`. Otherwise set `stage=metadata`.
   - **Transcript (`metadata`):**
     - If `force_asr` is active (`clean-video --mode=retranscribe` already ran once), skip captions and invoke `transcribe_audio.py` directly **without** `--force` so retained `audio.*` is reused on resume.
     - Otherwise run `workspace_ops.py fetch-transcript --video-id=<video_id> --lang=vi,en`. If `classification` is `no_matching_lang`, retry **once** with `--lang=auto`; if still `no_matching_lang`, treat as `no_captions`.
     - Route `ok` as winning transcript (ignoring preserved `transcript_asr.json` on normal refresh), `blocked` -> `blocked` halt (0 ASR), `transient` -> `error.json` + `failed` (0 ASR), and `persistent` -> `INCOMPLETE` sentinel draft -> `stage=staged`.
     - On `no_captions`: reuse valid preserved `transcript_asr.json` on normal refresh (reading header metadata), else run `.venv\Scripts\python.exe -B .agents/skills/youtube-watch/scripts/transcribe_audio.py --url=https://youtu.be/<video_id> --video-id=<video_id> --out-dir=cache/<video_id> --hf-home=cache/hf --max-duration-seconds=<cap>` (omit `--force`; 0 means unlimited).
     - On winning caption or `transcribe_audio.py` exit 0, record `stage=transcript --transcript-source=<source>`. On `transcribe_audio.py` exit 1/2 (`RequestBlocked` or missing mandatory dep -> `blocked` halt; other CUDA/download/ASR error -> `error.json` + `failed`, no silent CPU fallback). On exit 3 (`skipped_duration`), skip `stage=transcript`, run `check-visual-deps`, capture up to 8 `--overview` frames if available, and stage an `INCOMPLETE` draft with rerun command in Section 6 -> `stage=staged`.
   - **Chunk & Sequential Read (`transcript` -> `chunked` -> `reading`):**
     - Reuse matching `chunks/index.json` or run `.venv\Scripts\python.exe -B .agents/skills/youtube-watch/scripts/chunk_transcript.py --transcript=<raw_note_or_asr_json> --metadata=cache/<video_id>/metadata.json --out-dir=cache/<video_id>/chunks` -> `stage=chunked`.
     - Read all chunks directly when `chunk_count <= 2`; when `chunk_count > 2`, read every `chunk_01.md..chunk_NN.md` sequentially (reuse non-empty `chunk_notes/chunk_NN.md` or write 250–400-word distilled notes; zero skipped middle chapters) -> `stage=reading`.
   - **Visuals & Draft (`reading` -> `visuals` -> `staged`):**
     - Run `workspace_ops.py check-visual-deps`; if exit 1, degrade cleanly to `transcript_only` (`status` `partial`, `verdict` `WATCH` if visuals irreplaceable, log in Section 6).
     - Fetch timestamps from `index.json["visual_cues"]` plus slide/chart/table/code/UI/ASR-garble cues via `workspace_ops.py fetch-visuals --video-id=<video_id> --pass=<N> --at=<csv>` (1–60 timestamps per pass; `--max-frames` auto-set for 13–60; `--force` only to replace a pass).
     - Handle **P3 `fetch-visuals`** results: on exit 0 with `status == "partial_visual_coverage"`, keep all usable frames and log `blocker` in Section 6; on exit 4 (`access_blocked`), do **not** loop or retry manually — degrade to `transcript_only` (`status` `partial`), logging `blocker.category`, `summary`, and optional `details` tail in Section 6; on exit 1, keep any partial frames or degrade to `partial` and log `blocker`.
     - Read `manifest.json`, inspect non-blank JPEG frames in batches of 4–8, append verified observations to `cache/<video_id>/visual_notes.md`, run at most 1 follow-up pass offset ±3–5s for blank/stale frames, record `--add-visual-pass=<N> --stage=visuals`, and stage kept frames via `workspace_ops.py stage-frame --video-id=<video_id> --src=<path> --name=<flat_name>` (`clear-staged-assets --video-id=<video_id>` before re-staging). Write `cache/<video_id>/digest.draft.md` per Synthesis Rules below and set `stage=staged`.
4. **`draft_playlist`:** Read `manifest.json`, `cache/playlists/<list_id>/state.json`, and all published child digests under `notes/`, stage `cache/playlists/<list_id>/playlist_digest.draft.md` matching `references/playlist-template.md` verbatim (including `total_videos: "0"` sentinel when empty/unavailable), and run `.venv\Scripts\python.exe -B .agents/skills/youtube-watch/scripts/run_state.py playlist-update-item --list-id=<list_id> --stage=staged --task-id=<task_id>`.
5. **`validate_video` / `validate_playlist`:** Loop draft fixes until exit 0 before dispatching `digest-verifier`:
   - Video: `.venv\Scripts\python.exe -B .agents/skills/youtube-watch/scripts/workspace_ops.py validate-video --video-id=<video_id> --round=<round> --transcript-chars=<total_chars> --duration-seconds=<sec> --task-id=<task_id>` (pass `--transcript-chars=0` when `transcript_source` is `none`; omit `--duration-seconds` if unknown).
   - Playlist: `.venv\Scripts\python.exe -B .agents/skills/youtube-watch/scripts/workspace_ops.py validate-playlist --list-id=<list_id> --round=<round> --task-id=<task_id>`.
6. **`verify_video_slice` / `verify_playlist_slice`:** Dispatch fresh-context read-only `digest-verifier` in `video_slice` or `playlist_slice` mode (per `references/verifier-rubric.md`) against `slice_items` and the draft. Record via `.venv\Scripts\python.exe -B .agents/skills/youtube-watch/scripts/run_state.py record-review-slice --target-type=<video|playlist> --target-id=<id> --slice=<slice> --round=<round> --total-slices=<total_slices> --items-json=<json> --defects-json=<json> --summary=<str> --task-id=<task_id>` (or `--defects-file=<path>`). Complete all slices `1..T` before final synthesis.
7. **`verify_video` / `verify_playlist`:** Mandatory for single-call drafts AND after the final slice `T/T` completes. Dispatch fresh-context read-only `digest-verifier` in `video` or `playlist` mode (checking `validator_round_<NN>.json`, `slice_files`, metadata/state, child notes, and every staged JPEG). Record via `.venv\Scripts\python.exe -B .agents/skills/youtube-watch/scripts/run_state.py record-review --target-type=<video|playlist> --target-id=<id> --verdict=<PASS|FAIL> --round=<round> --total-slices=<total_slices> --defects-json=<json> --summary=<str> --task-id=<task_id>` (or `--defects-file=<path>`).
   - **Verifier dispatch failure recovery:** If dispatching `digest-verifier` fails due to a transient harness/model error during any `verify_*` step, pause via `workspace_ops.py sleep` with `--seconds=5`, `--seconds=15`, and `--seconds=45` (up to 3 retries), keeping all completed `round_<NN>_slice_*.json` files intact. If all retries fail on a multi-item batch/playlist video, keep `state.json` at `validated`, mark `awaiting_verification` (`playlist-update-item` and/or `target-set --status=awaiting_verification`), log an ADR event, and continue remaining items (`finalize-task` -> `completed_with_pending`); on a single-video task or `verify_playlist*`, keep `validated`, mark `awaiting_verification`, and finalize as `completed_with_pending`.
8. **`repair_video` / `repair_playlist`:** **Unlimited quality-gated loop (zero 2-pass cap, zero time limit).** Read `review_path`, fix every defect in the staged draft (re-staging assets via `clear-staged-assets` + `stage-frame` if needed), then run `validate-video` / `validate-playlist` and route via `resolve-resume` to fresh `digest-verifier` round `N + 1` (running `verify_*_slice` `1..T` before final `verify_*` when windowed). If `stagnant_rounds >= 2`, **switch strategy**: gather missing primary evidence (re-read raw chunks, fetch an extra visual pass, re-check child notes) OR strip unsupported claims, document physical gaps honestly in Section 6, downgrade `status` to `partial` (or `incomplete` + `verdict: INCOMPLETE`), re-validate, and reach `PASS`.
9. **`publish_video` / `publish_playlist`:** Run `.venv\Scripts\python.exe -B .agents/skills/youtube-watch/scripts/workspace_ops.py publish-video --video-id=<video_id> --transcript-chars=<total_chars> --duration-seconds=<sec> --date=<YYYY-MM-DD> --slug=<slug> --task-id=<task_id> --list-id=<list_id>` (omit optional `--duration-seconds` or `--list-id` when absent) or `workspace_ops.py publish-playlist --list-id=<list_id> --date=<YYYY-MM-DD> --slug=<slug> --task-id=<task_id>`. Python enforces the SHA-256 `PASS` gate, `INCOMPLETE` preservation guard (`preserved_existing` + `digest.incomplete.md` / `playlist_digest.incomplete.md` + `refresh_blocked: true`), and Windows-safe atomic swap.
10. **`finalize_task`:** Run `.venv\Scripts\python.exe -B .agents/skills/youtube-watch/scripts/run_state.py finalize-task --task-id=<task_id>`, then output a concise Vietnamese summary (`task_id`, ADR path `cache/tasks/<task_id>_<slug>.md`, task status, per-item verdicts/paths/warnings, and exact resume hint if unfinished).

## Synthesis & Validation Rules

1. **Templates & hygiene:** Match `references/digest-template.md` (single videos) or `references/playlist-template.md` (playlists) verbatim: all 10 double-quoted YAML frontmatter keys, exact Vietnamese H2 headings in order, zero body `---` thematic breaks, plain `###` headings without `[HH:MM:SS](url)` links, un-backticked plain numbers (80%, 1400), and relative image links `![mô tả ngắn](assets/<video_id>/<file>)` only.
2. **Single-home MECE rule:** State every distinct fact, command, or number once in its single best home across Sections 2–4; in Section 4 choose **either** a compact table **or** terse bullets for a comparison, never both. Omit greeting, weather, and subscribe/teaser filler.
3. **Prose budget (`total_chars >= 5000`):** Keep stripped prose `<= 0.50 * total_chars` (roughly 550–600 words for a 6,000-char transcript; > 60% warns and > 85% fails `ANTI_DUMP_ERROR`). Anchor Section 3 claims to clickable `[HH:MM:SS](https://youtu.be/<video_id>?t=<sec>)` links within `duration_seconds + 5`.

## Red Flags & Rationalization Blockers

| Excuse / Failure Pattern | Mandatory Counter-Rule |
| --- | --- |
| "Gấp lắm, skip `digest-verifier` or fix a quick typo after `PASS` and write directly to `notes/`." | Any draft edit changes `draft_sha256` and fails `publish-video` / `publish-playlist`. Re-run `validate-*`, pass fresh `digest-verifier`, record `PASS`, and publish via `workspace_ops.py`. |
| "Old workflow banned subagents / ran `validate_digest.py` or shell file-copy/move cmdlets directly." | V2 mandates 1-level `digest-verifier` (auto-registering from `.agents/agents/digest-verifier/agent.md` if absent), `workspace_ops.py validate-*`, and atomic `publish-*`. |
| "Rounds 1–2 failed on a blurry 360p frame, so stop at a 2-pass cap, move to `digest.failed.md`, or guess `14 ms`." | Zero 2-pass cap and zero fabrication. On `stagnant_rounds >= 2`, switch strategy: fetch extra primary evidence OR strip the unverified number, log the 360p limit in Section 6, downgrade `status: partial` (`verdict: WATCH` if visuals irreplaceable), re-validate, and pass round 3 `digest-verifier`. |
| "Run semicolon environment-variable chains, a leading dot-backslash prefix before `.venv`, raw `yt-dlp`, `fetch_transcript.py`, or `fetch_visuals.py` directly." | Violates the narrowed 4-slash `shell` allowlist. Run `.venv\Scripts\python.exe -B .agents/skills/youtube-watch/scripts/...` directly (`workspace_ops.py` handles isolation). |
| "Delete corrupt `.tmp` or `round_01_slice_04.json` manually, or discard slices 1–3." | Direct `delete **` is denied. Run `run_state.py resolve-resume` — it cleans orphan `*.tmp`, preserves valid slices 1–3, and reschedules only broken slice 4. |
| "Stop and ask the user mid-resume about slice JSON schema, playlist index format, or `faster-whisper`." | Never ask routine or mid-run questions. `resolve-resume` returns exact `next_action` and slice metadata; `references/` holds every schema. |
| "Slice T/T just finished, so repair or publish directly without `verify_video` / `verify_playlist`." | Slices check raw chunks/children only. Always run final synthesis `verify_video` / `verify_playlist` and `record-review` before `repair_*` or `publish_*`. |
| "User wants 'không sót ý nào', so repeat every fact across Sections 2, 3, 4 prose, and a summary table." | State each distinct fact once in its single home under `<= 0.50 * total_chars`; > 60% warns and > 85% fails with `ANTI_DUMP_ERROR`. |
| "HTTP 429 on captions means run local `faster-whisper` or write `INCOMPLETE` in `notes/`." | `workspace_ops.py` retries transient errors 3 times (5s/15s/45s), halts `blocked` at 0 retries, and records `failed` + `error.json` without ASR or `INCOMPLETE` in `notes/`. |
