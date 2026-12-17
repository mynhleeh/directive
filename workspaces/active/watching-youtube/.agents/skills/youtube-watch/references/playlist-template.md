# Playlist Digest Template

Canonical contract and worked example for exported Vietnamese YouTube playlist digest bundles in `output/`.

## Bundle Path & Frontmatter Contract

Publish validated playlist digests to the sibling folder bundle pattern below (where `YYYY_MM_DD-HH_MM-` matches the local-timezone timestamp when the playlist bundle was first created lazily, pinned in `cache/playlists/<list_id>/state.json` via `bundle_dir` and `bundle_slug` and never renamed; `<ten_playlist>` is lowercase ASCII `snake_case` up to 60 characters via char-slice with `đ -> d`, falling back to `untitled`, appending `_1` for Windows reserved device names; collisions append `-<list_id>`, `-2`, ... to the folder name only, never to the inner filename; playlist summaries have no cover and no `assets/` folder):

```text
output/YYYY_MM_DD-HH_MM-playlist-<ten_playlist>/playlist-<ten_playlist>.md
output/YYYY_MM_DD-HH_MM-playlist-<ten_playlist>/YYYY_MM_DD-HH_MM-<content_title>/<content_title>.md
```

Include all 10 required YAML frontmatter keys as non-empty double-quoted strings (always quote integer counts, timestamps, `title`, and `channel` so YAML never coerces them to integers, datetimes, booleans, or `null`):

| Key | Allowed Values / Format | Notes |
| --- | --- | --- |
| `list_id` | Valid YouTube playlist ID (`^[A-Za-z0-9_-]{10,}$`) | Rejects `RD*`, `LL`, `WL`, `LM`, `HL`; matches frontmatter bundle discovery |
| `title` | Non-empty string | Use `Untitled Playlist (<list_id>)` sentinel when metadata fails |
| `channel` | Non-empty string | Use `unknown` when metadata fails |
| `url` | Canonical playlist URL | `https://www.youtube.com/playlist?list=<list_id>` |
| `total_videos` | Non-negative integer string | Must equal `completed_videos + incomplete_videos + failed_videos` |
| `completed_videos` | Non-negative integer string | Counts `complete`, `partial`, and `skipped` entries |
| `incomplete_videos` | Non-negative integer string | Counts `incomplete` and `unavailable_no_id` entries |
| `failed_videos` | Non-negative integer string | Counts `failed` entries |
| `status` | `complete`, `partial`, `incomplete` | `complete` requires 0 incomplete and 0 failed; `incomplete` requires `completed_videos` equal 0 when `total_videos > 0` |
| `generated_at` | `YYYY-MM-DDTHH:MM:SS(Z\|±HH:MM)` | ISO-8601 second precision with explicit offset or `Z`; always double-quoted |

## Empty or Unavailable Playlist Sentinel

When a playlist is empty (0 videos) or permanently unavailable (private or deleted), populate frontmatter with these exact sentinel values and write one short non-empty explanation line in Section 3 instead of a Markdown table:

```yaml
---
list_id: "<list_id>"
title: "Untitled Playlist (<list_id>)"
channel: "unknown"
url: "https://www.youtube.com/playlist?list=<list_id>"
total_videos: "0"
completed_videos: "0"
incomplete_videos: "0"
failed_videos: "0"
status: "incomplete"
generated_at: "YYYY-MM-DDTHH:MM:SS+07:00"
---
```

## Six-Section Slot Contract & Skeleton

Include these exact 6 Vietnamese H2 headings in exact order, each non-empty, with zero body `---` thematic breaks and zero un-fenced `<list_id>` or placeholder stubs:

1. `## 1. Tổng quan & khuyến nghị xem playlist` — Overall playlist assessment, target audience, completion breakdown, and whether the reader should watch sequentially or rely on specific digests.
2. `## 2. Bản đồ nội dung & mạch kiến thức chung` — Thematic map across episodes, conceptual progression, and optional `mermaid` flow diagram (9 nodes or fewer, quoted labels for parentheses or brackets).
3. `## 3. Danh sách video theo thứ tự & phán quyết` — When `total_videos > 0`, one 6-column table (`| STT | Video | Thời lượng | Phán quyết | Trạng thái | Ghi chú nhanh |`) matching every playlist entry in exact `1..N` order. Link published, copied, or preserved child bundles directly inside the same playlist folder as exact 2-segment relative paths `[title](<child_folder>/<child_file>.md)` (zero `..`, `\`, colons, extra nesting, or external URLs) with `Phán quyết` matching child frontmatter `verdict` and `Trạng thái` matching child frontmatter `status` (including preserved `complete` or `partial` on `refresh_blocked: true`). For `failed` or `unavailable_no_id` rows, set `Phán quyết` to `FAILED` or `INCOMPLETE`, `Trạng thái` to `failed` or `unavailable_no_id`, and emit plain text without a broken `.md` link. When `total_videos` is 0, replace the table with a short non-empty explanation line.
4. `## 4. Thứ tự ưu tiên xem đề xuất` — Concrete recommended watching or reading order grouped by prerequisite value (`WATCH` priorities vs `READ_ONLY` shortcuts vs `SKIP`).
5. `## 5. Điểm giao nhau, lặp lại & mâu thuẫn giữa các video` — Verified shared concepts, redundant overlaps that can be skipped, and real contradictions or version differences across videos.
6. `## 6. Giới hạn, video lỗi & điểm chưa kiểm chứng` — Document failed videos, `unavailable_no_id` entries, `incomplete` entries, visual gaps, and any `refresh_blocked: true` preserved child notes (write `Không có.` only when every entry is clean and complete).

```markdown
---
list_id: "<list_id>"
title: "<playlist_title>"
channel: "<channel_name>"
url: "https://www.youtube.com/playlist?list=<list_id>"
total_videos: "2"
completed_videos: "2"
incomplete_videos: "0"
failed_videos: "0"
status: "complete"
generated_at: "YYYY-MM-DDTHH:MM:SS+07:00"
---

# <playlist_title>

## 1. Tổng quan & khuyến nghị xem playlist

Summary of playlist value, completion counts, and target audience.

## 2. Bản đồ nội dung & mạch kiến thức chung

- Core progression linking video 1 through video N.

## 3. Danh sách video theo thứ tự & phán quyết

| STT | Video | Thời lượng | Phán quyết | Trạng thái | Ghi chú nhanh |
| --- | --- | --- | --- | --- | --- |
| 1 | [Bài 1: Tiêu đề](2026_12_17-16_55-bai_1/bai_1.md) | 00:12:30 | `WATCH` | `complete` | Thực hành trực tiếp |
| 2 | [Bài 2: Tiêu đề](2026_12_17-17_10-bai_2/bai_2.md) | 00:18:10 | `READ_ONLY` | `complete` | Tổng hợp lý thuyết |

## 4. Thứ tự ưu tiên xem đề xuất

1. Xem trực tiếp Bài 1 trước khi đọc Bài 2.

## 5. Điểm giao nhau, lặp lại & mâu thuẫn giữa các video

- Bài 2 nhắc lại phần khái niệm nền của Bài 1 trong 3 phút đầu nhưng mở rộng sang ví dụ triển khai.

## 6. Giới hạn, video lỗi & điểm chưa kiểm chứng

Không có.
```

## Worked Example (Compact `partial` Playlist Synthesis)

Notice how the example below tracks a 4-entry playlist containing 2 `complete` notes (one `WATCH`, one `READ_ONLY`), 1 `partial` note with a visual gap, and 1 `unavailable_no_id` entry with zero broken links and zero `---` body dividers:

````markdown
---
list_id: "PL9aBcDeFgHiJk"
title: "Docker Networking Thực Chiến"
channel: "Hạ Tầng Việt"
url: "https://www.youtube.com/playlist?list=PL9aBcDeFgHiJk"
total_videos: "4"
completed_videos: "3"
incomplete_videos: "1"
failed_videos: "0"
status: "partial"
generated_at: "2026-12-17T18:00:00+07:00"
---

# Docker Networking Thực Chiến

## 1. Tổng quan & khuyến nghị xem playlist

Playlist gồm 4 mục về mạng container trong Docker, trong đó 3 video đã tổng hợp đầy đủ hoặc một phần và 1 mục bị ẩn khỏi danh sách phát. Người học nên xem trực tiếp Bài 1 để nắm thao tác cấu hình bridge và DNS, sau đó đọc hai bản digest Bài 2 và Bài 3 để tiết kiệm khoảng 35 phút.

## 2. Bản đồ nội dung & mạch kiến thức chung

Chuỗi bài đi từ mô hình bridge mặc định trên một host sang giao tiếp đa host bằng overlay, rồi kết thúc bằng quy trình bắt gói tin chẩn đoán kết nối.

```mermaid
flowchart LR
    A["Bài 1: Bridge & DNS nội bộ"] --> B["Bài 2: Overlay đa host"]
    B --> C["Bài 3: Chẩn đoán bằng tcpdump"]
    D["Mục 4: Đã ẩn trên YouTube"] -.-> B
```

## 3. Danh sách video theo thứ tự & phán quyết

| STT | Video | Thời lượng | Phán quyết | Trạng thái | Ghi chú nhanh |
| --- | --- | --- | --- | --- | --- |
| 1 | [Bài 1: Bridge và DNS nội bộ](2026_12_17-17_05-bai_1_bridge_va_dns_noi_bo/bai_1_bridge_va_dns_noi_bo.md) | 00:15:20 | `WATCH` | `complete` | Có demo gõ lệnh và kiểm tra `docker inspect` |
| 2 | [Bài 2: Overlay Network đa host](2026_12_17-17_25-bai_2_overlay_network_da_host/bai_2_overlay_network_da_host.md) | 00:19:45 | `READ_ONLY` | `complete` | Slide trình bày khái niệm VXLAN và swarm |
| 3 | [Bài 3: Debug gói tin với tcpdump](2026_12_17-17_45-bai_3_debug_goi_tin_voi_tcpdump/bai_3_debug_goi_tin_voi_tcpdump.md) | 00:14:10 | `READ_ONLY` | `partial` | Khung hình bảng lọc BPF ở 08:40 bị mờ |
| 4 | Video đã bị ẩn hoặc xóa (`[Private video]`) | unknown | `INCOMPLETE` | `unavailable_no_id` | Thiếu ID video hợp lệ từ YouTube |

## 4. Thứ tự ưu tiên xem đề xuất

1. **Ưu tiên 1 (Xem trực tiếp):** Bài 1 (`WATCH`), vì phần thực hành tách/nối mạng động không cần khởi động lại container dễ theo dõi nhất qua video.
2. **Ưu tiên 2 (Đọc digest thay thế):** Bài 2 và Bài 3 (`READ_ONLY`), đọc bản tổng hợp để nắm kiến trúc VXLAN và cờ lệnh `tcpdump` trọng tâm.

## 5. Điểm giao nhau, lặp lại & mâu thuẫn giữa các video

- **Điểm lặp lại:** 4 phút đầu của Bài 2 ôn lại cơ chế `docker0` đã giải thích kỹ ở Bài 1, có thể bỏ qua nếu đã nắm Bài 1.
- **Bổ sung / khác biệt:** Bài 1 dùng `docker network create` trên một node duy nhất, còn Bài 2 chuyển sang `docker swarm init` và driver `overlay` cho nhiều node.

## 6. Giới hạn, video lỗi & điểm chưa kiểm chứng

- Mục số 4 trả về `[Private video]` không có `video_id` hợp lệ (`unavailable_no_id`), nên không thể kiểm chứng nội dung hay vị trí chính xác trong mạch kiến thức.
- Bài 3 có trạng thái `partial` do khung hình tại 08:40 ở độ phân giải thấp không đọc rõ cột thống kê phụ trên biểu đồ băng thông.
````
