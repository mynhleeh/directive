---
name: watching-youtube-workspace
description: "Live-paired active workspace bundle for autonomous YouTube video and playlist inspection, 2-tier read-only subagent verification, resumable ADR task logs, Vietnamese triage Markdown digests, and local faster-whisper GPU ASR fallback."
tags: [workspace, watching-youtube, youtube-analyst, digest-verifier, video-digest, playlist-digest, vietnamese, faster-whisper, live-paired, active]
---

# Watching YouTube Workspace

Active `Live-paired` configuration bundle for autonomous YouTube video and playlist inspection, Vietnamese triage (`WATCH`, `READ_ONLY`, `SKIP`, `INCOMPLETE`), thumbnail cover download and key-frame capture on demand, 2-tier read-only subagent verification (windowed for oversized inputs), resumable ADR task dossiers under `cache/tasks/`, and validated Markdown digest bundles under `output/` (self-contained per-video folders holding `<content_title>.md`, optional decorative `assets/cover.<ext>`, and frames under `assets/`, plus sibling playlist folders holding nested child video bundles). Keep `.agents/`, `.opencode/agents/`, `opencode.jsonc`, `pyproject.toml`, and `tests/` mirrored with the external live workspace without embedding fixed workstation paths here. Presence of these files documents the declared configuration; it does not prove that a runtime has loaded or selected the agent, rules, or skills.

## Purpose and Scope

This workspace supports unattended dual-harness YouTube video and explicit playlist triage (`output/YYYY_MM_DD-HH_MM-playlist-<ten_playlist>/playlist-<ten_playlist>.md` with nested child video bundles and 2-segment relative links) and substitute-reading digest synthesis (`output/YYYY_MM_DD-HH_MM-<content_title>/<content_title>.md` with ISO-8601 `generated_at` timestamps and bidirectional cross-scope duplicate copy via `copy-video-bundle`). It prioritizes Vietnamese content with local GPU `faster-whisper` (`large-v3-turbo`) fallback when captions are missing or unusable, audits staged drafts through a fresh-context 1-level read-only `digest-verifier` subagent (using `video_slice` / `playlist_slice` windowed passes for videos exceeding 6 chunks or playlists exceeding 15 published child digests before final `video` / `playlist` synthesis checks), tracks resumable execution in `cache/tasks/` ADR dossiers (where `completed_with_pending` resumes both `failed` and `awaiting_verification` items plus `validated` or `verify_failed` playlist indexes), and keeps unrelated output bundles, local model caches, and raw media isolated.

| Resource | Purpose |
| --- | --- |
| [YouTube Analyst agent](.agents/agents/youtube-analyst/agent.md) | Canonical primary agent definition for video/playlist routing, unattended execution, verification loops, caching boundaries, and summary reporting |
| [Digest Verifier agent](.agents/agents/digest-verifier/agent.md) | Canonical 1-level read-only subagent definition auditing single-call or windowed video and playlist drafts against primary evidence |
| [Grounded digest integrity rule](.agents/rules/grounded-digest-integrity.rule.md) | Grounding, anti-dump, media safety, verification, and unattended degradation invariants |
| [Digest markdown format rule](.agents/rules/digest-markdown-format.rule.md) | Ten-key YAML frontmatter, seven-section video and six-section playlist digest contracts, and Markdown hygiene |
| [YouTube Watch skill](.agents/skills/youtube-watch/SKILL.md) | End-to-end video/playlist triage, resume loop, templates, verifier rubric, and 7 Python helper scripts |
| [OpenCode analyst mirror](.opencode/agents/youtube-analyst.md) | OpenCode primary agent definition sharing canonical body prose with the `.agents/` analyst agent |
| [OpenCode verifier mirror](.opencode/agents/digest-verifier.md) | OpenCode read-only subagent definition sharing canonical body prose with the `.agents/` verifier agent |
| [OpenCode config](opencode.jsonc) | OpenCode V2 configuration: `policies` blocking `mcp.use` on `browse*`, narrowed 4-slash `shell` allowlist, direct `delete **` denied, raw-input denies, and strictly read-only `digest-verifier` |
| [Python project manifest](pyproject.toml) | Python 3.12-3.14 dependencies, optional `cuda` and `dev` extras, and `pytest` settings |
| [Workspace tests](tests/test_workspace_parity.py) | Unit, CLI, parity, and eval suite covering helpers, playlist/state/ops contracts, dual-harness parity, and OpenCode V2 permissions |

## Skills and Upstream Dependencies

The project-specific `youtube-watch` skill stays in this bundle alongside its references (`references/digest-template.md`, `references/playlist-template.md`, `references/verifier-rubric.md`) and 7 Python helper scripts (`video_common.py`, `chunk_transcript.py`, `transcribe_audio.py`, `validate_digest.py`, `validate_playlist.py`, `run_state.py`, `workspace_ops.py`). Shared skills stay in the [shared skills catalog](../../../instructions/skills/INDEX.md) and should not be copied into this bundle.

In `opencode.jsonc`, `youtube-analyst` uses a narrowed 4-slash-variant `shell` allowlist scoped strictly to `.agents/skills/youtube-watch/scripts/*`, denies direct `delete **` across the workspace, and denies direct `edit`/`write` on `output/**`, `cache/hf/**`, `cache/tasks/**`, `cache/active_run.json`, `**/state.json`, `**/reviews/**`, and raw read-only inputs (`cache/*/metadata.json`, `cache/*/raw_note.md`, `cache/*/transcript_asr.json`, `cache/*/cover.*`, `cache/*/staged_assets/**`, `cache/playlists/*/manifest.json`), while `digest-verifier` stays strictly read-only (`read`, `glob`, `grep` only).

Media acquisition uses the upstream `JimmySadek/video-fetcher-to-markdown` skill pinned to `v2.1.0` (MIT), installed manually in the live workspace under `.agents/skills/youtube-fetcher/` and kept unmodified with its original `LICENSE`.

## Mirror Exclusions

Exclude the following live-only, generated, or manually installed paths from this `Live-paired` bundle:

- `.agents/skills/youtube-fetcher/` and third-party `.agents/skills/*` or `.opencode/skills/*` directories outside `youtube-watch` (manually installed upstream `v2.1.0` skill and host-local skill copies)
- `output/` and `cache/` (runtime digest bundles, assets, `cache/hf/` models, `cache/deno/`, `cache/tasks/` ADR dossiers, `cache/playlists/`, `cache/active_run.json`, and per-video working files)
- `.venv/`, `uv.lock` (local lockfile excluded per A3), and `.tools/` (local CUDA DLL fallback)
- `docs/`, `.gitignore`, and live `README.md` (live operator guide and planning docs)
- `__pycache__/` and `.pytest_cache/` (Python bytecode and test cache directories)

## Maintenance

1. Change configuration only within approved scope inside the live workspace or this paired bundle without drifting both independently.
2. Mirror approved updates to `.agents/` (excluding third-party `.agents/skills/*` such as `youtube-fetcher/`), `.opencode/agents/` (excluding third-party `.opencode/skills/*`), `opencode.jsonc`, `pyproject.toml`, and `tests/` using LF line endings, omitting all excluded paths above.
3. Run SHA-256 parity checks across mirrored files, execute `pytest`, and run `scripts/check_markdown.py` after syncing.
4. Update [workspaces/INDEX.md](../../INDEX.md) when this bundle's status, storage model, or description changes.
