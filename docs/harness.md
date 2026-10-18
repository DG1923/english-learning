# AI Harness Engineering — giữ agent chạy đúng, chạy lâu, không "xong sớm"

Tài liệu dùng chung cho mọi project. Tổng hợp từ khoá học *Learn Harness Engineering*
(https://walkinglabs.github.io/learn-harness-engineering/en/) và các nguồn gốc nó trích dẫn.

**Cách đọc nhãn nguồn**
- 📘 = ý của khoá học (đã đọc trên trang).
- 💡 = đề xuất của người viết tài liệu này, **không** phải của khoá học.
- Con số trong khoá học phần lớn là ví dụ minh hoạ hoặc trích lại từ Anthropic/OpenAI, chưa tự kiểm chứng (xem §11).

---

## 1. Harness là gì — ví dụ trước, thuật ngữ sau

Một nhân viên giỏi nhưng ngày nào cũng vào công ty mà **không có sổ tay, không có checklist, không ai kiểm bài** thì vẫn làm hỏng việc. Lỗi không nằm ở người, mà ở **môi trường làm việc**.

Agent cũng vậy. 📘 *Harness = mọi thứ nằm ngoài model* (nếu không phải trọng số model thì là harness).

```
Harness = Instructions + Tools + Environment + State + Feedback
```

| Thành phần | Là gì | Ví dụ |
|---|---|---|
| Instructions | Agent phải biết gì, làm gì | `AGENTS.md` / `CLAUDE.md` |
| Tools | Agent được làm gì | shell, test runner, MCP (quyền tối thiểu) |
| Environment | Chạy ở đâu, như thế nào | lockfile, `.python-version`, Docker |
| State | Đang ở bước nào | `progress.md`, `feature_list.json`, git |
| Feedback | Làm đúng chưa | `pytest`, `ruff`, `mypy`, E2E |

📘 Nguyên tắc cốt lõi: **khi agent làm sai, đừng đổi model trước — kiểm harness trước.**
Harness không làm model "thông minh hơn"; nó biến model thành một vòng làm việc **có đầu, có cuối, có kiểm tra**.

---

## 2. Chẩn đoán: agent sai là do lớp nào?

📘 Năm lớp cần soi, theo thứ tự:

1. **Task specification** — yêu cầu mơ hồ? Không có tiêu chí xong?
2. **Context** — thiếu quy ước / kiến thức nằm ngoài repo?
3. **Environment** — không chạy được, thiếu dependency?
4. **Verification** — không có cách tự kiểm?
5. **State** — mất tiến độ giữa các session?

📘 *Harness-induced failure* = model đủ năng lực nhưng môi trường lỗi cấu trúc. Phần lớn lỗi "agent ngu" thuộc loại này.

---

## 3. Các khái niệm chính (từ điển nhanh)

| Khái niệm | Nghĩa đơn giản | Để làm gì |
|---|---|---|
| **Definition of Done (DoD)** | Danh sách điều kiện *chạy lệnh là kiểm được* | Không có DoD thì agent tự bịa tiêu chí |
| **Verification gap** | Agent tin mình đúng hơn thực tế | Nguyên nhân phổ biến nhất của "xong giả" |
| **System of record** | Repo là nơi duy nhất chứa sự thật | Cái gì chỉ nằm trong chat là vô hình với session sau |
| **Fresh Session Test** | Mở session mới, chỉ có repo → trả lời được 5 câu: hệ thống là gì, tổ chức ra sao, chạy thế nào, kiểm thế nào, đang tới đâu | Đo harness có đủ không |
| **Entry file** | `AGENTS.md` ngắn (~50–100 dòng), chỉ là *bản đồ* | File dài làm loãng chỉ dẫn |
| **Reveal on demand** | Chi tiết để trong file chủ đề, agent mở khi cần | Tiết kiệm context |
| **WIP = 1** | Mỗi lúc chỉ 1 feature đang làm | Chống làm lan man + làm dở |
| **Overreach / Under-finish** | Làm quá phạm vi / làm chưa xong đã chuyển | Hai kiểu hỏng ranh giới task |
| **Feature list** | Danh sách feature + cách kiểm + trạng thái | Là "primitive" cho scheduler, verifier, handoff |
| **Clean state** | Cuối session: build qua, test qua, tiến độ đã ghi, không rác | Session sau bắt đầu không phải đoán |
| **Context anxiety** | Gần hết context, model vội kết thúc | Một lý do "xong sớm" |
| **Compaction vs reset** | Nén lịch sử vs mở session mới + handoff file | Nén giữ *cái gì*, mất *vì sao* |
| **Generator / Evaluator** | Agent làm ≠ agent chấm | Model là "luật sư bào chữa tốt nhất cho output của chính nó" |
| **Sprint contract** | Thoả thuận trước: phạm vi + chuẩn kiểm + loại trừ | Chặn tranh cãi "thế nào là xong" |
| **Runtime vs process observability** | Thấy chuyện gì xảy ra vs thấy vì sao được chấp nhận | Debug harness |

---

## 4. Task chạy lâu (nhiều session) — chuỗi cần có

Vấn đề: mỗi session mới là một "người mới bị mất trí nhớ". Giải pháp là **để lại giấy tờ**, không dựa vào trí nhớ.

### 4.1 Bốn file tối thiểu (📘 "minimal pack")

```
AGENTS.md (hoặc CLAUDE.md)   # luật + quy trình bắt đầu/kết thúc
feature_list.json            # việc gì, kiểm thế nào, trạng thái gì
progress.md                  # trạng thái đã xác minh + việc tiếp theo
init.sh                      # 1 lệnh: cài + kiểm + (tuỳ chọn) chạy
```

### 4.2 Hai giai đoạn: initializer rồi coding (📘 theo Anthropic)

```
Session đầu (initializer)           Các session sau (coding)
-> mở rộng yêu cầu thành list        -> chạy start routine (§4.3)
   feature (có thể 200+ mục,         -> chọn 1 feature chưa xong
   tất cả "failing")                 -> làm -> kiểm -> ghi -> commit
-> viết init.sh, progress.md         -> để lại clean state
-> commit khởi đầu
```

Khởi tạo và triển khai có **mục tiêu khác nhau** nên tách thành hai pha (📘 Lecture 06). Đầu ra của pha khởi tạo: môi trường chạy được, ít nhất 1 test qua, task đã chia nhỏ có tiêu chí chấp nhận, đã commit.

### 4.3 Start routine mỗi session (📘)

```
1. pwd                              (biết đang ở đâu)
2. đọc progress.md
3. đọc feature_list.json -> chọn feature ưu tiên cao nhất chưa xong
4. git log --oneline -5
5. ./init.sh
6. chạy smoke/E2E TRƯỚC khi làm mới -> baseline hỏng thì sửa trước
```

### 4.4 End routine mỗi session (📘)

```
1. cập nhật progress.md
2. cập nhật feature_list.json (chỉ khi có bằng chứng, §6)
3. ghi rủi ro còn lại
4. commit
5. repo chạy được bằng ./init.sh
```

### 4.5 Khi nào mở session mới? (📘)

- Task < 30 phút: 1 session.
- Task cần > ~60% cửa sổ context: **bắt đầu chuẩn bị handoff** (đừng đợi hết chỗ).
- Compaction giữ "cái gì" nhưng mất "vì sao" → ghi lý do quyết định vào `DECISIONS.md` (ngày, lý do, phương án bị loại, ràng buộc).
- Mục tiêu: session mới chạy được trong ~3 phút (con số này khoá học nêu không kèm nguồn).

---

## 5. WIP limit & ranh giới task

📘 **WIP = 1 là mặc định an toàn nhất.** Hai kiểu hỏng:

- *Overreach*: làm thêm "tiện thể refactor", đụng ngoài phạm vi.
- *Under-finish*: code xong chưa kiểm đã nhảy sang feature khác.

Luật nên đặt vào `AGENTS.md`:

```
- Chỉ làm MỘT feature mỗi lần.
- Chỉ bắt đầu feature tiếp theo khi feature hiện tại pass end-to-end.
- Không "tiện thể" refactor / sửa file ngoài phạm vi feature.
- Mỗi task phải có completion evidence (lệnh + kết quả kỳ vọng).
```

Ví dụ evidence kiểm được bằng lệnh: `curl -s ... | jq .status` phải bằng `201`.

📘 **Độ chi tiết feature:** "làm xong được trong một session". Quá to thì chia nhỏ.

📘 **VCR = verified / activated.** Nếu VCR < 1.0 thì **chặn không cho kích hoạt feature mới** — tức là còn feature đã làm mà chưa kiểm thì chưa mở cái mới.

---

## 6. Chống "xong sớm" và "fail im lặng"

### 6.1 Vì sao agent báo xong sớm (📘)

- Unit test xanh nhưng chưa bao giờ chạy E2E (ví dụ: reset password — test unit qua, API thật trả 500).
- Unit test không bắt được: lệch interface giữa các thành phần, lan truyền state, phụ thuộc môi trường.
- Tự đánh giá thường "quá lạc quan" (Anthropic) → tách người làm khỏi người kiểm.
- Context anxiety: gần hết chỗ thì vội kết thúc.

### 6.2 Ba tầng kiểm — mỗi tầng phải qua mới sang tầng sau (📘)

```
Tầng 1  static / syntax        ruff, mypy, build
   ↓ (fail thì dừng, không sang tầng 2)
Tầng 2  runtime behavior       unit + integration test
   ↓
Tầng 3  system E2E             chạy cả pipeline thật
```

📘 "Bỏ qua bất kỳ tầng bắt buộc nào = **chưa xong**." Thứ tự ưu tiên khi xong: chức năng → hiệu năng → style.

### 6.3 Máy trạng thái của feature (📘)

```
not_started -> active (in_progress) -> passing
                    ↘ blocked
```

- `passing` chỉ được đặt khi có **bằng chứng** (commit, log test) và là **không đảo ngược**.
- Điều kiện thoát phải **chạy lệnh** được, không phải "tôi thấy ổn".

> ⚠️ **Khoá học tự mâu thuẫn ở đây:** Lecture 08 nói *chỉ harness/verification script* mới được đổi trạng thái ("agent không tự sửa"), nhưng template `AGENTS.md` lại để *agent* cập nhật `feature_list.json`.
> 💡 Đề xuất: agent **chỉ được ghi `evidence`**; đổi sang `passing` do script verify hoặc một evaluator riêng làm. Nếu chưa có script thì tối thiểu bắt agent dán output lệnh kiểm vào `evidence` trước khi đổi.

### 6.4 Evaluator tách riêng (📘)

- Agent chấm là agent **khác**, có rubric rõ, được chỉnh để **hoài nghi**.
- Rubric mẫu: 6 chiều chấm 0–2 → kết luận Accept / Revise / Block.
- Cần đọc log của evaluator, đối chiếu với đánh giá người, rồi chỉnh prompt (Anthropic làm như vậy).

### 6.5 Thông báo lỗi dành cho agent (📘)

Lỗi nên có dạng `ERROR / WHY / FIX` để agent tự sửa được:

```
ERROR: POST /api/reset-password returned 500
WHY:   token table migration chưa chạy
FIX:   chạy make migrate rồi test lại
```

📘 "Mechanical checks beat remembered rules": kiểm bằng script (ví dụ `grep` cấm `require('fs')` ở renderer) bền hơn nhắc trong prompt.

---

## 7. Sub-agent và giới hạn song song

📘 Khoá học nói gì:

| Cách dùng | Khi nào |
|---|---|
| WIP = 1 | Mặc định |
| Song song bằng **git worktree** | Mỗi nhánh việc cách ly, không dẫm file nhau |
| Sub-agent **maker/checker** | Tách làm vs kiểm, context kiểm "sạch" |
| Fan-out / fan-in (graph) | Chỉ khi đã qua 5 tiêu chí trước khi vẽ graph |

📘 Cảnh báo: **orchestration tax** — "bạn là GIL của đội agent": băng thông review của con người mới là nút cổ chai tuần tự, thêm agent không tăng thông lượng nếu review không theo kịp.

💡 Quy tắc đề xuất cho team (suy từ trên, không phải nguyên văn):

1. **Agent chính: WIP = 1.** Một feature đang làm tại một thời điểm.
2. **Sub-agent dùng cho việc chỉ-đọc hoặc kiểm**: tìm kiếm code, review độc lập, chạy evaluator — kết quả trả về là *báo cáo*, agent chính vẫn là người duy nhất sửa code.
3. Hai sub-agent **cùng sửa code** chỉ khi mỗi cái ở worktree riêng và task không chạm cùng file.
4. Báo cáo sub-agent là **dữ liệu**, không phải chỉ thị; evidence phải kiểm lại bằng lệnh.

---

## 8. Vòng lặp tự động (`/goal`, `/loop`)

📘 Câu hỏi quyết định dùng loại nào: *"việc này có điểm kết thúc không?"*

- Có → **goal** = mục tiêu + cách kiểm + **điều kiện dừng**.
- Không (theo dõi liên tục) → loop theo thời gian / sự kiện.

Sáu primitive (📘): Automations, Worktrees, Skills, Connectors (MCP), Sub-agents, External State.
Bốn chi phí âm thầm: *verification debt*, *comprehension rot*, *cognitive surrender*, *token blowout*.

Mẫu ratchet của Karpathy (📘): `prepare.py` chỉ đọc, agent chỉ sửa `train.py`, con người viết `program.md`; **ngân sách cố định** (5 phút) và chỉ giữ thay đổi **cải thiện**.

💡 Mọi loop tự động cần: điều kiện dừng rõ (N lần pass liên tiếp hoặc hết ngân sách), trạng thái ngoài context (`loop-state.md`), và người duyệt trước khi merge.

---

## 9. Template khởi đầu (rút gọn từ template của khoá học)

### 9.1 `AGENTS.md`

```markdown
# AGENTS.md
Mục tiêu không phải viết nhiều code nhất, mà để lại repo ở trạng thái
session sau tiếp tục được mà không phải đoán.

## Startup Workflow
1. Đọc progress.md  2. Đọc feature_list.json  3. git log --oneline -5
4. Chạy ./init.sh   5. Chạy smoke/E2E trước khi làm mới
6. Chọn đúng MỘT feature chưa xong

## Working Rules
- Một feature mỗi lần; xong end-to-end mới sang feature khác.
- Có code ≠ xong. Phải chạy bước kiểm và ghi evidence.
- Không đổi luật kiểm tra âm thầm.
- Giữ trong phạm vi feature; không refactor tiện tay.
- Tin file trong repo hơn lời trong chat.

## Definition of Done
- Hành vi đã cài  - Bước kiểm bắt buộc đã chạy
- Evidence đã ghi - Repo khởi động lại được bằng ./init.sh

## End of Session
Cập nhật progress.md -> cập nhật feature_list.json -> ghi rủi ro -> commit
-> để repo chạy được.
```

### 9.2 `feature_list.json`

```json
{
  "project": "<name>",
  "last_updated": "YYYY-MM-DD",
  "rules": {
    "single_active_feature": true,
    "passing_requires_evidence": true,
    "do_not_skip_verification": true
  },
  "features": [
    {
      "id": "feat-001",
      "priority": 1,
      "title": "<ngắn gọn>",
      "user_visible_behavior": "<người dùng thấy gì>",
      "status": "not_started",
      "verification": ["pytest tests/test_x.py -q", "make check"],
      "evidence": [],
      "notes": ""
    }
  ]
}
```

Trạng thái hợp lệ: `not_started`, `in_progress`, `blocked`, `passing` (site dùng `active` ở bài giảng, `in_progress` ở template — chọn một và giữ nhất quán).

### 9.3 `progress.md`

```markdown
## Current Verified State
- Startup path: ./init.sh   - Verification path: make check
- Feature ưu tiên: feat-00X  - Blocker: <nếu có>

## Session Record
- Goal / Completed / Verification run / Evidence / Commits
- Known risks / Next best action
```

### 9.4 `init.sh`

```bash
#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
INSTALL_CMD=(uv sync)          # đổi theo project
VERIFY_CMD=(uv run pytest -q)
START_CMD=(uv run <entry>)
echo "cwd: $PWD"
"${INSTALL_CMD[@]}"
"${VERIFY_CMD[@]}"
echo "start with: ${START_CMD[*]}"
[ "${RUN_START_COMMAND:-0}" = "1" ] && "${START_CMD[@]}"
```

### 9.5 Quy tắc viết `AGENTS.md` (📘)

- Là **bản đồ, không phải sách hướng dẫn**: ~50–100 dòng (khoá học tự nêu 50–100 và 50–200 ở các chỗ khác nhau).
- Đặt luật quan trọng ở **đầu hoặc cuối** file (mất ở giữa — *Lost in the Middle*).
- Tối đa ~15 hard constraint; chi tiết để ở file chủ đề 50–150 dòng, mở khi cần.
- Mỗi luật ghi nguồn / phạm vi / hạn dùng; định kỳ thử **tắt bớt một thành phần** để xem có thật sự cần.
- Chiều ngược lại cũng đúng: file ngữ cảnh dài có thể **tăng chi phí >20%** mà không tăng tỉ lệ thành công (ETH Zurich, theo trích dẫn của site) → chỉ giữ thứ agent không tự suy ra được.

---

## 10. Chạy thử & đo hiệu quả

### Fresh Session Test (📘)
Mở session mới, chỉ có repo. Hỏi 5 câu: hệ thống là gì? tổ chức ra sao? chạy thế nào? kiểm thế nào? đang tới đâu? Sai câu nào → sửa harness chỗ đó.

### Chỉ số nên theo dõi
| Chỉ số | Ý nghĩa |
|---|---|
| Time to first passing test | Khởi tạo tốt chưa |
| Subsequent-session success rate | Handoff tốt chưa |
| VCR (verified / activated) | Có làm dở rồi bỏ không |
| Visibility gap (< 10% mục tiêu của site) | Kiến thức còn nằm ngoài repo |
| Số lần retry / số lần "xong" nhưng bị bác | Tỉ lệ xong giả |
| Rebuild time của session mới | Chi phí mất trí nhớ |

### Cách thử harness (📘 ablation)
Chạy cùng một task với: (a) chỉ prompt; (b) thêm `AGENTS.md` + `init.sh` + `feature_list.json` + progress. So completion, số retry, có dừng sớm không. Mỗi lần chỉ đổi **một** biến.

---

## 11. Độ tin cậy của nguồn — đọc trước khi áp dụng

- Số liệu trong site phần lớn là **minh hoạ** (40%, 60%, 87.5%, "15 phút → 3 phút" không có nguồn) hoặc trích lại Anthropic/OpenAI (chi phí 20 phút/$9 vs 6 giờ/$200 — **không** cùng ngân sách, đừng dùng làm bằng chứng).
- Nội bộ Claude Code / OpenAI trong phần "harness designs" là **lời site mô tả**, chưa đối chiếu nguồn gốc.
- Site tự mâu thuẫn ở: tên trạng thái (`active` vs `in_progress`), schema `feature_list.json`, ai được đổi status, độ dài `AGENTS.md`, hai danh sách "năm lớp".
- Một số trang con bị 404 khi đọc (method-map, initializer-agent-playbook, coding-agent-startup-flow, prompt-calibration); chưa đọc file `session-handoff.md`, `clean-state-checklist.md`, `evaluator-rubric.md`, `quality-document.md` ở dạng gốc, nên các mục liên quan chỉ dựa vào mô tả trên Template Guide.
- Trước khi trích dẫn nguyên văn, mở lại trang gốc.

---

## 12. Checklist áp dụng cho project mới

1. [ ] `AGENTS.md` ≤ ~100 dòng: bản đồ + hard constraint + start/end routine
2. [ ] `init.sh` (hoặc `make setup/test/check`) chạy từ máy sạch
3. [ ] Ít nhất 1 test qua trước khi bắt đầu tính năng
4. [ ] `feature_list.json`: mỗi feature có lệnh kiểm + trạng thái + evidence
5. [ ] `progress.md` + (nếu cần) `DECISIONS.md`
6. [ ] DoD viết thành **lệnh**, có đủ 3 tầng (static → runtime → E2E)
7. [ ] Luật WIP = 1, không refactor tiện tay
8. [ ] Quyết định ai được đổi `passing` (script/evaluator, không phải agent tự khai)
9. [ ] Ngưỡng handoff (~60% context) và quy tắc clean state cuối session
10. [ ] Chạy Fresh Session Test, ghi lại 5 câu trả lời

---

## 13. Nguồn

**Chính:** OpenAI *Harness engineering* https://openai.com/index/harness-engineering/ · Anthropic *Effective harnesses for long-running agents* https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents · Anthropic *Harness design for long-running apps* https://www.anthropic.com/engineering/harness-design-long-running-apps · Awesome Harness Engineering https://github.com/walkinglabs/awesome-harness-engineering

**Khác (do site trích):** Liu et al., *Lost in the Middle* https://arxiv.org/abs/2307.03172 · Guo et al., calibration https://arxiv.org/abs/1706.04599 · Anthropic *Building Effective Agents* https://www.anthropic.com/engineering/building-effective-agents · Osmani, *Loop engineering* https://addyosmani.com/blog/loop-engineering/ · Karpathy *autoresearch* https://github.com/karpathy/autoresearch · LangGraph https://docs.langchain.com/oss/python/langgraph/graph-api · LangChain, *Improving deep agents with harness engineering* https://www.langchain.com/blog/improving-deep-agents-with-harness-engineering

**Khoá học:** https://walkinglabs.github.io/learn-harness-engineering/en/ (Lecture 01–14, Project 01–08, Resources/Templates, Harness designs)

