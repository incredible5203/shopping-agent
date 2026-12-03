> **Current review status (2026-12-03):** The [Wesley implementation record](../../notes/wesley-remediation.md) documents the rebuilt candidate, regression results and remaining semantic limits. The [verified decisions](../../notes/wesley-review-decisions.md) preserve the findings against `b7d8c6c`. Historical findings and implementation records below are preserved; their source lines, hashes and counts refer to their original snapshots.

# 과거 감사 기록 — reviewed commit `5e7da36`

> 아래 원 감사 본문은 사용자가 작성한 과거 snapshot으로 보존했다. 줄 번호·SHA·검사 수는 해당 시점에 관한 기록이다. 후속 검증 정정과 적용/검증 상태는 문서 끝의 부록을 읽어야 하며, 원문의 결론을 현재 후보의 상태로 그대로 적용하지 않는다.

# Code review: `mixed_adaptive` (혼합 적응형)

| | |
|---|---|
| Reviewed artifact | [`agent.py`](agent.py): 131,652 bytes, SHA-256 `2f1d744f…096e` (matches `registry.json`) |
| Development baseline | [`baselines/v1/agent.py`](baselines/v1/agent.py) (`mixed_adaptive.v1`) |
| Design inputs | [README.md](README.md), [AGENTS.md](../../AGENTS.md), [strategy-families-ko.md](../../notes/strategy-families-ko.md), [competition-requirements-and-variants-ko.md](../../notes/competition-requirements-and-variants-ko.md), [child-integration-and-validation-ko.md](../../notes/child-integration-and-validation-ko.md), [strategy-engine.md](../../notes/strategy-engine.md); upstream contract in `public/oro/docs/miner-guide.md` |
| Date | 2026-12-03 |
| Method | Full static read of the bundle, plus offline probes against the bundle with a stubbed `ProxyClient` (no network, no inference, no practice run). No code or documentation was changed. |

Line numbers like `L1747` refer to this folder's `agent.py`. The three family bundles are identical apart from L3. Fixes belong in the shared modules (`profile_support.py`, `strategy_engine.py`, `clarification.py`, `mining_runtime.py`), followed by `prepare_miners.py`.

---

## 1. Verdict

- **The state model this family depends on is implemented.** Requirement, procedure, candidate and cart revisions are separate. A quantity-only cart change invalidates repeatable approvals. Stale facts are cleared only by newer observations. Approvals are bound to the exact `(tool, args)` and the fresh reply. Steps and questions are reserved for dependent duties and re-approval.
- **This family is the most exposed to the shared liveness defects.** It refreshes the plan every 2 steps and on every message or cart event, so it makes the most planner calls. Any malformed planner reply crashes the episode (S1), a failed inference crashes it (S2), and there is no wall-clock reserve while the context grows with every observation (S3). S1 and S3 are rated **Critical** here.
- **Change handling (the family's selling point) over-invalidates.** Any flagged change, including a shopper-only revision, marks every fact of every candidate stale (S11). And the approval flow these tasks need can be silently dropped (S4) or wiped by a rejected buy proposal (S5).
- **The Ken mechanisms are only partly present.** The question plan is implemented. Negation is weak (S8). Reference and compatibility requirements are not wired into the live adapter (F4). The REIGN-style review cache is written but never read (F5).
- **The family identity is thin.** It differs only in work order (`refresh→question→verify→compare→retrieve`, L638), sample target (5) and refresh interval (2 steps, L1172). The planner never sees the family or the sample target.

---

## 2. What is actually family-specific

| Setting | Value | Where | Effect in the running agent |
|---|---|---|---|
| `POLICIES['mixed_adaptive'].work_order` | refresh, question, verify, compare, retrieve | L638 / `strategy_engine.py:248` | `prioritize_work` (L1080) puts re-reads and optional questions ahead of other optional work. Required items always go first. |
| `FAMILY_SETTINGS.samples` | 5 | L1172 / `mining_runtime.py:22` | Passed only to the fallback actor prompt (L1923), not to the planner (L1900). It is capped by `max_steps - reserve - 1`, where `reserve = max(3, (max_steps+2)//3)` (L1878-1879). |
| `FAMILY_SETTINGS.refresh_interval` | 2 | L1172 | Refresh every 2 steps. In practice it is more often, because `process_dirty` is set after every message, cart action and watched-revision change (L1715-1725). |

---

## 3. Design conformance (README bullets and the family rows in strategy-families §4 and competition-requirements §2)

Legend: ✅ implemented as described · ◐ partially implemented or depends on the LLM · ✗ not implemented or not wired

| Design item | Status | Evidence / notes |
|---|---|---|
| REIGN: 현재 세계의 검색·변경·최종 점검 (search, change handling and final check in the current world) | ◐ | Buy and decline force a fresh plan (L1940-1942) and pass the deterministic guard (L1808-1846). Change handling is global rather than targeted (S11). The REIGN-style review cache is never read (F5). |
| Ken: 질문 계획 (question plan) | ✅ | `ClarificationLedger` with observed-field questions, hints, item balance and answer provenance (L1114-1163, L1410-1463). |
| Ken: 부정 조건 (negative conditions) | ◐ | `ne` and `one_of` exist, but exact string semantics let near-synonyms pass a `ne` constraint (S8). |
| Ken: 호환 및 참조 요구 (compatibility and reference requirements) | ✗ | The engine has `Constraint.reference` (L486, L784-788), but `LivePlan` never builds one (L1295). There is no compatibility relation input, and `unit_scales` is never supplied (F4). |
| 요구·절차·장바구니 revision 분리 (separate requirement, procedure and cart revisions) | ✅ | `requirement_revision`, `procedure_revision`, cart signature and per-candidate `revision` (L652-660, L999-1007). |
| 최신 증거만 stale 상태 해제 (only newer evidence clears stale state) | ✅ | `field_steps` / `sku_field_steps` / `offer_floors` compared against `event_floor` (L1572-1576, L1615-1631). Search rows can't refresh opened products (L1683). |
| 수량 변경 뒤 승인 재요구 (re-approval after a quantity change) | ✅ | The cart signature includes quantity (L1002), and dependents are invalidated transitively (L1042-1052). Side effects in the guard can also trigger this spuriously (S5). |
| 질문 및 종료 예산의 의존관계 예약 (reserve question and finishing budget for dependencies) | ◐ | Steps and questions: `schedule` (L1054-1078) plus the reservations in `guard` (L1760-1787). Wall-clock time is not reserved (S3). |
| 5개 초기 표본 (5 initial samples) | ◐ | Advisory only, and only reaches the actor (F1). |
| 변경·질문 우선 큐 (change- and question-first queue) | ✅ | Work order above. |
| Question ledger: observed keys, hints, item balance, answer provenance | ✅ | As above. Weak points: question wording and a single attempt per property (S18). |
| 필수 승인 예산을 보존하는 단일 속성 질문 (one-property questions that keep the approval budget) | ✅ | L1781-1787. Question actions can never carry a `procedure_id` (L1251, L1644-1646). |
| Current price/quantity eligible/excluded/pending | ◐ | Works, but quotes invalidate each other (S12), and cart pre-add needs a parseable price in an exactly matching unit (S7). |
| Declared final cost bound to exact cart and revision; stale search prices not restored | ✅ | L1465-1529, L1683. |
| competition-requirements §2 mixed: 고객 개정 (only explicitly withdrawn requirements are removed) | ◐ | Drops need a grounded non-query shopper source (L1272-1274). A *rewrite* that cites any later message can still relax a query requirement (S19). |
| competition-requirements §2 mixed: 가격·재고 변동 (invalidate affected candidates, ranking, cart, approval) | ◐ | Invalidation happens, but it is global (S11). |
| competition-requirements §2 mixed: 승인·설명·거절 절차 (approval, explanation and decline procedures) | ◐ | Approval binding is correct. Its liveness is fragile (S4, S5). Decline is nearly unreachable (S13). |
| AGENTS.md: terminal gates, no replay, size limit, no tables | ✅ | Same as the other families. |

---

## 4. Gaps specific to this family

**F1. The sample target of 5 does not drive behaviour (Medium).** The planner builds the queue without knowing the target, and the actor only sees it when the queue is empty.

**F2. Planner call volume is the highest of the three (Critical, compounds S1-S3).** With a refresh every ≤2 steps plus a refresh after every message, cart action and buy attempt, a 20-30-step task can need 15-30 planner calls. Each call sends the full observation history with up to 5000 output tokens, under a 270 s deadline and an 80-call cap. Every one of those calls is also a chance for S1 (malformed reply) or S2 (single failed attempt) to end the episode. *Measure* seconds and calls per task on the practice world before anything else.

**F3. Change handling is coarse (High, see S11).**
- Any entry the planner places in `changes` triggers `note_event()` with no keys (L1348). Every attribute, price, stock and seller value of every candidate becomes stale, `event_floor` moves to that step, and every product must be re-opened before it can be eligible.
- A shopper revision such as "make it blue instead" doesn't change store facts, yet it costs a full re-read of the catalog.
- Changes are only detected when the planner quotes them from a new observation. Price or stock changes visible in a re-read do propagate without a flag, through revision tracking (L1723-1725).

**F4. Reference and compatibility requirements are not wired (Medium).** A request like "the same size as the one I bought" or "compatible with model X" can only be handled if the LLM turns it into a scalar after opening the referenced product. The planner prompt says to keep references unresolved, but no field carries them, so the requirement is either missing (and `requirements_complete` should then be false, which blocks the finish) or guessed. The design acknowledges this as future work (competition-requirements §5).

**F5. The REIGN-style review cache is dead code (Low, informational).** `cache_review` is written after a successful guard (L1845), but `has_review` (L1096) is never called. Final checking is fully deterministic. That is safe, but there is no review "against competing options" as listed in strategy-engine.md for REIGN.

**F6. Questions come first, so S18 matters more here (Medium).** Questions run early, so their wording ("For requested item 1, do you have a requirement for <raw key>?") and the single attempt per property decide whether a hidden need is found. A hidden need that is missed scores 0 under the upstream contract.

**F7. S19 is High for this family.** Customer revisions are this family's job, and the design allows removal only for explicitly withdrawn requirements. The code still lets a rewrite citing an unrelated later shopper message change the value or `hard` flag of an original requirement.

---

## 5. Shared-engine findings that affect this agent

The S-numbers are the same in all three family reviews. "v1" says whether the frozen baseline already had the issue.

| ID | Finding | Severity (this family) | v1 | Verified |
|---|---|---|---|---|
| S1 | An unvalidated planner reply crashes the episode | **Critical** | yes | yes |
| S2 | One inference attempt, no degradation path | High | yes | code |
| S3 | No wall-clock reserve; full-history planner context | **Critical** | yes | code |
| S4 | Approval completion is dropped unless `cart_projection` is re-sent | High | yes | yes |
| S5 | The buy guard mutates cart and approval state even when it rejects | High | yes | yes |
| S6 | The first planner value of a protected rule is locked in | High | yes | yes |
| S7 | Money parsing and unit matching are too narrow; cart pre-add now requires them | High | worse | yes |
| S8 | Exact string `eq`/`ne` gives false fails and false passes | Medium | yes | yes |
| S9 | Planner "alternatives" run as a sequence | Low-Medium | yes | yes |
| S10 | The `opening` observation never reaches the planner | Medium | yes | yes |
| S11 | Any flagged change marks every fact of every candidate stale | **High** | yes | code |
| S12 | Cost quotes invalidate each other | Medium | **new** | yes |
| S13 | Decline is nearly unreachable | Medium | yes | code |
| S14 | Terminal-description regex blocks ordinary tools | Medium | yes | yes |
| S15 | The best/cheapest gate needs every candidate resolved plus a coverage proof | Medium | yes | partly |
| S16 | Four withheld actions in a row crash the episode | Medium | yes | code |
| S17 | The profile's new-domain revision trigger never fires | Low (conformance) | yes | yes |
| S18 | Fixed question template exposes the internal item ID and raw keys | Medium | **new** | code |
| S19 | A later message can relax a query-sourced hard constraint | **High** | yes | code |

**S1. An unvalidated planner reply crashes the episode.** `apply()` iterates `patch.get(key, [])` with no type checks (L1266, 1272, 1275, 1306, 1328, 1344, 1345, 1354, 1381, 1385). A JSON `null` raises `TypeError`, and a non-dict item raises `AttributeError`. `json.loads` fails on a reply truncated at `max_tokens: 5000` (L1901-1905). `prioritize_work` calls `float(benefit)` and raises on `null` (L1083). The first and periodic `refresh()` calls (L1906, L1909) are outside the `try`.
*Verified:* `drops`, `requirements`, `work`, `labels`, `changes` and `clarification_results` set to `null` each raise `TypeError`. A truncated plan at the step-2 refresh of a `mixed_adaptive` run raised `JSONDecodeError` out of `run_episode`. Result: "did not finish".

**S2. One inference attempt, no degradation path.** `ProxyClient(timeout=45, max_retries=1)` (L1872) makes a single attempt, where the upstream reference uses 2 retries and a 120 s timeout. Any 429, 5xx or timeout, the 80-call cap and the deadline all raise `RuntimeError` (L1888-1896).

**S3. No wall-clock reserve; full-history planner context.** The deadline is 270 s (L1873) against the upstream 300 s per-task limit. Every refresh sends all raw observations, the tool schemas twice, the previous plan and the profile (L1900). At 500 KB the call raises instead of trimming (L1890). No time is reserved for the finishing action; when time runs out the loop exits without finishing. See F2.

**S4. Approval completion is dropped unless `cart_projection` is re-sent.** The approval reply is a message, which sets `process_dirty=True` (L1720). `completed_procedures` are ignored while the flag is set (L1392). Once a cart exists, only a `cart_projection` in the same patch pointing at `last_cart_source` clears it (L1361-1379, L1396). Until then every iteration refreshes again (L1908) and `terminal_lines` returns `[]` (L1745).
*Verified:* the approval is ignored without the re-sent projection and accepted with it. The planner prompt does not say the projection must be repeated.

**S5. The buy guard mutates cart and approval state even when it rejects.** For buy actions, `guard()` calls `engine.assess_cart` (L1829), which calls `observe_cart(lines)` (L890, L999-1007). That replaces `_cart_keys` with the proposed lines and invalidates every completed `repeat_on_change` approval. The guard also moves `approval_floor` (L1821-1824). This happens even for rejected queue alternatives, or for `[]` while `process_dirty` is set.
*Verified:* a rejected alternative `buy_now(m2)` wiped the approval for cart `m1`, and the real `place_order` then failed with "required process is unfinished". Each spurious invalidation costs another approval message from the question budget.

**S6. The first planner value of a protected rule is locked in.** The first value of `budget`, `money_unit`, `expected_quantities`, `same_seller`, `criteria`, `pareto`, `questions_limit` or `voucher` is frozen (L1329-1342). A later difference without a grounded non-query `rule_updates` entry adds a diagnostic, and the buy guard then refuses for the rest of the episode (L1810).
*Verified:* `money_unit` `'$'` then `'USD'` keeps `'$'` and adds the diagnostic.

**S7. Money parsing and unit matching are too narrow; cart pre-add now requires them.** `measure()` needs a leading number (L468): `"$19.99"`, `"USD 5"` and `"1,299.00"` return `None`. Unit labels must match exactly (no `unit_scales`). New in this candidate, the cart pre-add check requires a resolved price (L1788-1805).
*Verified:* a `USD` price with `money_unit='$'` gives `unknown`.

**S8. Exact string `eq`/`ne` gives false fails and false passes.** `_compare` (L740-770): `ne 'black'` passes "Jet Black", and `eq 'black'` fails it. *Verified.* This is relevant to Ken's negative conditions.

**S9. Planner "alternatives" run as a sequence.** The loop executes queued alternatives one after another until the next refresh (L1910-1920). *Verified.* The 2-step interval limits the damage in this family.

**S10. The `opening` observation never reaches the planner.** It is used only for profile rows and the actor (L1880-1882), not for `sources` or the planner context (L1900). Requirements stated there can't be grounded.

**S11. Any flagged change marks every fact of every candidate stale.** See F3.

**S12. Cost quotes invalidate each other (new).** Each new quote signature bumps the requirement revision and `approval_floor` (L1517-1519). Every other stored quote fails the revision check (L907), and approvals are invalidated too. Installing `cost_policy` discards earlier quote observations (L1471-1472, L1503-1505).
*Verified:* two quotes in one patch leave the older one pending (revision 3 vs 4).

**S13. Decline is nearly unreachable.** Declining requires a coverage proof and every opened candidate at `fail` (L1812-1819). Zero opened candidates or any unknown field blocks it. Unless the decline tool carries a bound procedure, it is scheduled as terminal, so every required non-terminal duty, including a purchase approval, must be complete first (L1774-1777). This matters for the "decline rule" procedures in this family's scope.

**S14. Terminal-description regex blocks ordinary tools.** A description mentioning `checkout`, "place an order" or "end the session" blocks any non-buy tool (L1755-1757).
*Verified:* `add_to_cart` described as "…paid at checkout" is refused.

**S15. The best/cheapest gate needs every candidate resolved plus a coverage proof.** When `criteria` are present, every observed candidate must be resolved, including the product-level key of variant products (*verified*). The choice must be `ranked[:1]`, and coverage must be proven from a typed total and `has_more=false` (L1835-1862).

**S16. Four withheld actions in a row crash the episode.** On the actor path, 4 withheld actions or 3 replies without a tool call raise `RuntimeError` (L1927-1929, L1946-1949).

**S17. The profile's new-domain revision trigger never fires.** `ingest` builds a fresh `Product` each time, so `_domain(record)` is always unknown, `new_domain` (L180) never fires, and labels are lost on re-open. *Verified.* `ToolCatalog.profiling_tools` (L314) is unused.

**S18. Fixed question template exposes the internal item ID and raw keys (new).** See F6.

**S19. A later message can relax a query-sourced hard constraint.** Only rewrites citing `source_id == 'query'` are blocked (L1288). Citing any substring of any later shopper message can rewrite the value or `hard` flag. Soft requirements are ignored by `evaluate` (L780). See F7.

---

## 6. Confirmed working (no action needed)

- Approval is bound to the exact planned `(tool, args)`, including the message text, refreshed after changes, and accepted only from the fresh reply to that action after `approval_floor` (L1253-1256, L1381-1393).
- A "yes" to a property question can't complete an approval. Optional questions reserve re-approval questions and steps (L1781-1787).
- No-preference and unhelpful replies can't delete or overwrite earlier requirements, and they can't be the source of a drop (L1266-1283, L1307).
- A watched cart or reference candidate whose revision changes raises `approval_floor` and sets `process_dirty` (L1723-1725).
- Mutating environment calls are sent once and never replayed (L1959-1961). An ambiguous result stops the run instead of resending the call.

---

## 7. Suggested priority for the next development round

1. Make the run loop survive bad planner replies and failed inference (S1, S2, S16). Add a wall-clock finish reserve and a bounded planner context with a summary of older sources (S3, F2). These matter most for this family.
2. Fix approval liveness and remove side effects from guards (S4, S5). Keep the last valid cart projection, and use `preview_cart` inside `guard`.
3. Scope invalidation to what a change touches: candidate and field for store changes, requirements only for shopper revisions (S11, F3).
4. Require an explicit-withdrawal or revision quote that refers to the same field before an original requirement can be rewritten (S19, F7).
5. Make money parsing robust and allow corrections to protected rules (S7, S6). Make decline reachable when the evidence supports it (S13).
6. Run the practice world comparing `mixed_adaptive.v1` with the current candidate, recording planner calls, seconds per task, and the "changes missed", "process requirement missed" and "did not finish" counts.

## Appendix: offline probe summary

The probes loaded this bundle with a stub `src.agent.proxy_client` and called `StoreProfile.ingest`, `StrategyEngine.evaluate/rank`, `LivePlan.apply/observe/guard/candidate_views/compile_costs` and `run_episode` (`mixed_adaptive` family) with a scripted mock proxy. None of the archived winner code was imported or run.


---

## 검증 정정과 후속 개발 상태

이 부록은 원 감사의 관찰, 그 관찰에서 추론한 영향, 후속 구현을 구분한다. 원문의 심각도는 실제 practice 결과로 검증된 등급이 아니다. 원 감사의 줄 번호·바이트·SHA는 `5e7da36` 시점 대상이며 재생성된 파일의 현재 값으로 인용하지 않는다. 후속 공통 소스 변경은 원래 v1을 보존한 개발 후보 작업이며, 아직 이 부록은 최종 통합 검사 수나 새 제출 파일의 크기·SHA를 확정하지 않는다.

### 원 감사 표현의 정정

| 항목 | 검증된 범위와 정정 |
|---|---|
| S3 / planner 호출 부담 | 원 코드에도 270초 자체 deadline, inference/loop의 8초 cutoff와 외부 300초 한도에 대한 여유가 있었다. 따라서 “wall-clock reserve가 전혀 없다”는 표현은 부정확하다. 다만 남은 필수 절차와 실제 종료 호출을 실행하도록 시간을 배분하는 정책은 없었다. 전체 이력 전달의 비용과 계열별 호출량·실패율은 별도 측정 대상이다. |
| S6 / 보호 규칙 | 진단 목록은 매 `apply()`에서 초기화된다. 따라서 잘못된 patch 하나가 진단 문자열을 영구 보존한다는 설명은 틀리다. 최초의 부정확한 보호 값 자체가 남거나 같은 잘못된 값을 계속 재제출하여 종료가 막히는 문제는 구분해서 다뤄야 한다. 정정에는 실제 최초 요청·도구 계약의 근거가 필요하며 예산·수량을 임의로 완화해서는 안 된다. |
| S8 / 문자열 비교 | 정확한 `eq/ne` 자체는 일반 연산자로서 정상이다. 자연어의 “black”과 실제 “Jet Black”이 같은 요구를 뜻하는지는 속성별 의미 근거 문제다. 전역 substring·동의어·고정 색상 표를 추가하는 해법은 다른 값과 부품별 속성을 잘못 합칠 수 있으므로 채택하지 않는다. 미확인 의미 관계는 명시적으로 unresolved로 두거나 실제 근거로 별도 구조화한다. |
| S12 / 견적 무효화 | 원 구현에서 새롭거나 달라진 견적이 전역 requirement revision을 바꾸어 다른 견적을 stale로 만드는 관찰은 맞다. 그러나 같은 scope·같은 signature의 실제 새 응답으로 다시 결합하면 전역 revision을 더 올리지 않고 여러 견적을 유효하게 복구할 수 있었다. 따라서 “오직 하나의 견적만 유효할 수 있다”는 영구 불가능 주장은 과도하다. 후속 변경은 관련 장바구니·상품·요구·비용 revision의 범위를 명확히 유지해야 한다. |
| S15 / 최적 선택 | 전역 최저가·최적이라는 요청에는 적절한 탐색 범위 증거가 필요하다. 종료를 쉽게 만들려고 이 관문을 삭제하면 안 된다. 검토 대상은 구매 가능한 SKU의 하드 조건·현재 재고·총비용 적격성을 먼저 적용하는 순서, 실제 동률의 동등 취급, 구매 단위가 아닌 parent key의 혼입, 범위를 증명하지 못하는 coverage 자료의 처리다. |
| Pareto | Pareto frontier의 여러 후보 중 하나를 받는 것은 수학적으로 올바르며 그 자체가 “tie handling 미구현”이라는 결함은 아니다. 추가 순서·선호·고객 선택은 실제 요청이나 세계 계약이 요구할 때만 필요하다. 고정 가중치로 임의의 단일 최적값을 만들지 않는다. |
| S17 / 프로필 label | 원 코드에서도 같은 record가 동등하여 교체되지 않는 재열람에서는 label이 유지될 수 있었다. 모든 재열람에서 무조건 유실된다는 표현은 부정확하다. 레코드 교체에 따른 label 유실과 label 설치 시 새 도메인을 감지하지 못하는 경로는 실제 보강 대상이다. 후속 API는 근거 snapshot이 같은 재열람과 무관한 값 변화에서는 label을 보존하고, 근거가 변하거나 사라지면 unknown으로 되돌린다. |
| cache / mixed F5 | `cache_review`는 기록되지만 원 실행 경로에서 `has_review`를 읽지 않는다는 관찰은 맞다. 그러나 criteria가 있을 때 실제 후보를 ranking하므로 “경쟁 후보와 비교하는 검토 자체가 없다”는 해석은 틀리다. 별도 REIGN식 reviewer나 cache 활용은 현재 결정론적 비교와 다른 기능이며 자동으로 도입해야 할 필수 수정은 아니다. |

### 확정된 문제와 안전한 수정 조건

S4, S5, S11, S19는 검토 대상 번들에서 독립 오프라인 재현으로 확인했다. S4는 메시지 후 재계획 필요 상태와 실제 cart 미확인 상태를 나누고 마지막으로 검증한 cart projection을 실제 변경 전까지 보존해야 한다. 기존 메시지를 다시 해석하더라도 새 요구·비용·cart revision 이후의 정확한 승인 응답이라는 검사는 유지한다.

S5는 거절한 대안 검사에서 물리 cart와 승인 원장을 바꾸지 않는 검사가 필요하다. `assess_cart`를 `preview_cart`로 바꾸는 것만으로는 충분하지 않다. 승인 당시 cart·수량·요구·비용 snapshot과 새 구매 제안을 비교하여, cart A의 승인이 cart B를 승인하지 못하도록 해야 한다.

S11은 고객 요구 개정과 상품 사실 변경을 구별해야 한다. 고객 개정에는 요구·절차 상태를 갱신하고, 실제 상품 변경에는 확인된 후보와 필드를 무효화한다. 범위가 불명확한 실제 매장 전체 변경에는 보수적인 전역 fallback이 필요할 수 있다. S19는 어떤 후속 메시지의 substring이 존재한다는 사실만으로 이전 하드 조건의 철회·완화를 허용하지 말아야 한다. 같은 요구를 명시적으로 개정한 근거와 이전/새 값의 연결을 확인하고, 모호한 경우 기존 조건을 보존한다.

### 이번 후속 작업의 구현·검증 구분

> **Historical interim status:** This subsection predates the final `b7d8c6c` integration record below. For remaining defects and the next required changes, use the [Wesley review decisions](../../notes/wesley-review-decisions.md).

- **공통 소스에 적용한 profile/clarification API:** `StoreProfile.set_label()`은 실제로 연 상품의 정확한 근거 필드와 snapshot을 저장한다. 동일 근거의 재열람은 label을 보존하고 근거 변경·소실은 unknown과 재검토를 만든다. 실제 label 설치 시 known domain과 새 도메인을 갱신한다. 고정 상품/도메인/속성 표는 추가하지 않는다.
- **공통 소스에 적용한 표시·재질문 API:** 정확한 내부 item/field 키와 별개로 실제 요청·관측에 근거한 표시명을 받는다. 관측 근거가 없는 의미 치환은 채택하지 않으며 기본 property 표시는 대소문자 경계·밑줄 등 typography만 정리한다. 실제 `unhelpful` 답의 출처를 지정한 경우에만 최초 질문 뒤 한 번의 재표현을 허용한다. answered/no_preference와 세 번째 시도는 허용하지 않는다. 매 실제 시도는 라이브 예산·필수 승인·종료 예약 관문을 다시 통과해야 한다.
- **계열별 연결:** optimizer의 비교 관련 질문 우선도는 현재 요청의 실제 criteria 필드에만 적용한다. 고객 힌트와 품목 균형은 유지한다. 표시명·retry 출처·가족 정책을 라이브 어댑터에 연결하는 작업 및 다른 공유 엔진/실행 루프 수정은 통합 검증 대상이다.
- **최종 상태:** 위 API의 독립 회귀와 전체 제출 후보의 검증은 구별한다. 최종 빌드·통합 검사 결과·정확한 바이트/SHA·미해결 범위는 최종 작업 보고와 등록부를 기준으로 확인해야 한다. 원 감사의 “Verified” 열이나 이 부록의 구현 설명은 practice 승률 개선·서버 제출 승인·새 기준본 승격의 증거가 아니다.

혼합 적응형의 F1/F2는 planner에 family·표본 목표를 전달하지 않았던 사실과 호출 부담의 가설을 구분한다. F3/F7은 S11/S19의 공통 소스 문제다. F4의 engine reference 기능은 라이브 참조/호환 그래프의 완전한 연결을 뜻하지 않으며 관측 근거를 가진 제한된 adapter 보강으로 다뤄야 한다. F5는 캐시 미조회이지 ranking 부재가 아니다. F6의 원시 질문 문구·단일 시도는 후속 표시/제한 재표현 API로 보강하지만 hidden-needs 검출률 개선은 측정하지 않았다.


## 현재 개발 후보의 최종 반영 결과

이 절이 위의 작업 중 상태를 갱신한다. 원 감사는 `5e7da36` 당시 기록으로 계속 보존한다.

- S1/S2/S3/S9/S10/S16: patch 원자 검증, 추론 전용 제한 재시도, 근거를 보존하는 제한 문맥, 실제 opening 출처, 대안 재계획과 종료 시간 배분을 연결했다.
- S4/S5/S12: 승인 fingerprint와 부작용 없는 구매 검사, cart 없는 직접 구매의 검증된 제안 lines, 독립적인 복수 견적을 연결했다.
- S6/S7/S8/S11/S19: 근거 있는 규칙 정정, 관측된 숫자 형식·단위·참조, 필드별 변경 시점, 조건·절차별 개정 권한을 연결했다. 정확 eq/ne를 전역 부분 일치로 바꾸지 않았다.
- S13/S14/S15: 구매/거절별 절차, 빈 검색·품절·예산 초과의 거절 근거, 동작에 따른 종료 판정, 실제 구매 적격성 후 순위 및 최상 동률 처리를 연결했다. 최적성 증거 관문은 유지한다.
- S17/S18 및 계열 연결: 근거 기반 프로필 재검토, 표시명·실제 unhelpful 답에 대한 제한 재질문, planner의 family·표본 안내와 대기 질문의 우선도 보완을 연결했다.

전체 변경·정정·미구현 범위는 [리뷰 보강 기록](../../notes/review-remediation-ko.md)을 따른다. 의미 추출의 모델 의존, 일반 호환 그래프·전역 장바구니 최적화·일반 서버 TTL·원자적 결제 상한은 남은 범위다. 실제 practice·유료 추론·실전 제출 및 보관 winner 실행은 하지 않았다.

검증: 오프라인 **344개 통과**(기존 226개에 리뷰 회귀 118개 추가). 현재 `agent.py`: **172,789 UTF-8 bytes**, SHA-256 `1fead359ca03308cc660493427dd9394e23e7a7e0f75125d3143cd419504ea79`. 내부 한도 900,000 bytes 미만이며 `mixed_adaptive.v1`는 변경하지 않았다. [검사·소스 해시](../../notes/offline-validation.json), [등록부](registry.json)를 함께 확인한다.
