# PTIT Operating Systems Syllabus Map and Dynamic Discovery Guide

Read this reference when scoping a topic, reconciling chapter numbering across materials, checking PTIT exam convention traps, or locating study resources inside a learner's evolving course directory.

## 1. Domain-First Chapter Crosswalk

PTIT Operating Systems materials vary across editions, Vietnamese/English slide decks, and supplementary theory question banks. Always index topics by **domain** rather than assuming a fixed chapter number.

| Domain | Textbook Numbering | Lecture Slide Variants | Reference Review Labels |
| --- | --- | --- | --- |
| Overview & OS Architecture | Chapter 1 | Chapter 1 | Chapter 1 (`1.1`-`1.7`) |
| Process, Threads, Scheduling, Sync & Deadlock | Chapter 2 | Chapter 3 or Chapter 4 | Chapter 2 (`2.1`-`2.4`) |
| Memory, Paging, Segmentation & Virtual Memory | Chapter 3 | Chapter 3 or Chapter 4 | Chapter 3 (`3.1`-`3.10`) |
| File Systems, FAT16, Disk Scheduling & I/O | Chapter 4 | Chapter 2 | Chapter 4 (`4.1`-`4.10`) |

When a learner cites `"Chapter 2"` or `"Chapter 3"` without naming the source type, check `os_toolkit.py discover` first or clarify once whether they mean the textbook topic or the slide topic.

## 2. Domain Topic Tree and Search Keywords

Use these bilingual topic keywords with `python -B .agents/agents/os-lecturer/scripts/os_toolkit.py search --root <dir> --query <kw>` regardless of how folders or files are named.

### Domain A: OS Overview and Architecture

| Subtopic | Bilingual Search Keywords | Core Concepts & Exam Focus |
| --- | --- | --- |
| Computer & OS Roles | `thành phần hệ thống`, `trung gian`, `virtual machine`, `máy ảo` | Hardware -> OS -> System/App software -> User; resource allocation vs. program execution control |
| Hardware & Interrupts | `ngắt`, `interrupt`, `vec tơ ngắt`, `timer`, `DMA`, `bus` | Hardware vs. software interrupts (traps), interrupt vector lookup, timer preemption, DMA throughput |
| OS Services & Programming Interface | `dịch vụ`, `lời gọi hệ thống`, `system call`, `API`, `dual-mode`, `đặc quyền` | User mode vs. kernel/privileged mode, why system calls bridge user apps and privileged operations |
| Evolution & OS Structures | `xử lý theo mẻ`, `đa chương trình`, `chia sẻ thời gian`, `monolithic`, `microkernel`, `vi nhân` | Batch, multiprogramming, time-sharing/multitasking, layered, microkernel vs. monolithic trade-offs, Windows/Linux/Android examples |

### Domain B: Process and Thread Management

| Subtopic | Bilingual Search Keywords | Core Concepts & Exam Focus |
| --- | --- | --- |
| Process & PCB | `tiến trình`, `PCB`, `trạng thái`, `context switch`, `chuyển đổi ngữ cảnh` | 5-state transitions (`New`, `Ready`, `Running`, `Blocked/Waiting`, `Terminated`), PCB fields, process tables, creation/termination |
| Threads | `luồng`, `dòng thực hiện`, `user-level thread`, `kernel-level thread`, `đa luồng` | Shared process address space/globals vs. per-thread PC, registers, stack; blocking system-call pitfall of user-level threads |
| CPU Scheduling | `điều độ`, `FCFS`, `SJF`, `SPF`, `SRTF`, `round robin`, `mức ưu tiên` | Long/medium/short-term scheduling, preemptive vs. non-preemptive, turnaround vs. waiting vs. response time, starvation |
| Concurrency & Synchronization | `đồng bộ hóa`, `đoạn nguy hiểm`, `critical section`, `Peterson`, `Test_and_Set`, `semaphore`, `cờ hiệu`, `monitor` | Mutual exclusion, progress, bounded waiting, busy waiting, atomic `wait`/`signal`, Dining Philosophers, Producer-Consumer |
| Deadlock | `bế tắc`, `deadlock`, `Banker`, `người cho vay`, `đồ thị chờ đợi`, `an toàn` | 4 Coffman conditions (mutual exclusion, hold-and-wait, no preemption, circular wait), prevention vs. avoidance (Banker) vs. detection/recovery |

### Domain C: Memory Management and Virtual Memory

| Subtopic | Bilingual Search Keywords | Core Concepts & Exam Focus |
| --- | --- | --- |
| Addressing & Binding | `địa chỉ logic`, `địa chỉ vật lý`, `gán địa chỉ`, `liên kết động`, `swapping` | Compile/load/execution-time binding, MMU base + limit registers, dynamic loading vs. dynamic linking, swapping |
| Contiguous Partitioning | `phân chương`, `kề cận`, `buddy`, `phân mảnh trong`, `phân mảnh ngoài` | Fixed vs. dynamic partitions, First/Best/Worst Fit, internal vs. external fragmentation, buddy system (`2^k`) |
| Paging & Segmentation | `phân trang`, `khung trang`, `bảng phân trang`, `phân đoạn`, `TLB` | Page/frame power-of-2 bit splitting, multi-level page tables, TLB hit ratio, segmentation `(s, d)` bounds check, segmented paging |
| Virtual Memory & Replacement | `bộ nhớ ảo`, `nạp trang theo nhu cầu`, `đổi trang`, `OPT`, `FIFO`, `LRU`, `đồng hồ`, `CLOCK` | Page fault handling (`P` bit), Belady anomaly, OPT, FIFO, LRU, Clock (`U` bit), Enhanced Clock (`U, M` bits), page buffering |
| Frame Allocation & Thrashing | `cấp phát khung`, `trì trệ`, `thrashing`, `working set`, `Pentium` | Min frames per instruction architecture, local vs. global replacement, working-set window, Intel Pentium 2-level & Windows 32-bit overview |

### Domain D: File Systems, Secondary Storage, and I/O

| Subtopic | Bilingual Search Keywords | Core Concepts & Exam Focus |
| --- | --- | --- |
| Files & Directories | `khái niệm file`, `truy cập tuần tự`, `truy cập trực tiếp`, `thư mục`, `đường dẫn` | Attributes, sequential/direct/indexed access, open/close tables, single/two/tree/acyclic-graph directories, absolute vs. relative paths |
| Allocation & Free Space | `cấp phát các khối`, `danh sách kết nối`, `khối chỉ số`, `inode`, `khối trống`, `bit vector` | Contiguous, linked list, FAT indexed-linked, multi-level index block limits, block size trade-offs, bitmap vs. free list |
| Directory Internals, Reliability & Security | `bảng băm`, `khối hỏng`, `sao dự phòng`, `SCANDISK`, `ACL`, `mật khẩu` | Linear list vs. hash table, bad-block handling, full vs. incremental backup, consistency checks, ACL vs. capability/UCL |
| FAT16 Architecture | `hệ thống file FAT`, `Boot sector`, `bảng FAT`, `thư mục gốc`, `absread`, `cluster` | Logical drive layout (`Boot -> FAT -> Root Dir -> Data`), FAT16 cluster chains, root directory 32-byte entries, low-level sector reading |
| Disk Scheduling & I/O | `điều độ đĩa`, `SSTF`, `SCAN`, `C-SCAN`, `LOOK`, `C-LOOK`, `driver`, `buffer`, `cache`, `spooling` | HDD seek/rotational latency vs. SSD FCFS, elevator/circular arm algorithms, character vs. block drivers, double buffering vs. cache vs. spooling |

## 3. PTIT Exam Conventions and Recurring Traps

Always check and state these conventions explicitly before finalizing a worked solution:

1. **Priority Number Direction (`cpu`):** Coursebook end-of-chapter problems often assign lower integers to higher priority (`low_wins`, e.g., `1 > 4`), whereas some review decks invert it (`high_wins`, e.g., `4 > 1`). Never assume a direction; confirm from the problem statement or ask once, and pass `--priority-order` explicitly to `os_toolkit.py`.
2. **Student Review Deck Bugs:** Student-compiled exam prep slides occasionally contain arithmetic or rule slips (for example, allocating a full time quantum to a short burst that already terminated, or mis-subtracting waiting intervals). Always treat `os_toolkit.py` output and textbook rules as ground truth over unverified slide arithmetic, and warn the learner politely if their slide key differs.
3. **Page-Fault Counting (`page`):** Textbooks count every miss including initial compulsory cold loads (`total_faults`), whereas several PTIT trace diagrams place `F` markers only on replacements after frames fill (`replacement_faults`). Report both numbers clearly so the learner matches either grading style.
4. **Clock & Enhanced Clock (`U, M`):** On page load or page hit, `U = 1`. Standard Clock advances the hand right after loading into a free slot or replacing. Enhanced Clock checks Pass 1 `(U=0, M=0)` without modifying `U`, then Pass 2 `(U=0, M=1)` resetting `U = 1 -> 0` along the scan, repeating if needed.
5. **Disk Wrap Cost (`disk`):** `C-SCAN` and `C-LOOK` draw a dashed return jump (`0 <-> cylinders - 1` or `min_req <-> max_req`) without servicing intermediate cylinders. Report both `service_seek_distance` (excluding the return jump) and `total_seek_distance` (including `wrap_jump_distance`) so the learner is covered under both PTIT conventions.
6. **2D Array Page Faults & Multi-Level Inodes:** Row-major `C` matrices (`a[i][j]`) vs. column-major traversal (`a[j][i]`), multi-level page tables, and multi-level `inode` capacity questions are closed-form arithmetic formulas; verify them with an explicit one-line Python calculation via `run_command`.

## 4. Dynamic Material Discovery Protocol

Run `python -B .agents/agents/os-lecturer/scripts/os_toolkit.py discover --root <course_dir> --json` at session start (or whenever a course directory path changes) rather than guessing filenames:

| Discovered `category` | Typical Material Role | How to Consume Safely |
| --- | --- | --- |
| `textbook` | Primary coursebook (`Tier 1`) | Search keywords with `search`, then read 1-5 pages with `pages --range`. |
| `slides` | PTIT lecture decks (`Tier 1`) | Check chapter title on page 1-3 before mapping domain; read bounded page slices. |
| `past_exam` | Digitized PTIT past written exams (`exams/past/*.md`, `Tier 1`) | Search with `search` or read bounded sections via `read_file` to match authentic written exam structure (`4 Câu`, `90 phút`) and calibrate `PRACTICE & INSPECT` prompts without spoiling solutions early. |
| `exam_priority` | Chapter/subtopic exam weight guide (`exams/priority.md`) | Indexed with **Slide** chapter labels (`Chương 1..4`: `Ch2=File`, `Ch3=Memory`, `Ch4=Process`); reconcile via Section 1 Crosswalk before mapping to textbook chapters or prioritizing `PRACTICE & INSPECT` drills. |
| `past_exam_image` | Optional scanned past exam images (`*.jpg`/`*.png`, if present) | Inspect via multimodal `read_file` when digitized `past_exam` Markdown does not already cover that paper. |
| `exam_bank` / `exam_key` | Supplementary MCQ/theory question PDFs and keys (`exams/300_questions-theory.pdf`) | Usable for verified MCQ drills inside `PRACTICE & INSPECT` and syllabus scope checks; verify calculated or theory answers against `os_toolkit.py` and Tier 1 textbooks, and keep `exam_key` hidden until learner submission. |
| `quiz_csv` / `quiz_xlsx` | Review MCQ workbooks (`review/*.xlsx`) or generated banks (`exams/generated/*`) | Discoverable and searchable via `os_toolkit.py`; treat pre-existing workbooks as read-only and write new exports only to confirmed paths via `os_toolkit.py export-quiz`. |
| `flashcard_tsv` | Optional 2-column `Question<TAB>Answer` decks (if present) | Reuse when present for `PRACTICE & INSPECT` Active Recall drills; match this exact format when exporting via `os_toolkit.py export-tsv`. |
| `interactive_visualizer` | Existing offline HTML visual labs (`references/*.html`, `Tier 1`) | Inspect existing labs via `discover` before proposing or authoring a new `knowledge-visualizer` artifact. |
| `mistake_log` / `study_queue` | Persistent learner trackers (`Tier 2`) | Check `queue-due` and recent errors at session start via `os_toolkit.py`. |

**Image-Heavy PDF Guard (`image_heavy: true`):** When `discover` reports `image_heavy: true` (such as scanned/handwritten slide decks like `references/note-ung_trong_trinh.pdf` showing low extractable text alongside embedded images), do not extrapolate unseen diagrams or input tables. Render or inspect pages if multimodal tools exist, or ask the learner to paste the problem table/screenshot.
