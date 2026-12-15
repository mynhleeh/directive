# Phương pháp Học & Thiết kế Tri thức: Suy ngược từ Mục tiêu (Goal-Backward Learning)

Tài liệu đặc tả ngắn gọn dùng làm cơ sở viết prompt, thiết kế `SKILL.md` và cấu hình `agent` giảng dạy/ôn tập cho mọi môn học.

---

## 1. Cơ sở Khoa học & Tên gọi Chính thức

Phương pháp này kết hợp **3 cơ chế nhận thức đã được kiểm chứng**:
1. **Working Backward / Backward Chaining** *(Pólya; Newell & Simon)*: Xuất phát từ trạng thái đích (mục tiêu), liên tục đặt câu hỏi *"để đạt đích này, điều kiện/cơ chế ngay trước đó bắt buộc phải là gì?"*
2. **Elaborative Interrogation** *(Pressley et al.; Dunlosky et al.)*: Ép não giải thích quan hệ nhân–quả (*"tại sao thành phần này tồn tại?"*) thay vì học thuộc danh sách phẳng.
3. **Schema-based Reconstructive Retrieval** *(Bartlett)*: Chỉ lưu **ít điểm mốc (anchors)** trong trí nhớ dài hạn rồi dùng suy luận logic để **tái tạo (reconstruct)** phần chi tiết khi làm bài.

---

## 2. Quy trình 4 Bước Chuẩn hóa (Core Workflow)

Mỗi khi chuyển hóa một chủ đề học tập, thực hiện đúng 4 bước:

1. **Chốt Nút thắt / Trục đánh đổi gốc (`Root Anchor`):**
   - Chủ đề này sinh ra để giải quyết bài toán cốt lõi nào, hoặc các phương án đang đánh đổi trên trục nào?
2. **Rút gọn Điểm mốc tối thiểu (`Minimal Landmarks`):**
   - Chỉ giữ lại `1–3` mốc mục tiêu (hoặc `2–3` vòng/nhóm logic nếu chủ đề dạng liệt kê). Tuyệt đối không bắt đầu bằng danh sách dài.
3. **Chạy Chuỗi Suy ngược (`Goal -> Deduction Chain`):**
   - Với từng mốc, suy diễn nối tiếp theo 3 nấc:
     - **Nấc 1 (Mục tiêu):** Cần đạt điều gì?
     - **Nấc 2 (Cơ chế tất yếu):** Muốn đạt điều đó thì phải thiết kế/tổ chức thế nào hoặc bỏ đi chi phí gì?
     - **Nấc 3 (Hệ quả & Bẫy):** Từ cơ chế đó tất yếu sinh ra **ưu điểm**, **nhược điểm/giới hạn** và **điểm dễ nhầm** nào?
4. **Nén Trực quan (`Visual Compression`):**
   - Tiến hóa/chuỗi nhân–quả hoặc phân cấp nhiều nhánh $\to$ **Sơ đồ Mermaid** (`Nhóm mục tiêu -> Thành phần -> Nội dung cốt lõi`).
   - So sánh đa phương án $\to$ **Bảng đối chiếu** (`Mục tiêu & Cơ chế | Ưu điểm | Nhược điểm`).

---

## 3. Prompt Mẫu Tái sử dụng (Cho Mọi Môn học)

```text
Hãy giúp tôi ghi nhớ và hiểu sâu [CHỦ ĐỀ / TÀI LIỆU ĐÍNH KÈM] theo phương pháp Suy ngược từ Mục tiêu (Working Backward + Elaborative Interrogation), thay vì trình bày tuần tự từ đầu tới cuối:

1. Chỉ ra 1 trục đánh đổi/nút thắt gốc và các điểm mốc tối thiểu cần nhớ.
2. Với mỗi điểm mốc, truy ngược từ mục tiêu -> cơ chế/thành phần con -> hệ quả (ưu điểm, nhược điểm, ngoại lệ/bẫy) thành chuỗi suy luận liên tiếp.
3. Nén lại bằng sơ đồ Mermaid (cho cấu trúc phân cấp/chuỗi tiến hóa) hoặc bảng so sánh (cho các phương án đối chiếu).
4. Kiểm chứng toàn bộ nội dung với tài liệu gốc của môn học; bỏ các thuật ngữ ngoại ngữ không cần thiết nếu tiếng Việt đã đủ rõ.
```

---

## 4. Đặc tả Khi Thiết kế Agent / Skill (`Design Spec`)

| Thành phần | Quy tắc bắt buộc |
| --- | --- |
| **Input tối thiểu** | Tên chủ đề/mục tiêu ôn tập + tài liệu nguồn chuẩn của môn học (giáo trình, slide, đề thi). |
| **Grounding Gate** | Phải đối chiếu tài liệu nguồn trước khi rút điểm mốc; không tự bịa khái niệm hay bỏ sót ý chấm điểm. |
| **Anti-Rote Invariant** | Cấm liệt kê danh sách `> 3` mục rời rạc mà không gom nhóm theo mục tiêu; cấm nêu ưu/nhược điểm tách rời khỏi cơ chế sinh ra nó. |
| **Visual Rule** | Chỉ dùng Mermaid (`flowchart LR/TD`, tối đa 3 tầng tới node lá nội dung) cho cấu trúc/chuỗi; dùng bảng cho so sánh. |
| **Language Hygiene** | Giữ thuật ngữ chuyên ngành thực sự cần thiết hoặc viết tắt chuẩn; ưu tiên diễn đạt bản địa súc tích để giảm tải trí nhớ. |
