---
trigger: glob
globs: "**/*.java, **/src/**, **/test/**, **/pom.xml"
description: "Code implementation protocol: micro-unit inside-out order, pre-implementation alignment gate, optional/on-demand pedagogical walkthrough, 5-group financial edge-case test matrix, and dual-verification gate."
---

# 09. Pedagogical Code Implementation Protocol

This rule establishes mandatory standards for incremental, academically grounded, and pedagogically transparent Java implementation across the Personal Financial Management System (PFMS). Monolithic code dumps, unsubstantiated implementations, and unverified assumptions are strictly prohibited.

Every code generation or modification turn must deliver production-grade, cleanly structured Java code adhering to clean architecture, high precision financial domain standards, and rigorous verification.

## 1. Micro-Unit Incremental Delivery & Inside-Out Construction Order

Triển khai mã nguồn phải tuyệt đối tuân thủ quy tắc chia nhỏ vi mô (Micro-Unit) kết hợp với trật tự kiến trúc từ trong ra ngoài (Inside-Out), loại bỏ hoàn toàn việc sinh mã nguyên khối (Monolithic One-Shot).

### 1.1. Micro-Unit Turn Boundary Limit

Per Rule 00 (`00-core-charter.rule.md`, [R1]) and Rule 05 (`05-scaffold-first-construction.rule.md`), each turn modifying or authoring code must contain at most **one single coherent unit**:

1. **Exactly one Value Object** (with full validation, immutability, and equality contracts), OR
2. **Exactly one Domain Entity paired with its Unit Test Suite**, OR
3. **Exactly one Repository / Gateway Interface** (declaring persistence and abstraction contracts), OR
4. **Exactly one Domain Service Method paired with its targeted Unit Test Cases**.

Simultaneous generation of multiple entities, bulk creation of an entire package, or generating an Entity, Service, and Controller in a single turn is strictly prohibited.

### 1.2. Inside-Out Architectural Construction Order

Implementation must strictly proceed from the innermost domain core outward to peripheral interface adapters, adhering to Robert C. Martin's *Clean Architecture* (2018, Chapter 22 "The Clean Architecture") and Martin Fowler's *Patterns of Enterprise Application Architecture* (2002, Chapter 9 "Domain Model"):

```
[Layer 1: Domain Entities & Value Objects]
                  │ (depends on nothing external)
                  ▼
[Layer 2: Repository & Port Interfaces]
                  │ (abstractions for state persistence)
                  ▼
[Layer 3: Domain Services & Use Cases]
                  │ (application business logic & financial rules)
                  ▼
[Layer 4: Controllers, Gateways & UI/CLI]
                    (input parsing, presentation, and external drivers)
```

1. **Layer 1 - Domain Models & Value Objects:**
   - Author primitive-free Value Objects (`Money`, `Currency`, `TransactionType`, `DateRange`) and Domain Entities (`Wallet`, `Transaction`, `Budget`, `Account`).
   - Grounding: Fowler PEAA (2002, p. 486 "Value Object", p. 488 "Money") and Joshua Bloch *Effective Java* (2018, Item 17 "Minimize mutability"). Value Objects must be immutable, self-validating, and hold no external dependencies.
2. **Layer 2 - Repository & Port Interfaces:**
   - Define pure Java interfaces specifying queries and persistence contracts (`WalletRepository`, `TransactionRepository`).
   - Grounding: Clean Architecture (Martin 2018, Chapter 11 "The Dependency Inversion Principle"). Domain layers depend solely on abstractions; no persistence implementation (JDBC, JPA, File I/O) enters Layer 1 or 2.
3. **Layer 3 - Domain Services & Application Use Cases:**
   - Implement business orchestration services (`TransferService`, `InterestCalculationService`, `BudgetTrackingService`).
   - Enforce transactional boundaries, cross-entity coordination, and regulatory formulas (e.g., SBV Circular 14/2017/TT-NHNN).
4. **Layer 4 - Controllers, Data Adapters & UI/CLI:**
   - Implement CLI text handlers, menu coordinators, and JSON/file serialization adapters.
   - Grounding: Clean Architecture (Martin 2018, Chapter 22). Presentation and I/O depend inward on Layer 3 use cases; inner layers remain completely decoupled from console or transport mechanisms.

## 2. Pre-Implementation Alignment Gate (Zero Guesswork Protocol)

Trước khi viết bất kỳ dòng mã Java nào, Agent bắt buộc phải thực hiện thủ tục mở Cổng đồng thuận (Alignment Gate) trực tiếp trong phiên hội thoại. Việc tự ý suy đoán yêu cầu nghiệp vụ là hành vi vi phạm nghiêm trọng.

### 2.1. Mandatory Pre-Implementation Alignment Specification

Prior to invoking `write_file` or `edit_file` on Java sources, present a concise alignment summary containing:

1. **Target Artifact & Coordinates:**
   - Target file path (e.g., `src/main/java/com/pfms/domain/model/Money.java`).
   - Enclosing package and proposed type signature (`public final class Money implements Comparable<Money>`).
2. **Interface Contract & Signatures:**
   - Public constructors and static factory methods (e.g., `Money.of(BigDecimal, Currency)`).
   - Public API methods with explicit argument types, return types, and thrown exceptions.
3. **Invariants & Domain Business Rules:**
   - Documented invariants (e.g., amount non-null, scale fixed at 2, currency matching ISO-4217).
   - Traceability anchor to SRS Use Case ID, Rule 04 financial standards, or regulatory formulas.
4. **Blast Radius & Test Plan:**
   - Affected test files (`src/test/java/com/pfms/domain/model/MoneyTest.java`).
   - Boundary scenarios to be verified in the immediate turn.

### 2.2. Zero Guesswork & Ambiguity Halting Policy

Per Rule 00 [R2] (Mandatory Source Verification & Clarify Gate) and Rule 01 (Academic & Domain Knowledge Grounding):

1. If a domain formula, boundary rule, rounding convention, or default status is absent or ambiguously specified in repository documentation:
   - **DO NOT** make unverified assumptions or invent fallback business logic.
   - **HALT IMMEDIATELY** and present an objective comparative trade-off table to the user:
     - *Option A vs. Option B*: Description, academic/industrial precedent, advantages, trade-offs.
   - Await explicit user decision before drafting any code.
2. If available documentation partially covers the unit:
   - Proceed exclusively on the verified portion.
   - Explicitly flag the unverified portion for user direction.

## 3. On-Demand Pedagogical Walkthrough Protocol

Khi người dùng có yêu cầu giải thích, đào tạo sư phạm, hoặc khi được kích hoạt bởi tác tử chuyên trách (`academic-mentor`), nội dung giải trình tuân thủ cấu trúc 4 phần chuyên sâu dưới đây. Trong các lượt triển khai kỹ thuật thông thường (ví dụ bởi `finance-expert` hoặc chế độ lập trình trực tiếp), phần giải trình này là tùy chọn theo nhu cầu (on-demand), không bắt buộc phải xuất hiện trong chat nhằm bảo đảm nguyên tắc Action-First và tối ưu chi phí token:

### 3.1. Phần A: Bản chất đời thực trong PFMS (Real-World Domain Context)

- **Mục tiêu:** Kết nối cấu trúc mã nguồn trừu tượng với nghiệp vụ quản lý tài chính cá nhân trong đời sống thực tế.
- **Nội dung bắt buộc:**
  - Giải thích rõ đối tượng/hàm này tương ứng với thực thể hoặc hành vi nào ngoài đời thực (ví dụ: ví điện tử, số dư khả dụng, hạn mức thấu chi, kỳ tính lãi thực tế, trích lập quỹ dự phòng khẩn cấp).
  - Phân tích rủi ro tài chính nếu mã nguồn được thiết kế sai hoặc lỏng lẻo (ví dụ: mất tiền do sai số làm tròn, âm tiền do tranh chấp giao dịch đồng thời, thất thoát dòng tiền do bỏ sót phí giao dịch).

### 3.2. Phần B: Tư duy OOP, SOLID & Design Patterns (Rubric & Academic Grounding)

- **Mục tiêu:** Chứng minh tính đúng đắn về mặt kiến trúc phần mềm, đối chiếu trực tiếp với thang điểm học thuật (Rubric) và y văn chuẩn mực.
- **Nội dung bắt buộc:**
  - **Khớp nối thang điểm học thuật (`academic/assignment-requirement.md`):**
    - Đóng gói & Thiết kế lớp (Encapsulation & Class Design - 10đ): Che giấu trạng thái nội tại, bảo toàn tính bất biến (immutability), loại bỏ hoàn toàn getter/setter rác.
    - Quan hệ Liên kết & Hợp thành (Association / Composition - 10đ): Áp dụng nguyên tắc "Favor composition over inheritance" (Bloch 2018, Item 18).
    - Kế thừa & Đa hình (Inheritance & Polymorphism - 10đ): Kế thừa đúng bản chất "IS-A", tuân thủ Liskov Substitution Principle (LSP).
    - Giao diện & Trừu tượng hóa (Interfaces & Abstraction - 10đ): Tách biệt hợp đồng giao tiếp với chi tiết triển khai (Bloch 2018, Item 20).
    - Tập hợp, Kiểu tổng quát & Xử lý ngoại lệ (Collections, Generics, Exceptions - 10đ): Sử dụng generic an toàn, trả về collection rỗng thay vì null (Bloch 2018, Item 54), phân biệt Checked Exception vs. Unchecked Domain Exception.
    - Nguyên lý SOLID & Mẫu thiết kế (SOLID & Design Patterns - 10đ): SRP, OCP, LSP, ISP, DIP; các mẫu chuẩn như Factory Method, Strategy, Builder, State, Observer.
    - Chất lượng mã nguồn & Kiểm thử (Code Quality & Testing - 10đ): Clean code, JUnit 5, kiểm thử biên.
  - **Trích dẫn y văn kiến trúc chuẩn mực:**
    - Martin Fowler *Patterns of Enterprise Application Architecture* (2002): Định vị mẫu thiết kế (Value Object p. 486, Money p. 488, Domain Model p. 116, Repository p. 322).
    - Joshua Bloch *Effective Java* (3rd Edition, 2018): Trích dẫn rõ số hiệu Item áp dụng (Item 1 Static factories, Item 17 Immutability, Item 49 Parameter validation, Item 60 Tránh float/double trong tài chính).
    - Robert C. Martin *Clean Architecture* (2018): Dependency Inversion Principle, ranh giới tầng kiến trúc (Architectural Boundaries).

### 3.3. Phần C: Bản đồ luồng chạy & Giải mã từng dòng code (Execution Flow & Line-by-Line Decoding)

- **Mục tiêu:** Mở hộp đen kỹ thuật, giúp người học nắm bắt chi tiết từng quyết định cài đặt.
- **Nội dung bắt buộc:**
  - **Sơ đồ luồng dữ liệu (Data & Execution Flow):** Trình bày tuần tự các bước xử lý từ khi nhận tham số, kiểm tra tiền điều kiện (Pre-conditions), thực thi tính toán, biến đổi trạng thái, đến khi trả kết quả hoặc ném ngoại lệ.
  - **Giải mã các điểm kỹ thuật cốt lõi (Technical Deep-Dive):**
    - Cơ chế số học tài chính: Phân tích phép toán `BigDecimal`, chỉ định rõ `scale` và cơ chế làm tròn `RoundingMode.HALF_EVEN` (Banker's Rounding).
    - Phòng vệ dữ liệu (Defensive Copying): Sử dụng các cấu trúc dữ liệu không thể biến đổi (`Collections.unmodifiableList`, `java.time` immutable objects).
    - Xử lý ngoại lệ có chủ đích: Lý do chọn loại Exception (ví dụ: `InsufficientFundsException` kế thừa từ `DomainException` thay vì dùng chung `RuntimeException` vô nghĩa).

### 3.4. Phần D: Key Concept & Checkpoint Reflection (Đúc kết tri thức & Phản tư)

- **Mục tiêu:** Khắc sâu bài học lập trình hướng đối tượng và kích thích năng lực tư duy phản biện.
- **Nội dung bắt buộc:**
  - **Key Concept (1-2 ý):** Tóm tắt quy tắc vàng rút ra từ unit này (ví dụ: *"Tiền tệ luôn là một Value Object bất biến, không bao giờ đại diện bằng số thực nguyên thủy"*).
  - **Checkpoint Reflection (1 câu hỏi gợi mở):** Đưa ra đúng 1 câu hỏi tình huống hoặc câu hỏi kiến trúc sâu sắc để người dùng/học viên tự suy ngẫm và đánh giá độ hiểu sâu (ví dụ: *"Nếu nghiệp vụ yêu cầu cho phép ví thấu chi với hạn mức thay đổi linh hoạt theo điểm tín dụng của người dùng, việc thiết kế Balance dưới dạng Entity hay Value Object sẽ dễ dàng mở rộng hơn theo nguyên lý OCP?"*).

## 4. Financial Edge-Case Matrix Standard

Mọi module xử lý tài chính (Tài khoản, Giao dịch, Ngân sách, Tính lãi, Chuyển khoản) đều phải được kiểm thử toàn diện qua Ma trận 5 nhóm kiểm thử biên bắt buộc. Mọi bài kiểm thử phải được viết bằng JUnit 5 theo mô hình Given-When-Then (Arrange-Act-Assert).

| Nhóm Kiểm Thử | Tên Phân Nhóm | Kịch Bản Kiểm Thử Bắt Buộc | Cơ Sở Chuẩn Hóa / Mục Tiêu Nghiệp Vụ |
| :--- | :--- | :--- | :--- |
| **Nhóm 1** | **Happy Path** (Dữ liệu hợp lệ chuẩn) | - Nạp tiền hợp lệ vào ví dương.<br>- Rút tiền hợp lệ nhỏ hơn số dư.<br>- Chuyển khoản giữa hai ví cùng loại tiền tệ.<br>- Tính lãi suất theo kỳ hạn chuẩn với số dư nguyên vẹn. | Xác nhận chức năng hoạt động chính xác trong điều kiện danh định; đối soát trạng thái cân bằng tài chính sau biến động. |
| **Nhóm 2** | **Boundary & Precision** (Biên số học & Độ chính xác thập phân) | - Giá trị nhỏ nhất: Giao dịch số tiền tối thiểu (`0.01` ngoại tệ hoặc `1 VND`).<br>- Giá trị cực lớn: Giao dịch số tiền hàng tỷ/nghìn tỷ (`10^12+`) không gây tràn số.<br>- Phép chia và lãi suất: Sử dụng số học `BigDecimal` với làm tròn `RoundingMode.HALF_EVEN` (Banker's Rounding). | - Tuân thủ ASTM E29 (Standard Practice for Using Significant Digits) và IEEE-754.<br>- Triệt tiêu sai số tích lũy đơn hướng (Systemic Bias) khi xử lý hàng triệu phép toán. |
| **Nhóm 3** | **Negative & Zero Values** (Số không, Số âm & Thấu chi) | - Giao dịch với số tiền bằng không (`0.00`): Bắt buộc từ chối, ném ngoại lệ miền giá trị hợp lệ.<br>- Giao dịch số tiền âm (`-50,000`): Bắt buộc từ chối; nạp/rút luôn nhận số dương tuyệt đối.<br>- Rút vượt quá số dư (Overdraft): Ném `InsufficientFundsException` trừ khi ví có hợp đồng thấu chi được cấu hình rõ ràng. | - Rule 04 Section 1 (Financial Arithmetic & Type Safety).<br>- Bảo toàn bất biến tài chính: Tài sản không tự biến mất hoặc phát sinh giá trị ảo. |
| **Nhóm 4** | **Temporal Invariants** (Bất biến thời gian & Lịch pháp) | - Năm nhuận: Tính lãi suất chính xác ngày 29/02 so với năm thường (366 ngày vs. 365 ngày).<br>- Biên ngày cuối tháng: Giao dịch định kỳ vào các ngày 28, 29, 30, 31.<br>- Đảo ngược dòng thời gian: Giao dịch có thời điểm trong tương lai bất hợp lệ, hoặc ngày kết thúc kỳ tính lãi trước ngày bắt đầu.<br>- Cơ chế tính lãi chuẩn: Áp dụng công thức số ngày thực tế theo Thông tư 14/2017/TT-NHNN (SBV). | - Thông tư số 14/2017/TT-NHNN của Ngân hàng Nhà nước Việt Nam về phương pháp tính lãi.<br>- Ngăn chặn sai lệch dòng tiền tại các điểm nút lịch pháp thiên văn. |
| **Nhóm 5** | **State & Robustness** (Vòng đời trạng thái & Tính bền bỉ) | - Ví bị khóa/đóng (Frozen/Closed): Mọi giao dịch phát sinh trên tài khoản bị khóa phải thất bại ngay từ tiền điều kiện.<br>- Dữ liệu rác/null: Tham số đầu vào null, chuỗi mô tả rỗng, UUID sai định dạng.<br>- Trùng lặp giao dịch (Idempotency): Gửi lại cùng một mã giao dịch (Transaction ID) không được phép ghi nhận trừ tiền hai lần. | - Thiết kế hướng phòng thủ (Defensive Design) & Bloch *Effective Java* (Item 49).<br>- Đảm bảo tính toàn vẹn trạng thái hệ thống khi có lỗi mạng hoặc người dùng bấm đúp. |

## 5. Dual-Verification Gate

Không có bất kỳ Micro-Unit nào được phép công bố hoàn tất (`DONE`) nếu chưa vượt qua Cổng kiểm chứng kép với đầy đủ bằng chứng định lượng (tuân thủ Rule 00 [R3] "Evidence Before Assertion").

### 5.1. Verification Gate 1: Automated Test Execution Log

Agent phải trực tiếp thực thi lệnh kiểm thử trên terminal và ghi nhận đầy đủ output log thực tế:

```powershell
mvn test -Dtest=<TargetUnitTestClass>
```

- **Tiêu chuẩn vượt qua (Pass Criteria):**
  - Trạng thái build: `BUILD SUCCESS`.
  - Kết quả kiểm thử: `Failures: 0, Errors: 0, Skipped: 0`.
  - Nghiêm cấm hành vi tuyên bố mã nguồn "đã chạy ổn định", "đã pass toàn bộ test" mà không đưa ra log thực thi từ công cụ build hệ thống.

### 5.2. Verification Gate 2: Bidirectional Traceability & Design Alignment

Đối soát toàn vẹn 100% giữa mã nguồn vừa viết với các tài nguyên đặc tả thiết kế thượng nguồn:

1. **Đối soát Class Diagram (OOD):**
   - Tên lớp, tên thuộc tính, phạm vi truy cập (`public`, `private`, `protected`).
   - Mối quan hệ giữa các lớp (Association, Aggregation, Composition, Inheritance, Realization).
   - Kiểu trả về và danh sách tham số của các phương thức công khai.
2. **Đối soát Yêu cầu nghiệp vụ (SRS & Use Cases):**
   - Đảm bảo mã nguồn đáp ứng chính xác Pre-conditions, Main Success Scenario, và Exception Flows đã định nghĩa trong tài liệu yêu cầu.
3. **Kích hoạt quy chế Đồng bộ hai chiều (Rule 00 [R7]):**
   - Nếu trong quá trình viết mã phát hiện thiết kế UML ban đầu thiếu sót hoặc có khiếm khuyết nghiệp vụ, Agent **không được phép** âm thầm thay đổi mã lệch pha với UML.
   - Bắt buộc phải dừng lại, báo cáo mâu thuẫn, cập nhật tài liệu UML/SRS (Backward Impact) trước khi tiếp tục hoàn thiện mã nguồn.

## 6. Prohibited Anti-Patterns & Enforcement Matrix

Mọi hành vi vi phạm các điều khoản dưới đây đều bị coi là phá vỡ kỷ luật phát triển phần mềm chuẩn mực:

| Vi phạm | Mô Tả Hành Vi Sai Phạm | Biện Pháp Cưỡng Chế / Khắc Phục |
| :--- | :--- | :--- |
| **Big-Bang Dump** | Sinh mã hàng loạt nhiều lớp, toàn bộ package hoặc toàn bộ chức năng trong một lần trả lời duy nhất. | Hủy bỏ mã nguồn sinh thừa; yêu cầu quay lại từ Micro-Unit đầu tiên theo trật tự Inside-Out. |
| **Silent Guesswork** | Tự suy đoán công thức tính lãi, tự đặt quy tắc làm tròn hoặc tự biên chế logic nghiệp vụ khi tài liệu chưa ghi rõ. | Kích hoạt ngay Rule 00 [R2]; lập bảng so sánh giải pháp để người dùng quyết định. |
| **Trivial Testing** | Chỉ viết test cho getter/setter vô bổ, né tránh kiểm thử biên số học (`BigDecimal`), số âm, số không hoặc lịch pháp. | Từ chối nghiệm thu; bắt buộc bổ sung đủ 5 nhóm kiểm thử theo Ma trận kiểm thử biên tài chính. |
| **Unverified Delivery** | Bàn giao mã nguồn mà không cung cấp bằng chứng chạy kiểm thử thực tế (`mvn test`) và không đối soát với thiết kế UML/SRS. | Đánh dấu nhiệm vụ CHƯA HOÀN TẤT; yêu cầu thực thi kiểm thử và bổ sung bằng chứng theo Rule 00 [R3]. |
| **Unverified Assertion** | Khẳng định mã nguồn không có lỗi nhưng không chạy lệnh `mvn test` để lấy log thực tế. | Vi phạm trực tiếp Rule 00 [R3]; buộc phải thực thi lệnh và đính kèm log đầu ra vào báo cáo. |
