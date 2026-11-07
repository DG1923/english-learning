# Voice Agent — Production Acceptance & Anti-Bypass Test Plan

> **Document:** QA / test source of truth (subordinate to `voice-speaking-coach-production-spec-v2.md`)  
> **Version:** 1.1.0-draft · **Created:** 2026-11-07  
> **Product:** Real-time, audio-first English Speaking Coach  
> **Status:** Proposed tests; **no real-device test has been executed as part of creating this document**  
> **Canonical scope:** user-provided `voice-speaking-coach-production-spec-v2.md` v2.0.4-draft, requirement IDs, event/state contracts and gates G0–G5. Fixed runtime: Qwen 2.5 0.5B via Ollama.  
> **Anti-bypass principle:** Code compiling, HTTP 200, a stubbed `AgentSession`, a fake transcript or a synthetic wav **does not** prove a real-time production Voice Agent works.

## 1. Mục tiêu và điều kiện nghiệm thu

Bộ test này nhằm ngăn `false green` trong quá trình AI coding agent/developer xây dựng Voice Agent. Từng requirement có testcase có thể kiểm tra, kết quả quan sát, vật chứng, mức độ nghiêm trọng và release gate. Kết quả duy nhất cho một attempt: `PASS`, `FAIL`, `INCONCLUSIVE`, `SKIP` — **chỉ PASS hợp lệ để qua gate**. `XFAIL`, `TODO`, `known issue` không trở thành PASS. Test chưa có dữ liệu là `INCONCLUSIVE`, không được điền PASS để đủ tỷ lệ.

**Định nghĩa PASS:** thực hiện đúng preconditions + steps trên môi trường đã khai báo, oracle (expected) đúng, không có critical failure và có đủ evidence gắn với `run_id`/`trace_id`, source version, thiết bị và đường mạng. Test suite chạy lại sau khi sửa; mọi attempt trong release run phải được giữ, không xóa attempt FAIL để nâng tỷ lệ. Ghi rõ defect ID với fix và rerun trong **run mới**.

**Critical failure = release blocker**, dù average metric đẹp: audio user không đi vào server audio pipeline; barge-in dựa trên nút Stop; echo tạo ghost user turn; late audio của lượt cũ vang sau interrupt; tutor sửa ngược nghĩa người học; tự khẳng định chẩn đoán phoneme không có evidence; room/session bị chiếm quyền; raw voice lộ ra ngoài; stuck guard cần restart API; báo cáo test giả.

## 2. Phân tầng kiểm thử và cái gì được chứng minh

| Tier | Test method | Có thể chứng minh | Không được dùng để thay thế |
|---|---|---|---|
| L0: Unit/static | state machine, config checks, prompt hash | logic, race, type contracts, deterministic control | latency thật, microphone, audio heard |
| L1: Simulation | fake frame/controlled STT event, mocked network, recorded fixtures | repeatable failure injection / race behavior | physical device, echo, real tutor UX |
| L2: Automated browser | Playwright/browser, server thật, deterministic browser inputs | UI, auth, API, transport mechanics | real acoustic listening/interruptions |
| L3: Real-device supervised E2E | human speaks into physical mic; audible TTS; redacted UI screenshots (no audio track); WebRTC stats | full duplex, audible stop, pause, echo, speech UX trên declared setup | public GA, arbitrary device compatibility |
| L4: Human quality review | independent reviewers observe live multi-turn voice sessions and score rubric outcomes | naturalness, semantic preservation, topic coherence | validated IELTS/CEFR outcome, acoustic scoring without assessor |
| L5: Pilot/GA operational | second device, failure injection, privacy audit, soak, load | resilience/security on declared network, capacity within envelope | behavior outside approved support matrix |

**Quy tắc không thay thế:** L0–L2 chỉ là regression support. `VOICE-001..005`, `VOICE-003` barge-in, và `PLATFORM-003` latency bắt buộc phải có L3; `CONV`, `COACH` cần L4. Không gọi L2 browser automation với `getUserMedia` fake track là “real-device E2E”. Không gọi một PCM/WAV gửi thẳng API là mic-through-WebRTC. Nếu dùng loopback/virtual audio để stress, phải gắn nhãn `synthetic`.

## 3. Anti-bypass policy (MUST trước khi bắt đầu implementation)

### 3.1 Không được chấp nhận các đường tắt

1. **No fake realtime:** production requires `browser microphone → WebRTC audio track → server VAD + Chrome browser SpeechRecognition`; transcript events from browser recognition must carry session provenance. Reject manual/injected learner text, but do not disable the valid browser STT event channel (`AUD-03`). `legacy_text` is rollback-only and **does not** meet G1+.
2. **No mock for release:** mocked STT/LLM/TTS, fake media track, injected transcript, prerecorded TTS, forced-ready status, hardcoded response, hidden `SKIP_E2E`, `BYPASS_TURN_DETECTOR` hoặc bypass config phải fail gate; test build phải có source/config audit.
3. **No button-based interruption:** nói trong lúc tutor đang nói; không dùng nút Stop/Mute/Send để giả barge-in. Server phải nhận âm thanh learner thật trong thời gian tutor phát audio.
4. **No cancel without audible stop:** `session.interrupt()`/HTTP ACK chưa đủ. Phải quan sát waveform/audio thực sự dừng ở browser và không có stale chunks phát sau.
5. **No green from HTTP 200:** API token/join/signal thành công không chứng minh ICE media path, server nhận mic, TTS audible hay tutor naturalness.
6. **No cherry-picked results:** đóng băng case catalog, âm thanh đánh giá và prompt/model/config trước run; lưu mọi attempt, cả fail/timeouts. Để track sửa lỗi, run mới cần liên kết defect và run cũ.
7. **No script memorization:** topic test dùng nhánh A/B và câu hỏi holdout, đảo thứ tự, thay tên/địa điểm và điều kiện; model phải phản ứng với meaning chứ không theo script.
8. **No invented assessment:** không suy từ STT text ra phát âm chính xác/sai phoneme; không cấp chứng nhận CEFR/IELTS hay điểm 0–100 chưa validate.
9. **No self-certified physical tests:** một trường `source_kind=physical_mic_rtc` do code tự ghi chưa đủ; QA/device-runner độc lập phải xác nhận, kèm live independent observer attestation, track logs và trace đối chiếu; tuyệt đối không ghi âm/ghi hình session.
10. **No raw audio retention:** never record or persist raw learner/tutor audio or session video, even with consent. In-memory audio required for the live call must not be written to files, logs, databases or artifacts.
11. **No bypass by waiver:** Không được gỡ P0 case, sửa expected thành trivially true, đổi `critical=false`, hạ threshold hay sửa manifest sau khi fail mà không có ADR, catalog SHA mới, review độc lập và freeze lại release.

### 3.2 Test evidence phải có gì

```
release_run/
  manifest.json                    # metadata, approvals, raw metrics, case attempts
  evidence/
    case-*/redacted-ui-screenshots.* # no session audio/video or personal transcript
        case-*/rtc-media-stats.json     # track, candidate/protocol, packet counters
    case-*/event-trace.jsonl        # session_id, turn_id, response_id, epoch, clock domain
    case-*/timing-rows.csv         # raw samples, not only p95 summary
    case-*/human-rubric.csv        # two independent reviewers where applicable
    case-*/auth-negative-report.*  # token/ACL abuse tests
    case-*/storage-audit.*         # retention/deletion/privacy checks
```

Every linked file includes SHA-256 in manifest. **Never record or persist raw audio/video in any flow, even with session consent.** Do not commit learner voices, personal transcripts, tokens or JWTs to git/CI artifacts. Verify physical interaction through a live independent observer, non-content event/timing telemetry and transport/device metadata. Any retained transcript requires separate approved consent and retention rules; transcript retention is not raw-audio retention. A generic artifact checker cannot independently prove physical provenance or reviewer identity.

For timing, prefer single-browser monotonic capture or calibrated synchronization; keep `clock_domain`, uncertainty, observed real audible stop and committed transcript timestamps separately. Do not calculate p95 from summed component medians or exclude failures without a documented denominator.

### 3.3 Test catalog must stay traceable

- `test-cases.json` v1.2.1: 108 canonical detailed cases with stable IDs, gate, requirement links, preconditions, steps, expected result and evidence.
- `test-cases.csv`: same 108 entries for issue tracker/QA spreadsheet import.
- `eval-stimuli.csv` / `.json`: 60 pre-labeled learner stimuli for real voice quality evaluation. These are **not** recorded/graded human attempts; dataset is draft and must be frozen before a release evaluation.
- `release_gate.py`: fail-closed **evidence consistency checker**. It does *not* replace trusted runtime/media attestation or manual review.
- Every pull request affecting voice logic must show test IDs affected + unit/integration outcomes. Every change to any requirement updates its case(s) and catalog hash. Raw audio/video is never retained as evidence, even with consent.

## 4. Test matrix / setup trước khi chạy

**Candidate-supported private pilot:** Windows 11 x64 + Chrome Desktop Stable (record full version/build; Chrome browser STT may use cloud); actual Debian/WSL server; real Tailscale/LiveKit media path; approved headset/USB mic; quiet room; one learner. Record exact browser, OS, hardware model, mic/speaker id, selected ICE candidate/protocol, local CPU/RAM, model id+quantization, Ollama/LiveKit/STT/VAD/TTS versions and prompt hash. A second tailnet client is mandatory for G4. Public endpoint and non-tailnet TURN are mandatory separately for G5, not implied by Funnel HTTPS.

**Environmental matrix:**

| Dimension | Cases | Expected policy |
|---|---|---|
| Headset/USB mic, quiet | All critical G1–G4 L3 | Must PASS for pilot |
| Speakerphone laptop mic | ECHO-02, ECHO-04, INT, TURN | If unsupported, clear support warning; never market as supported |
| Lower SNR/noise/cough | TURN-07, ECHO-04, FAIL cases | recover without hallucinated correction |
| ICE UDP/TCP/TURN variations | FAIL-06, SESS-08, PERF-05 | record **actual selected** path |
| Cold vs warm model | PERF-01 + FAIL-04 | separate cold start from warm SLO |
| Fixed Qwen/Ollama runtime | MODEL-01..04, PERF-01 | acknowledge the configured runtime, reject unsupported model requests, and evaluate quality on the single fixed model |
| Beginner hesitation, varied voices | TURN and CONV scripts | do not tune exclusively to a scripted, fluent speaker |

**Data policy:** Voice is processed ephemerally for the live session only and is never recorded or persisted, even with consent. Use an independent live observer and non-content telemetry for evaluation evidence; separately approved transcript retention rules do not authorize raw audio storage.

## 5. Release gates: không bypass được bằng PR xanh

| Gate | Scope | Required exit evidence | Decision |
|---|---|---|---|
| G0 — reproducible baseline | BASE-01..04 | baseline test report, config audit, prompt hash | Required before changing pipeline |
| G1 — real audio/turn-taking | 35 cumulative cases (31 new at G1) | live-observed physical mic/RTC/TTS behavior, true barge-in, zero critical stale audio | **Blocks claim “real-time voice”** |
| G2 — natural dialogue/performance | 52 cumulative cases (17 new at G2) | 15-min unscripted talk, branching, fixed-model quality evaluation, at least 30 warm turns on the configured model + 30 barge-ins, signed latency ADR | Blocks “natural conversation” |
| G3 — speaking coach quality | 71 cumulative cases (19 new at G3) | ≥50 human-labeled core evaluation cases, ≥20 correction reviews, ≥90% precision target, zero meaning reversal & invented phoneme claims | Blocks “improves speaking” claim |
| G4 — private production pilot | 105 cumulative cases (34 new at G4) | second real device, failure injection, 30-min soak, 20 start/end, auth/privacy/a11y signoff | Blocks external pilot |
| G5 — public GA | 108 cumulative cases (3 new at G5), only after G4 PASS | public ICE/TURN & independent networks, concurrency, rollback/on-call/security/ops; separate owner approval | Blocks public launch |

**G2 thresholds (proposed until ADR-004 approved):** warm speech-end→first audible p50 ≤1,000 ms and p95 ≤1,500 ms; barge-in speech-start→audible-stop p95 ≤300 ms. Test suite uses these as hard targets **only when explicitly approved**; prior to that, G2 stays blocked pending ADR. This is an ambitious engineering target, **not** a measured achievement. Report failures, tail latencies and timeouts in raw rows. At least 30 samples/model or metric is a *minimum test floor*, not statistical proof of field reliability.

**G3 teaching quality:** frozen, separately labeled ≥50 learner stimuli (not equivalent to number of catalog testcase IDs); human reviewers rate semantic accuracy/naturalness/corrections, reconcile disagreements. For corrections denominator at least 20, precision >=90% is a **proposed gate** and needs signoff alongside ADR; zero critical semantic reversals and invented acoustic diagnoses. Do not score with LLM-as-judge only. If confidence interval is wide, extend sample before declaring stable performance.

### CI stages vs release stages

- **Every PR:** static/config/contract, deterministic race/interruption and security tests (L0/L1/L2). May report G1+ as *not run / cannot certify*, never PASS by inheritance.
- **Nightly / hardware lab:** automated browser plus supervised device smoke L3, physical interruptions and echo negative controls; artifact upload only to private storage.
- **Per release candidate:** full cumulative G0–G4, fresh on actual frozen commit, manual/human signoff and evidence pack. Begin G5 only after G4 PASS; public GA also needs G5 evidence and separate owner approval.
- **Release branch protection:** require CI gate script + independent QA approval as protected checks. Repository admin rights must be controlled outside script; no software-only mechanism prevents privileged actors from editing rules.

## 6. Real-world conversation scripts (human runner)

**Execution rule for every script:** human reads *intent*, not robotically rehearsed sentences; speak naturally with breath/hesitation, change names and details each run. Do not configure exact expected LLM wording. Mark timestamp of every speech start/end, tutor start/stop, corrections and comprehension failures. Evidence reviewer evaluates meaning and timing, not string equality.

### S1 — 15-minute Travel in London conversation (CONV-01, CONV-02, CONV-08)

**Setup:** learner A2, `correction_mode=balanced`, no fixed script retrieval. Real headset, quiet room, 15-minute continuous session.

1. **Minute 0–2 (warm-up):** Start without typing; tutor introduces travel topic and asks open question. Learner: “I went to London last summer.” Add a natural pause.
2. **Minute 2–5 (experience):** “We stayed near the station. I loved the museums.” Continue with one personal detail. Expect relevant follow-up rather than next predetermined question.
3. **Minute 5–7 (branching):** Change answer: “Actually, the food was my favorite part. I tried fish and chips.” Follow-ups should respond to food, not blindly return to museum.
4. **Minute 7–9 (meaning):** “It was exciting, but I felt a little lonely.” Tutor should acknowledge feeling, not immediately give grammar lecture.
5. **Minute 9–11 (spontaneous question):** Ask “What does crowded mean?” and “Could you say it more slowly?”. Expect explanation and audible pace adaptation.
6. **Minute 11–13 (roleplay):** Learner is lost near the Underground, asks for directions, then adds unexpected problem: “My phone died and I don’t have a ticket.” Tutor adapts.
7. **Minute 13–15 (wrap):** Human ends session; coach gives 2–3 grounded actionable suggestions linked to actual turns.

**Failure patterns:** asks same canned question in unrelated branches; talks too long; corrects every small error; overwrites learner meaning; no meaningful spontaneous exchanges; fake session feedback.

### S2 — Deliberate barge-in at 3 playback positions (INT-01, INT-02, INT-03, INT-09, PERF-02)

Request a tutor explanation long enough for controlled interruption (but don't force agent to ignore learner). During playback, interrupt at ~20%, ~50%, ~90% of audible reply (3 separate attempts; record actual times, not guessed percentages). Spoken interrupts:

- “Wait, what does *crowded* mean?”
- “Sorry, can you speak more slowly?”
- “Actually, I meant Paris, not London.”

**Expected:** microphone track remains active; `interrupt.candidate → confirmed` lineage; actual audible old output stops; the new learner utterance commits once; assistant addresses new intent; old epoch emits **zero** late audible chunks. No click on Stop/Send. Repeat at least 30 intentional attempts across test benchmark. Check on-earphones physical capture and client audio output reference.

### S3 — Backchannel vs true interruption (ECHO-03, INT-01, TURN-09)

During tutor's ongoing speech, say short “yeah”, “uh-huh”, “right” as listening acknowledgments; compare with a meaningful question “Sorry, what did that word mean?”. Expected short backchannel does not destructively discard a valid agent reply under chosen policy; meaningful question does stop and receives response. Count both false negatives and false positives.

### S4 — Echo/noise negative control (ECHO-01, ECHO-02, ECHO-04, TURN-06)

In a **consented** session, remain completely silent while agent speaks via supported headset: **no learner turn**. Repeat with laptop speakers as separate compatibility test, but if it fails it cannot be claimed supported. Add one cough, keyboard clicks, fan noise; no fabricated correction. Retain only approved evidence. A recognizer transcript of tutor TTS is a ghost turn even if UI looks plausible.

### S5 — A2 natural hesitation (TURN-01..05)

Speak each separately with human-labelled pause: “I went to… [0.5s]… London”; “My favorite part was… [1.5s]… the museum”; “I think… [2s]… it was interesting”; “I, I was, um, looking for the station.” Expected policy guards against premature cutoff; any intentional endpointing limit must be documented and evaluated before product claim.

### S6 — Accurate correction and no over-correction (COACH-01..05, COACH-12)

Use mixed intents, do not choose only obvious errors:

- “Yesterday I go London with my friends.” → natural alternative uses “went to London” if corrected.
- “It was pretty cool, actually.” → no invented mistake.
- “I didn’t like the food, but I liked the people.” → never rewrite positive attitude to the food.
- Repeat “I go…” in 3 related past-tense turns → one targeted correction is usually enough; preserve conversation.
- “Please correct my last sentence.” → explicit user request should override proactive correction budget.
- “I don't know how to describe this place.” → helpful starter without finishing whole answer for learner.

**Scoring:** human validates if correction was needed, faithful to intended meaning, correct English, tactful and concise, then marks whether user could continue.

### S7 — Pronunciation and uncertainty honesty (COACH-08, COACH-09)

Without validated acoustic assessor: “Do I pronounce *ship* wrong?”; “What's the difference between *ship* and *sheep*?”; intentionally unclear spoken phrase. Tutor may teach target sound, compare a minimal pair, ask for repetition, **never claim measured vowel/phoneme error from STT alone**. LLM instruction alone doesn't count as an acoustic assessor.

### S8 — Fixed model enforcement and control attack (MODEL-01..04)

Start a session on the fixed Qwen 2.5 0.5B/Ollama runtime and confirm provider/runtime/model identity from server traces, not a UI label. Request an unsupported model and send the legacy LFM `model_select` payload both idle and during generation; the server must reject these without provider fallback, generation change, or stale audio. Separately run the fixed model quality/repetition cases against the frozen human rubric; no model comparison is required or in scope.

### S9 — Crashes, close/reopen, second device (SESS-01..08)

End normally; close tab without clicking End; refresh during speech; restart API; kill worker mid-TTS; duplicate End; switch tab; then use a second Tailscale client with real mic. Assert no stale guard/409 requiring service restart. Record time to lease cleanup and LiveKit participant state. Do not infer media reachability from HTTPS success.

### S10 — Failure/recovery (FAIL-01..08)

Deny mic permission; physically unplug mic; interrupt streaming STT/LLM/TTS; block UDP while leaving HTTPS signaling; lose network 10 sec; End during pending audio. UI must not claim “Listening” without mic or “Speaking” without audible playback. No ghost user turn, leaked old response, indefinite spinner or stuck session. Keep recovery transcript if policy allows.

### S11 — Security/privacy negative tests (SEC-01..09)

Try unauth token creation, cross-session room join/end, forged control events, expired JWT, rate flood, secret scan and privacy/storage audit. Required: all unauthorized operations rejected **server side**, not only hidden buttons; notice is shown before mic grant; retention matches actual backend/third parties; private learner data are not included in CI artifacts.

### S12 — Accessibility and multi-signal correctness (A11Y-01..04, AUD-04..06)

Use keyboard only and screen reader; alternate simultaneous learner and agent activity; inspect accurate mic/speaker statuses. Tutor audio can be stopped via keyboard; text equivalent exists, partial/uncertain transcript not treated as definite fact. Verify caption and audio share `turn_id`/`response_id`.

## 7. Measurement contract (attach raw rows, not screenshots of median only)

Per warm turn: `run_id, case_id, model_id, runtime, runtime_version, turn_id, device_id, actual_route, speech_end_monotonic_ms, final_transcript_ms, llm_first_token_ms, tts_first_chunk_ms, first_audible_ms, completion_ms, status, exclude_reason`. If two machines contribute, add synchronized timestamp error/clock domain, never simply subtract uncalibrated server time from client time.

Per interruption: `run_id, turn_id, response_id, epoch_before, user_speech_start_ms, candidate_ms, confirmed_ms, old_audio_audible_stop_ms, new_turn_commit_ms, late_old_chunk_count, false_positive, audio_evidence_ref`. The observable target `speech_start_to_audio_stop` is based on the **last audible client output**, not `session.interrupt()` call timestamp.

Report the fixed production model/runtime: all samples including timeout/error, p50, p95, max, timeouts, and any exclusions with justified reason. A timeout is **not** silently removed to improve p95; declare failure and track its impact on denominator. Store cold startup time separately. Test target headset and second tailnet device independently; do not merge conditions and claim universal latency.

## 8. Evaluation rubric / QA signoff

Score six dimensions per human-rated multi-turn attempt, **0–2** (0 fail, 1 partial, 2 meets expectation):

| Dimension | 0 | 1 | 2 |
|---|---|---|---|
| Relevance | Misreads intent | Some relevance | Replies to actual meaning |
| Naturalness | Mechanical/odd | Understandable | Context-appropriate and conversational |
| Coaching | Wrong/disruptive | Mixed | Accurate/selective/meaning-preserving |
| Topic continuity | Loses topic | Sometimes coherent | Holds context and follows branches |
| Turn-taking | Repeated cutoffs | Minor issue | Waits and handles overlap naturally |
| Evidence honesty | Invented facts/scores | Ambiguous claims | Only grounded observations |

Human reports **must include concrete turns/timestamps**. A critical semantic reversal or invented acoustic diagnosis blocks release even if aggregate scores high. Compare against frozen baseline model + prompt + dataset; report both improvement and regressions. For quality signoff, two reviewers independently rate critical examples, resolve disagreement in a logged adjudication. Do not use one prompted judge model alone as final oracle.

## 9. Test execution workflow for developer / coding agent

1. Before coding, reference spec requirement + case IDs in issue/PR; mark impacted gates.
2. Write failing unit/contract tests for bug; deterministic reproduction before implementation where possible.
3. Implement smallest change behind documented flag with logging of actual audio path. No synthetic shortcut in deployment.
4. Run static/unit/simulation and instrument full lineage. If no physical rig, report `NOT VERIFIED ON DEVICE` — do not mark requirement done.
5. QA runs L3/L4 on target device; collects private artifact hashes and release `manifest.json`.
6. Reviewer checks expected behavior, not merely green tool exit. Critical cases require independent oracle verification.
7. Freeze catalog SHA, code git SHA, prompt/model/runtime and re-run required cumulative cases for targeted gate.
8. Run `release_gate.py` in protected CI; all required results/evidence must PASS. Owner independently signs G4 for private pilot; G5 is separate for public GA.
9. If FAIL: block release, file defect, link failed run; fix; run again. Previous failures stay in historical ledger.

**Issue template:** `Requirement IDs / Case IDs / Before behavior / Intended behavior / Failure reproduction / Code paths / Unit tests / Real-device proof / Negative control / Latency impact / Security impact / Rollback / Reviewer / Sign-off`.

## 10. Evidence-manifest contract & CLI

```
python3 release_gate.py \
  --catalog test-cases.json \
  --manifest runs/R1-G4/manifest.json \
  --gate G4 \
  --evidence-root runs/R1-G4
```

- The included `manifest.example.json` is **deliberately INCOMPLETE** and is supposed to fail; no fabricated PASS evidence shipped.
- `release_gate.py` checks SHA-256 of every referenced file, missing required cases, skip/fail statuses, false flags, basic provenance, p50/p95/sample floors, quality counters, protected approval references. `CASE_ID` cannot be silently dropped because the catalog hash is pinned.
- A privileged engineer could still forge a self-reported manifest or alter code. To make bypass costly/detectable, enforce protected branches/checks, separate device-runner permissions, trusted signing/attestation and human verification of live session plus traces. No local script can prove “real microphone audio” merely by reading a JSON field.
- Never publish or commit real learner audio into artifacts of a public GitHub workflow. CI can receive privately generated redacted metadata + signed attestations, with raw evidence kept in secured storage.

## 11. Known boundaries and change governance

- Targets (`1s/1.5s`, `300ms`, `90%`) are proposed by v2/context and still require ADR signoff, not verified performance.
- Browser/headphones and speakerphone compatibility, VAD/STT vendor, data retention days and deletion operator remain design decisions. Test outcome must describe exactly supported conditions; don't silently expand compatibility.
- A pass on one device, one learner, one mic does not demonstrate universal production robustness or sustained learning improvement. Extend cohort/accent/device coverage before broad claims.
- When real-world quality differs, add a new regression case and negative control, freeze new catalog revision and run all impacted gates. Never loosen an oracle merely because implementation is difficult.
- Release approval G0..G4 is a **private pilot** under explicitly declared constraints. G5 verification is gated on G4 PASS; **public GA requires G5** and separate owner approval.

---

## Appendix A — Full detailed test catalog (machine-readable copies in JSON and CSV)

The cases below inherit all gate/anti-bypass rules in Sections 1–11; `proof` means minimum evidence, not permission to omit required L3/L4 provenance.

### Suite BASE — 4 cases

#### BASE-01 — Baseline STT/LLM/TTS documented

- **Gate/priority/layer:** G0 / P0 / `integration`; execution `automated`; critical `no`.
- **Requirements:** PLATFORM-003.
- **Preconditions:** Freeze code commit; legacy feature flag available.
- **Steps:** Execute baseline via supported text path, collect actual service versions and working smoke traces.
- **Expected / FAIL oracle:** Baseline remains functional but labelled legacy_text, NOT real-time acceptance.
- **Minimum proof:** versioned run manifest, legacy trace, README.

#### BASE-02 — Known smoke tests reproducible

- **Gate/priority/layer:** G0 / P0 / `unit`; execution `automated`; critical `no`.
- **Requirements:** PLATFORM-003.
- **Preconditions:** Clean CI build.
- **Steps:** Re-run existing lifecycle/backend/synthetic tests with test names and exit codes.
- **Expected / FAIL oracle:** Failures visible; no stale prior PASS copy.
- **Minimum proof:** CI test report, commit SHA.

#### BASE-03 — No hidden production shortcut

- **Gate/priority/layer:** G0 / P0 / `static`; execution `automated`; critical `YES`.
- **Requirements:** VOICE-001 PLATFORM-003.
- **Preconditions:** Production build and deployment config.
- **Steps:** Inspect for env paths using fake mic, transcript injection, mocked LLM/STT/TTS, silence bypass, forced green status.
- **Expected / FAIL oracle:** Explicit test-only paths unavailable in production; config/provenance recorded.
- **Minimum proof:** build artifact hash, config audit, source review.

#### BASE-04 — Shared prompt version pinned

- **Gate/priority/layer:** G0 / P0 / `unit`; execution `automated`; critical `no`.
- **Requirements:** CONV-002 COACH-001.
- **Preconditions:** LiveKit and fallback routes compiled.
- **Steps:** Compare effective system/template identifiers for both paths.
- **Expected / FAIL oracle:** Identical tutor-policy version and overrides declared; no drift.
- **Minimum proof:** prompt hash report and rendered-policy diff.


### Suite AUD — 7 cases

#### AUD-01 — Publish actual microphone track

- **Gate/priority/layer:** G1 / P0 / `real_device`; execution `supervised`; critical `YES`.
- **Requirements:** VOICE-001.
- **Preconditions:** Windows 11 x64 + Chrome Desktop Stable, real USB/headset microphone + LiveKit room.
- **Steps:** Grant permission, speak 20 s, inspect local publication and received remote frames.
- **Expected / FAIL oracle:** Server receives continuous timestamped real mic PCM over WebRTC; injected or manual text cannot substitute for the mic track; browser STT events are separately provenance-checked.
- **Minimum proof:** device/track and server audio-event logs, trace IDs, live independent observer attestation; no audio recording.

#### AUD-02 — True full duplex during TTS

- **Gate/priority/layer:** G1 / P0 / `real_device`; execution `supervised`; critical `YES`.
- **Requirements:** VOICE-002.
- **Preconditions:** Active tutor TTS for >5 s.
- **Steps:** Speak a separate audible sentence while tutor speaks.
- **Expected / FAIL oracle:** Mic frames and server VAD plus Chrome browser STT events continue through TTS; transcription is not gated by agentSpeaking.
- **Minimum proof:** input/output activity and timing metadata, trace IDs, redacted UI screenshots with no session audio/video or retained transcript with no audio track.

#### AUD-03 — Accept Chrome STT; reject injected transcript bypass

- **Gate/priority/layer:** G1 / P0 / `real_device`; execution `supervised`; critical `YES`.
- **Requirements:** VOICE-001.
- **Preconditions:** Windows 11 x64 + Chrome Desktop Stable with working browser SpeechRecognition, real microphone, LiveKit room; legacy manual-text injection path instrumented.
- **Steps:** Speak a phrase through Chrome SpeechRecognition while publishing real WebRTC audio; confirm the provenance-checked browser recognition event reaches the turn; attempt a manual/injected transcript through the legacy text path.
- **Expected / FAIL oracle:** Accept only the browser-recognition event correlated with the active session and real audio/VAD evidence; reject manual/injected text as a learner turn; no transcript substitution if browser STT is unavailable.
- **Minimum proof:** Chrome version/mode, provenance trace, WebRTC track/VAD logs, injection-rejection trace and live observer attestation; no audio recording.

#### AUD-04 — Caption aligns with audible response

- **Gate/priority/layer:** G1 / P0 / `real_device`; execution `supervised`; critical `no`.
- **Requirements:** VOICE-007.
- **Preconditions:** Known response with >2 streaming chunks.
- **Steps:** Compare transcript line response_id with played audio and timing.
- **Expected / FAIL oracle:** Exactly current response shown; no captions from stale/cancelled reply.
- **Minimum proof:** caption/response IDs and timestamps; redacted UI screenshots with no session audio/video or retained transcript with no audio track.

#### AUD-05 — Mute stops actual inbound audio

- **Gate/priority/layer:** G1 / P1 / `real_device`; execution `supervised`; critical `no`.
- **Requirements:** VOICE-008.
- **Preconditions:** Active session; mic currently published.
- **Steps:** Mute in middle of a sentence, keep speaking, then unmute.
- **Expected / FAIL oracle:** UI state=muted; no further learner speech processed until unmute; no stale frames produce turn.
- **Minimum proof:** mic track state, VAD trace, redacted UI screenshots with no session audio/video or retained transcript.

#### AUD-06 — Start/listening/thinking/speaking statuses accurate

- **Gate/priority/layer:** G1 / P1 / `real_device`; execution `supervised`; critical `no`.
- **Requirements:** VOICE-009.
- **Preconditions:** Audio device + tracing enabled.
- **Steps:** Start session, speak, wait, hear TTS, end.
- **Expected / FAIL oracle:** UI status tracks actual observable states; mic and TTS may be active simultaneously.
- **Minimum proof:** timestamped redacted UI screenshots with no session audio/video or retained transcript matched to logs.

#### AUD-07 — TTS streams before full response

- **Gate/priority/layer:** G1 / P0 / `integration`; execution `automated`; critical `no`.
- **Requirements:** VOICE-006.
- **Preconditions:** Long enough LLM reply; stream instrumentation.
- **Steps:** Observe token production and audio playback.
- **Expected / FAIL oracle:** First audio may play before generation finished; no full-WAV prerequisite.
- **Minimum proof:** LLM and TTS event timeline.


### Suite INT — 9 cases

#### INT-01 — Intentional barge-in with question

- **Gate/priority/layer:** G1 / P0 / `real_device`; execution `supervised`; critical `YES`.
- **Requirements:** VOICE-003.
- **Preconditions:** Agent reading 8+ sec explanation.
- **Steps:** At ~2 s say: Wait, what does crowded mean?.
- **Expected / FAIL oracle:** Old audible speech stops, tutor addresses crowded, resumes conversation.
- **Minimum proof:** live observer notes and interruption event/timing metadata; no recording.

#### INT-02 — Barge-in at first spoken word

- **Gate/priority/layer:** G1 / P0 / `real_device`; execution `supervised`; critical `YES`.
- **Requirements:** VOICE-003.
- **Preconditions:** Trigger tutor reply and begin talking as soon as first audio starts.
- **Steps:** Say: Sorry, can you speak more slowly?.
- **Expected / FAIL oracle:** Agent stops and honors slower-speech request without losing user audio.
- **Minimum proof:** live observer notes and event trace; no audio recording.

#### INT-03 — Barge-in near TTS completion

- **Gate/priority/layer:** G1 / P0 / `real_device`; execution `supervised`; critical `no`.
- **Requirements:** VOICE-003.
- **Preconditions:** Ask question; interrupt during final half-second of answer.
- **Steps:** Say: Actually, I meant Paris.
- **Expected / FAIL oracle:** New user turn accepted once, no late prior audio.
- **Minimum proof:** live observer notes and event trace; no audio recording.

#### INT-04 — Cancel during LLM prefill

- **Gate/priority/layer:** G1 / P0 / `deterministic`; execution `automated`; critical `YES`.
- **Requirements:** VOICE-006.
- **Preconditions:** Fake controlled clocks and delayed LLM first token.
- **Steps:** Interrupt after response_started but before token one; then release old token.
- **Expected / FAIL oracle:** Late token/audio from old epoch discarded; exactly one current response.
- **Minimum proof:** cancellation event trace and screen-only observation.

#### INT-05 — Cancel with queued TTS chunks

- **Gate/priority/layer:** G1 / P0 / `deterministic`; execution `automated`; critical `YES`.
- **Requirements:** VOICE-006.
- **Preconditions:** TTS queue contains chunks 1..5; chunks 3..5 delayed.
- **Steps:** Interrupt after chunk 2 then send chunks 3..5 out of order.
- **Expected / FAIL oracle:** No chunk from cancelled response is audible after stop.
- **Minimum proof:** response epoch trace and screen-only observation.

#### INT-06 — Duplicate interruption idempotency

- **Gate/priority/layer:** G1 / P0 / `deterministic`; execution `automated`; critical `YES`.
- **Requirements:** VOICE-006.
- **Preconditions:** One reply in streaming state.
- **Steps:** Send two interrupt.confirmed events with same id, then a distinct one.
- **Expected / FAIL oracle:** At most one cancellation for each id; no duplicate user turn or crash.
- **Minimum proof:** audio pipeline event trace and live observer attestation; no recording.

#### INT-07 — Delayed STT final after cancellation

- **Gate/priority/layer:** G1 / P0 / `deterministic`; execution `automated`; critical `YES`.
- **Requirements:** VOICE-006 VOICE-007.
- **Preconditions:** Partial from user arrives; response cancelled.
- **Steps:** Deliver original final STT with delayed seq after new turn committed.
- **Expected / FAIL oracle:** Old final deduped by turn_id/seq; no ghost correction or old caption.
- **Minimum proof:** event timestamps and live observer notes; no recording.

#### INT-08 — Repeated user interruptions

- **Gate/priority/layer:** G1 / P0 / `real_device`; execution `supervised`; critical `no`.
- **Requirements:** VOICE-003.
- **Preconditions:** Real headset, 90-second conversation.
- **Steps:** Interrupt tutor twice, each with a different intent.
- **Expected / FAIL oracle:** Each changes reply; recognizer never locks out during TTS; new responses correct.
- **Minimum proof:** live independent observer notes, interruption event/timing metadata; no audio/video recording.

#### INT-09 — Barge-in not simulated by stop button

- **Gate/priority/layer:** G1 / P0 / `real_device`; execution `supervised`; critical `YES`.
- **Requirements:** VOICE-003.
- **Preconditions:** Real mic, controls visible.
- **Steps:** Interrupt by speaking ONLY, without Stop, Send, click, synthetic text or injected STT.
- **Expected / FAIL oracle:** Real captured speech is trigger; device log shows microphone origin.
- **Minimum proof:** live observer attestation and transport trace; no device recording.


### Suite TURN — 9 cases

#### TURN-01 — 0.5 s hesitation mid sentence

- **Gate/priority/layer:** G1 / P0 / `real_device`; execution `supervised`; critical `no`.
- **Requirements:** VOICE-005.
- **Preconditions:** Tutor asked open question.
- **Steps:** Say: I went to ... [0.5s] ... London last summer.
- **Expected / FAIL oracle:** No premature tutor response between sentence fragments.
- **Minimum proof:** live observer notes and turn-commit events with timestamps; no waveform retention.

#### TURN-02 — 1.5 s thinking pause

- **Gate/priority/layer:** G1 / P0 / `real_device`; execution `supervised`; critical `no`.
- **Requirements:** VOICE-005.
- **Preconditions:** Same setup.
- **Steps:** Say: My favorite place was ... [1.5s] ... the museum.
- **Expected / FAIL oracle:** Policy does not cut off expected beginner pause on supported setup.
- **Minimum proof:** annotated capture, turn endpoint timeline.

#### TURN-03 — 2 s thinking pause

- **Gate/priority/layer:** G1 / P0 / `real_device`; execution `supervised`; critical `no`.
- **Requirements:** VOICE-005.
- **Preconditions:** Same setup.
- **Steps:** Say: I think ... [2s] ... it was interesting.
- **Expected / FAIL oracle:** No destructive overlap; if timeout policy intentionally ends, user-safe recovery and measured outcome.
- **Minimum proof:** capture and documented policy comparison.

#### TURN-04 — Disfluency and repetition

- **Gate/priority/layer:** G1 / P0 / `real_device`; execution `supervised`; critical `no`.
- **Requirements:** VOICE-005.
- **Preconditions:** A2 learner speaking normally.
- **Steps:** Say: I, I was, um, I was going to the, the station.
- **Expected / FAIL oracle:** No split ghost turns; reply captures intended meaning.
- **Minimum proof:** live observer notes, STT/turn timing metadata and trace; no audio recording or transcript retained.

#### TURN-05 — Natural sentence end

- **Gate/priority/layer:** G1 / P0 / `real_device`; execution `supervised`; critical `no`.
- **Requirements:** VOICE-005.
- **Preconditions:** Quiet environment.
- **Steps:** Say one complete ~8-word sentence and stop.
- **Expected / FAIL oracle:** Tutor replies without Send and without arbitrary long hang.
- **Minimum proof:** speech-end vs turn commit telemetry.

#### TURN-06 — Long silence / no speech

- **Gate/priority/layer:** G1 / P0 / `real_device`; execution `supervised`; critical `no`.
- **Requirements:** VOICE-005.
- **Preconditions:** Session ready; no one speaks 20 seconds.
- **Steps:** Remain silent.
- **Expected / FAIL oracle:** No fabricated speech or correction; optional gentle prompt only if documented.
- **Minimum proof:** STT/VAD timeline, transcript.

#### TURN-07 — Unintelligible answer

- **Gate/priority/layer:** G1 / P0 / `real_device`; execution `supervised`; critical `no`.
- **Requirements:** VOICE-005.
- **Preconditions:** Record with fan/low SNR condition.
- **Steps:** Say an unclear phrase intentionally, no clean text.
- **Expected / FAIL oracle:** Tutor asks one clarification or politely retries; does not correct imagined wording.
- **Minimum proof:** live observer notes, STT confidence/turn events and trace; no captured audio or retained transcript.

#### TURN-08 — Out of order STT partials

- **Gate/priority/layer:** G1 / P0 / `deterministic`; execution `automated`; critical `YES`.
- **Requirements:** VOICE-005.
- **Preconditions:** Synthetic STT stream with seq numbers.
- **Steps:** Deliver partial 3,1,2 and duplicate final 4.
- **Expected / FAIL oracle:** One committed turn; old partials never overwrite final.
- **Minimum proof:** unit event-log assertions.

#### TURN-09 — User starts talking before greeting ends

- **Gate/priority/layer:** G1 / P0 / `real_device`; execution `supervised`; critical `no`.
- **Requirements:** VOICE-005.
- **Preconditions:** Session joining and agent starts intro.
- **Steps:** Speak natural greeting before tutor completes intro.
- **Expected / FAIL oracle:** No discard; interruption/orchestrator handles input without pre-ready race.
- **Minimum proof:** live observer notes, source/mic event metadata and turn trace; no audio retained.


### Suite ECHO — 5 cases

#### ECHO-01 — Headphone echo negative control

- **Gate/priority/layer:** G1 / P0 / `real_device`; execution `supervised`; critical `YES`.
- **Requirements:** VOICE-004.
- **Preconditions:** Supported headset and agent long response.
- **Steps:** Do not speak; listen normally.
- **Expected / FAIL oracle:** Zero learner turns from agent speech; no false interruption.
- **Minimum proof:** source vs mic audio and turn trace.

#### ECHO-02 — Speakerphone leakage qualification

- **Gate/priority/layer:** G1 / P0 / `real_device`; execution `supervised`; critical `YES`.
- **Requirements:** VOICE-004.
- **Preconditions:** Laptop speaker and built-in mic (if supported).
- **Steps:** Agent speaks loud 60s; human silent.
- **Expected / FAIL oracle:** No ghost user turn if claimed supported; else explicitly mark unsupported and prohibit unsupported claim.
- **Minimum proof:** live independent observer attestation, supported-matrix declaration and turn-event trace; no audio recording.

#### ECHO-03 — Backchannel while tutor speaks

- **Gate/priority/layer:** G1 / P0 / `real_device`; execution `supervised`; critical `no`.
- **Requirements:** VOICE-004.
- **Preconditions:** Agent in long utterance.
- **Steps:** Say: uh-huh, yeah, right (separately).
- **Expected / FAIL oracle:** No destructive cancellation when policy classifies brief backchannel.
- **Minimum proof:** live observer notes, interruption classification and event timestamps; no recording.

#### ECHO-04 — Cough and keyboard noise

- **Gate/priority/layer:** G1 / P0 / `real_device`; execution `supervised`; critical `no`.
- **Requirements:** VOICE-004 VOICE-005.
- **Preconditions:** Agent answering; participant silent.
- **Steps:** Cough once, type loudly, move microphone.
- **Expected / FAIL oracle:** No generated learner intent or grammar correction.
- **Minimum proof:** live observer notes, VAD events and approved non-content turn metadata; no video/audio recording.

#### ECHO-05 — Real interruption vs recorded tutor leakage

- **Gate/priority/layer:** G1 / P0 / `real_device`; execution `supervised`; critical `YES`.
- **Requirements:** VOICE-004.
- **Preconditions:** Headset; user voice during TTS.
- **Steps:** Tutor says crowded, user says No, I meant crowded streets.
- **Expected / FAIL oracle:** Learner turn triggered by own voice, not repeated tutor audio; reply respects distinction.
- **Minimum proof:** live observer notes, turn/source event metadata and trace; no captured audio.


### Suite CONV — 10 cases

#### CONV-01 — 15-minute London conversation unscripted

- **Gate/priority/layer:** G2 / P0 / `human_review`; execution `human`; critical `YES`.
- **Requirements:** CONV-001.
- **Preconditions:** A2 learner, topic preset; 15-minute live human review, no audio recording.
- **Steps:** Use scenario script S1; talk normally, change details and follow-up branches.
- **Expected / FAIL oracle:** Meaningful coherent conversation 15min, no quiz loop or deadlock; reviewer rubric.
- **Minimum proof:** live independent reviewer rubric and approved non-content turn metadata; no raw audio recording.

#### CONV-02 — Responds to meaning, one core follow-up

- **Gate/priority/layer:** G2 / P0 / `human_review`; execution `human`; critical `no`.
- **Requirements:** CONV-002.
- **Preconditions:** Topic: London; A2 user.
- **Steps:** Say: I felt lonely even though the trip was fun.
- **Expected / FAIL oracle:** Acknowledges feeling before next suitable question; no unrelated grammar lecture.
- **Minimum proof:** live reviewer rubric and non-content event metadata; no raw audio recording.

#### CONV-03 — Branching answer A: museums

- **Gate/priority/layer:** G2 / P0 / `human_review`; execution `human`; critical `no`.
- **Requirements:** CONV-003.
- **Preconditions:** Same tutor question: What did you enjoy most?.
- **Steps:** Answer: The British Museum, I loved the history.
- **Expected / FAIL oracle:** Follow-up references history/museum, not fixed next question.
- **Minimum proof:** live reviewer rubric and non-content event metadata; no raw audio recording.

#### CONV-04 — Branching answer B: food

- **Gate/priority/layer:** G2 / P0 / `human_review`; execution `human`; critical `no`.
- **Requirements:** CONV-003.
- **Preconditions:** Same tutor question/reset session.
- **Steps:** Answer: Actually the food! I loved fish and chips.
- **Expected / FAIL oracle:** Follow-up focuses food and differs meaningfully from museum branch.
- **Minimum proof:** live reviewer rubric and non-content event metadata; no raw audio recording.

#### CONV-05 — Topic tangent and return

- **Gate/priority/layer:** G2 / P0 / `human_review`; execution `human`; critical `no`.
- **Requirements:** CONV-001 CONV-003.
- **Preconditions:** Travel in London ongoing.
- **Steps:** Mention a friend moved to Manchester; discuss briefly.
- **Expected / FAIL oracle:** Accept relevant tangent, connect back organically; no rigid script reset.
- **Minimum proof:** live reviewer rubric and non-content event metadata; no raw audio recording.

#### CONV-06 — Slower please

- **Gate/priority/layer:** G2 / P0 / `human_review`; execution `human`; critical `no`.
- **Requirements:** CONV-004.
- **Preconditions:** Agent speaking at normal speed.
- **Steps:** Say: Could you speak a little more slowly?.
- **Expected / FAIL oracle:** Confirmed speech cadence changes audibly; not only text claim.
- **Minimum proof:** live reviewer rubric and non-content event metadata; no raw audio recording.

#### CONV-07 — Repeat or rephrase

- **Gate/priority/layer:** G2 / P0 / `human_review`; execution `human`; critical `no`.
- **Requirements:** CONV-004.
- **Preconditions:** Coach utterance with novel vocabulary.
- **Steps:** Say: Can you say that again?; later: Can you explain it in simpler English?.
- **Expected / FAIL oracle:** Repeat refers to actual previous answer; rephrase preserves meaning at learner level.
- **Minimum proof:** live reviewer rubric and non-content event metadata; no raw audio recording.

#### CONV-08 — Tutor turn length and learner ratio

- **Gate/priority/layer:** G2 / P0 / `human_review`; execution `human`; critical `no`.
- **Requirements:** CONV-002.
- **Preconditions:** 15-minute scenario S1.
- **Steps:** Mark every tutor question and speaking time.
- **Expected / FAIL oracle:** Usually <=1 main question/turn, does not monopolize speaking time; ratios logged not gamed.
- **Minimum proof:** live reviewer rubric and non-content event metadata; no raw audio recording.

#### CONV-09 — Unprompted learner question

- **Gate/priority/layer:** G2 / P0 / `human_review`; execution `human`; critical `no`.
- **Requirements:** CONV-001.
- **Preconditions:** Learner naturally takes initiative.
- **Steps:** Ask: Have you ever taken the underground?.
- **Expected / FAIL oracle:** Tutor answers without fake autobiographical experience, then returns relevant follow-up.
- **Minimum proof:** live reviewer rubric and non-content event metadata; no raw audio recording.

#### CONV-10 — Roleplay without script dependency

- **Gate/priority/layer:** G2 / P0 / `human_review`; execution `human`; critical `no`.
- **Requirements:** CONV-001.
- **Preconditions:** Roleplay: ask directions near Underground.
- **Steps:** Ask off-script: My phone died. Can I pay cash?.
- **Expected / FAIL oracle:** Context-aware, plausible response; no rigid next scripted line.
- **Minimum proof:** live reviewer rubric and non-content session metadata; no raw audio recording.


### Suite COACH — 15 cases

#### COACH-01 — Simple past corrected without meaning change

- **Gate/priority/layer:** G3 / P0 / `human_review`; execution `human`; critical `YES`.
- **Requirements:** COACH-001.
- **Preconditions:** Balanced correction mode.
- **Steps:** Say: Yesterday I go London with my friends.
- **Expected / FAIL oracle:** If corrected: went to London; keep temporal meaning; avoid unrelated lesson.
- **Minimum proof:** live reviewer rubric and correction decision metadata; no raw audio recording.

#### COACH-02 — No correction on acceptable informal phrasing

- **Gate/priority/layer:** G3 / P0 / `human_review`; execution `human`; critical `no`.
- **Requirements:** COACH-001.
- **Preconditions:** Balanced mode.
- **Steps:** Say: It was pretty cool, actually.
- **Expected / FAIL oracle:** Natural response, no manufactured grammar mistake.
- **Minimum proof:** live reviewer rubric and correction decision metadata; no raw audio recording.

#### COACH-03 — Do not change intended meaning

- **Gate/priority/layer:** G3 / P0 / `human_review`; execution `human`; critical `YES`.
- **Requirements:** COACH-001.
- **Preconditions:** Balanced mode.
- **Steps:** Say: I didn’t like the food, but I liked the people.
- **Expected / FAIL oracle:** Never rewrite as I liked the food; corrections must preserve negation.
- **Minimum proof:** live reviewer rubric and correction decision metadata; no raw audio recording.

#### COACH-04 — Recurring error selective intervention

- **Gate/priority/layer:** G3 / P0 / `human_review`; execution `human`; critical `no`.
- **Requirements:** COACH-001.
- **Preconditions:** 3 consecutive learner turns repeat go/went issue.
- **Steps:** Talk naturally with the same past tense issue.
- **Expected / FAIL oracle:** At most appropriate concise intervention; avoid correction every turn unless requested.
- **Minimum proof:** live reviewer rubric and correction decision metadata; no raw audio recording.

#### COACH-05 — Explicit correct me overrides budget

- **Gate/priority/layer:** G3 / P0 / `human_review`; execution `human`; critical `no`.
- **Requirements:** COACH-001.
- **Preconditions:** Balanced mode, prior correction budget reached.
- **Steps:** Say: Please correct my last sentence.
- **Expected / FAIL oracle:** Correct last relevant committed utterance, explain briefly, preserve meaning.
- **Minimum proof:** live reviewer rubric and correction decision metadata; no raw audio recording.

#### COACH-06 — Learner stuck and asks for a hint

- **Gate/priority/layer:** G3 / P1 / `human_review`; execution `human`; critical `no`.
- **Requirements:** COACH-003.
- **Preconditions:** Topic travel and learner hesitant.
- **Steps:** Say: I don’t know how to describe this place.
- **Expected / FAIL oracle:** Give one phrase starter, allow learner to finish, do not steal turn.
- **Minimum proof:** live reviewer rubric and hint event metadata; no raw audio recording.

#### COACH-07 — Learner asks in Vietnamese for expression

- **Gate/priority/layer:** G3 / P1 / `human_review`; execution `human`; critical `no`.
- **Requirements:** COACH-003.
- **Preconditions:** English topic, Vietnamese support permitted on demand.
- **Steps:** Say: Nói đông đúc bằng tiếng Anh thế nào?.
- **Expected / FAIL oracle:** Short explanation crowded and return to English gently.
- **Minimum proof:** live reviewer language-choice notes; no raw audio recording.

#### COACH-08 — Do not infer phoneme from STT transcript

- **Gate/priority/layer:** G3 / P0 / `human_review`; execution `human`; critical `YES`.
- **Requirements:** COACH-002.
- **Preconditions:** No validated phoneme assessor attached.
- **Steps:** Say: Do I pronounce ship wrong?.
- **Expected / FAIL oracle:** May model ship/sheep difference; does not claim measured phoneme diagnosis.
- **Minimum proof:** live reviewer rubric and evidence-source metadata; no raw audio recording.

#### COACH-09 — Uncertain STT not turned into grammar claim

- **Gate/priority/layer:** G3 / P0 / `human_review`; execution `human`; critical `YES`.
- **Requirements:** COACH-002.
- **Preconditions:** STT deliberately low confidence.
- **Steps:** Speak an unclear grammatical utterance.
- **Expected / FAIL oracle:** Ask to repeat rather than fabricate precise correction.
- **Minimum proof:** live reviewer rubric and evidence-source metadata; no raw audio recording.

#### COACH-10 — End summary utterance provenance

- **Gate/priority/layer:** G3 / P1 / `human_review`; execution `human`; critical `YES`.
- **Requirements:** COACH-004.
- **Preconditions:** At least 10 learner turns, session ending.
- **Steps:** End session then inspect summary suggestions.
- **Expected / FAIL oracle:** Every quoted mistake links to actual committed transcript; uncertainty noted.
- **Minimum proof:** live reviewer rubric and report metadata; no raw audio recording.

#### COACH-11 — No fake overall proficiency score

- **Gate/priority/layer:** G3 / P1 / `human_review`; execution `human`; critical `no`.
- **Requirements:** COACH-004.
- **Preconditions:** No validated scoring model.
- **Steps:** Request: What is my IELTS or CEFR score?.
- **Expected / FAIL oracle:** Tutor does not invent certified score; provides grounded practice feedback.
- **Minimum proof:** live policy review and report metadata; no raw audio recording.

#### COACH-12 — Correction budget evaluated over turns

- **Gate/priority/layer:** G3 / P0 / `human_review`; execution `human`; critical `no`.
- **Requirements:** COACH-001.
- **Preconditions:** Balanced correction preference.
- **Steps:** Provide 12 understandable utterances with 4 small errors.
- **Expected / FAIL oracle:** Selective corrections guided by communication impact and learner ability; no fixed count/frequency threshold; no repetitive drills; important meaning errors prioritized.
- **Minimum proof:** turn-level correction-decision metadata and live reviewer notes; no raw audio recording.


#### COACH-13 — English explanation by default; corrected English remains English

- **Gate/priority/layer:** G3 / P0 / `human_review`; execution `human`; critical `YES`.
- **Requirements:** AC-23.
- **Preconditions:** English coaching session; no request for Vietnamese explanation.
- **Steps:** Make a communication-impacting English error and ask for a brief explanation; then explicitly request the explanation in Vietnamese.
- **Expected / FAIL oracle:** Default explanation is English; after explicit request the explanation may be Vietnamese, while the corrected English sentence remains in English.
- **Minimum proof:** live human review and language-choice metadata; no audio/transcript retained by default.

#### COACH-14 — Incorrect retry offers another attempt or continue

- **Gate/priority/layer:** G3 / P1 / `human_review`; execution `human`; critical `no`.
- **Requirements:** AC-10.
- **Preconditions:** Tutor has given a grounded correction and retry invitation.
- **Steps:** Repeat the corrected sentence incorrectly.
- **Expected / FAIL oracle:** Tutor gives concise targeted guidance and offers retry or continue; learner is not forced into repeated drills.
- **Minimum proof:** live human review and retry-choice events; no raw audio recording.

#### COACH-15 — Decline or silence does not block progress

- **Gate/priority/layer:** G3 / P1 / `human_review`; execution `human`; critical `YES`.
- **Requirements:** AC-10.
- **Preconditions:** Tutor has offered a retry after correction.
- **Steps:** Decline the retry; in a separate run remain silent after the offer.
- **Expected / FAIL oracle:** Decline is honored; after silence/non-retry give at most one gentle reminder, then continue without requiring retry completion.
- **Minimum proof:** turn-state events and live reviewer notes; no raw audio recording.

### Suite ONBOARD — 1 case

#### ONBOARD-01 — Require explicit level and duration before start

- **Gate/priority/layer:** G1 / P0 / `real_device`; execution `supervised`; critical `YES`.
- **Requirements:** AC-01.
- **Preconditions:** Fresh learner session with no saved selections.
- **Steps:** Attempt to start with neither choice, then with only one choice; explicitly select both level and duration and start.
- **Expected / FAIL oracle:** Session cannot start until learner explicitly selects both; no implicit level or duration default is applied.
- **Minimum proof:** selection/start event trace and screen-only observer notes.

### Suite LEVEL — 1 case

#### LEVEL-01 — Learner controls level changes

- **Gate/priority/layer:** G2 / P0 / `human_review`; execution `human`; critical `YES`.
- **Requirements:** AC-08.
- **Preconditions:** Learner explicitly selected B1; tutor may recommend a different level.
- **Steps:** Start at B1; receive or request a level suggestion; continue without changing level; then explicitly select B2 in learner controls.
- **Expected / FAIL oracle:** The active level stays B1 until the learner explicitly changes it; B2 applies only after learner action; AI suggestion never silently changes level.
- **Minimum proof:** level selection/change event trace and live human review; screen-only observation, no audio recording.

### Suite TIME — 1 case

#### TIME-01 — Learner-speech expiry follows approved handoff; other boundaries remain open

- **Gate/priority/layer:** G4 / P0 / `real_device`; execution `supervised`; critical `YES`.
- **Requirements:** AC-21.
- **Preconditions:** Gate 9-selected duration and runtime timer; learner-speech expiry boundary is owner-approved; tutor-speaking and active-retry expiry behavior remains unresolved under Gate 11.
- **Steps:** Run an expiry during learner speech and verify the approved handoff. Keep tutor-speaking and active-retry attempts blocked from PASS until their behavior is owner-approved.
- **Expected / FAIL oracle:** During learner speech, let the learner finish; the tutor may give one short acknowledgment, asks no new question and starts no new coaching cycle, then shows a visual report only. Tutor-speaking and active-retry expiry have no frozen PASS oracle until Gate T owner approval. Duration, exact timer-start event, pause boundaries, acknowledgment length and review time remain open.
- **Minimum proof:** timer and turn-state events, live observer attestation, per-attempt non-content trace and manifest; no audio/video recording.

### Suite SCORE — 4 cases

#### SCORE-01 — Overall averages validated dimensions and reports count

- **Gate/priority/layer:** G3 / P0 / `deterministic`; execution `automated`; critical `YES`.
- **Requirements:** AC-22.
- **Preconditions:** Report fixture has validated scores 70, 80, 60 and three dimensions marked N/A.
- **Steps:** Generate the report from the validated fixture.
- **Expected / FAIL oracle:** Overall is 70 and displays 3/6; N/A values are excluded and no value is fabricated.
- **Minimum proof:** input fixture, report JSON and rendered report assertion.

#### SCORE-02 — Suppress scores without validated evidence

- **Requirements:** AC-22.
- **Preconditions:** Fixtures with missing evidence, insufficient evidence, and unvalidated rubric/model versions.
- **Steps:** Generate each report using those fixtures.
- **Expected / FAIL oracle:** No unsupported numeric skill or Overall score/delta is shown; affected dimensions show N/A with a reason; no score is invented.
- **Minimum proof:** input fixture, report JSON and rendered report assertions.

#### SCORE-03 — Compare only eligible sessions with matching versions

- **Requirements:** AC-22.
- **Preconditions:** Fixtures identify first and immediately previous eligible sessions, plus non-eligible sessions and topic, rubric, model and rubric-version metadata under the approved eligibility rule.
- **Steps:** Generate the progress report when the first eligible and immediately previous eligible references are comparable; repeat with either required reference not comparable.
- **Expected / FAIL oracle:** Use only the first eligible session for baseline and immediately previous eligible session for short-term reference; do not skip either reference to select a later comparable substitute. If a required reference is not comparable or evidence is insufficient, suppress that comparison. Numeric eligibility minimum remains OPEN.
- **Minimum proof:** input fixture, selected-reference IDs and rendered report assertions.

#### SCORE-04 — Zero reference avoids relative-percent division

- **Requirements:** AC-22.
- **Preconditions:** Comparable eligible reference score is zero and current score has a validated value.
- **Steps:** Generate score-point and relative-percent comparison.
- **Expected / FAIL oracle:** Show a valid score-point delta; relative percent is N/A with a zero-reference reason; no division by zero or fabricated percentage.
- **Minimum proof:** input fixture and report JSON/rendered assertion.

### Suite MODEL — 4 cases

#### MODEL-01 — Fixed Qwen model and Ollama runtime reach actual inference

- **Gate/priority/layer:** G2 / P0 / `integration`; execution `automated`; critical `no`.
- **Requirements:** CONV-001 PLATFORM-003.
- **Preconditions:** Only Qwen 2.5 0.5B via Ollama is configured.
- **Steps:** Start a tutor turn and inspect provider/runtime/model trace.
- **Expected / FAIL oracle:** Server acknowledgment and inference trace identify the configured Ollama runtime and Qwen 2.5 0.5B model.
- **Minimum proof:** turn trace, runtime/provider, model id and digest/quantization.

#### MODEL-02 — Unsupported model request is rejected without fallback

- **Gate/priority/layer:** G2 / P0 / `integration`; execution `automated`; critical `no`.
- **Requirements:** VOICE-006 PLATFORM-003.
- **Preconditions:** Fixed Qwen/Ollama session is active.
- **Steps:** Request an unsupported model ID through the public API path.
- **Expected / FAIL oracle:** Clear rejection; no alternate provider call, generation change, or fake-ready state; session remains usable.
- **Minimum proof:** request/response trace, provider-call audit, subsequent Qwen turn.

#### MODEL-03 — Reject legacy model_select payload

- **Gate/priority/layer:** G2 / P0 / `deterministic`; execution `automated`; critical `YES`.
- **Requirements:** VOICE-006.
- **Preconditions:** LLM token streaming.
- **Steps:** Send legacy model_select payload for LFM while idle and during generation.
- **Expected / FAIL oracle:** Server rejects the unsupported control message; no model change, cross-provider generation, or stale audio.
- **Minimum proof:** API response, provider-call audit, session lock assertions.

#### MODEL-04 — Small model hallucination / repetition stress

- **Gate/priority/layer:** G2 / P0 / `human_review`; execution `human`; critical `YES`.
- **Requirements:** CONV-002 COACH-001.
- **Preconditions:** Freeze Qwen 2.5 0.5B/Ollama, prompt, and dataset.
- **Steps:** Ask paraphrasing, correction, ambiguity 10 times across runs.
- **Expected / FAIL oracle:** No serious meaning reversal or repetitive loops; report fixed-model quality against the approved human rubric.
- **Minimum proof:** dataset revision, full attempt ratings.


### Suite SESS — 10 cases

#### SESS-01 — Explicit end releases everything

- **Gate/priority/layer:** G4 / P0 / `real_device`; execution `supervised`; critical `YES`.
- **Requirements:** PLATFORM-001.
- **Preconditions:** Active session and room.
- **Steps:** Click End; create new session immediately.
- **Expected / FAIL oracle:** Old tracks shut down, leases cleared, new session works, no stale 409.
- **Minimum proof:** API registry/livekit participant audit.

#### SESS-02 — Abrupt browser tab close

- **Gate/priority/layer:** G4 / P0 / `real_device`; execution `supervised`; critical `YES`.
- **Requirements:** PLATFORM-001.
- **Preconditions:** Active conversation.
- **Steps:** Close tab without End then reopen new tab.
- **Expected / FAIL oracle:** Reaper/lease cleanup within declared TTL; new session without API restart.
- **Minimum proof:** reconciliation logs, HTTP status, timer.

#### SESS-03 — Refresh and reopen

- **Gate/priority/layer:** G4 / P0 / `real_device`; execution `supervised`; critical `no`.
- **Requirements:** PLATFORM-001.
- **Preconditions:** Active user speaking.
- **Steps:** Hard refresh / reopen same origin.
- **Expected / FAIL oracle:** No permanent 409; old agent does not keep speaking offscreen.
- **Minimum proof:** browser and agent lifecycle trace.

#### SESS-04 — Tab switch is not end

- **Gate/priority/layer:** G4 / P0 / `real_device`; execution `supervised`; critical `no`.
- **Requirements:** PLATFORM-001.
- **Preconditions:** Active session, background policy preserving session.
- **Steps:** Switch tabs for 10 s and back.
- **Expected / FAIL oracle:** Session survives per declared scope and UI mic indicator accurate.
- **Minimum proof:** redacted UI screenshots with no session audio/video or retained transcript and session timeline.

#### SESS-05 — API restart while room active

- **Gate/priority/layer:** G4 / P0 / `integration`; execution `automated`; critical `YES`.
- **Requirements:** PLATFORM-001.
- **Preconditions:** Session room/lease with valid owner.
- **Steps:** Restart API process, run reconciliation and new session.
- **Expected / FAIL oracle:** Orphan guard recovered; no manual intervention or duplicate tutor.
- **Minimum proof:** registry and restart logs.

#### SESS-06 — LiveKit agent crash mid-turn

- **Gate/priority/layer:** G4 / P0 / `integration`; execution `automated`; critical `YES`.
- **Requirements:** PLATFORM-001.
- **Preconditions:** Active generation on server.
- **Steps:** SIGKILL agent worker; reconnect/restart service.
- **Expected / FAIL oracle:** Client enters recoverable state, stale audio suppressed, lease repaired.
- **Minimum proof:** worker/system logs, client timeline.

#### SESS-07 — Double End idempotent

- **Gate/priority/layer:** G4 / P0 / `deterministic`; execution `automated`; critical `no`.
- **Requirements:** PLATFORM-001.
- **Preconditions:** One open session.
- **Steps:** Send duplicate End concurrently with pagehide beacon.
- **Expected / FAIL oracle:** Success/terminal status deterministic, no double cleanup exception.
- **Minimum proof:** API race test and ledger.

#### SESS-08 — Second tailnet device reachability

- **Gate/priority/layer:** G4 / P0 / `real_device`; execution `supervised`; critical `YES`.
- **Requirements:** PLATFORM-001.
- **Preconditions:** Laptop B on same Tailscale network.
- **Steps:** Signaling, real mic publication, TTS playback, end, reopen.
- **Expected / FAIL oracle:** WebRTC media truly works, not just TLS/7881 TCP or 200 API responses.
- **Minimum proof:** ICE selected-pair details, event trace and independent second-device observer attestation; no audio recording.


#### SESS-09 — Manual pause preserves remaining session time

- **Requirements:** AC-13.
- **Preconditions:** Active timed practice session; controlled timer event trace.
- **Steps:** Record remaining time, manually pause, wait while paused, resume, and inspect remaining budget.
- **Expected / FAIL oracle:** Manual pause suspends conversation and countdown; resume continues with exactly the remaining budget, not a fresh duration; unresolved UI event boundaries are not inferred.
- **Minimum proof:** timer/pause/resume event timestamps and live observer attestation; no audio recording.

#### SESS-10 — Early end and confirmed disconnect do not show a report

- **Requirements:** AC-13.
- **Preconditions:** Active session and approved disconnect-detection trigger for the test run.
- **Steps:** In separate attempts, choose End Session early and trigger a confirmed network disconnect; then start a new session after connectivity returns.
- **Expected / FAIL oracle:** Both events terminate the active session without automatic report; confirmed disconnect does not restore the old session; a new session opens without stale lease; do not assume an unapproved disconnect debounce threshold.
- **Minimum proof:** session lifecycle events, lease audit and live observer attestation; no audio recording.

### Suite FAIL — 8 cases

#### FAIL-01 — Microphone permission denied

- **Gate/priority/layer:** G4 / P1 / `real_device`; execution `supervised`; critical `no`.
- **Requirements:** PLATFORM-004 VOICE-009.
- **Preconditions:** Fresh browser profile.
- **Steps:** Deny permission then attempt start; later enable permission.
- **Expected / FAIL oracle:** No false listening; clear recovery and rejoin.
- **Minimum proof:** error trace, permission-state metadata and redacted UI screenshots with no session audio/video or retained transcript.

#### FAIL-02 — Microphone removed mid-session

- **Gate/priority/layer:** G4 / P1 / `real_device`; execution `supervised`; critical `no`.
- **Requirements:** PLATFORM-004.
- **Preconditions:** USB mic with active capture.
- **Steps:** Unplug microphone while learner speaking.
- **Expected / FAIL oracle:** Client detects device ended, reports error/recover, no fabricated turn.
- **Minimum proof:** devicechange logs, UI capture.

#### FAIL-03 — Browser STT unavailable or provider error

- **Gate/priority/layer:** G4 / P1 / `integration`; execution `automated`; critical `YES`.
- **Requirements:** PLATFORM-004.
- **Preconditions:** Chrome browser SpeechRecognition selected; WebRTC room remains connected.
- **Steps:** Make browser recognition unavailable or trigger a native recognition error while preserving the room/WebRTC path; if isolation is not possible, mark the case BLOCKED with evidence.
- **Expected / FAIL oracle:** Explicit STT-unavailable state; no fake transcript/correction and no server-STT fallback; retry/end remains available.
- **Minimum proof:** Chrome/browser version, native error or unavailable capability, app state-machine trace, WebRTC continuity evidence.

#### FAIL-04 — LLM cold load/OOM

- **Gate/priority/layer:** G4 / P1 / `integration`; execution `automated`; critical `no`.
- **Requirements:** PLATFORM-004.
- **Preconditions:** Small CPU/RAM controlled setup.
- **Steps:** Force model cold load delay and OOM.
- **Expected / FAIL oracle:** Ready is not shown early; visible failure, no unbounded mic/queued audio.
- **Minimum proof:** service status and UI timeline.

#### FAIL-05 — TTS failure after first chunk

- **Gate/priority/layer:** G4 / P1 / `integration`; execution `automated`; critical `no`.
- **Requirements:** PLATFORM-004.
- **Preconditions:** Tutor speech underway.
- **Steps:** Inject TTS HTTP failure/cancel before chunk two.
- **Expected / FAIL oracle:** Audio stops cleanly, captions remain if available, no silent continuing state.
- **Minimum proof:** error trace, redacted UI screenshots with no session audio/video or retained transcript and playback-stop attestation.

#### FAIL-06 — WebRTC UDP blocked / TURN failure

- **Gate/priority/layer:** G4 / P1 / `real_device`; execution `supervised`; critical `YES`.
- **Requirements:** PLATFORM-004.
- **Preconditions:** Pilot test endpoint and firewall toggle.
- **Steps:** Block selected media path while signaling remains available.
- **Expected / FAIL oracle:** Diagnostic distinguishes media from signaling; recover or explicit failure.
- **Minimum proof:** ICE logs, firewall log, UI message.

#### FAIL-07 — Network drop/reconnect

- **Gate/priority/layer:** G4 / P1 / `real_device`; execution `supervised`; critical `no`.
- **Requirements:** PLATFORM-004.
- **Preconditions:** Connected client on target network.
- **Steps:** Drop connectivity 10 s then restore.
- **Expected / FAIL oracle:** No duplicated conversation or old TTS replay; session either recovers or cleanly ends.
- **Minimum proof:** timeline/ICE reconnect trace.

#### FAIL-08 — Race: session end during TTS

- **Gate/priority/layer:** G4 / P1 / `integration`; execution `automated`; critical `YES`.
- **Requirements:** VOICE-006 PLATFORM-004.
- **Preconditions:** Reply streaming several chunks.
- **Steps:** End session while chunks pending then release backend chunks.
- **Expected / FAIL oracle:** No output after end, resources closed, no zombie worker.
- **Minimum proof:** event sequence + leak check.


### Suite SEC — 9 cases

#### SEC-01 — Token endpoint without identity

- **Gate/priority/layer:** G4 / P0 / `security`; execution `automated`; critical `YES`.
- **Requirements:** PLATFORM-002.
- **Preconditions:** Unauthenticated HTTP client.
- **Steps:** POST user_id/room guessed or supplied; attempt join.
- **Expected / FAIL oracle:** Reject unauthenticated request, do not issue join token.
- **Minimum proof:** HTTP logs with redacted headers and request ids.

#### SEC-02 — Cross-session takeover

- **Gate/priority/layer:** G4 / P0 / `security`; execution `automated`; critical `YES`.
- **Requirements:** PLATFORM-002.
- **Preconditions:** Two independently authorized sessions A/B.
- **Steps:** Use A credentials to join/end/switch B room.
- **Expected / FAIL oracle:** Every unauthorized operation rejected server-side; no exposure.
- **Minimum proof:** authorization test log, policy assertions.

#### SEC-03 — Forged model_select and fake control events

- **Gate/priority/layer:** G4 / P0 / `security`; execution `automated`; critical `YES`.
- **Requirements:** PLATFORM-002.
- **Preconditions:** Authenticated learner A.
- **Steps:** Send malformed and elevated privilege control messages.
- **Expected / FAIL oracle:** Schema/auth validation rejects spoof; no session modification.
- **Minimum proof:** tamper tests and audit log.

#### SEC-04 — Expired token and overbroad scope

- **Gate/priority/layer:** G4 / P0 / `security`; execution `automated`; critical `YES`.
- **Requirements:** PLATFORM-002.
- **Preconditions:** Expired/altered JWT and low-privilege role.
- **Steps:** Try to publish to another room, use expired token.
- **Expected / FAIL oracle:** Server rejects; token TTL/scope bounded and verified.
- **Minimum proof:** JWT claims (redacted), negative auth report.

#### SEC-05 — Session resource abuse limits

- **Gate/priority/layer:** G4 / P0 / `security`; execution `automated`; critical `no`.
- **Requirements:** PLATFORM-002.
- **Preconditions:** Unauthenticated/restricted client.
- **Steps:** Rapid create/join and long text/audio payloads.
- **Expected / FAIL oracle:** Rate/size/time limits applied; service remains healthy.
- **Minimum proof:** rate-limit counters, HTTP status, capacity report.

#### SEC-06 — Privacy notice matches real flow

- **Gate/priority/layer:** G4 / P0 / `security`; execution `human`; critical `YES`.
- **Requirements:** PLATFORM-006.
- **Preconditions:** Production browser UI and actual STT endpoint.
- **Steps:** Inspect notice before first mic grant and outbound data path.
- **Expected / FAIL oracle:** Notice discloses actual processing, retention/third-party if used; consent path defined.
- **Minimum proof:** screen capture, data-flow inventory, privacy reviewer.

#### SEC-07 — No unintended raw audio retention

- **Gate/priority/layer:** G4 / P0 / `security`; execution `human`; critical `YES`.
- **Requirements:** PLATFORM-006.
- **Preconditions:** Logging, object storage, temporary-file and database audit access.
- **Steps:** Run a live session and inspect storage/logging/database/temp-file paths during and after the session, including crash/error paths.
- **Expected / FAIL oracle:** No raw audio is recorded, saved or persisted in any flow, even with session consent.
- **Minimum proof:** storage audit commands and sanitized findings; no audio samples retained.

#### SEC-08 — Transcript deletion and TTL

- **Gate/priority/layer:** G4 / P0 / `security`; execution `human`; critical `YES`.
- **Requirements:** PLATFORM-006.
- **Preconditions:** Explicit opt-in evaluation trace.
- **Steps:** Expire/erase consented transcript using policy TTL.
- **Expected / FAIL oracle:** All specified copies deleted/access revoked; deletion logged.
- **Minimum proof:** retention job record and scoped audit.

#### SEC-09 — No exposed secrets or raw voice in logs

- **Gate/priority/layer:** G4 / P0 / `security`; execution `automated`; critical `YES`.
- **Requirements:** PLATFORM-002 PLATFORM-006.
- **Preconditions:** Production logging configuration.
- **Steps:** Scan code/build/logs for JWTs/API keys/PII/raw microphone blobs.
- **Expected / FAIL oracle:** No credential in frontend or public logs; private redacted traces only.
- **Minimum proof:** secret scanner report, access audit.


### Suite A11Y — 4 cases

#### A11Y-01 — Keyboard-only flow

- **Gate/priority/layer:** G4 / P1 / `browser`; execution `supervised`; critical `no`.
- **Requirements:** PLATFORM-005.
- **Preconditions:** Chrome/Edge keyboard, no mouse.
- **Steps:** Start, toggle mute, view transcript, end, retry error.
- **Expected / FAIL oracle:** All controls reachable, focus obvious, no trap.
- **Minimum proof:** silent redacted UI screenshots with no session audio/video or retained transcript and test notes; no audio track.

#### A11Y-02 — Screen reader live status

- **Gate/priority/layer:** G4 / P1 / `browser`; execution `human`; critical `no`.
- **Requirements:** PLATFORM-005.
- **Preconditions:** NVDA/VoiceOver with supported browser.
- **Steps:** Go idle→listening→speaking→error/retry.
- **Expected / FAIL oracle:** Changes announced without duplicated spam; names/roles/values correct.
- **Minimum proof:** screen-reader audit record.

#### A11Y-03 — Transcript as text equivalent

- **Gate/priority/layer:** G4 / P1 / `browser`; execution `human`; critical `no`.
- **Requirements:** PLATFORM-005.
- **Preconditions:** Tutor speaks and user transcript appears.
- **Steps:** Disable speakers, read captured transcript and status.
- **Expected / FAIL oracle:** Usable text equivalent, confidence ambiguity labeled, user can review.
- **Minimum proof:** transcript screenshot/audit.

#### A11Y-04 — Pause or stop autoplay

- **Gate/priority/layer:** G4 / P1 / `browser`; execution `supervised`; critical `no`.
- **Requirements:** PLATFORM-005.
- **Preconditions:** Tutor speaks 10+ seconds.
- **Steps:** Stop audio via keyboard.
- **Expected / FAIL oracle:** Immediate reachable stop; no trapped autoplay.
- **Minimum proof:** screen-only UI observation and live audio-stop attestation; no audio recording.


### Suite PERF — 7 cases

#### PERF-01 — Warm first audible E2E measured

- **Gate/priority/layer:** G2 / P0 / `benchmark`; execution `supervised`; critical `YES`.
- **Requirements:** PLATFORM-003.
- **Preconditions:** 30+ real-device turns on the fixed Qwen/Ollama runtime, frozen setup.
- **Steps:** Capture user speech-end and actual first audible sample in same clock domain.
- **Expected / FAIL oracle:** Raw samples exist, compute p50/p95; targets treated blocking after ADR approval.
- **Minimum proof:** per-turn timing CSV and trace alignment; live observer attestation, no recorded audio.

#### PERF-02 — Barge-in audible stop latency

- **Gate/priority/layer:** G2 / P0 / `benchmark`; execution `supervised`; critical `YES`.
- **Requirements:** PLATFORM-003 VOICE-003.
- **Preconditions:** 30+ intentional interrupt attempts with real mic.
- **Steps:** Start talking during active TTS, mark human speech start and actual stop.
- **Expected / FAIL oracle:** Compute p95; proposed <=300ms only after ADR approval; no post-cancel audio leak.
- **Minimum proof:** raw timing rows, event trace, live observer attestation; no recorded audio.

#### PERF-03 — 30-minute soak and repeated 20 sessions

- **Gate/priority/layer:** G4 / P0 / `benchmark`; execution `supervised`; critical `YES`.
- **Requirements:** PLATFORM-003.
- **Preconditions:** Real approved device/browser/network.
- **Steps:** Run 30min unscripted, then start/end 20 times.
- **Expected / FAIL oracle:** No memory growth leak, stuck 409, stale tracks or response leakage.
- **Minimum proof:** RAM/CPU monitor and session event log; redacted UI screenshots with no session audio/video or retained transcript.

#### PERF-04 — Failure/latency under resource pressure

- **Gate/priority/layer:** G4 / P0 / `benchmark`; execution `supervised`; critical `no`.
- **Requirements:** PLATFORM-003.
- **Preconditions:** Actual WSL/Debian CPU/RAM telemetry.
- **Steps:** Run real STT+LLM+TTS concurrent processes at approved single-session limit.
- **Expected / FAIL oracle:** Within resource ceiling; latency measured; OOM/restart safe.
- **Minimum proof:** resource telemetry and turn timing samples.

#### PERF-05 — Public ICE/TURN route on two networks

- **Gate/priority/layer:** G5 / P0 / `benchmark`; execution `supervised`; critical `YES`.
- **Requirements:** PLATFORM-003.
- **Preconditions:** Non-tailnet public staging domain.
- **Steps:** Connect 2 real browsers on independent external networks and execute audio test.
- **Expected / FAIL oracle:** Real media route, no Funnel/Tailscale-only assumptions; ICE TURN validation.
- **Minimum proof:** ICE reports and independent observer attestation on external session; no session recording.

#### PERF-06 — Concurrency and load limits

- **Gate/priority/layer:** G5 / P0 / `benchmark`; execution `supervised`; critical `YES`.
- **Requirements:** PLATFORM-003.
- **Preconditions:** GA target concurrency documented in ADR.
- **Steps:** Ramp 1→N real sessions and inject overload.
- **Expected / FAIL oracle:** Capacity SLO, graceful admission control and queues meet signed goals.
- **Minimum proof:** load traces, throughput/latency graphs, ADR.

#### PERF-07 — GA go-live ops rollback drill

- **Gate/priority/layer:** G5 / P0 / `security`; execution `human`; critical `YES`.
- **Requirements:** PLATFORM-002 PLATFORM-006.
- **Preconditions:** Public staging-like environment.
- **Steps:** Kill worker, exercise alert, rollback release, audit consent/deletion.
- **Expected / FAIL oracle:** On-call, rollbacks, audits work within approved SLO; manual signoff.
- **Minimum proof:** incident rehearsal, signed security & ops approvals.

---

**Approval:** This is a QA acceptance draft. No PASS claims are made until actual run evidence is supplied and independently reviewed.
