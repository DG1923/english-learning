# 00 · Operating contract — hệ thống ra quyết định

## Mục tiêu và vai trò

Bộ instruction đóng vai trò *policy + playbook*; pstack cung cấp phase workflow và automation; Superpowers giữ discipline tại bước code. Đây **không phải** hai bộ plan song song. Pstack là control plane, Superpowers là kỹ thuật làm việc bên trong agent được giao.

Các artifact pstack đã định nghĩa (`PRODUCT.md`, `ROADMAP.md`, `specs/NN-*.md`, `STATE.md`, `CLAUDE.md`) là canonical. `docs/acceptance`, `docs/research`, `docs/tasks` là **phụ lục có refs**, không phải nguồn định nghĩa yêu cầu thứ hai. Code và tests có thể bị sai so với yêu cầu; đừng lấy behavior hiện tại làm tiêu chí sản phẩm nếu nó xung đột với spec.

## Chuyển trạng thái

`IDEA -> SPEC_DRAFT -> SPEC_APPROVED -> RESEARCHED -> READY -> IN_PROGRESS -> VERIFYING -> VERIFIED -> PR_READY -> MERGED -> RELEASED`.

- `SPEC_APPROVED`: owner đã duyệt AC/NFR và phạm vi mock/real.
- `RESEARCHED`: có audit reusable solutions, hoặc lý do chính đáng không dùng.
- `READY`: ticket DAG hợp lệ, dependencies và baseline rõ.
- `VERIFYING`: code có thể hoàn thành nhưng evidence chưa được độc lập xác nhận.
- `VERIFIED`: tất cả mandatory gates + acceptance + reviews đã đạt **trên đúng SHA**.
- `PR_READY`: đóng gói PR/evidence. Không tự động có nghĩa merge/deploy.
- `BLOCKED`: contract ambiguous, tests thiếu/không thể chạy, skip fail, gate fail vượt retry, hoặc cần approval/hardware.

Mọi thay đổi code sau VERIFIED sẽ làm mất hiệu lực của chứng minh trước đó cho tới khi re-run. Phần trăm checklist không thay thế proof.

## Tách role

| Role | Quyền |
| --- | --- |
| Owner/Product | Approve/revise spec, thresholds, deployment |
| pstack conductor | Schedule phases, fresh-context builders, maintain ROADMAP/STATE; không self-approve |
| Spec / Research agent | Requirements, scenario contract, reuse evidence; không khóa acceptance khi chưa approval |
| Builder (Superpowers) | RED-GREEN-REFACTOR, implementation, local tests; không bypass acceptance |
| Independent reviewer | Verify built-vs-specced, security/parsimony; không coi self-report là bằng chứng |
| CI/acceptance runner | Actual commands, timestamps, environment, SHA, pass/fail logs |

## Contract mutation

Được thay đổi: code, focused dev tests, docs cho behavior đã approved, research notes/ADRs qua quy trình.

Cần owner approval riêng: product AC, scenario expected behavior, numeric performance budget, skip/xfail của mandatory tests, supported browser/device, scope/out-of-scope, CI policy. Khi need change: tạo Change Request với old/new/reason/impact; giữ baseline lịch sử để audit; không sửa lén.

## Few-shot

**Input:** "Voice tutor mất mic khi chuyển tab. Tôi chỉ cần tiếp tục hội thoại." 

**Correct:** đọc current spec (tab switch phải survive), ghi scenario FAIL/RED, truy tìm event handler, không thêm tính năng mới hoặc kết thúc session ở `visibilitychange`; trả ticket với AC/scenario và evidence mục tiêu.

**Incorrect:** tự đổi spec thành "tab switch ends session" vì code hiện tại đã như vậy; test được cập nhật để pass.
