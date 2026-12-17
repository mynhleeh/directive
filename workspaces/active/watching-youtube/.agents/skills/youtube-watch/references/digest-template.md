# Digest Template

Canonical contract and worked example for exported Vietnamese YouTube digest bundles in `output/`.

## Bundle Path & Frontmatter Contract

Publish validated standalone digests to the self-contained folder bundle pattern below (where `YYYY_MM_DD-HH_MM-` matches the local-timezone `generated_at` timestamp, and `<content_title>` is lowercase ASCII `snake_case` up to 60 characters via char-slice with Vietnamese diacritics stripped via `đ -> d`, falling back to `untitled`, appending `_1` for Windows reserved device names; collisions append `-<video_id>`, `-2`, ... to the folder name only; playlist child bundles use the exact same folder pattern nested directly inside their parent playlist bundle):

```text
output/YYYY_MM_DD-HH_MM-<content_title>/<content_title>.md
output/YYYY_MM_DD-HH_MM-<content_title>/assets/   # omitted when 0 assets
```

Include all 10 required YAML frontmatter keys as double-quoted non-empty strings (do not add a `cover` YAML key; always quote timestamps, `HH:MM:SS` durations, and `channel` so YAML never coerces them to datetimes, integers, or `null`):

| Key | Allowed Values / Format | Notes |
| --- | --- | --- |
| `video_id` | 11-character YouTube ID | Matches frontmatter bundle discovery and timestamp links |
| `title` | Non-empty string | Use unavailable sentinel when metadata fails |
| `channel` | Non-empty string | Use `unknown` when metadata fails |
| `url` | Canonical YouTube URL | Use canonical sentinel URL when metadata fails |
| `duration` | `HH:MM:SS` matching `^\d{2,}:\d{2}:\d{2}$` | Accept `unknown` only when `status` is `incomplete` |
| `language` | Caption or detected ASR code | Use `unknown` when unavailable |
| `transcript_source` | `manual`, `auto-generated`, `faster-whisper`, `none` | `none` cannot pair with `status: complete` |
| `status` | `complete`, `partial`, `incomplete` | `incomplete` must pair with `verdict: INCOMPLETE` |
| `verdict` | `WATCH`, `READ_ONLY`, `SKIP`, `INCOMPLETE` | Must match the Verdict Rubric below |
| `generated_at` | `YYYY-MM-DDTHH:MM:SS(Z\|±HH:MM)` | ISO-8601 second precision with explicit offset or `Z`; always double-quoted |

## Unavailable-Metadata Sentinels

When metadata fetch fails on a persistent blocker (`status: incomplete`), populate the unavailable fields with these exact sentinel values:

```yaml
---
video_id: "<video_id>"
title: "Untitled (<video_id>)"
channel: "unknown"
url: "https://youtu.be/<video_id>"
duration: "unknown"
language: "unknown"
transcript_source: "none"
status: "incomplete"
verdict: "INCOMPLETE"
generated_at: "YYYY-MM-DDTHH:MM:SS+07:00"
---
```

## Verdict Rubric

| Verdict | Observable Criteria |
| --- | --- |
| `WATCH` | High share of irreplaceable visual or live demonstration value (handwriting derivations, live coding/debugging, nuanced UI walkthroughs, storytelling) where reading loses substantial nuance, or an unusually dense reference worth investing full viewing time |
| `READ_ONLY` | Genuine, useful insights, facts, or frameworks worth retaining, but largely talking-head, podcast, slides read aloud, or padded commentary; the digest plus selected frames captures nearly all practical value |
| `SKIP` | Low information density, clickbait, rehashed introductory material, heavy promotion, or unsubstantiated claims; the 60-second summary already suffices |
| `INCOMPLETE` | Persistent blocker only (published to `output/` unless an existing `complete` or `partial` bundle in the same scope would be preserved): private, unavailable, removed, login-gated, or age-restricted video; live or upcoming stream; or captionless video exceeding an explicit user-supplied `--max-duration-seconds` cap |

Transient network/HTTP 429 failures and download, CUDA, or ASR runtime errors log to `error.json` inside the video's cache directory and report in chat without creating an `INCOMPLETE` file in `output/`.

## Seven-Section Slot Contract & Skeleton

Include an optional standalone decorative thumbnail cover `![Ảnh bìa video](assets/cover.<ext>)` immediately below `# <title>` and above `## 1.` (1 blank line above and below; omit and note in Section 6 when unavailable), followed by these exact 7 Vietnamese H2 headings in exact order, each non-empty, with zero body `---` thematic breaks and zero un-fenced placeholder tokens:

1. `## 1. Phán quyết nhanh (Đáng xem hay đọc thay?)` — State the verdict token (`WATCH`, `READ_ONLY`, `SKIP`, or `INCOMPLETE`) plus 2–3 concrete sentences explaining why, who should watch directly, and who only needs the digest.
2. `## 2. Bản chất video trong 60 giây` — 3–5 concrete bullets covering the core problem, central thesis/argument, method or scope, and concrete takeaway (zero meta-commentary filler).
3. `## 3. Insight & bài học cốt lõi` — Highest-signal distilled insights, frameworks, numbers, or trade-offs, each anchored to a clickable `HH:MM:SS` timestamp link matching the video ID and duration (exact link syntax shown in the skeleton fence below).
4. `## 4. Nội dung tổng hợp theo chương / mạch chính` — Structured thematic/chapter synthesis deep enough to substitute for `READ_ONLY` videos, stating each rule once, omitting greeting/weather/subscribe filler, embedding only verified non-redundant frames via relative `assets` image links (exact path syntax shown in the skeleton fence below), and using compact tables or `mermaid` diagrams (9 nodes or fewer, quoted labels for parentheses/brackets) where helpful.
5. `## 5. Đoạn nên mở xem trực tiếp (nếu không xem hết)` — Compact 3-column table (`Mốc giờ`, `Chủ đề`, `Lý do đáng xem`) highlighting demos, charts, or examples (or 1 short line stating none for `SKIP`/`INCOMPLETE`).
6. `## 6. Giới hạn & điểm chưa kiểm chứng` — Honest list of noisy captions, ASR/CPU notices, unreadable/missing frames, transcript duration anomalies (omit out-of-range clickable links), or duration-cap rerun commands (write `Không có.` only when clean and verified).
7. `## 7. Tài liệu & liên kết trích từ mô tả` — Links copied strictly from `metadata.json` description (never invented; write `Không có liên kết tham khảo trong mô tả.` when absent).

```markdown
---
video_id: "<video_id>"
title: "<video_title>"
channel: "<channel_name>"
url: "https://youtu.be/<video_id>"
duration: "00:15:00"
language: "vi"
transcript_source: "manual"
status: "complete"
verdict: "READ_ONLY"
generated_at: "YYYY-MM-DDTHH:MM:SS+07:00"
---

# <video_title>

![Ảnh bìa video](assets/cover.jpg)

## 1. Phán quyết nhanh (Đáng xem hay đọc thay?)

**<verdict>** — Two to three concrete sentences justifying the verdict and target audience.

## 2. Bản chất video trong 60 giây

- Core problem and context.
- Central thesis, approach, or scope.
- Concrete, falsifiable takeaway.

## 3. Insight & bài học cốt lõi

- **Insight title ([00:02:15](https://youtu.be/<video_id>?t=135)):** Distilled claim, metric, or trade-off.

## 4. Nội dung tổng hợp theo chương / mạch chính

### Mạch 1: Chủ đề chính (00:00 - 05:30)

Distilled synthesis of concepts, steps, and verified visuals:

![Mô tả ngắn khung hình đã kiểm tra](assets/<file>.jpg)

## 5. Đoạn nên mở xem trực tiếp (nếu không xem hết)

| Mốc giờ | Chủ đề | Lý do đáng xem |
| --- | --- | --- |
| 00:02:15 | Demo kiến trúc | Minh họa trực quan luồng xử lý |

## 6. Giới hạn & điểm chưa kiểm chứng

Không có.

## 7. Tài liệu & liên kết trích từ mô tả

Không có liên kết tham khảo trong mô tả.
```

## Worked Example (Compact `READ_ONLY` Synthesis)

Notice how the example below distills 18 minutes of speech into analytical structure without restating filler, repeating rules, or inserting `---` dividers in the body:

````markdown
---
video_id: "k9LmN2PqR4s"
title: "Tối ưu truy vấn PostgreSQL cho bảng trăm triệu dòng"
channel: "Backend Thực Chiến"
url: "https://youtu.be/k9LmN2PqR4s"
duration: "00:18:40"
language: "vi"
transcript_source: "manual"
status: "complete"
verdict: "READ_ONLY"
generated_at: "2026-12-17T16:55:08+07:00"
---

# Tối ưu truy vấn PostgreSQL cho bảng trăm triệu dòng

![Ảnh bìa video](assets/cover.jpg)

## 1. Phán quyết nhanh (Đáng xem hay đọc thay?)

**READ_ONLY** — Video trình bày mạch lạc bằng slide và giải thích bằng lời các kỹ thuật đánh chỉ mục và phân vùng trên PostgreSQL 16 mà không có thao tác debugging phức tạp bắt buộc phải xem trực tiếp. Kỹ sư backend cần checklist tối ưu truy vấn có thể đọc bản tổng hợp này để nắm trọn bộ tham số và ngưỡng áp dụng; chỉ cần mở video nếu muốn xem lướt hai đoạn chạy `EXPLAIN ANALYZE` mẫu.

## 2. Bản chất video trong 60 giây

- **Vấn đề:** Bảng nhật ký giao dịch vượt 120 triệu dòng khiến truy vấn lọc theo khoảng thời gian và trạng thái tăng độ trễ từ 45 ms lên hơn 4,2 giây.
- **Luận điểm chính:** Chọn đúng thứ tự cột trong B-tree composite index và cắt dữ liệu bằng range partitioning theo tháng giải quyết phần lớn nút thắt trước khi phải sharding.
- **Phạm vi:** So sánh B-tree đơn, composite index `(tenant_id, created_at)`, BRIN index cho dữ liệu append-only, và declarative partitioning theo tháng.
- **Kết luận thực dụng:** Ưu tiên composite index đúng độ chọn lọc cao ở đầu; chỉ chuyển sang BRIN hoặc partition khi kích thước index vượt bộ nhớ đệm `shared_buffers`.

## 3. Insight & bài học cốt lõi

- **Đảo thứ tự cột B-tree giảm 94% page read ([00:03:20](https://youtu.be/k9LmN2PqR4s?t=200)):** Đặt cột lọc bằng (`tenant_id = ...`) trước cột khoảng (`created_at >= ...`) đưa số buffer đọc từ 18.400 trang xuống còn 1.050 trang.
- **BRIN nhỏ hơn B-tree gần 98% cho cột tăng đơn điệu ([00:08:45](https://youtu.be/k9LmN2PqR4s?t=525)):** Trên bảng 120 triệu dòng chỉ thêm cuối theo thời gian, B-tree chiếm 2,6 GB trong khi BRIN chỉ chiếm 48 MB nhưng đòi hỏi dữ liệu không bị cập nhật xáo trộn vị trí vật lý.
- **Partition theo tháng phục vụ xóa dữ liệu cũ tức thì ([00:13:10](https://youtu.be/k9LmN2PqR4s?t=790)):** Dùng `DROP TABLE` hoặc `DETACH PARTITION` giải phóng dữ liệu hết hạn trong vài mili-giây thay vì chạy `DELETE` gây phình bảng và tắc `autovacuum`.

## 4. Nội dung tổng hợp theo chương / mạch chính

### 1. Chẩn đoán nút thắt qua `EXPLAIN (ANALYZE, BUFFERS)` (00:00 - 06:10)

Tác giả phân tích hai nguyên nhân làm truy vấn chậm: lọc trên cột có độ chọn lọc thấp trước khi thu hẹp theo `tenant_id`, và ép PostgreSQL chuyển sang `Sequential Scan` khi ước lượng số dòng trả về vượt khoảng 10–15% bảng.

```mermaid
flowchart LR
    A["Truy vấn chậm"] --> B{"Dữ liệu append-only?"}
    B -->|"Có"| C["Thử BRIN hoặc Partition"]
    B -->|"Không"| D["Composite B-tree: cột bằng trước, cột khoảng sau"]
```

### 2. Lựa chọn giữa Composite B-tree, BRIN và Partition (06:11 - 18:40)

| Kỹ thuật | Dung lượng (120M dòng) | Phù hợp nhất khi | Rủi ro chính |
| --- | --- | --- | --- |
| Composite B-tree | 2,6 GB | Truy vấn đa điều kiện `=` rồi `>=` | Chiếm RAM nếu nhiều index phụ |
| BRIN index | 48 MB | Cột thời gian gần như xếp tuần tự vật lý | Chậm mạnh nếu `UPDATE` làm lệch thứ tự trang |
| Monthly Partition | Theo từng tháng | Cần xóa lưu trữ định kỳ không khóa bảng | Tăng chi phí lập kế hoạch nếu quá nhiều partition nhỏ |

## 5. Đoạn nên mở xem trực tiếp (nếu không xem hết)

| Mốc giờ | Chủ đề | Lý do đáng xem |
| --- | --- | --- |
| 00:04:10 | Đọc `Buffers: shared hit/read` trên `EXPLAIN` | Nhìn trực tiếp cách nhận biết truy vấn tốn I/O đĩa |
| 00:14:05 | Thao tác `DETACH PARTITION CONCURRENTLY` | Xem bước tách bảng không chặn giao dịch đang chạy |

## 6. Giới hạn & điểm chưa kiểm chứng

Không có.

## 7. Tài liệu & liên kết trích từ mô tả

- Mẫu cấu hình và script benchmark PostgreSQL 16: `https://github.com/example-org/pg16-index-notes`
````
