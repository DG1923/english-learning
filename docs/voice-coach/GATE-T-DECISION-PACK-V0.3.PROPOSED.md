# Voice Coach — Gate T Decision Pack v0.3 (PROPOSED / OWNER REVIEW)

**Date:** 2026-11-08  
**Branch:** `feature/livekit-web-integration`  
**Status:** `OWNER_REVIEW_REQUESTED__ALL_V0_3_OPEN_UNAPPROVED`. **NO GATE PASS; NO IMPLEMENTATION AUTHORIZATION.**  
**Authority:** latest owner-approved Voice Coach Blueprint and append-only `docs/documents/DECISIONS.md`; this pack proposes resolutions for the seven blocker groups enumerated in [Acceptance Contract v2](ACCEPTANCE-V2.REVIEW.md).  
**Audience:** product owner (policy choices), independent QA (test oracle/methodology), architecture/security (compatibility/privacy).  
**Date/versions are planning metadata, not test execution.** No device, service, model, load or privacy experiment ran when this file was authored.

## 0. Frozen decisions — do not ask the owner to choose again

- **Runtime/architecture direction:** LiveKit WebRTC/agent; Ollama with **fixed Qwen2.5 0.5B** tutor model; Edge TTS for outgoing speech.
- **STT:** Chrome Web Speech as initial **authoritative** recognition source, behind a swappable `SttProvider` interface. Do not start another server STT model on the approximately **4 GiB CPU-only WSL machine**; future server STT migration is a separate decision. Chrome recognition can be network-dependent/cloud-backed — never promise browser offline support.
- **Physical G50:** Windows 11 25H2 x64; newest and immediately preceding **Chrome Stable**; USB mic/headset vs integrated mic/speakers = **W1–W4**. Freeze exact Chrome/build/device identities at test time; previous Stable unavailable means BLOCKED, not silently substituted.
- **Sample:** **200 attempted real learner turns**; **50 per G50-W1/W2/W3/W4**, failed/timeout attempts retained. The split across two network *profiles* is not approved yet.
- **Two network categories:** local baseline + constrained. Exact emulator settings still OPEN.
- **Latency:** speech-end → **first physically audible AI sound**, pooled p95 target **≤2 s**, report per-stratum p50/p95 with failures and missing samples separately.
- **Interruption/echo:** ≥95% scripted intentional barge-ins accepted; old audible tutor audio stops at p95 ≤500 ms; ≥95% negative echo/noise controls do **not** produce a false learner turn.
- **Disconnect:** 100% no resurrected old session and no duplicate responses for deterministic scripted **confirmed** disconnect cases; exact confirmation timing OPEN.
- **Priority:** manual end > confirmed disconnect > expiry > new learner turn. First tutor audible speech begins timer; Pause freezes both practice and countdown; normal expiry may show **visual-only** report; manual end/confirmed disconnect never auto-generate report.
- **Scoring:** Fluency 40/35/25, Clarity 50/30/20, Grammar 45/35/20, Vocabulary 45/30/25, Natural Expression 40/35/25, baseline subcriterion weights subject to independent review. Overall **unweighted arithmetic mean** of valid skill scores, `n/6`; `n=0` N/A. Pronunciation N/A absent validated acoustic evidence. ≥60 seconds valid learner speech for session scoring eligibility. Dual-blind experts stratified A1–B2/topic + adjudication.
- **Privacy:** separate transcript/report and calibration opt-ins both OFF by default; opt-in retention ≤30 days; no persisted raw audio; delete application-controlled text/report stores/caches ≤7 calendar days after authenticated request. Backup/vendor behavior OPEN.
- **Gate exit:** explicitly approved complete contract + requirement↔oracle traceability + independent QA review + separate owner sign-off. L3 real-device and L4 quality evidence required at **Gate V**, not falsely treated as prerequisites already passed for authoring Gate T.

## 1. Seven decisions — summary and approvals requested

Every A/B/C option below is a **candidate**, not the user's choice. “Recommendation” means engineering/QA recommendation **ONLY**. A numerical value in this document is **not a frozen criterion** until the owner explicitly approves the option and its outstanding dependency list.

| Group | Decision the owner needs to make | Recommended candidate | Key remaining independent proof | Affected scenarios |
|---|---|---|---|---|
| GT-01 | Define constrained network + how 200 attempts span profiles | **B: reproducible moderate network**, 25 attempts/profile/device | emulator calibration, Browser STT remote dependency and representative household network | SC-01, SC-16 |
| GT-02 | Missing/timeout policy, allowed failed turns and latency sample sufficiency | **B: latency and availability separate, max 5% non-success**, min sample rule | calibrate physical observer timestamps; test statistical uncertainty | SC-16 |
| GT-03 | Exact intentional interruption vs AI echo test cohorts | **B: balanced scripted positive/negative with quiet/noisy strata** | headset vs speakers, recording-free event annotation, Chrome AEC accuracy | SC-02, SC-03 |
| GT-04 | Disconnect confirmation and reconnect behavior | **B: bounded reconnection grace before terminal confirmed disconnect** | LiveKit events, browser page-close, unreliable network injection | SC-08 |
| GT-05 | Timer, pause, expiry, retry and near-simultaneous events | **B: server-authoritative event reducer with deterministic tie-break** | ACK/first-audible trust, timing/race tests, exact allowed active turn | SC-08, SC-13 |
| GT-06 | Skill validity, expert sample size and tolerance | **B: stratified calibration with independent dual review and pilot** | expert rubric agreement, STT accent bias, score reliability | SC-07, SC-14 |
| GT-07 | Browser/Edge disclosure, opt-ins, backups and data deletion | **B: minimal data, explicit provider notice + enforceable storage cleanup** | provider legal/terms and data flow, backup mechanics, opt-out proof | SC-10, SC-12 |

**Cross-cutting closure requirement (GT-08 traceability, NOT a new eighth product-choice group):** independently verify the full Blueprint→AC-01..23→SC-01..18→test layers→positive/negative oracle→owner decision matrix; no orphan mandatory requirement. Gate T final requires explicit QA and owner sign-off. This pack proposes seven decisions; the traceability review is a mandatory exit task, not a hidden eighth approval.

---

## GT-01 — Network profiles, allocation and reproducibility

**Already approved:** baseline and constrained categories, two Chrome Stable × two audio configurations, 50 attempts each.

| Option | Candidate configuration / allocation | Benefit | Risk/trade-off |
|---|---|---|---|
| A — Minimal | Baseline LAN/Wi-Fi with measured native behavior; constrained **e.g.** 150 ms additional RTT, 1% packet loss, 1.5 Mbps uplink/3 Mbps downlink; 40 baseline + 10 constrained per G50 row | Most observations represent ordinary case; less artificial loss | Only 40 constrained attempts across all devices; weak evidence about p95 under poor networks |
| **B — Recommended** | Baseline measured; constrained **illustrative proposal** 150 ms RTT, 30 ms jitter, 1% random packet loss, 1 Mbps up / 3 Mbps down; **25 baseline + 25 constrained per device row** (100 each profile in total) | Balanced reproducible comparison and enough per-route visibility | Tighter per-device+profile cells (n=25) limit reliability inference; simulator may not throttle browser STT's external service equally |
| C — Aggressive | Constrained **illustrative proposal** 300 ms RTT, 50 ms jitter, 3% packet loss, 0.5 Mbps up / 1 Mbps down; 25/25 profile split | Stress protection under severe degraded network | May make p95 2 s target unrealistic; mixes infrastructure failure with product quality and can overfit a laboratory scenario |

**Recommendation:** **B**, but only if the test controller can capture actual path behavior and Chrome network mode. These exact settings are *candidate values, NOT approved*. Define direction and units unambiguously (round-trip vs one-way, total rate vs added rate; jitter distribution and random seed).

**Candidate PASS/FAIL oracle after approval:** PASS the **network protocol contract** only if network proxy/emulator version, topology and seed are frozen; baseline and constrained each have required 25 attempts in **each** of W1–W4, hardware/build fixed and measured RTT/jitter/loss/rate within a reviewer-approved tolerance. FAIL/BLOCKED if emulation bypasses Chrome remote STT, the actual injected profile differs materially, previous Chrome Stable unavailable, or any row is underfilled without an approved rerun protocol. **This is acceptance-method readiness, not voice performance PASS.**

**Additional research before freeze:** inspect network paths WebRTC media/signaling/Ollama backend/Edge TTS/Chrome Web Speech provider; choose Windows-host vs router/proxy shaping; baseline network capture without audio/text content; calibrate emulator on both Wi-Fi/speaker/headset; determine whether controlled constrained profile reaches browser recognition provider at all. **OPEN:** emulator choice, injection topology, setting tolerance, environment, final owner choice.

## GT-02 — Latency failure ceilings, timeout and censored attempt denominator

**Already approved:** 200 attempted turns split 50×4, pooled p95 speech-end→first actual audible ≤2s, p50/p95 + per-stratum failures, no zero-substituting failed durations.

| Option | Candidate acceptance policy | Benefit | Trade-off |
|---|---|---|---|
| A — Strict | 0 unsuccessful/timeout attempts across all 200; latency p95 ≤2s over 200 valid audible samples | Simple, strongest availability guarantee | Can fail on a single Chrome STT/network transient; sensitive to test setup |
| **B — Recommended** | **Candidate** non-success ceiling **≤5%** attempted turns overall **and** **≤10%** within each W1–W4 row. At least **45/50** actual measurable successful audible observations per row; report pooled and per-network profile latency plus complete failed/censored ledger. If any denominator/clock invalid: BLOCKED, never a PASS | Balances real browser variability with explicit success sufficiency | 5% may still be high for speaking coach; 45/50 per stratum gives uncertain tail estimate, requiring statistical review |
| C — Lenient | Up to **10%** non-success overall, up to **20%** per row; min 40 measured per row; success-only p95 ≤2s | Easier early launch, aids data gathering | Understates repeated learner frustration; a fast-success subset can mask outages |

**Recommendation:** **B as an owner decision candidate only**, not proven feasible or mathematically sufficient. QA must review whether min 45 sample p95 is statistically meaningful before owner freeze; if not, revise sample plan rather than claiming precision.

**Candidate metric definition:** `attempted` includes each scripted real learner intent that the protocol legitimately begins, including missing final, timeout, STT failure, no audible sound, duplicate/stale reply and wrong response. `successful` needs right-turn actual audible speech and calibrated start/end markers. Report `failed_by_reason`, missing onset/offset and censoring as distinct fields; no retry-until-green. Define **observation timeout candidate 10 s** after speech end for failure classification (OPEN, not a latency target and not a maximum permitted p95). `p95` is over successfully measured latencies using a predeclared nearest-rank or interpolated estimator; estimator choice is OPEN. Timeout attempts remain failure, not zero, and their omission from success-only latency must not silently PASS availability.

**Candidate PASS/FAIL oracle after approval:** PASS iff both availability ceiling and p95 criteria hold on complete attempted ledger, all four row sufficiency rules hold, calibrated first-audible markers exist, and per-profile results are reported. FAIL if metrics exceed thresholds. **INCONCLUSIVE/BLOCKED** if clock alignment, sampling, replay, browser STT provenance or missing tests invalidate the denominator — do not relabel setup errors as success.

**Research required:** observer-based vs loopback waveform onset detection without persisted raw audio; Chrome/VAD speech-end observer calibration, clock sync and timestamp drift; STT/Edge provider outages and retry semantics; sample-size/CI, estimator choice, per-network allocation with GT-01, timeout treatment, whether errors in constrained profile may be counted separately but must stay in denominator.

## GT-03 — Barge-in, double-talk, echoes and measurement cohorts

**Already approved:** scripted intentional barge-in ≥95% processed, old agent audible stop p95 ≤500 ms; ≥95% AI-only/noise negative controls cause no false learner turn. Real learner and real playback required L3.

| Option | Candidate setup | Benefit | Trade-off |
|---|---|---|---|
| A — Minimal quiet | 20 intentional interruptions + 20 AI-only controls per audio configuration, quiet room only | Quick engineering smoke | Weak acoustic and language variability; one fail = 5% swing |
| **B — Recommended** | Separate positive and negative cohorts with **candidate 40 intentional interruptions + 40 AI-only/noise controls per audio route** (USB headset and built-in speaker/mic), evenly split quiet vs moderate ambient-noise cases; blinded independent observer labels; double-talk and short filler controls described | Captures true usability vs false-trigger tradeoff and two audio modes | 160 total special trials; additional QA sessions and observer cost. These are **separate experimental cohorts** and do **not** automatically count toward the 200 latency attempts |
| C — Stress heavy | 100 positive + 100 negative per route with quiet/noisy, high-volume loudspeaker and non-native accent stratification | Better tail/false-trigger insight | Large cost and potential confounding; should follow a smaller pilot |

**Recommendation:** **B**, provided QA explicitly defines the numerator and denominator for each cohort. The exact 40-trial counts are **unapproved** and **must not be silently merged** into the 200-turn allocation.

**Candidate PASS/FAIL after approval:** `positive_success` counts only a real learner intent beginning while audible AI output is playing, old audio stops, and the new turn is accepted/answered correctly; success ≥95%. `stop_latency` is timed from independently observed **learner speech onset** to **actual tutor audio stop**, p95 ≤500ms. `negative_success` counts trials with tutor audio/noise but **no human learner speech** that create **zero** phantom learner turn; ≥95%. Report separately by headset vs speaker, environment and Chrome version; no pooled-only hiding. FAIL a trial when human utterance is ignored due to the current `shouldDropFinalTranscript` suppression, a tutor echo triggers a turn, stale audio continues, or the timestamp lacks independent observation. Trial validity/stop-timestamp methods remain OPEN.

**Research required:** evaluate Chrome hardware/browser AEC and Web Speech interim/final behavior when AI speaking; headset vs speakers, volume and distance, scripted L1/L2 echo controls vs real L3 annotation; independent measurement without persistent audio; distinguish true barge-in from “uh-huh” backchannel; verify LiveKit text turn and audio cancel path on pinned SDK. Do not claim native LiveKit interruption automatically solves Chrome browser-STT echo.

## GT-04 — Disconnect detection, graceful reconnect and confirmed termination

**Already approved:** after confirmed disconnect, **100%** of deterministic scripted runs must not resurrect the old session or duplicate the reply; manual end > confirmed disconnect > expiry > new turn; early end/disconnect no report.

| Option | Candidate debounce/behavior | Benefit | Trade-off |
|---|---|---|---|
| A — Immediate | Any LiveKit disconnected indication terminates session immediately | Simple, prevents stale sessions quickly | Brief Wi-Fi hiccups unnecessarily end practice |
| **B — Recommended** | **Candidate 5-second grace** for transient reconnecting transport state; during grace suspend acceptance of fresh turns and prevent stale AI output; if recovered with same authenticated session before deadline, resume; otherwise atomically confirm disconnect and mark old session terminal | Better for flaky household internet; bounded and testable | More difficult race logic, split-brain prevention and timer semantics; may still be too slow/fast for Chrome STT |
| C — Longer grace | Candidate **15-second grace** with reconnect/re-auth as needed | More tolerant of bad networks | More ghost-state, cost and confusion; risks violating end/expiry UX if not handled carefully |

**Recommendation:** **B as a proposal only**, and *do not permit reconnect after confirmed disconnect*. On browser close/unload, immediate explicit user end can bypass grace only if authenticated and observed; do not rely solely on unreliable `pagehide` beacon. If API/LiveKit states disagree, server session state remains authoritative; no zombie `active_session_id`.

**Candidate PASS/FAIL after approval:** 100% across a **candidate >=30 deterministic fault-injection cases** (not yet approved): short drops shorter than grace, drop at grace boundary, persistent outage, tab close, client rapid reconnect, pause/expiry concurrency, duplicated end notification, agent shutdown and API restart. No old-session resurrection, no repeated model response, no auto-report for confirmed disconnect, no stuck session guard. Measure detection vs confirmation times and bounded cleanup. Missing or non-deterministic event evidence = BLOCKED, not PASS.

**Research required:** actual LiveKit/Chrome connection state event ordering, ICE/network failure detection vs true disconnect, FastAPI session transaction/atomicity, browser-only STT `onend` independence, how paused timer behaves during transient loss, whether 5 s is enough under GT-01 constrained profile.

## GT-05 — Timer/pause/expiry/active retry and event-race rules

**Already approved:** options 5/10/15 minutes, start at first actual tutor audible speech, pause freezes practice+timer, manual end and confirmed disconnect no report, normal expiry visual-only report, finish safe current turn but never begin another coaching cycle; event precedence manual end > confirmed disconnect > expiry > new turn.

| Option | Candidate authoritative behavior | Benefit | Trade-off |
|---|---|---|---|
| A — Browser-centric clock | Browser reports first playback and uses a local monotonic timer, backend reconciles on event sync | Simple UX and local measurement | browser/tab suspension, tampering or network delays can drift the authoritative session |
| **B — Recommended** | Backend stores authoritative deadline and terminal state; browser sends **attested first-audible observation** and periodically reconciles clock. Reducer applies a deterministic event sequence and approved precedence. Pending retry canceled on expiry; currently active safely bounded turn finishes; pause suspends new turns and output at a specified cancel boundary | Auditable, idempotent across reload/reconnect | First-audible client proof and exact pause/resume semantics require design; cannot naively trust a client timestamp |
| C — Agent/SFU timer | Agent starts timer from TTS playout callbacks, browser mirrors | Avoids some client tampering | TTS “playing”/published is not necessarily audible at device; adds synchronization assumptions |

**Recommendation:** **B** but keep time-of-first-audible measurement and authoritative start handshake OPEN until verified. Avoid timer start at `session.start` or at LLM first-token.

**Candidate transition oracle (to validate with owner):**

| Race | Expected candidate result |
|---|---|
| Pause while AI audibly speaking | Freeze countdown and **pause/stop active playback** without resuming stale audio unexpectedly; exact “resume same chunk vs regenerate” OPEN |
| Pause during learner utterance | Stop accepting/committing new finals until resumed; keep already-accepted turn idempotent; whether in-progress audio is discarded OPEN |
| Normal expiry while learner actively speaking | Allow current bounded utterance to finish; no new question/retry; short optional neutral acknowledgement only if explicitly approved |
| Normal expiry during AI response | Complete the **currently active safe** AI response, no further question/cycle; stuck response subject to timeout, never infinite extension |
| Normal expiry when retry invitation is queued but not accepted | Drop pending retry, produce visual report only |
| Manual end simultaneous with expiry | End immediately, **no report** |
| Confirmed disconnect simultaneous with expiry | End immediately, **no report** |
| Duplicate pause/resume/expiry callbacks | Idempotent state and no double countdown/report |

**Candidate PASS/FAIL after approval:** deterministic reducer tests for every race, no negative remaining time or timer running while PAUSED, terminal session cannot process old audio/finals, no report except normal expiry. Fault injection proves no duplicate close or coaching cycle. **OPEN:** exact tie-break timestamp/ordering, allowed current-turn duration, client ack trust, pause audio resume policy, distinction between queued and active retry, expired-while-offline case.

**Research required:** first-audible observation feasibility without persisted audio, monotonic clock anchoring, LiveKit playout pause/cancel APIs, Chrome background-tab throttle, expected owner UX for incomplete utterance and agent output, recovery interactions with GT-04.

## GT-06 — Valid-score evidence, dual-expert calibration and agreement thresholds

**Already approved:** five text/evidence-capable subcriteria weighted as frozen baseline (Fluency, Clarity, Grammar, Vocabulary, Natural Expression); Pronunciation N/A without validated acoustics; overall simple mean of valid skills and `n/6`, n=0 N/A, ≥60 s **valid learner speaking**, blind two-expert ratings, level A1–B2/topic stratification and adjudication.

**Important limitation:** transcript-only STT may preserve words but lose acoustic pause/rhythm data. Fluency **rhythm** (25%) and continuity/hesitation dimensions may not be valid from text alone, particularly when Browser Web Speech hides timing. **Do not award an unvalidated fluency score just because the rubric weights exist.**

| Option | Candidate study design and threshold | Benefit | Trade-off |
|---|---|---|---|
| A — Small pilot | 40 independently consented sessions, two raters, stratify broad level/topic; proposed MAE ≤12/100 per eligible skill against adjudicated scores | Low-cost first pass | Too sparse across A1–B2 and topics; misleading confidence |
| **B — Recommended staged** | **Pilot 40 cases**, then a **candidate 160 independently consented/evidenced sessions**, balanced across A1/A2/B1/B2 and multiple topics; two blind experts, adjudicate substantial disagreement; candidate per-skill MAE **≤10/100**, within-**±15 points** at least **90%** of eligible cases, plus inter-rater reliability report and by-level breakdown | Better quality control without assuming a large dataset already exists | Expert costs; MAE and coverage thresholds are proposals; need evidence from pilot to choose defensible bounds |
| C — Large strict | ≥400 independent cases, by-level/topic/accent strata; proposed MAE ≤7/100 and ≥95% within ±10 | Stronger generalization study | Higher cost and likely unattainable with Qwen0.5B/browser STT baseline without improving evidence method |

**Recommendation:** **B as research-first proposal**, with **no expert-dataset size or MAE target approved yet**. Consent is independent; reports must not persist raw audio. If experts need acoustic evidence for a subcriterion, plan an approved **ephemeral live review workflow** without storing raw audio or remove that skill until valid. Never claim acoustic expert validation using transcripts only.

**Suggested validity rules (PROPOSED):**
- Valid speech time calculated from a verifiable learner-speech event stream, excluding AI speech, silence, STT failures and repeated transcript duplicates; device timestamp provenance required. If unreliable, score eligibility = N/A rather than guess `>=60s`.
- For each skill, a validity predicate must require minimum **independent observable evidence**; no score from hallucinated content. For fluency rhythm, require reviewed timing/acoustic evidence or mark that dimension/skill N/A under a separately agreed formula (do not silently renormalize previously approved weights).
- For each score, store schema/rubric version, `evidence_status`, `source_type`, `n/6`, textual explanation and error reason if N/A; log without raw audio and only persist authorized text/report.
- No phoneme/pronunciation number from STT transcript or IPA model output.

**Candidate PASS/FAIL after approval:** L1 exact rubric arithmetic, missing-skill handling, `n=0`, <60s and baseline comparison tests all pass; L4 pilot+benchmark independent dual blind agreement and adjudication satisfy *approved* MAE/coverage/stratification; per-level bias and rater disagreement reported. Invalid or absent acoustic evidence must not become a number; if valid data insufficient, **N/A and calibration INCONCLUSIVE**, not scoring PASS.

**Research required:** expert rater calibration and conflict tolerance, balanced topic/level/accent sample plan, availability of consented artifacts without raw-audio retention, whether Chrome STT exposes auditable pause/rhythm cues, sample independence, measurement CI, score drift across model/prompt updates. `160`, `10/100`, `90%`, `±15` are **candidate values, not approvals**.

## GT-07 — Privacy UX, Chrome STT/Edge TTS disclosures, backups and audit retention

**Already approved:** two explicit independently selectable opt-ins, **both OFF by default**: (1) transcript/report storage ≤30 days, (2) calibration use. Raw learner audio never persisted; authenticated delete app-controlled text/report stores and caches ≤7 calendar days. No claim that local app controls third-party retention.

| Option | Candidate policy | Benefit | Trade-off |
|---|---|---|---|
| A — Minimal legal baseline | Separate OFF opt-ins plus short provider notice; delete live DB/cache within seven days; backups handled by normal lifecycle | Lowest UI/ops cost | Risk of vague provider processing and undeclared stale backup restore |
| **B — Recommended** | Just-in-time, plain-language notice before starting mic: Chrome Web Speech *may use a browser-provider cloud service* and Edge TTS sends **tutor text** for speech synthesis; separate OFF transcript/report and calibration opt-ins. Encrypt/store only permitted text, purge app DB/cache within 7 days, enforce ≤30-day app text retention. Backups: **candidate deletion tombstone + restore-time suppression + defined backup rotation proof**, with distinct backup propagation SLA to be owner/technical reviewed | Good user comprehension and auditable deletion boundary; preserves low RAM/browser-first architecture | Requires consent UX, backup inventory, restore tests and real provider legal review |
| C — Privacy restrictive | No optional transcript/report persistence at all, no calibration program; text only transient in memory; deny voice if Chrome browser mode requires unapproved third-party processing | Minimizes stored content | Removes progress history/calibration; external provider processing still needs disclosure; not the currently selected opt-in product |

**Recommendation:** **B**, without inventing Chrome STT or Edge TTS vendor retention terms. **Backup deletion delay is still OPEN**: distinguish app-controlled active stores/caches (approved ≤7-day SLA) from immutable/disaster recovery backups, third-party processors and security logs. Never present “deleted everywhere” without evidence.

**Proposed consent copy (for review, NOT legal approval):**

> “Chế độ luyện nói sử dụng tính năng nhận dạng giọng nói của trình duyệt Chrome. Tùy cấu hình, âm thanh có thể được xử lý bởi dịch vụ của nhà cung cấp trình duyệt. Ứng dụng gửi nội dung phản hồi của gia sư tới dịch vụ Edge TTS để tạo giọng nói. Ứng dụng không lưu bản ghi âm của bạn.”

> “Lưu transcript và báo cáo để xem lại trong tối đa 30 ngày” — OFF by default.

> “Cho phép sử dụng dữ liệu đã đồng ý cho hiệu chỉnh chất lượng đánh giá” — OFF independently by default, with specific scope and withdrawal notice to be refined.

**Candidate PASS/FAIL after approval:** test opt-out *before any persistence*; consent version, grant/revoke events with authorization; reject storage when OFF; expiry/purge within 30 days; authenticated deletion API reliably removes app-managed records/cache within 7 days and prevents reappearance from restore; backups receive documented lifecycle and restoration suppression; security logs do not leak transcript/raw-audio; negative tests for unauthorized request and changed consent; complete external recipient/data-flow/terms and privacy notice sign-off. FAIL if data is stored without consent, raw audio persisted, deletion impossible in app stores or external processing misleadingly described. **OPEN:** backups retention/propagation bound, third-party TOS/data handling, final UX copy, exact audit log retention and redaction.

**Research required:** Chrome Web Speech remote processing terms/current Stable behavior; online `edge-tts` community client licensing and service availability/terms; enumerate DB, caches, logs, traces, browser local state, backups and analytics; deletion tombstone/restore architecture; consent granularity (transcripts vs reports, calibration withdrawals) and security/privacy/legal reviewer.

---

## 2. Decision ballot for owner (one choice in each row, or DEFER)

| ID | Options (none preselected as owner decision) | Recommendation | Owner selection | Review status |
|---|---|---|---|---|
| GT-01 | A minimal / B balanced / C aggressive / DEFER | B | **OPEN** | Unapproved |
| GT-02 | A zero failures / B ≤5% overall + ≤10% per device / C ≤10% overall + ≤20% per device / DEFER | B | **OPEN** | Unapproved |
| GT-03 | A quiet small / B positive+negative balanced / C stress heavy / DEFER | B | **OPEN** | Unapproved |
| GT-04 | A immediate / B 5-second grace / C 15-second grace / DEFER | B | **OPEN** | Unapproved |
| GT-05 | A browser clock / B server authoritative with observed audible handshake / C agent clock / DEFER | B | **OPEN** | Unapproved |
| GT-06 | A 40 pilot / B 40 pilot then 160 cases / C ≥400 cases / DEFER | B | **OPEN** | Unapproved |
| GT-07 | A minimal / B explicit provider notice + backup tombstone / C no persistent optional data / DEFER | B | **OPEN** | Unapproved |

**Owner approval template (does NOT itself mean approval):**  
`GT-01=B; GT-02=B; GT-03=DEFER; GT-04=B; GT-05=B; GT-06=DEFER; GT-07=B. Approve only explicit proposed option values; preserve all OPEN technical research/verification requirements; do not PASS Gate T.`

## 3. Research/verification work independent QA must complete

| Package | Owner | Required output before Gate T freeze |
|---|---|---|
| Q-01 Network | QA + architecture | network emulator configuration + route coverage (Chrome cloud STT/LiveKit/Edge), physical calibration traces without audio, verified allocation |
| Q-02 Metrics | independent performance QA | timestamp/clock protocol, censored timeout algorithm and approved failure threshold, sample sufficiency/uncertainty review |
| Q-03 Acoustics | independent device QA | positive/negative trial scripts, onset/stop measurement, noise/speaker conditions, barge-in+echo oracle |
| Q-04 Lifecycle | backend/agent tech reviewer | LiveKit/Chrome disconnect transitions, fault-injection truth table and confirmed-disconnect criteria |
| Q-05 Timers | product+QA | exhaustive race/priority table, first audible timer signal contract, paused playback semantics, retry expiry |
| Q-06 Scoring | independent English-teaching specialists | stratified, consent-compatible expert dataset plan, validity predicates and agreed score tolerance |
| Q-07 Privacy | security/privacy reviewer | processor/vendor terms, consent copy, retention/deletion/backups log inventory, restore suppression tests |
| Q-08 Traceability | independent QA lead | latest Blueprint→AC-01..23→SC-01..18→test oracle and evidence matrix, no unassigned mandatory requirement |

Research reports are **NOT RUN** here. They do not have to contain 200 physical result rows before implementation; they **do** need approved test methods and a realistic plan that can later capture L3/L4 evidence. Keep isolated Gate R experiments separate from Gate T owner approvals.

## 4. Proposed Gate T freeze checklist / anti-bypass

- [ ] Product owner explicitly selects GT-01..GT-07 options (may DEFER, in which case affected blocker stays OPEN).
- [ ] All settings marked OPEN in selected options resolved or specifically declared nonblocking with a reviewed rationale — **no automatic PASS from choosing B**.
- [ ] Q-01..Q-08 evidence and traceability reviewed by independent QA; safety/privacy independently signed.
- [ ] All L1/L2/L3/L4 test design has preconditions, numbered scenarios, positive/negative oracle, captured evidence, denominator, version and failure handling.
- [ ] Explicit owner `GATE_T_APPROVED` applies to the **final contract revision**, separate from approvals of individual option values.
- [ ] Gate R/P and final ADR separately pass prior to authorized production code; Gate V physical tests and release owner sign-off happen after implementation.
- [ ] No document says L3, E2E, load, calibration or security test **PASSED** unless the test actually ran and evidence exists.

**Current state after authoring this file:** `GATE_T_VALUES_PARTIALLY_APPROVED__V0_3_PROPOSALS_OPEN__GATE_T_PENDING`; `GATE_R_PENDING`; `ARCHITECTURE_DRAFT`; `GATE_P_PENDING`; `GATE_E_NOT_AUTHORIZED`; `G50_L3_NOT_RUN`.

## 5. Source of truth and related docs

- [Gate T Acceptance Contract v2](ACCEPTANCE-V2.REVIEW.md)
- [Architecture v2](ARCHITECTURE-V2.REVIEW.md)
- [Voice Coach flows/state v2](FLOWS-STATE-V2.REVIEW.md)
- [Implementation DAG v2](IMPLEMENTATION-DAG-V2.REVIEW.md)
- [Gate T Decision Pack v0.2 historical decisions](GATE-T-OPEN-DECISIONS.PROPOSED.md)
- [Browser-first pluggable STT decision](STT-BROWSER-FIRST-PLUGGABLE-ADR.DRAFT.md)
- [Existing minilab evidence](GATE-R-EXISTING-MINILAB-EVIDENCE.md)
- [Owner Decision Log](../documents/DECISIONS.md)
