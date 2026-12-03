> **Current review status (2026-12-03):** The [Wesley implementation record](../../notes/wesley-remediation.md) documents the rebuilt candidate, regression results and remaining semantic limits. The [verified decisions](../../notes/wesley-review-decisions.md) preserve the findings against `b7d8c6c`. Historical findings and implementation records below are preserved; their source lines, hashes and counts refer to their original snapshots.

# 과거 감사 기록 — reviewed commit `5e7da36`

> 아래 원 감사 본문은 사용자가 작성한 과거 snapshot으로 보존했다. 줄 번호·SHA·검사 수는 해당 시점에 관한 기록이다. 후속 검증 정정과 적용/검증 상태는 문서 끝의 부록을 읽어야 하며, 원문의 결론을 현재 후보의 상태로 그대로 적용하지 않는다.

# Code review: `single_precision` (단일 속성 정밀형)

| | |
|---|---|
| Reviewed artifact | [`agent.py`](agent.py): 131,654 bytes, SHA-256 `9c10e3cb…be13` (matches `registry.json`) |
| Development baseline | [`baselines/v1/agent.py`](baselines/v1/agent.py) (`single_precision.v1`) |
| Design inputs | [README.md](README.md), [AGENTS.md](../../AGENTS.md), [strategy-families-ko.md](../../notes/strategy-families-ko.md), [competition-requirements-and-variants-ko.md](../../notes/competition-requirements-and-variants-ko.md), [child-integration-and-validation-ko.md](../../notes/child-integration-and-validation-ko.md), [strategy-engine.md](../../notes/strategy-engine.md); upstream contract in `public/oro/docs/miner-guide.md` |
| Date | 2026-12-03 |
| Method | Full static read of the bundle, plus offline probes against the bundle with a stubbed `ProxyClient` (no network, no inference, no practice run). No code or documentation was changed. |

Line numbers like `L1747` refer to this folder's `agent.py`. Fixes belong in the shared modules (`profile_support.py`, `strategy_engine.py`, `clarification.py`, `mining_runtime.py`), followed by `prepare_miners.py`. The shared-module locations are listed alongside.

---

## 1. Verdict

- **The documented safeguards are mostly present in the code**: grounded requirement provenance, pass/fail/unknown evaluation, Decimal basket arithmetic, exact procedure binding, a question ledger built only from observed fields, SKU/quantity-scoped cost evidence, and blocking of stale search prices. No fixed product, attribute or unit tables were found.
- **The family identity is thin.** The three family bundles are byte-identical except `BUILD_FAMILY` (L3). This family differs only in its work order (`verify→retrieve→question→compare→refresh`, L638), its sample target (3) and its refresh interval (5 steps, L1172). The planner, which produces most actions, is never told the family or the sample target.
- **Liveness is the main problem, not correctness.** Several shared defects can stop the agent from ever reaching a valid finish, or crash it. Under the upstream all-or-nothing scoring, that is a score of 0 ("did not finish"). The most serious ones: an unvalidated planner reply crashes the episode (S1), approval completion is silently dropped (S4), a rejected buy proposal wipes an existing approval (S5), the first `money_unit` value is locked in (S6), and common price strings don't parse (S7).
- **Accuracy risk specific to this family:** string `eq`/`ne` use exact normalized equality. A `ne "black"` (exclusion) constraint passes for "Jet Black", and an `eq "black"` constraint fails a valid "Jet Black" product (S8). Exact-match and exclusion are this family's core operations.
- Nothing here has been measured live. Most of the issues below were reproduced offline (marked **verified**).

---

## 2. What is actually family-specific

| Setting | Value | Where | Effect in the running agent |
|---|---|---|---|
| `POLICIES['single_precision'].work_order` | verify, retrieve, question, compare, refresh | L638 / `strategy_engine.py:248` | `prioritize_work` (L1080) sorts the planner's `work` queue. Required items go first, then this order, then `benefit`. |
| `FAMILY_SETTINGS.samples` | 3 | L1172 / `mining_runtime.py:22` | `sample_target` (L1879) is passed **only** to the fallback actor prompt (L1923). The planner context (L1900) contains no sample target and no family, so the queue it produces ignores it. |
| `FAMILY_SETTINGS.refresh_interval` | 5 | L1172 | The plan is refreshed every 5 steps, or sooner if `process_dirty` is set (L1908). This is the longest interval of the three families. |

Everything else (gates, ledger, cost model, guards, prompts) is shared with `02_multi_optimizer` and `03_mixed_adaptive`.

---

## 3. Design conformance (README bullets and the family row in strategy-families §4)

Legend: ✅ implemented as described · ◐ partially implemented or depends on the LLM · ✗ not implemented or not wired

| Design item | Status | Evidence / notes |
|---|---|---|
| C.RONALDO: 관측 기반 검색 확장 (observation-based search expansion) | ◐ | Only as planner/actor prompt text. No code generates query variants from observed vocabulary. `StoreProfile.search_behavior()` (L211) infers ANY/ALL matching correctly from compatible searches, but the result is only displayed to the LLM. |
| hioro: 속성별 결정론 검증 (per-attribute deterministic verification) | ◐ | `Constraint` + `evaluate` (L480, L772) give pass/fail/unknown per field and SKU. String comparison is exact equality, so near-synonyms produce the wrong verdict (S8). Variant checks work only if the planner supplies `variant_bindings`. The base product key can stay unresolved (S15). |
| 어느 하드 조건도 순위 벌점으로 바꾸지 않음 (no hard constraint becomes a ranking penalty) | ✅ | `rank` (L811) ranks only candidates that pass `evaluate`. Fail and unknown are kept separate. But a later shopper message can rewrite a query requirement to `hard:false` (S19). |
| 동적 속성명과 사실 출처 (dynamic attribute names, fact provenance) | ✅ | `_attributes` keeps full nested names (L39). Requirements must quote a shopper source (`grounded`, L1234). |
| 3개 초기 표본 (3 initial samples) | ◐ | Advisory only, and only reaches the fallback actor (see §2, F1). |
| 검증 우선 큐 (verification-first queue) | ✅ | Work order above. |
| Question ledger from actually observed keys, request hints, cross-item balance, answer provenance | ✅ | `ClarificationLedger.register/ranked` (L1121, L1142) and `compile_clarifications` (L1410). Answers are only accepted from the same item, exact field and step. Weak spots: question wording (S18) and a single attempt per property (by design). |
| 필수 승인 예산을 보존하는 단일 속성 질문 (one-property questions that keep the approval budget) | ✅ | Optional messages reserve re-approval questions and steps (L1781-1787). Question actions are stripped of `procedure_id` (L1251, L1644). |
| Current price/quantity eligible/excluded/pending views | ◐ | `candidate_visibility` (L870) and `candidate_views` (L1531) work. When quotes are required, every new quote makes all other quotes stale (S12). Cart pre-add needs a parseable price in exactly the request's unit (S7). |
| Declared final cost bound to exact cart and revision; stale search prices not restored | ✅ | `compile_costs` (L1465), `current_cost` (L1523). Search rows for opened products are skipped (L1683). Step-based validity is checked. |
| strategy-families §4: "새 조건·카트 변경 및 종료 전에도 갱신" (refresh on new conditions, cart changes and before finishing) | ◐ | Refresh is triggered by `process_dirty` and before buy/decline (L1940). The dirty flag can stay set indefinitely (S4). |
| AGENTS.md: profile has a way to be revised | ◐ | The new-domain trigger never fires (S17). Only the shape-change and partial-detail triggers work. |
| AGENTS.md: every terminal path uses the common gates | ✅ | Buy and decline only pass through `guard`. Error and timeout paths finish nothing, so there is no unguarded fallback. |
| AGENTS.md: environment mutation sent once, never replayed | ✅ | L1959-1961. |
| AGENTS.md: < 900,000 bytes, no exec/encoding, no fixed tables | ✅ | 131,654 bytes. `preflight_source` checks pass. No product, unit or colour tables found. |

---

## 4. Gaps specific to this family

**F1. The sample target of 3 does not drive behaviour (Medium).** The planner produces the queue and never sees `sample_target` or the family. The actor sees it only when the queue is empty. The "3 initial samples, then verify" policy described in strategy-families §4 therefore depends on whether the planner chooses to open products early.

**F2. Questions are ranked third and may never run before purchase (Medium, needs measurement).** Verify and retrieve items are re-issued on every refresh and always sort ahead of `question` items, which are always `required:false` with `benefit ≤ 1` (L1463). Under the upstream contract, a held-back need the agent never asks about scores 0 as "needs not found". Of the three families, this one is the most exposed. Measure the "needs not found" rate before relying on it.

**F3. The 5-step refresh interval makes S9 worst here (Medium).** Up to four stale "alternative" queue items can run back to back before the plan is refreshed.

**F4. Exact match, negation and range are this family's core operations, so S8 is High here.** Range constraints (two hard constraints, `ge` + `le`) are supported. Units are preserved, but with no conversion path (`unit_scales` is never supplied by `LivePlan`), any spelling mismatch such as `in`/`inch` gives `unknown`.

**F5. Explicit-cheapest requests depend on the coverage proof (High, via S15).** The design table lists "명시적 최저가" (explicit cheapest) under this family. The guard refuses the purchase unless the search result reports an integer total, an explicit false continuation flag and a full ID list.

---

## 5. Shared-engine findings that affect this agent

The S-numbers are the same in all three family reviews. "v1" says whether the frozen baseline already had the issue.

| ID | Finding | Severity (this family) | v1 | Verified |
|---|---|---|---|---|
| S1 | An unvalidated planner reply crashes the episode | Critical | yes | yes |
| S2 | One inference attempt, no degradation path | High | yes | code |
| S3 | No wall-clock reserve; full-history planner context | High | yes | code |
| S4 | Approval completion is dropped unless `cart_projection` is re-sent | High | yes | yes |
| S5 | The buy guard mutates cart and approval state even when it rejects | High | yes | yes |
| S6 | The first planner value of a protected rule is locked in | High | yes | yes |
| S7 | Money parsing and unit matching are too narrow; cart pre-add now requires them | High | worse | yes |
| S8 | Exact string `eq`/`ne` gives false fails and false passes | **High** | yes | yes |
| S9 | Planner "alternatives" run as a sequence | Medium (worst here) | yes | yes |
| S10 | The `opening` observation never reaches the planner | Medium | yes | yes |
| S11 | Any flagged change marks every fact of every candidate stale | Medium | yes | code |
| S12 | Cost quotes invalidate each other | Medium | **new** | yes |
| S13 | Decline is nearly unreachable | Medium | yes | code |
| S14 | Terminal-description regex blocks ordinary tools | Medium | yes | yes |
| S15 | The best/cheapest gate needs every candidate resolved plus a coverage proof | High | yes | partly |
| S16 | Four withheld actions in a row crash the episode | Medium | yes | code |
| S17 | The profile's new-domain revision trigger never fires | Low (conformance) | yes | yes |
| S18 | Fixed question template exposes the internal item ID and raw keys | Low | **new** | code |
| S19 | A later message can relax a query-sourced hard constraint | Medium | yes | code |

**S1. An unvalidated planner reply crashes the episode.** `apply()` iterates `patch.get(key, [])` with no type checks (L1266, 1272, 1275, 1306, 1328, 1344, 1345, 1354, 1381, 1385). A JSON `null` raises `TypeError`, and a non-dict list item raises `AttributeError`. `json.loads` fails on a reply truncated at `max_tokens: 5000` (L1901-1905). `prioritize_work` calls `float(benefit)` and raises on `null` (L1083). The first `refresh()` (L1906) and the periodic one (L1909) are outside the `try`, so the exception escapes `agent_main`.
*Verified:* `drops`, `requirements`, `work`, `labels`, `changes` and `clarification_results` set to `null` each raise `TypeError`. A truncated plan at the step-2 refresh raises `JSONDecodeError` out of `run_episode`.
*Impact:* any malformed plan ends the task as "did not finish". *Direction:* normalise every planner key to its expected type, and treat a failed refresh as "keep the previous plan" rather than an exception.

**S2. One inference attempt, no degradation path.** `ProxyClient(timeout=45, max_retries=1)` (L1872) makes a single attempt. The upstream reference uses 2 retries with a 120 s timeout. Any 429, 5xx or timeout raises `RuntimeError` (L1895-1896), and so do the 80-call cap and the deadline (L1888-1889). There is no "finish with what is verified" path.

**S3. No wall-clock reserve; full-history planner context.** The deadline is 270 s (L1873) against the upstream 300 s per-task limit. Every refresh sends all raw observations (`sources`), the tool schemas twice (`tools` plus `sources['tools']`), the previous plan and the profile (L1900), and asks for up to 5000 output tokens. At 500 KB the call raises instead of trimming (L1890). Steps are reserved for finishing; seconds are not. When time runs out, the loop simply exits without finishing. *Needs measurement* on the practice world: count planner calls and seconds per task.

**S4. Approval completion is dropped unless `cart_projection` is re-sent.** A message observation sets `process_dirty=True` (L1720). `completed_procedures` are accepted only when `not self.process_dirty` (L1392). Once any cart action has happened, the flag is cleared only by a `cart_projection` in the *same* patch that points at `last_cart_source` (L1361-1379); the fallback reset at L1396 applies only when there is no cart source. While the flag is set, every loop iteration triggers another refresh (L1908), and `terminal_lines` returns `[]` (L1745), so buying is impossible. `assess_cart([])` also calls `observe_cart([])` (see S5).
*Verified:* an approval reply with `completed_procedures` but no re-sent projection gives `completed={}` and leaves `process_dirty` True. The same patch with the projection re-sent completes the approval. The planner prompt never says the projection must be repeated.

**S5. The buy guard mutates cart and approval state even when it rejects.** For buy actions, `guard()` calls `engine.assess_cart` (L1829), which calls `observe_cart(lines)` (L890, L999-1007). That replaces `_cart_keys` with the *proposed* lines and invalidates every completed `repeat_on_change` procedure. The guard also moves `approval_floor` when the proposed cart differs (L1821-1824). This happens for queue alternatives that end up rejected, which contradicts the design rule "preview without mutating cart/approval". `preview_cart` exists but isn't used here.
*Verified:* with the approval complete for cart `m1`, `guard('buy_now', {id:'m2'})` was rejected and the approval disappeared. The real `place_order` then returned "required process is unfinished". Re-approval costs a message from the question budget.

**S6. The first planner value of a protected rule is locked in.** The first value seen for `budget`, `money_unit`, `expected_quantities`, `same_seller`, `criteria`, `pareto`, `questions_limit` or `voucher` is frozen (L1329-1342). A later different value needs a grounded `rule_updates` entry from a non-query shopper source. Otherwise it appends a diagnostic, and the buy guard then refuses with "plan unresolved" (L1810) on every later turn, while the plan keeps the first value (L1343).
*Verified:* `money_unit` of `'$'` followed by `'USD'` keeps `'$'` and adds the diagnostic. A first plan that writes `null`, `{}` or a slightly wrong literal therefore blocks the episode for good. *Direction:* let the first non-empty value be set freely, and allow corrections that the same original quote still supports.

**S7. Money parsing and unit matching are too narrow; cart pre-add now requires them.** `measure()` only accepts a leading number (L468): `"$19.99"`, `"USD 5"` and `"1,299.00"` all return `None`. `unit_scales` is never supplied, so the price unit must equal `money_unit` exactly after normalisation (`'$' ≠ 'usd'`). New in this candidate, `cart_add` requires `candidate_visibility(..., require_money=True)` to pass (L1788-1805). Unparsable or mismatched prices therefore block entering the cart at all, where v1 had no pre-add gate.
*Verified:* the price `10 USD` with `money_unit='$'` gives `unknown`. Combined with S6, a wrong first `money_unit` means nothing can ever be bought.

**S8. Exact string `eq`/`ne` gives false fails and false passes.** `_compare` (L740-770) compares normalized labels for exact equality.
*Verified:* `ne 'black'` passes for "Jet Black", and `eq 'black'` fails it. The first result buys an item the shopper excluded ("request not met"). The second hard-excludes a valid item, so the agent either buys something else or can't finish. The design (competition-requirements §2, single table) requires negation to be unknown without evidence. *Direction:* when values overlap partially or are otherwise non-identical, return unknown for both `eq` and `ne` and let the planner or a question resolve it.

**S9. Planner "alternatives" run as a sequence.** The planner prompt describes `work` as "a queue of one-step alternatives" (L1173). The loop, however, pops and executes the next item on every step until the next refresh (L1910-1920).
*Verified:* three alternative searches ran at steps 1, 2 and 3 with no replan. With interval 5, up to four stale items can run. A buy alternative in the queue also triggers S5.

**S10. The `opening` observation never reaches the planner.** `policy['opening']` is ingested as non-opened profile rows (L1882) and shown to the actor (L1880). It isn't in `sources` or the planner context (L1900). Requirements that appear only in the opening can't be grounded, which leads to "request not met" or a plan that never becomes complete. The upstream reference appends the opening to the request.

**S11. Any flagged change marks every fact of every candidate stale.** `changes` calls `engine.note_event()` with `keys=None` (L1348). Every attribute, price, stock and seller value of every candidate becomes stale, and `event_floor` moves forward, so each product must be re-opened before it can be eligible again. A shopper-side change does not alter store facts, yet it triggers the same. The design (§2 mixed table) says only affected candidates should be invalidated.

**S12. Cost quotes invalidate each other (new).** Each new quote signature calls `note_event(keys=[], requirements_changed=True)` and raises `approval_floor` (L1517-1519). The requirement revision changes, so every other stored `CostEvidence` fails the revision check (L907) and becomes pending. Installing `cost_policy` also raises `approval_floor`, which discards quotes observed earlier (L1471-1472, L1503-1505).
*Verified:* quotes for `m1` and `m2` in one patch leave `m2` eligible and `m1` pending (revision 3 vs 4). In worlds that require a quote, at most one candidate can be eligible at a time, so "cheapest" comparisons can never succeed.

**S13. Decline is nearly unreachable.** Declining requires a coverage proof and that every opened candidate evaluates to `fail` (L1812-1819). Zero opened candidates, or one candidate with an unknown field, blocks the decline. A decline without a bound procedure is scheduled as terminal (L1774-1777), so every required non-terminal duty must be complete first, including a purchase approval that will never be needed. Tasks whose correct answer is a decline end as "did not finish".

**S14. Terminal-description regex blocks ordinary tools.** Any non-buy/decline tool whose description contains `checkout`, "place an order" or "end the session" is refused (L1755-1757).
*Verified:* `add_to_cart` described as "Items in the cart are paid at checkout" is blocked, so the cart can never be filled.

**S15. The best/cheapest gate needs every candidate resolved plus a coverage proof.** When `criteria` are present (L1835-1844):
(a) every observed candidate for the item must be fully resolved. This includes the product-level key `(id, '')` of products whose attributes live on variants (*verified:* `('p','')` stays unresolved), and unmapped products default to the line's item (L1838).
(b) The chosen line must be `ranked[:1]`. Ties are broken by product ID, so an equally good item is rejected.
(c) `coverage_proven` (L1848-1862) needs an integer total, an explicit false continuation flag and the full ID list.
The design accepts lower completion here, but for explicit-cheapest requests this usually means "did not finish". Treat it as a design decision to measure.

**S16. Four withheld actions in a row crash the episode.** On the actor path, 4 consecutive locally withheld actions (L1946-1949) or 3 replies without a tool call (L1927-1929) raise `RuntimeError`. Guard rejections are expected in normal operation (S13, S15), so a recoverable state becomes "did not finish".

**S17. The profile's new-domain revision trigger never fires.** Labels are written onto the `Product` object (L1358), but `ingest` builds a fresh `Product` on every observation (L161, L186). As a result `_domain(record)` is always `('unknown', 0.0)`, `new_domain` (L180) is never true, `_known_domains` stays empty, and a product loses its label when it is re-opened. *Verified.* `ToolCatalog.profiling_tools` (L314) is never used.

**S18. Fixed question template exposes the internal item ID and raw keys (new).** `question_text` (L1146) produces text like "For requested item 1, do you have a requirement for specs material body?". It contains the internal item ID and the raw flattened key, and it can't be simplified even though the actor prompt says to simplify. With one attempt per property, an unclear reply is final.

**S19. A later message can relax a query-sourced hard constraint.** Only rewrites that cite `source_id == 'query'` are blocked (L1288). A rewrite citing *any* substring of *any* later shopper message, for example "yes", can change the value or set `hard:false`. Soft requirements have no deterministic effect (L780), so the change effectively deletes the constraint. AGENTS.md says nothing may relax a hard constraint.

---

## 6. Confirmed working (no action needed)

- Requirements, drops and procedure entries must quote a source verbatim (L1234). An initial requirement can't be rewritten by citing the query (L1288).
- Arguments are validated against the schema before every environment call (L1916, L1937). Mutating calls are never replayed (L1960).
- Stock and price are kept current with per-field and per-SKU step floors. Search rows can't refresh opened products (L1683). A newer variant array drops missing SKUs (L1607-1613).
- A quantity-only cart change invalidates repeatable approvals (cart signature includes quantity, L1002). Dependent procedures are invalidated transitively (L1042).
- Purchase approval needs the exact bound `(tool, args)` and the fresh response to that exact action (L1253-1256, L1389). A "yes" to a property question can't complete an approval.
- A no-preference or unhelpful reply can't delete or overwrite an earlier requirement (L1266-1283).
- Decimal arithmetic, voucher thresholds and caps, and the `max(computed, observed final)` rule mean no unexplained discount is granted (L969-981).

---

## 7. Suggested priority for the next development round

1. Make the run loop survive bad planner replies and failed inference (S1, S2, S16). Add a time-based finish reserve (S3).
2. Remove side effects from guards and fix approval liveness (S5, S4). Use `preview_cart` in `guard`, and keep the last valid cart projection.
3. Make units and money robust (S7, S6): parse common currency formats, and allow first-value and supported corrections for protected rules.
4. Make near-synonym `eq`/`ne` return unknown (S8). Add a question or reverify path for it. This is the family's core function.
5. Run the practice world comparing `single_precision.v1` with the current candidate, recording per task: finish rate, failure category, planner calls and seconds.

## Appendix: offline probe summary

The probes loaded this bundle with a stub `src.agent.proxy_client` and called `StoreProfile.ingest`, `StrategyEngine.evaluate/rank/preview_cart`, `LivePlan.apply/observe/guard/candidate_views` and `run_episode` with a scripted mock proxy. None of the archived winner code was imported or run.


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

단일 정밀형에서는 정확한 속성 경계와 부정·범위 요구를 보존하는 것이 우선이다. 표시명을 읽기 쉽게 바꾸어도 원래 속성 키를 합치지 않는다. 표본 수를 무조건 강제하거나 최저가 목적을 임의로 추가하지 않는다.


## 현재 개발 후보의 최종 반영 결과

이 절이 위의 작업 중 상태를 갱신한다. 원 감사는 `5e7da36` 당시 기록으로 계속 보존한다.

- S1/S2/S3/S9/S10/S16: patch 원자 검증, 추론 전용 제한 재시도, 근거를 보존하는 제한 문맥, 실제 opening 출처, 대안 재계획과 종료 시간 배분을 연결했다.
- S4/S5/S12: 승인 fingerprint와 부작용 없는 구매 검사, cart 없는 직접 구매의 검증된 제안 lines, 독립적인 복수 견적을 연결했다.
- S6/S7/S8/S11/S19: 근거 있는 규칙 정정, 관측된 숫자 형식·단위·참조, 필드별 변경 시점, 조건·절차별 개정 권한을 연결했다. 정확 eq/ne를 전역 부분 일치로 바꾸지 않았다.
- S13/S14/S15: 구매/거절별 절차, 빈 검색·품절·예산 초과의 거절 근거, 동작에 따른 종료 판정, 실제 구매 적격성 후 순위 및 최상 동률 처리를 연결했다. 최적성 증거 관문은 유지한다.
- S17/S18 및 계열 연결: 근거 기반 프로필 재검토, 표시명·실제 unhelpful 답에 대한 제한 재질문, planner의 family·표본 안내와 대기 질문의 우선도 보완을 연결했다.

전체 변경·정정·미구현 범위는 [리뷰 보강 기록](../../notes/review-remediation-ko.md)을 따른다. 의미 추출의 모델 의존, 일반 호환 그래프·전역 장바구니 최적화·일반 서버 TTL·원자적 결제 상한은 남은 범위다. 실제 practice·유료 추론·실전 제출 및 보관 winner 실행은 하지 않았다.

검증: 오프라인 **344개 통과**(기존 226개에 리뷰 회귀 118개 추가). 현재 `agent.py`: **172,791 UTF-8 bytes**, SHA-256 `5d9dd54e8eec4f53ad5ac4d1aa17379c47a750f83fe368a1c9ea56a98f62b572`. 내부 한도 900,000 bytes 미만이며 `single_precision.v1`는 변경하지 않았다. [검사·소스 해시](../../notes/offline-validation.json), [등록부](registry.json)를 함께 확인한다.
