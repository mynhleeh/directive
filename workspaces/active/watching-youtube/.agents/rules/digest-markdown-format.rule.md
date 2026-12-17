---
trigger: glob
globs: "notes/**/*.md, cache/**/*.draft.md"
description: "Canonical YAML frontmatter, Vietnamese H2 sections, relative asset links, playlist digest contract, Mermaid limits, and Markdown hygiene for staged .draft.md and exported notes/ digests."
---

# Digest Markdown Format

Physical structure, YAML frontmatter, section order, and Markdown hygiene contract for every staged `.draft.md` and exported digest written under `notes/`.

## 1. Filename & Language Contract

1. Name every published single-video digest `notes/YYYY-MM-DD_<slug>_<video_id>.md` (and every playlist digest `notes/YYYY-MM-DD_playlist_<slug>_<list_id>.md`), where `YYYY-MM-DD` matches `generated_at` and `<slug>` is ASCII kebab-case (max 60 characters, Vietnamese diacritics stripped with `đ -> d`, falling back to `untitled` when metadata is unavailable).
2. Write digest prose in Vietnamese while preserving established English technical terms. For single-video digests, record the source video's caption or detected ASR language code (or `unknown`) in frontmatter `language`.

## 2. YAML Frontmatter Contract

Include all 10 required single-video keys as non-empty quoted YAML strings:

| Key | Allowed Values / Format | Notes |
| --- | --- | --- |
| `video_id` | 11-character YouTube ID | Matches filename suffix and timestamp links |
| `title` | Non-empty string | Use `Untitled (<video_id>)` sentinel when metadata fails |
| `channel` | Non-empty string | Use `unknown` sentinel when metadata fails |
| `url` | Canonical video URL | Use `https://youtu.be/<video_id>` sentinel on fallback |
| `duration` | `HH:MM:SS` (`^\d{2,}:\d{2}:\d{2}$`) | Accept `unknown` only when `status` is `incomplete` |
| `language` | Source language code | Use `unknown` sentinel when unavailable |
| `transcript_source` | `manual`, `auto-generated`, `faster-whisper`, `none` | `none` cannot pair with `status: complete` |
| `status` | `complete`, `partial`, `incomplete` | `incomplete` must pair with `verdict: INCOMPLETE` |
| `verdict` | `WATCH`, `READ_ONLY`, `SKIP`, `INCOMPLETE` | Must match observable triage criteria |
| `generated_at` | `YYYY-MM-DD` | Always quoted so YAML preserves a string |

## 3. Required 7 Vietnamese H2 Sections (Exact Order)

Include these exact 7 H2 headings in order in single-video digests, each with a non-empty body and zero leftover placeholder stubs (`[TBD]`, `[TODO]`, `TODO:`, `<slug>`, `<video_id>`, `<id>`, `<sec>`, `<file>`, `<URL>`) outside code spans or fences:

1. `## 1. Phán quyết nhanh (Đáng xem hay đọc thay?)`
2. `## 2. Bản chất video trong 60 giây`
3. `## 3. Insight & bài học cốt lõi`
4. `## 4. Nội dung tổng hợp theo chương / mạch chính`
5. `## 5. Đoạn nên mở xem trực tiếp (nếu không xem hết)`
6. `## 6. Giới hạn & điểm chưa kiểm chứng`
7. `## 7. Tài liệu & liên kết trích từ mô tả`

## 4. Visual Assets, Diagrams & Tables

1. **Relative Image Links:** Embed selected verified frames solely as `![mô tả ngắn](assets/<video_id>/<file>)` without parent traversal or absolute paths. Keep `notes/assets/<video_id>/` strictly paired with the digest (zero broken links and zero unreferenced orphan files).
2. **Mermaid Diagrams:** Keep `mermaid` fenced diagrams to 9 nodes or fewer and quote labels containing parentheses or brackets.
3. **Compact Tables:** Use uniform column counts, single-space pipe padding (`| val |`), 3-hyphen delimiter cells (`| --- | --- |`), and two spaces for empty cells (`|  |`). Separate tables from surrounding text with blank lines and keep zero blank lines inside a table.

## 5. Physical Markdown Hygiene

1. **No Body Thematic Breaks:** Never place `---`, `***`, or `___` in the Markdown body after closing the frontmatter.
2. **Code Fences:** Use balanced 3-backtick fences with an explicit language tag (`yaml`, `mermaid`, `text`, etc.) and blank lines before and after each fence.
3. **Arrows & Entities:** Use ASCII `->` and avoid HTML entities or Unicode arrows (`→`, `⇒`) outside code spans and fences.
4. **Whitespace & Encoding:** Use UTF-8 without BOM, LF (`\n`) line endings, zero trailing spaces, zero tabs outside code fences, zero consecutive blank lines, and exactly one trailing newline.

## 6. Playlist Digest Contract

1. **Filename & 10 Double-Quoted Frontmatter Keys:** Publish playlist summaries to `notes/YYYY-MM-DD_playlist_<slug>_<list_id>.md` with non-empty double-quoted strings for `list_id`, `title`, `channel`, `url`, `total_videos`, `completed_videos`, `incomplete_videos`, `failed_videos`, `status`, and `generated_at` (`YYYY-MM-DD`).
2. **Counts & Status Consistency:** Integer string counts must satisfy `completed_videos + incomplete_videos + failed_videos == total_videos` (`completed_videos` counts `complete`, `partial`, `skipped`; `incomplete_videos` counts `incomplete`, `unavailable_no_id`; `failed_videos` counts `failed`). Allowed `status` values are `complete` (requires `total_videos > 0` with 0 incomplete and 0 failed), `partial`, and `incomplete` (`completed_videos == 0` when `total_videos > 0`, and mandatory when `total_videos: "0"`).
3. **Empty or Unavailable Sentinel (`total_videos: "0"`):** When a playlist has 0 entries or is permanently unavailable, set `total_videos: "0"`, `completed_videos: "0"`, `incomplete_videos: "0"`, `failed_videos: "0"`, `status: "incomplete"`, `title: "Untitled Playlist (<list_id>)"` and `channel: "unknown"` when metadata is unavailable, and write a short non-empty explanation line in Section 3 instead of table rows.
4. **Required 6 Vietnamese H2 Sections (Exact Order, Non-Empty):**
   1. `## 1. Tổng quan & khuyến nghị xem playlist`
   2. `## 2. Bản đồ nội dung & mạch kiến thức chung`
   3. `## 3. Danh sách video theo thứ tự & phán quyết`
   4. `## 4. Thứ tự ưu tiên xem đề xuất`
   5. `## 5. Điểm giao nhau, lặp lại & mâu thuẫn giữa các video`
   6. `## 6. Giới hạn, video lỗi & điểm chưa kiểm chứng`
5. **Section 3 Table & Child Cross-Check:** When `total_videos > 0`, include a 6-column table (`| STT | Video | Thời lượng | Phán quyết | Trạng thái | Ghi chú nhanh |`) matching every playlist entry index in order, linking published child digests via flat relative paths `[title](<filename>.md)` inside `notes/` (zero `..`, absolute paths, or backslashes) with `Phán quyết` and `Trạng thái` matching the child digest's frontmatter. Mark `failed` or `unavailable_no_id` rows with `FAILED` or `INCOMPLETE` (and no broken file link), and document blocked refreshes or item failures in Section 6. Zero leftover `<list_id>` or template stubs may appear outside code spans or fences.
