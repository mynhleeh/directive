# KTCT Mac - Lenin Syllabus & Formula Map

Reference map for PTIT course `kinh-te-chinh-tri-mac-lenin` (`scope: [ptit]`, `period: ay2627-sem01`), anchored to the 2021 Ministry of Education and Training (Bo GD&DT) textbook (`coursebook/coursebook.pdf`, 263 PDF pages; 1:1 parity between printed page number and PDF 1-indexed page).

## 1. Course Workspace Sources & Authority Mapping

| File | Category | Pages | Grounding Role | Usage Policy |
| --- | --- | --- | --- | --- |
| `coursebook/coursebook.pdf` | `textbook` | 263 | Tier 1 Canonical Textbook Authority | Ground all definitions, laws, features, policies, and formulas here first |
| `coursebook/coursebook.md` & `coursebook/imgs/` | `markdown_note` | - | OCR Markdown textbook companion (`0` page anchors) & extracted diagram images | Fast search & LaTeX formula aid (`read_file` for linked `coursebook/imgs/`); always verify exact phrasing, OCR typos, formula symbols (`T'=T+Δt`, `V`), and page numbers against `coursebook/coursebook.pdf` + `econ-calc` |
| `mcqs/nqc/*.md` | `exam_bank` | - | Tier 4 Calibration Bank (Azota clone, `*`-marked keys) | Auto-accessible in background via `nqc-bank` / `mcq-bank` for exam scope, keyword traps & distractors; cross-verify typos/content against Tier 1 `coursebook/coursebook.pdf` + `econ-calc` |
| `mcqs/465.pdf` | `exam_bank` | 101 | Tier 4 Calibration Bank (`ĐÁP ÁN CHƯƠNG 1..6` tables) | Auto-accessible in background via `mcq-bank --sources 465` (`465` chaptered items); cross-verify against Tier 1 `coursebook/coursebook.pdf` + `econ-calc` |
| `mcqs/689.pdf` | `exam_bank` | 124 | Tier 4 Calibration Bank (Visual underline key) | Auto-accessible in background via `mcq-bank --sources 689` (`689` flat items; use `--query` or `--include-unmapped`); cross-verify extracted keys via `coursebook/coursebook.pdf` / `econ-calc` / `render-pages` |
| `mcqs/1-6.pdf` | `exam_bank` | 112 | Tier 4 Calibration Bank (Yellow highlight + red span key) | Auto-accessible in background via `mcq-bank --sources 1-6` (`449` chaptered items); cross-verify extracted keys via `coursebook/coursebook.pdf` / `econ-calc` / `render-pages` |
| `README.md` | `readme` | - | Workspace metadata (`scope: ptit`, `period: ay2627-sem01`) | Read at discovery |
| `project.gdoc` | Excluded | - | Archival group-report pointer stub | Strictly ignored by `ktct_toolkit.py` and agent responses |

Note on question banks: All `4` PDFs (`coursebook.pdf`, `465.pdf`, `689.pdf`, `1-6.pdf`) already carry UTF-8 Vietnamese text layers (`0` OCR needed). `mcq-bank` extracts `mcqs/nqc/*.md` (`*` keys), `mcqs/465.pdf` (`ĐÁP ÁN CHƯƠNG 1..6` tables), `mcqs/689.pdf` (black underline vectors), and `mcqs/1-6.pdf` (yellow highlight boxes + red text spans) directly; always cross-check disputed bank items against `coursebook/coursebook.pdf`, `econ-calc`, or bounded `render-pages --max-pages 3`.

## 2. Six-Chapter Syllabus Map (`coursebook/coursebook.pdf`, Bo GD&DT 2021)

| Chapter | Title (Bo GD&DT 2021) | PDF Range | Core Sections & Verified Page Anchors |
| --- | --- | --- | --- |
| Ch. 1 | Đối tượng, phương pháp nghiên cứu và chức năng của kinh tế chính trị Mác - Lênin | P8-P28 | `I.` Khái quát hình thành & phát triển (`P8`); `II.1` Đối tượng nghiên cứu (`P15`); `II.2` Mục đích (`P20`); `II.3` Phương pháp trừu tượng hóa khoa học (`P22-P24`); `III.` 4 chức năng: nhận thức (`P24`), thực tiễn (`P25`), tư tưởng (`P26`), phương pháp luận (`P27`) |
| Ch. 2 | Hàng hóa, thị trường và vai trò của các chủ thể tham gia thị trường | P29-P74 | `I.1` Sản xuất hàng hóa & 2 điều kiện ra đời (`P30`); `I.2a` Hai thuộc tính hàng hóa (`P31-P34`); `I.2b` Tính hai mặt lao động: cụ thể & trừu tượng (`P34-P35`); `I.2c` Lượng giá trị & nhân tố NSLD/CDLD (`P36-P38`); `I.3` Tiền tệ: nguồn gốc, bản chất, 5 chức năng (`P39-P44`); `I.4` Dịch vụ & hàng hóa đặc biệt (`P44-P48`); `II.1` Thị trường (`P49`); `II.2` KTTT & quy luật giá trị, cung-cầu, lưu thông tiền tệ, cạnh tranh (`P53-P67`); `III.` Vai trò chủ thể (`P68-P74`) |
| Ch. 3 | Giá trị thặng dư trong nền kinh tế thị trường | P75-P111 | `I.1a` Công thức chung $T - H - T'$ (`P76`); `I.1b` Hàng hóa sức lao động (`P77-P79`); `I.1c-d` Quá trình SX GTTD, $c$ và $v$, tuần hoàn & chu chuyển (`P79-P87`); `I.2` Bản chất GTTD ($m'$, $M$) (`P88-P90`); `I.3` Phương pháp tuyệt đối, tương đối, siêu ngạch (`P90-P92`); `II.` Tích lũy tư bản, cấu tạo hữu cơ $c/v$ (`P93-P97`); `III.1` Chi phí SX $k$, lợi nhuận $p$, $p'$, $\bar{p}'$, $G_{SX}$ (`P98-P105`); `III.2` Lợi tức $z, z'$ (`P106-P107`); `III.3` Địa tô $R$ & giá cả đất đai (`P108-P110`) |
| Ch. 4 | Cạnh tranh và độc quyền trong nền kinh tế thị trường | P112-P151 | `I.1-2` Độc quyền, độc quyền nhà nước, tác động & quan hệ cạnh tranh (`P112-P122`); `II.1` 5 đặc điểm độc quyền theo V.I. Lênin (`P123-P129`): tích tụ/tập trung (`P123`), tư bản tài chính (`P125`), xuất khẩu tư bản (`P127`), phân chia thị trường TG (`P128`), phân chia lãnh thổ (`P129`); `II.2` 3 đặc điểm độc quyền nhà nước (`P130-P133`); `III.` Biểu hiện mới & vai trò lịch sử CNTB (`P134-P151`) |
| Ch. 5 | Kinh tế thị trường định hướng xã hội chủ nghĩa và các quan hệ lợi ích kinh tế ở Việt Nam | P152-P200 | `I.1-2` Khái niệm & tính tất yếu KTTT ĐHXHCN (`P153-P158`); `I.3` Đặc trưng mục tiêu, sở hữu/thành phần KT, quản lý, phân phối (`P159-P167`); `II.1-2` Hoàn thiện thể chế KTTT ĐHXHCN (`P168-P175`); `III.1-2` Lợi ích kinh tế, quan hệ lợi ích, vai trò Nhà nước hài hòa & xử lý mâu thuẫn (`P176-P199`) |
| Ch. 6 | Công nghiệp hóa, hiện đại hóa và hội nhập kinh tế quốc tế của Việt Nam | P201-P257 | `I.1a` Khái quát các cuộc CMCN 1.0 -> 4.0 (`P202-P216`); `I.1b` Các mô hình CNH (`P217-P219`); `I.2` Tính tất yếu & nội dung CNH, HĐH ở VN (`P220-P232`); `II.1-3` Hội nhập KTQT: khái niệm, nội dung, tác động tích cực/tiêu cực, phương hướng nâng cao hiệu quả (`P233-P257`) |

### 2.1. Canonical Local Per-Part Unit Map (`P<part>-K<1..n>`)

Use **local per-part numbering** resetting `K` at `1` in every Part across all new chapter plans, side-quiz cues (`quiz C<X> P<p>-K<k>`), and `knowledge-logs/chapter<X>.md` files (historical `chapter3.md` used global `K1..25` numbering mapped below):

| Chapter & Part | Canonical Local Units (`P<part>-K<1..n>`) & Page Anchors |
| --- | --- |
| **Ch. 1 — Phần I** (`tr. 8-15`, `12` units) | `P1-K1` Đa dạng trường phái (`8-9`) • `P1-K2` Thuật ngữ 1615 & 2 thời kỳ (`9`) • `P1-K3` Cổ–trung đại (`9-10`) • `P1-K4` Trọng thương (`10`) • `P1-K5` Trọng nông (`10-11`) • `P1-K6` Cổ điển Anh (`11`) • `P1-K7` 2 dòng sau A. Smith (`12`) • `P1-K8` C. Mác & Ph. Ăngghen (`12-13`) • `P1-K9` V.I. Lênin & nhánh mácxít (`13-14`) • `P1-K10` CNXH không tưởng & tiểu tư sản (`14`) • `P1-K11` Dịch chuyển đối tượng 4 nấc (`10-13`) • `P1-K12` Tổng hợp đại biểu & kế thừa (`8-15`) |
| **Ch. 1 — Phần II** (`tr. 15-24`, `10` units) | `P2-K1` Đối tượng trước Mác & Hộp 1.1 (`15-16`) • `P2-K2` Cách tiếp cận C. Mác (`16-17`) • `P2-K3` Nghĩa hẹp vs. nghĩa rộng (`17-18`) • `P2-K4` V.I. Lênin: chế độ XH của SX (`18`) • `P2-K5` Biểu hiện QHXH (`19`) • `P2-K6` Mục đích KTCT (`20`) • `P2-K7` Quy luật KT vs. chính sách KT (`20-21`) • `P2-K8` Giá trị khoa học (`21-22`) • `P2-K9` Phép biện chứng duy vật (`22`) • `P2-K10` Trừu tượng hóa khoa học (`22-24`) |
| **Ch. 1 — Phần III** (`tr. 24-27`, `6` units) | `P3-K1` Chức năng nhận thức (`24`) • `P3-K2` Chức năng thực tiễn (`25`) • `P3-K3` Thực tiễn đối với sinh viên (`25-26`) • `P3-K4` Chức năng tư tưởng (`26`) • `P3-K5` Chức năng phương pháp luận (`27`) • `P3-K6` Ví dụ tiền tệ minh họa PPL (`27`) |
| **Ch. 2 — Phần I** (`tr. 29-48`, `6` core units) | `P1-K1` SXHH & 2 điều kiện (`30-31`) • `P1-K2` Hàng hóa & 2 thuộc tính (`31-34`) • `P1-K3` Tính 2 mặt lao động (`34-36`) • `P1-K4` Lượng giá trị & NSLĐ/CĐLĐ (`36-39`) • `P1-K5` Tiền tệ & 5 chức năng (`39-44`) • `P1-K6` Dịch vụ & HH đặc biệt (`44-48`) *(log deep-dives: `P1-A1..6`, `P1-T1..6`)* |
| **Ch. 2 — Phần II** (`tr. 49-68`, `10` core units) | `P2-K1` Thị trường & 2 cấp độ (`49-50`) • `P2-K2` Phân loại 4 căn cứ (`50-51`) • `P2-K3` 3 vai trò & cơ chế TT (`51-53`) • `P2-K4` KTTT & 4 đặc trưng (`53-55`) • `P2-K5` 3 ưu thế KTTT (`55-57`) • `P2-K6` 3 khuyết tật KTTT (`57-58`) • `P2-K7` Quy luật giá trị (`59-61`) • `P2-K8` Quy luật cung–cầu (`61-62`) • `P2-K9` Lưu thông tiền tệ (`62-63`) • `P2-K10` Quy luật cạnh tranh (`63-68`) *(log deep-dives: `P2-A1..5`)* |
| **Ch. 2 — Phần III** (`tr. 68-74`, `5` core units) | `P3-K1` Người sản xuất (`68-69`) • `P3-K2` Người tiêu dùng (`69`) • `P3-K3` Chủ thể trung gian (`69-70`) • `P3-K4` Nhà nước (`70-72`) • `P3-K5` Tổng hợp 4 chủ thể (`68-74`) *(log deep-dive: `P3-A1`)* |
| **Ch. 3 — Phần I** (`tr. 75-93`, `13` units) | `P1-K1` Công thức chung $T-H-T'$ (`76-77`) • `P1-K2` HH sức lao động & 2 điều kiện (`77`) • `P1-K3` 2 thuộc tính HH SLĐ (`77-79`) • `P1-K4` Quá trình SX GTTD (`79-82`) • `P1-K5` Tư bản bất biến $c$ vs. khả biến $v$ (`82-84`) • `P1-K6` Tiền công & thực hiện GTTD (`84-85`) • `P1-K7` Tuần hoàn tư bản (`85-86`) • `P1-K8` Chu chuyển tư bản $n = CH/ch$ (`86-88`) • `P1-K9` TB cố định $c_1$ vs. lưu động $c_2+v$ (`87-88`) • `P1-K10` Bản chất KT-XH GTTD (`88-89`) • `P1-K11` $m'$ và $M$ (`89-90`) • `P1-K12` GTTD tuyệt đối vs. tương đối (`90-92`) • `P1-K13` GTTD siêu ngạch & 3 CM SX (`92-93`) |
| **Ch. 3 — Phần II** (`tr. 93-98`, `5` units) | `P2-K1` Bản chất tích lũy tư bản (`93-94`) • `P2-K2` 4 nhân tố quy mô tích lũy (`94-96`) • `P2-K3` Cấu tạo hữu cơ $c/v$ (`96`) • `P2-K4` Tích tụ vs. tập trung tư bản (`96-97`) • `P2-K5` Hệ quả tích lũy & bần cùng hóa (`97-98`) *(legacy `chapter3.md`: `P2-K14..18`)* |
| **Ch. 3 — Phần III** (`tr. 98-111`, `7` units) | `P3-K1` Chi phí sản xuất $k = c+v$ (`98-100`) • `P3-K2` Lợi nhuận $p = G-k$ (`100-101`) • `P3-K3` Tỷ suất lợi nhuận $p'$ (`101-103`) • `P3-K4` $\bar{p}'$ & Giá cả SX $G_{SX}$ (`103-105`) • `P3-K5` Lợi nhuận thương nghiệp (`105`) • `P3-K6` Lợi tức $z, z'$ & tư bản giả (`106-108`) • `P3-K7` Địa tô $R$ & giá cả đất đai (`108-110`) *(legacy `chapter3.md`: `P3-K19..25`)* |
| **Ch. 4 — Phần I** (`tr. 112-122`, `5` units) | `P1-K1` Khái niệm độc quyền & 3 nguyên nhân (`112-115`) • `P1-K2` Lợi nhuận & giá cả độc quyền (`115-116`) • `P1-K3` Độc quyền nhà nước: khái niệm, 4 nguyên nhân, bản chất (`116-119`) • `P1-K4` 3 tác động tích cực & 3 tiêu cực (`119-121`) • `P1-K5` 3 loại cạnh tranh trong độc quyền (`121-122`) |
| **Ch. 4 — Phần II** (`tr. 123-134`, `8` units) | `P2-K1` Tích tụ, tập trung & 4 hình thức ĐQ (`123-125`) • `P2-K2` Tư bản tài chính & tài phiệt (`125-126`) • `P2-K3` Xuất khẩu tư bản (`127-128`) • `P2-K4` Phân chia thị trường thế giới (`128-129`) • `P2-K5` Phân chia lãnh thổ & thực dân mới (`129-130`) • `P2-K6` Kết hợp nhân sự ĐQNN (`130-131`) • `P2-K7` Sở hữu nhà nước & thị trường NN (`132-133`) • `P2-K8` Công cụ điều tiết & 3 cơ chế dung hợp (`133-134`) |
| **Ch. 4 — Phần III** (`tr. 134-151`, `8` units) | `P3-K1` Biểu hiện mới tích tụ/tập trung: Concern, Conglomerate, DN vừa–nhỏ (`134-136`) • `P3-K2` TB tài chính mới & chế độ ủy nhiệm (`137-138`) • `P3-K3` 4 điểm mới xuất khẩu tư bản (`138-139`) • `P3-K4` Phân chia thị trường: toàn cầu hóa & khu vực hóa (`139-140`) • `P3-K5` Phân chia lãnh thổ: "biên giới mềm" (`140`) • `P3-K6` 3 biểu hiện mới ĐQNN (`141-144`) • `P3-K7` 3 vai trò tích cực CNTB (`144-145`) • `P3-K8` 3 giới hạn lịch sử, mâu thuẫn & xu hướng tất yếu (`145-150`) |
| **Ch. 5 — Phần I** (`tr. 152-167`, `5` units) | `P1-K1` Khái niệm KTTT ĐHXHCN & Hộp 5.1 (`153-155`) • `P1-K2` 3 lý do tất yếu khách quan (`155-158`) • `P1-K3` Đặc trưng mục tiêu (`159-160`) • `P1-K4` Đặc trưng quan hệ sở hữu & thành phần KT (`160-164`) • `P1-K5` Đặc trưng quản lý, phân phối & gắn tăng trưởng–công bằng (`164-167`) |
| **Ch. 5 — Phần II** (`tr. 168-175`, `3` units) | `P2-K1` Thể chế KTTT ĐHXHCN, 3 lý do tất yếu & Hộp 5.2 (`168-171`) • `P2-K2` Hoàn thiện thể chế sở hữu, thành phần KT & chủ thể (`171-173`) • `P2-K3` Đồng bộ yếu tố thị trường, gắn tăng trưởng với công bằng, hội nhập & lãnh đạo Đảng/HTCT (`174-175`) |
| **Ch. 5 — Phần III** (`tr. 176-199`, `4` units) | `P3-K1` Lợi ích KT: khái niệm, bản chất, biểu hiện, vai trò & Hộp 5.3 (`176-180`) • `P3-K2` Quan hệ lợi ích KT: thống nhất/mâu thuẫn & 4 nhân tố (`181-185`) • `P3-K3` 4 quan hệ lợi ích cơ bản & 2 phương thức thực hiện (`185-192`) • `P3-K4` 4 vai trò Nhà nước bảo đảm hài hòa & xử lý mâu thuẫn, Hộp 5.4 (`192-198`) |
| **Ch. 6 — Phần I** (`tr. 202-233`, `8` units) | `P1-K1` Khái niệm & `4` cuộc CMCN (`1.0 -> 4.0`, Hộp 6.1) (`202-206`) • `P1-K2` Vai trò `1` & `2` CMCN: LLSX (`tư bản cố định`) & QHSX (`206-212`) • `P1-K3` Vai trò `3` CMCN: quản trị & tác động `4.0`, Hộp 6.2 (`212-217`) • `P1-K4` CNH & `3` mô hình CNH tiêu biểu (`217-220`) • `P1-K5` Khái niệm, `2` lý do tất yếu & `4` đặc điểm CNH–HĐH VN (`220-223`) • `P1-K6` Nội dung `1`: tạo điều kiện, máy cái (Lênin) & KT tri thức (`223-227`) • `P1-K7` Nội dung `2`: chuyển dịch cơ cấu KT & hoàn thiện QHSX (`227-229`) • `P1-K8` Nội dung `3`: thích ứng `4.0` & `4` nhiệm vụ ứng phó (`229-233`) |
| **Ch. 6 — Phần II** (`tr. 233-255`, `6` units) | `P2-K1` Khái niệm Hội nhập KTQT & `2` lý do tất yếu, Hộp 6.3 (`233-236`) • `P2-K2` Nội dung hội nhập: `5` điều kiện, hình thức & `5` mức độ (`PTA -> LM KT-TT`) (`236-237`) • `P2-K3` Tác động hội nhập: `3` tích cực & `7` tiêu cực (`237-241`) • `P2-K4` Phương hướng `a, b, c`: nhận thức, chiến lược–lộ trình & Hộp 6.4 (`241-247`) • `P2-K5` Phương hướng `d, đ`: thể chế–luật pháp & năng lực cạnh tranh DN (`247-250`) • `P2-K6` Phương hướng `e`: nền KT độc lập, tự chủ (`5` biện pháp) & biện chứng hội nhập (`250-255`) |

## 3. Ch. 2-3 Formula Matrix & `ktct_toolkit.py econ-calc` Bindings

All quantitative problems MUST run through `python .agents/agents/ktct-lecturer/scripts/ktct_toolkit.py econ-calc` (or bounded Python via `run_command` if multi-stage algebra exceeds CLI flags). Never do mental arithmetic.

| Concept | Coursebook Anchor | Verified Textbook Equation | `econ-calc --type` | Exact CLI Flags |
| --- | --- | --- | --- | --- |
| Lượng giá trị & NSLĐ/CĐLĐ | `P37-P38` | $\text{GT}_{1\text{ĐV}}' = \frac{\text{GT}_{1\text{ĐV}}}{\text{Hệ số NSLĐ}}$; $Q' = Q \cdot \text{Hệ số NSLĐ} \cdot \text{Hệ số CĐLĐ}$; $\Sigma\text{GT}' = \Sigma\text{GT} \cdot \text{Hệ số CĐLĐ}$ | `labor-value` | `--unit-value`, `--productivity-factor`, `--intensity-factor`, `--base-quantity` |
| Lượng tiền cần thiết cho lưu thông | `P62-P63` | $M = \frac{P \cdot Q - (G_1 + G_2) + G_3}{V}$ | `money-circulation` | `--pq`, `--g1`, `--g2`, `--g3`, `--velocity`, `--actual-money` |
| Giá trị hàng hóa & Tỷ suất GTTD | `P83, P89-P91` | $G = c + v + m$; $m' = \frac{m}{v}\cdot 100\% = \frac{t'}{t}\cdot 100\%$; $M = m'\cdot V$ | `surplus-value` | Forward: `--c`, `--v`, `--m` / `--m-prime-pct`; Workday shift: `--t`, `--t-prime`, `--delta-workday`, `--labor-value-change-pct`; Inverse: `--gross-value`, `--organic-ratio`, `--m-prime-pct` |
| Chu chuyển tư bản | `P87` | $n = \frac{CH}{ch}$; annual fixed + circulating turnover | `capital-turnover` | `--cycle-months`, `--year-months` (default `12`), `--fixed-capital`, `--fixed-life-years`, `--circulating-capital`, `--circulating-cycle-months` |
| Lợi nhuận, $\bar{p}'$ & Giá cả SX | `P98-P105` | $k = c+v$; $p' = \frac{p}{c+v}\cdot 100\%$; $\bar{p}' = \frac{\sum p}{\sum (c+v)}\cdot 100\%$; $G_{SX} = k + \bar{p}$ | `profit-rate` | Single firm: `--c`, `--v`, `--m` / `--p`; Multi-sector: `--sectors` (JSON list or `@file.json` of `{name,c,v,m/p}`) |
| Lợi tức, Giá cả đất đai & Cổ phiếu | `P107, P109` | $z' = \frac{z}{\text{TBCV}}\cdot 100\%$; $\text{Giá đất} = \frac{\text{Địa tô}}{\text{Lãi suất gửi NH}}$; $\text{Thị giá CP} = \frac{\text{Cổ tức}}{\text{Lãi suất gửi NH}}$ | `interest-share` | `--loan-capital`, `--interest`, `--rent`, `--deposit-rate-pct`, `--dividend` |

Equation note on `P104`: the bottom image on `P104` contains a typographical omission printing $\bar{p} = \bar{p} \times K$ without the prime on the RHS, whereas the preceding prose on `P104` defines average profit via the average profit rate $\bar{p}'$. Both `econ_calc.py` and explanations use $\bar{p} = \bar{p}' \times K$.

## 4. High-Yield PTIT Confusion & Trap Pairs

| Trap Pair | Common Wrong Instinct | Canonical Coursebook Distinction | Anchor |
| --- | --- | --- | --- |
| Lao động cụ thể vs. Lao động trừu tượng | Treating them as two sequential jobs or separate workers | Two aspects of the same commodity-producing labor: concrete creates use-value; abstract creates value | `P34-P35` |
| Năng suất lao động (NSLĐ) vs. Cường độ lao động (CĐLĐ) | Assuming both NSLĐ and CĐLĐ reduce unit value equally | Increasing NSLĐ lowers value per unit while leaving total value per unit time constant; increasing CĐLĐ keeps unit value constant and increases total value | `P37-P38` |
| Tư bản bất biến ($c$) vs. Tư bản cố định ($c_1$) | Equating $c$ directly with fixed capital | $c$ splits by value-creation role ($c$ transfers value, $v$ creates new value $v+m$); fixed vs. circulating splits by turnover speed (`c1` machinery vs `c2 + v` materials + wages) | `P82-P86` |
| Giá trị thặng dư tương đối vs. GTTD siêu ngạch | Saying relative and super-extra surplus value belong to completely unrelated mechanisms | Relative surplus value raises societal NSLĐ in wage-goods sectors to shorten $t$; super-extra surplus value is higher firm-level NSLĐ (`cá biệt < xã hội`), serving as the direct motive driving relative $m$ | `P90-P92` |
| Giá trị thặng dư ($m$) vs. Lợi nhuận ($p$) & $m'$ vs. $p'$ | Saying $p$ and $m$ differ in quantitative source, or $p' = m'$ | In total social capital $\sum p = \sum m$, only their apparent form differs ($m$ relates to $v$, whereas $p$ appears as child of total $k = c+v$); for $c > 0$, $p' < m'$ strictly | `P100-P102` |
| Địa tô chênh lệch I vs. Địa tô chênh lệch II & Địa tô tuyệt đối | Claiming only fertile land yields absolute rent | Differential rent I comes from natural fertility/location; differential rent II comes from intensive capital investment (`thâm canh`); absolute rent arises on ALL rented land due to agricultural monopoly of private land ownership (`P108-P109`) | `P108-P109` |
| Xuất khẩu tư bản vs. Xuất khẩu hàng hóa | Treating capital export as selling surplus consumer goods abroad | Capital export moves value abroad (direct FDI or indirect loan capital) to capture surplus value (`m`) or interest in host countries, central to Lenin's 3rd monopoly feature | `P127` |
| Đặc trưng quản lý KTTT ĐHXHCN | Saying the market operates without state regulation or with full state command | Managed by the socialist rule-of-law State led by the Communist Party of Vietnam, balancing market laws with state regulation | `P164-P165` |

## 5. Quick `ktct_toolkit.py` Discovery & Inspection Playbook

Use system Python explicitly because it carries `pymupdf`:

```powershell
# 1. Discover files under module root (project.gdoc omitted automatically)
python .agents/agents/ktct-lecturer/scripts/ktct_toolkit.py discover --root "." --json

# 2. Search across coursebook/mcqs, optionally filtering to a single file (e.g., mcqs/689.pdf or mcqs/465.pdf)
python .agents/agents/ktct-lecturer/scripts/ktct_toolkit.py search --root "." --query "tư bản khả biến" --json
python .agents/agents/ktct-lecturer/scripts/ktct_toolkit.py search --root "." --file mcqs/689.pdf --query "giá trị thặng dư" --json

# 3. Parse/sample unified multi-bank MCQs (nqc/*.md, 465.pdf, 689.pdf, 1-6.pdf) or nqc-only
python .agents/agents/ktct-lecturer/scripts/ktct_toolkit.py mcq-bank --root "." --chapter 1 --sample 5 --seed 42 --json
python .agents/agents/ktct-lecturer/scripts/ktct_toolkit.py mcq-bank --root "." --sources 465,689 --query "địa tô" --limit 5 --json
python .agents/agents/ktct-lecturer/scripts/ktct_toolkit.py nqc-bank --root "." --chapter 1 --sample 5 --seed 42 --json

# 3b. Sample across banks for one unit. A bare unit ID requires --chapter.
python -B .agents/agents/ktct-lecturer/scripts/ktct_toolkit.py mcq-bank --root "." --include-unmapped --balanced --unit "C3 P1-K5" --sample 6 --seed 3 --json

# 3c. Continuous-weight drill ordering (Progression = Cuốn chiếu vs Rải đều)
python .agents/agents/ktct-lecturer/scripts/ktct_toolkit.py hotspots --root "." --chapter 2 --order sequential --json
python .agents/agents/ktct-lecturer/scripts/ktct_toolkit.py hotspots --root "." --chapter 2 --order priority --sample 8 --stratified --seed 3 --format markdown

# 4. Read logged errors and manage opt-in Leitner spaced-repetition queue (init only after consent)
python .agents/agents/ktct-lecturer/scripts/ktct_toolkit.py error-bank --root "." --chapter 3 --unit P2-K2 --json
python .agents/agents/ktct-lecturer/scripts/ktct_toolkit.py review-queue due --root "." --limit 10 --json
python .agents/agents/ktct-lecturer/scripts/ktct_toolkit.py review-queue record --root "." --id <item_id> --outcome correct --session <sid> --json

# 5. Extract verified textbook pages (strictly cap <= 10 pages per call)
python .agents/agents/ktct-lecturer/scripts/ktct_toolkit.py pages --file coursebook/coursebook.pdf --range 89-91 --json

# 6. Inspect visual equations or highlighted PDF bank pages (strictly cap <= 3 pages per call)
python .agents/agents/ktct-lecturer/scripts/ktct_toolkit.py render-pages --file coursebook/coursebook.pdf --range 62-63 --json

# 7. Deterministic workday-shift calculation example
python .agents/agents/ktct-lecturer/scripts/ktct_toolkit.py econ-calc --type surplus-value --t 4 --t-prime 4 --delta-workday 1 --labor-value-change-pct -25 --json

# 8. On-demand drill session summary ingestion (learner returns to a prior drill)
python .agents/agents/ktct-lecturer/scripts/ktct_toolkit.py side-summary --session <uuid_or_jsonl_path> --json
```
