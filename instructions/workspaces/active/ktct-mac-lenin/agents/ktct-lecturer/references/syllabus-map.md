# KTCT Mac - Lenin Syllabus & Formula Map

Reference map for PTIT course `kinh-te-chinh-tri-mac-lenin` (`scope: [ptit]`, `period: ay2627-sem01`), anchored to the 2021 Ministry of Education and Training (Bo GD&DT) textbook (`coursebook/coursebook.pdf`, 263 PDF pages; 1:1 parity between printed page number and PDF 1-indexed page).

## 1. Course Workspace Sources & Authority Mapping

| File | Category | Pages | Grounding Role | Usage Policy |
| --- | --- | --- | --- | --- |
| `coursebook/coursebook.pdf` | `textbook` | 263 | Tier 1 Canonical Textbook Authority | Ground all definitions, laws, features, policies, and formulas here first |
| `coursebook/coursebook.md` | `markdown_note` | - | Plain-text textbook companion (`0` page anchors) | Searchable text aid; always verify page numbers against `coursebook/coursebook.pdf` |
| `mcqs/nqc/*.md` | `exam_bank` | - | Tier 4 Calibration Bank (Azota clone, `*`-marked keys) | Auto-accessible in background for exam scope, keyword traps & difficulty calibration; cross-verify typos/content against Tier 1 `coursebook/coursebook.pdf` |
| `mcqs/689.pdf` | `exam_bank` | 124 | Tier 4 External Bank (Visual underline key) | Access ONLY on explicit learner request; cross-verify keys against Tier 1 `coursebook/coursebook.pdf` / `econ-calc` |
| `mcqs/1-6.pdf` | `exam_bank` | 112 | Tier 4 External Bank (Yellow highlight + red span key) | Access ONLY on explicit learner request; cross-verify keys via Tier 1 `coursebook/coursebook.pdf` / `render-pages` |
| `README.md` | `readme` | - | Workspace metadata (`scope: ptit`, `period: ay2627-sem01`) | Read at discovery |
| `project.gdoc` | Excluded | - | Archival group-report pointer stub | Strictly ignored by `ktct_toolkit.py` and agent responses |

Note on question banks: `mcqs/nqc/*.md` marks answers with explicit `*` prefixes (`key_encoding: markdown_asterisk`), whereas `mcqs/689.pdf` and `mcqs/1-6.pdf` encode keys visually (underlines, background highlights, color spans) that text extraction drops. Always cross-check disputed bank items against `coursebook/coursebook.pdf`, `econ-calc`, or bounded `render-pages --max-pages 3`.

## 2. Six-Chapter Syllabus Map (`coursebook/coursebook.pdf`, Bo GD&DT 2021)

| Chapter | Title (Bo GD&DT 2021) | PDF Range | Core Sections & Verified Page Anchors |
| --- | --- | --- | --- |
| Ch. 1 | Đối tượng, phương pháp nghiên cứu và chức năng của kinh tế chính trị Mác - Lênin | P8-P28 | `I.` Khái quát hình thành & phát triển (`P8`); `II.1` Đối tượng nghiên cứu (`P15`); `II.2` Mục đích (`P20`); `II.3` Phương pháp trừu tượng hóa khoa học (`P22-P24`); `III.` 4 chức năng: nhận thức (`P24`), thực tiễn (`P25`), tư tưởng (`P26`), phương pháp luận (`P27`) |
| Ch. 2 | Hàng hóa, thị trường và vai trò của các chủ thể tham gia thị trường | P29-P74 | `I.1` Sản xuất hàng hóa & 2 điều kiện ra đời (`P30`); `I.2a` Hai thuộc tính hàng hóa (`P31-P34`); `I.2b` Tính hai mặt lao động: cụ thể & trừu tượng (`P34-P35`); `I.2c` Lượng giá trị & nhân tố NSLD/CDLD (`P36-P38`); `I.3` Tiền tệ: nguồn gốc, bản chất, 5 chức năng (`P39-P44`); `I.4` Dịch vụ & hàng hóa đặc biệt (`P44-P48`); `II.1` Thị trường (`P49`); `II.2` KTTT & quy luật giá trị, cung-cầu, lưu thông tiền tệ, cạnh tranh (`P53-P67`); `III.` Vai trò chủ thể (`P68-P74`) |
| Ch. 3 | Giá trị thặng dư trong nền kinh tế thị trường | P75-P111 | `I.1a` Công thức chung $T - H - T'$ (`P76`); `I.1b` Hàng hóa sức lao động (`P77-P79`); `I.1c-d` Quá trình SX GTTD, $c$ và $v$, tuần hoàn & chu chuyển (`P79-P87`); `I.2` Bản chất GTTD ($m'$, $M$) (`P88-P90`); `I.3` Phương pháp tuyệt đối, tương đối, siêu ngạch (`P90-P92`); `II.` Tích lũy tư bản, cấu tạo hữu cơ $c/v$ (`P93-P97`); `III.1` Chi phí SX $k$, lợi nhuận $p$, $p'$, $\bar{p}'$, $G_{SX}$ (`P98-P105`); `III.2` Lợi tức $z, z'$ (`P106-P107`); `III.3` Địa tô $R$ & giá cả đất đai (`P108-P110`) |
| Ch. 4 | Cạnh tranh và độc quyền trong nền kinh tế thị trường | P112-P151 | `I.1-2` Độc quyền, độc quyền nhà nước, tác động & quan hệ cạnh tranh (`P112-P122`); `II.1` 5 đặc điểm độc quyền theo V.I. Lênin (`P123-P129`): tích tụ/tập trung (`P123`), tư bản tài chính (`P125`), xuất khẩu tư bản (`P127`), phân chia thị trường TG (`P128`), phân chia lãnh thổ (`P129`); `II.2` 3 đặc điểm độc quyền nhà nước (`P130-P133`); `III.` Biểu hiện mới & vai trò lịch sử CNTB (`P134-P151`) |
| Ch. 5 | Kinh tế thị trường định hướng xã hội chủ nghĩa và các quan hệ lợi ích kinh tế ở Việt Nam | P152-P200 | `I.1-2` Khái niệm & tính tất yếu KTTT ĐHXHCN (`P153-P158`); `I.3` Đặc trưng mục tiêu, sở hữu/thành phần KT, quản lý, phân phối (`P159-P167`); `II.1-2` Hoàn thiện thể chế KTTT ĐHXHCN (`P168-P175`); `III.1-2` Lợi ích kinh tế, quan hệ lợi ích, vai trò Nhà nước hài hòa & xử lý mâu thuẫn (`P176-P199`) |
| Ch. 6 | Công nghiệp hóa, hiện đại hóa và hội nhập kinh tế quốc tế của Việt Nam | P201-P257 | `I.1a` Khái quát các cuộc CMCN 1.0 -> 4.0 (`P202-P216`); `I.1b` Các mô hình CNH (`P217-P219`); `I.2` Tính tất yếu & nội dung CNH, HĐH ở VN (`P220-P232`); `II.1-3` Hội nhập KTQT: khái niệm, nội dung, tác động tích cực/tiêu cực, phương hướng nâng cao hiệu quả (`P233-P257`) |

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

# 2. Search across coursebook/nqc, optionally filtering to a single file (e.g., mcqs/689.pdf when explicitly requested)
python .agents/agents/ktct-lecturer/scripts/ktct_toolkit.py search --root "." --query "tư bản khả biến" --json
python .agents/agents/ktct-lecturer/scripts/ktct_toolkit.py search --root "." --file mcqs/689.pdf --query "giá trị thặng dư" --json

# 3. Parse/sample Azota Markdown calibration bank (mcqs/nqc/*.md)
python .agents/agents/ktct-lecturer/scripts/ktct_toolkit.py nqc-bank --root "." --chapter 1 --sample 5 --seed 42 --json
python .agents/agents/ktct-lecturer/scripts/ktct_toolkit.py nqc-bank --root "." --query "trừu tượng hóa" --json

# 4. Extract verified textbook pages (strictly cap <= 10 pages per call)
python .agents/agents/ktct-lecturer/scripts/ktct_toolkit.py pages --file coursebook/coursebook.pdf --range 89-91 --json

# 5. Inspect visual equations or highlighted PDF bank pages (strictly cap <= 3 pages per call)
python .agents/agents/ktct-lecturer/scripts/ktct_toolkit.py render-pages --file coursebook/coursebook.pdf --range 62-63 --json

# 6. Deterministic workday-shift calculation example
python .agents/agents/ktct-lecturer/scripts/ktct_toolkit.py econ-calc --type surplus-value --t 4 --t-prime 4 --delta-workday 1 --labor-value-change-pct -25 --json
```
