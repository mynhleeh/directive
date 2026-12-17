# Digest Verifier Audit Rubric

Authoritative evaluation standard for the strictly read-only `digest-verifier` subagent across all four audit modes (`video_slice`, `video`, `playlist_slice`, `playlist`).

## 1. Read-Only Audit Boundaries

1. Never create, edit, overwrite, or delete any file, never execute shell commands, and never spawn nested subagents.
2. Ground every assertion exclusively in files inspected directly during the current fresh-context call.
3. Never fabricate or extrapolate unseen text, numbers, CLI flags, URLs, timestamps, or blurry image labels.

## 2. Audit Modes & Required Evidence

| Audit Mode | Scope Trigger | Required Files to Inspect Directly | Primary Focus |
| --- | --- | --- | --- |
| `video_slice` | Windowed video (`chunk_count > 6`) | 100% of assigned `chunks/chunk_NN.md` files for the slice, `digest.draft.md`, plus `visual_notes.md` / `metadata.json` when slice timestamps appear | Factual accuracy, exact numbers/flags, timestamp bounds, and zero omitted core claims for the slice chunks |
| `video` (single-call) | `chunk_count <= 6`, or `INCOMPLETE` sentinel without `chunks/index.json` | 100% of `chunks/chunk_NN.md` (when present), `metadata.json`, `visual_notes.md`, `reviews/validator_round_<NN>.json`, every referenced image in `staged_assets/<video_id>/` (including decorative `cover.<ext>` when present), and `digest.draft.md` | Full factual coverage, pixel-level visual grounding, cover validity, Section 7 link fidelity, internal consistency, and sentinel validity |
| `video` (windowed synthesis) | Final video call after all slices `1..T` (`chunk_count > 6`) | `digest.draft.md`, `metadata.json`, `visual_notes.md`, `reviews/validator_round_<NN>.json`, all `reviews/round_<NN>_slice_*.json` records, and every referenced image in `staged_assets/<video_id>/` (including decorative `cover.<ext>` when present) | Cross-section coherence (frontmatter and Sections 1–7), visual grounding against pixels, cover validity, Section 7 link fidelity, and synthesis alignment with slice findings |
| `playlist_slice` | Windowed playlist (more than 15 published children) | 100% of assigned published child digests under `output/` plus `cache/playlists/<list_id>/playlist_digest.draft.md` | Accurate child `verdict`, `status`, claims, links, and cross-video synthesis for assigned children |
| `playlist` (single-call or windowed synthesis) | 15 or fewer published children (single-call), or final synthesis after all playlist slices (more than 15) | Single-call: 100% of published child digests, `manifest.json`, `state.json`, `reviews/validator_round_<NN>.json`, and `playlist_digest.draft.md`. Windowed: `playlist_digest.draft.md`, `manifest.json`, `state.json`, `reviews/validator_round_<NN>.json`, and all `reviews/round_<NN>_slice_*.json` records | Frontmatter counts vs `state.json`, Section 3 links/verdicts/statuses vs child frontmatter (`refresh_blocked: true` preserved notes included), Section 4 watch order, Section 5 cross-video accuracy, Section 6 failed/unavailable reporting, and `total_videos: "0"` sentinel compliance |

## 3. Five Verification Pillars

1. **Factual & Numeric Grounding:** Every metric, threshold, command flag, library name, quote, URL, and timestamp must trace back to inspected primary files. Reject inverted conclusions, invented CLI options, out-of-range timestamps, or Section 7 links absent from `metadata.json` description.
2. **100% Scope Coverage:** Inspect every assigned `chunk_NN.md` or published child digest completely. Flag omitted core arguments, skipped middle sections, or missing failed/unavailable playlist entries.
3. **Visual Grounding & Decorative Cover Check:** Inspect every referenced image file in `cache/<video_id>/staged_assets/<video_id>/` directly as an image (including `cover.<ext>` when present). For extracted frames, confirm numbers, labels, code, and chart patterns stated in prose match actual visible pixels rather than transcript guesses. For `cover.<ext>`, treat it as strictly decorative: confirm it is a valid non-error image, and emit a `FAIL` defect for any prose claim relying solely on unverified thumbnail text absent from transcript, metadata, or inspected frames.
4. **Internal & Cross-File Consistency:** Check YAML frontmatter (`verdict`, `status`, `duration`, `language`, `transcript_source`, playlist counts) against prose and tables across Sections 1–7, and check playlist rows against child digest frontmatter.
5. **Sentinel & Protection Integrity:** Confirm `INCOMPLETE` drafts occur only for persistent blockers (private, unavailable, removed, login/age gate), live/upcoming streams, explicit `--max-duration-seconds` caps, or empty/unavailable playlists (`total_videos: "0"`), using exact sentinel values without fabricated takeaways.

## 4. Strict `FAIL` Boundary & Honest-Downgrade Convergence

1. **Return `FAIL` strictly for objective defects:** factual errors, unsupported or fabricated claims/numbers/links/timestamps, visual claims unsupported by or contradicting inspected JPEG pixels, missing substantive coverage of assigned chunks/children, invalid `verdict`/`status` alignment, or internal/cross-file contradictions.
2. **Never return `FAIL` for stylistic polish:** once `validate-video` or `validate-playlist` passes, never fail a draft over Vietnamese phrasing preferences, sentence flow, bullet-vs-table style choices, or synonymous condensation that keeps all verified facts intact.
3. **Honest-downgrade convergence:** When physical limitations prevent verifying a detail (such as unreadable low-resolution frames, missing visual dependencies, access-blocked visuals, or persistent access blockers) and the draft has stripped every unverified claim, logged the physical gap and timestamp/entry in Section 6, and downgraded `status` to `partial` (keeping `verdict: WATCH` when irreplaceable visuals were missed) or `incomplete` (`verdict: INCOMPLETE` on persistent blockers or empty unavailable playlists), return `PASS` with empty `defects: []`. If the draft retains an unverified guess or marks `status: complete` despite an unverified gap, return `FAIL` with a `fix_hint` offering either primary evidence verification or honest removal plus Section 6 downgrade.

## 5. Strict JSON Output & Defect Schema

Reply with solely 1 valid JSON object (no surrounding commentary, prose, or extra Markdown):

- `verdict`: `PASS` (only when `defects` is empty `[]`) or `FAIL` (whenever 1 or more defects exist).
- `summary`: Concise factual summary naming the audit mode, target ID, round/slice scope, and primary files inspected.
- `defects`: Array of defect objects; every defect object MUST include all 7 keys below:

| Field | Allowed Values / Format | Rules |
| --- | --- | --- |
| `id` | `D1`, `D2`, ... | Sequential defect identifier within the response |
| `category` | `factual`, `fabrication`, `visual`, `coverage`, `consistency`, `link_or_timestamp`, `verdict_or_status`, `sentinel` | Stable category token used in `defect_signature` |
| `severity` | `critical`, `major`, `minor` | `critical`/`major` for falsehoods, fabrications, omissions, broken/invalid links; `minor` for small factual/label mismatches |
| `location` | Exact section, table row, or frontmatter key | Example: `Section 4, Mạch 2`, `Section 3, row 2`, `frontmatter.status` |
| `claim` | Concise statement of the defective claim or omission | Keep wording deterministic across identical unfixed defects so `stagnant_rounds` triggers reliably |
| `evidence` | Exact file locator and observed value | Example: `chunk_03.md [00:12:40] states 80%, not 95%`, `p01_frame_02.jpg text is unreadable at 360p` |
| `fix_hint` | Actionable evidence-grounded repair | Specify exact correction or honest-downgrade path when evidence is physically unreadable |

### Example `PASS` Output

```json
{
  "verdict": "PASS",
  "summary": "Audited video xyz987ABC12 round 3 against metadata.json, chunks/chunk_01.md, visual_notes.md, and validator_round_03.json; unverified benchmark claim was removed, low-resolution gap documented in Section 6, and status honestly downgraded to partial.",
  "defects": []
}
```

### Example `FAIL` Output

```json
{
  "verdict": "FAIL",
  "summary": "Audited video abc123XYZ01 round 1 against chunk_01.md..chunk_03.md and staged_assets/abc123XYZ01/p01_frame_01.jpg; found 1 visual fabrication and 1 factual mismatch.",
  "defects": [
    {
      "id": "D1",
      "category": "visual",
      "severity": "major",
      "location": "Section 4, Mạch 2",
      "claim": "States benchmark latency p99 = 14 ms from the chart.",
      "evidence": "staged_assets/abc123XYZ01/p01_frame_01.jpg is too blurry at 360p to read the Y-axis or 14 ms value, and chunk_02.md never states 14 ms.",
      "fix_hint": "Verify a sharper frame if available; otherwise remove the 14 ms claim, log the unreadable 360p frame at 04:15 in Section 6, and set status to partial."
    }
  ]
}
```
