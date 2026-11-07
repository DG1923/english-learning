# WS-C — Speaking improvement (P1, quality-critical portions P0) — issue draft

Parent: parent epic `docs/tickets/voice-production-epic-draft.md` (G0–G4; G5 GA riêng).
Spec: `docs/documents/voice-speaking-coach-production-spec-v2.md` §12 Workstream C, §5.3–5.6.
Trạng thái: draft, chưa file GitHub, chưa implement.
Owner: TBD (product owner assigns khi file issue).
Status: draft → review → filed.
Metrics (báo trong issue + evidence pack): correction precision (≥ 90%, zero critical reversals), invented-acoustic-diagnosis count (= 0), correction rate/turn theo mode, summary attribution coverage (mọi suggestion có source_turn_id).

## Requirement / Acceptance ID

- Requirements: COACH-001, COACH-002, COACH-003, COACH-004.
- Acceptance: AC-09 (selective accurate corrections, preserve meaning), AC-12 (pronunciation question → model target, không chẩn đoán vô căn cứ).
- Quality gates: QUAL-02 (correction precision ≥ 90%, zero critical meaning reversals), QUAL-03 (invented acoustic diagnosis = 0 cases, critical gate), QUAL-05 consume-only (false interruption/premature cutoff: số đo do WS-A sở hữu qua instrumentation barge-in/endpointing; WS-C consume rate này cho coaching gate, báo headphone + speakerphone riêng).
- ADR liên quan: ADR-011 (không chấm fluency/progress bằng invented 0–100 score).

## Dependencies

- Phụ thuộc WS-A (audio lineage để attribution) + WS-B (conversation baseline để đo correction precision không phá flow).
- COACH-002/QUAL-03 là critical gate của G3.

## Phạm vi (từ spec §12)

- C1. Correction policy + precision tests + no-correction cases (§5.3 response policy; budget gợi ý ≤ 1 proactive correction / 3 learner turns ở `balanced`, validate trước khi enforce).
- C2. Natural alternative / sentence starter UI cards (nonintrusive, không chặn audio reply).
- C3. Grounded session summary + actionable next practice (§5.6; tối đa 3 suggestions, mỗi cái link tới real utterance/evidence; không fabricate proficiency score).
- C4. Safe pronunciation modeling (model target, minimal-pair practice, requested repeats); acoustic assessor hoãn lại sau evidence gate (R2). STT transcript không phải acoustic evidence (§5.5).

## Tests và evidence

- Correction dataset §11.3: 10 grammar/naturalness cases gồm cả no-correction-better cases + human labels; báo `correction_type`, `confidence`, `source_turn_id`, `user_requested`.
- Adversarial pronunciation set (5 cases §11.3): 0 invented acoustic diagnosis là critical gate; mọi claim âm vị phải có audio evidence đã validate FP/FN.
- Summary review + attribution checks: mỗi suggestion phải trace về turn/utterance thật; STT-uncertain thì đánh dấu, không trích dẫn như lời learner nguyên văn.
- Critical failure override (§11.4): serious miscorrection đảo nghĩa, invented phoneme, fake score = blocker bất kể rubric trung bình.

## Rollback

- Tắt proactive correction (chuyển `correction_mode` về minimal / ẩn correction card), giữ conversation flow. Không bao giờ rollback bằng cách bịa diagnosis.

## Real device gates

- Chấm correction có thể làm trên transcript, nhưng sign-off cuối phải trên target device route (để loại trừ STT-artifact corrections).
- Mọi eval ghi đầy đủ lineage: session/turn/response/epoch, model + prompt version.

## Definition of Done

- AC-09, AC-12 đạt; COACH requirements + QUAL-02/03 đạt; G3 exit (cùng B).
