> **Current review status (2026-12-03):** The [Wesley implementation record](../../notes/wesley-remediation.md) documents the rebuilt candidate, regression results and remaining semantic limits. The [verified decisions](../../notes/wesley-review-decisions.md) preserve the findings against `b7d8c6c`. Historical findings and implementation records below are preserved; their source lines, hashes and counts refer to their original snapshots.

# 과거 감사 기록 — reviewed commit `5e7da36`

> 아래 원 감사 본문은 사용자가 작성한 과거 snapshot으로 보존했다. 줄 번호·SHA·검사 수는 해당 시점에 관한 기록이다. 후속 검증 정정과 적용/검증 상태는 문서 끝의 부록을 읽어야 하며, 원문의 결론을 현재 후보의 상태로 그대로 적용하지 않는다.

# Code review: `multi_optimizer` (다중 속성 최적화형)

| | |
|---|---|
| Reviewed artifact | [`agent.py`](agent.py): 131,653 bytes, SHA-256 `3b2a9bdc…75b6` (matches `registry.json`) |
| Development baseline | [`baselines/v1/agent.py`](baselines/v1/agent.py) (`multi_optimizer.v1`) |
| Design inputs | [README.md](README.md), [AGENTS.md](../../AGENTS.md), [strategy-families-ko.md](../../notes/strategy-families-ko.md), [competition-requirements-and-variants-ko.md](../../notes/competition-requirements-and-variants-ko.md), [child-integration-and-validation-ko.md](../../notes/child-integration-and-validation-ko.md), [strategy-engine.md](../../notes/strategy-engine.md); upstream contract in `public/oro/docs/miner-guide.md` |
| Date | 2026-12-03 |
| Method | Full static read of the bundle, plus offline probes against the bundle with a stubbed `ProxyClient` (no network, no inference, no practice run). No code or documentation was changed. |

Line numbers like `L1835` refer to this folder's `agent.py`. The three family bundles are identical apart from L3, so the numbers also match the other two. Fixes belong in the shared modules (`profile_support.py`, `strategy_engine.py`, `clarification.py`, `mining_runtime.py`), followed by `prepare_miners.py`.

---

## 1. Verdict

- **The core of this family is implemented correctly in the engine.** Hard constraints are intersected before ranking. Lexicographic and Pareto ranking run only on feasible candidates. Unknown units stay unknown. Basket, quantity, seller and voucher arithmetic uses Decimal, and there are no fixed colour, product or unit tables.
- **The family's main purpose (cheapest/best selection) is blocked in practice.** The buy guard requires every observed candidate to be fully resolved, the chosen item to be the single top-ranked one, and a typed coverage proof from the search result (S15). In quote-required worlds, only one candidate can hold valid cost evidence at a time (S12). Either condition can turn a correct comparison into "did not finish". These two are rated **Critical** and **High** for this family.
- **The family identity is thin.** It differs only in work order (`compare→retrieve→verify→question→refresh`, L638), sample target (4) and refresh interval (3 steps, L1172). The planner never sees the family or the sample target.
- **Shared liveness defects** apply here as in the other families: a malformed planner reply crashes the episode (S1), approval completion is dropped (S4), a rejected buy proposal wipes an approval (S5), the first `money_unit` is locked in (S6), and common price strings don't parse (S7).
- The design itself defers combined-basket optimisation, reference/compatibility resolution and Pareto tie handling. They are still missing (F3-F6).

---

## 2. What is actually family-specific

| Setting | Value | Where | Effect in the running agent |
|---|---|---|---|
| `POLICIES['multi_optimizer'].work_order` | compare, retrieve, verify, question, refresh | L638 / `strategy_engine.py:248` | `prioritize_work` (L1080) sorts the planner queue: required items first, then this order, then `benefit`. |
| `FAMILY_SETTINGS.samples` | 4 | L1172 / `mining_runtime.py:22` | Passed only to the fallback actor prompt (L1923). Not part of the planner context (L1900). |
| `FAMILY_SETTINGS.refresh_interval` | 3 | L1172 | Refresh every 3 steps, or sooner when `process_dirty` is set (L1908). |

The final checks are the same in all three families. "Comparison first" only changes the order of queued planner work. The planner's `kind` labels are not family-aware, and the work vocabulary has no kind for cart or finish actions, so their position in the order depends on whichever label the planner happens to pick.

---

## 3. Design conformance (README bullets and the family rows in strategy-families §4 and competition-requirements §2)

Legend: ✅ implemented as described · ◐ partially implemented or depends on the LLM · ✗ not implemented or not wired

| Design item | Status | Evidence / notes |
|---|---|---|
| Destroyer: 조건·순위·근거 단계 분리 (separate condition, ranking and evidence stages) | ✅ | `evaluate` (L772), then `rank` (L811). Evidence comes from `CandidateState` per field and SKU. |
| C.RONALDO: 후보 회수 범위 보완 (extend candidate recall) | ◐ | Prompt text only. No code extends recall. `search_behavior()` (L211) is informational. |
| 하드 조건 교집합 후 요청 순서 비교 (intersect hard conditions, then compare in request order) | ✅ | `rank` keeps only passing candidates and sorts by the request's criteria tuple. Ties are broken by product ID (F2). |
| 단위 불명은 unknown (unknown unit stays unknown) | ✅ | `_aligned` returns `None` for different units (L662). One incompatible candidate makes the whole ranking unresolved (L843-845), which with S15 blocks the purchase. |
| Decimal 장바구니·쿠폰 계산 (Decimal basket and coupon arithmetic) | ✅ | `_assess_cart` (L897-990): eligible subtotal, threshold, strict threshold, cap, same-seller voucher, `must_apply`. Only one `VoucherRule` is supported (F4). |
| 고정 색상·상품·단위 표 제거 (no fixed colour/product/unit tables) | ✅ | None found. `preflight_source` rejects the known table names. |
| 4개 초기 표본 (4 initial samples) | ◐ | Advisory only, and only reaches the actor (F1). |
| 비교 우선 큐 (comparison-first queue) | ✅ | Work order above. |
| Question ledger, request hints, item balance, answer provenance | ✅ | `ClarificationLedger` (L1114) and `compile_clarifications` (L1410). It does not target "unresolved conditions needed for comparison" as strategy-families §4 describes for this family (F7). |
| 필수 승인 예산을 보존하는 단일 속성 질문 (one-property questions that keep the approval budget) | ✅ | L1781-1787. |
| Current price/quantity eligible/excluded/pending; coupled cost kept separate from item eligibility | ◐ | Coupling is detected only for `voucher` plus multiple items (L1550-1552, L1796). `same_seller` is not passed to the per-item views or the cart pre-add check (L1551, L1798). Quotes invalidate each other (S12). |
| Declared final cost bound to exact cart and revision; stale search prices not restored | ✅ | `compile_costs` (L1465), `current_cost` (L1523), search skip at L1683. |
| Lexicographic / Pareto as separate modes (competition-requirements §2) | ◐ | Both exist (`rank(pareto=…)`). Pareto acceptance takes any non-dominated member, without the tie-break or question the design asks for (F3). |
| Combined basket optimisation (seller shipping, coupon thresholds) | ✗ | Acknowledged as future work in the design §5. Only the basket the planner proposes is checked (F4). |
| 참조·호환 (reference and compatibility) | ✗ | `LivePlan` never sets `Constraint.reference` (L1295) or any relation input. `unit_scales` is never supplied. Acknowledged in the design (F5). |
| AGENTS.md: terminal gates, no replay, size limit, no tables | ✅ | Same as the other families. |

---

## 4. Gaps specific to this family

**F1. The sample target of 4 does not drive behaviour (Medium).** Same mechanism as the other families. The planner, which builds the queue, never sees the target.

**F2. The best-choice gate is stricter than "best among verified" (Critical, see S15).** For any `criteria`, the buy guard (L1835-1844) requires all of the following:
1. Every observed candidate for the item is fully resolved. This includes the product-level key of products with variant-level attributes (*verified*: `('p','')` stays unresolved while `('p','s1')` and `('p','s2')` rank). Products without a `candidate_items` entry default to the line's item (L1838).
2. The chosen line is `ranked[:1]`. Ties are broken by product ID, so an equally cheap alternative is refused.
3. `coverage_proven`: the search result shows an integer total, an explicit false `has_more`, and `seen_ids` covering that total (L1848-1862).

Many search tools return pages without a total, and catalogs often have products with an unknown field. The upstream contract scores "not the best option" as 0, but a non-finish also scores 0, so this gate gives up attempts that might have been correct. Treat it as a design decision to measure against v1, for example a bounded "best among exhaustively retrieved and verified" fallback once retrieval stops yielding new IDs.

**F3. Pareto acceptance is under-specified (Low-Medium).** With `pareto:true`, any member of the non-dominated set passes (L1840). competition-requirements §2 says that when one item must be chosen and there is no tie-break rule, the agent should ask a question or follow an allowed tie rule. Neither path exists.

**F4. Combined baskets (Medium).**
- Coupling is recognised only when there is a voucher and more than one item (L1550, L1796).
- `same_seller` is not applied in `candidate_views` or the cart pre-add check, so a second item from another seller can be added and is only rejected at buy time ("cart requires one seller", L944-945). That costs extra steps to remove and re-add.
- Only one voucher is supported. Per-seller shipping and quantity discounts are not modelled unless they come from a quote.
- Multi-item tasks depend on the planner supplying `candidate_items` and `item_by_id`. Without them, `terminal_lines` returns `[]` (L1738-1742) and buying is impossible.

**F5. Reference and compatibility requirements are not wired (Medium).** The engine supports `Constraint.reference`, but the live adapter never creates one. The planner prompt says "keep references unresolved", yet there is no schema field for it. A request like "same size as product X" or "compatible with X" can only be handled if the LLM resolves it to a scalar value after opening X.

**F6. S12 hits this family hardest (High).** Comparing total costs across candidates needs several valid quotes at the same time, and the current code keeps only the latest one valid.

**F7. Questions are not targeted at comparison (Low).** The ledger ranks questions the same way in every family (hint, item balance, distinctness, coverage). Nothing restricts or boosts questions about criteria fields or unresolved tie-break fields.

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
| S8 | Exact string `eq`/`ne` gives false fails and false passes | High | yes | yes |
| S9 | Planner "alternatives" run as a sequence | Medium | yes | yes |
| S10 | The `opening` observation never reaches the planner | Medium | yes | yes |
| S11 | Any flagged change marks every fact of every candidate stale | Medium | yes | code |
| S12 | Cost quotes invalidate each other | **High** | **new** | yes |
| S13 | Decline is nearly unreachable | Medium | yes | code |
| S14 | Terminal-description regex blocks ordinary tools | Medium | yes | yes |
| S15 | The best/cheapest gate needs every candidate resolved plus a coverage proof | **Critical** | yes | partly |
| S16 | Four withheld actions in a row crash the episode | Medium | yes | code |
| S17 | The profile's new-domain revision trigger never fires | Low (conformance) | yes | yes |
| S18 | Fixed question template exposes the internal item ID and raw keys | Low | **new** | code |
| S19 | A later message can relax a query-sourced hard constraint | Medium | yes | code |

**S1. An unvalidated planner reply crashes the episode.** `apply()` iterates `patch.get(key, [])` with no type checks (L1266, 1272, 1275, 1306, 1328, 1344, 1345, 1354, 1381, 1385). A JSON `null` raises `TypeError`, and a non-dict item raises `AttributeError`. `json.loads` fails on a reply truncated at `max_tokens: 5000` (L1901-1905). `prioritize_work` calls `float(benefit)` and raises on `null` (L1083). The first `refresh()` (L1906) and the periodic one (L1909) are outside the `try`, so the exception escapes `agent_main`.
*Verified:* `drops`, `requirements`, `work`, `labels`, `changes` and `clarification_results` set to `null` each raise `TypeError`. A truncated plan at a periodic refresh raises `JSONDecodeError` out of `run_episode`. Result: "did not finish".

**S2. One inference attempt, no degradation path.** `ProxyClient(timeout=45, max_retries=1)` (L1872) makes a single attempt, where the upstream reference uses 2 retries and a 120 s timeout. Any 429, 5xx or timeout, the 80-call cap and the deadline all raise `RuntimeError` (L1888-1896). There is no "finish with what is verified" path.

**S3. No wall-clock reserve; full-history planner context.** The deadline is 270 s (L1873) against the upstream 300 s per-task limit. Each refresh sends all raw observations, the tool schemas twice, the previous plan and the profile (L1900), with up to 5000 output tokens. At 500 KB the call raises instead of trimming (L1890). No time is reserved for the finishing action. *Needs measurement.*

**S4. Approval completion is dropped unless `cart_projection` is re-sent.** A message sets `process_dirty=True` (L1720). Completions are accepted only when the flag is clear (L1392). Once a cart exists, the flag is cleared only by a `cart_projection` in the same patch pointing at `last_cart_source` (L1361-1379, L1396). While it is set, every iteration refreshes again (L1908) and `terminal_lines` returns `[]` (L1745).
*Verified:* without the re-sent projection, `completed={}` and the flag stays set. With it, the approval completes.

**S5. The buy guard mutates cart and approval state even when it rejects.** For buy actions, `guard()` calls `engine.assess_cart` (L1829), which calls `observe_cart(lines)` (L890, L999-1007). That replaces `_cart_keys` with the proposed lines and invalidates every completed `repeat_on_change` procedure. The guard also moves `approval_floor` (L1821-1824). This happens even for rejected queue alternatives, which contradicts the rule "preview without mutating cart/approval". `preview_cart` exists but isn't used here.
*Verified:* a rejected alternative `buy_now(m2)` wiped the approval for cart `m1`, and the real `place_order` then failed with "required process is unfinished".

**S6. The first planner value of a protected rule is locked in.** The first value of `budget`, `money_unit`, `expected_quantities`, `same_seller`, `criteria`, `pareto`, `questions_limit` or `voucher` is frozen (L1329-1342). A later difference without a grounded non-query `rule_updates` entry adds a diagnostic, and the buy guard then refuses with "plan unresolved" from then on (L1810).
*Verified:* `money_unit` `'$'` then `'USD'` keeps `'$'` and adds the diagnostic. This matters especially here, because `criteria`, `pareto` and `voucher` are often refined after the first look at the catalog.

**S7. Money parsing and unit matching are too narrow; cart pre-add now requires them.** `measure()` needs a leading number (L468): `"$19.99"`, `"USD 5"` and `"1,299.00"` return `None`. `unit_scales` is never supplied, so labels must match exactly. New in this candidate, `cart_add` requires `require_money=True` eligibility (L1788-1805), so these prices block the cart entirely.
*Verified:* a `USD` price with `money_unit='$'` gives `unknown`.

**S8. Exact string `eq`/`ne` gives false fails and false passes.** `_compare` (L740-770) uses exact normalized equality.
*Verified:* `ne 'black'` passes "Jet Black", and `eq 'black'` fails it. With several hard attributes, one false fail removes a valid candidate. One false pass admits an item the shopper excluded.

**S9. Planner "alternatives" run as a sequence.** The prompt describes `work` as alternatives (L1173), but the loop executes them one after another until the next refresh (L1910-1920).
*Verified:* three alternative searches ran at steps 1-3.

**S10. The `opening` observation never reaches the planner.** It is used only for profile rows and the actor (L1880-1882), not for `sources` or the planner context (L1900). Requirements stated there can't be grounded.

**S11. Any flagged change marks every fact of every candidate stale.** `changes` calls `note_event()` with no keys (L1348). Every candidate must be re-opened before it can be eligible again, even after a shopper-only change.

**S12. Cost quotes invalidate each other (new).** Each new quote signature bumps the requirement revision and `approval_floor` (L1517-1519). Every other stored quote then fails the revision check (L907). Installing `cost_policy` discards quotes observed before it (L1471-1472, L1503-1505).
*Verified:* quotes for `m1` and `m2` in one patch leave `m2` eligible and `m1` pending (revision 3 vs 4).

**S13. Decline is nearly unreachable.** Declining requires a coverage proof and every opened candidate at `fail` (L1812-1819). Zero opened candidates or any unknown field blocks it. A decline without a bound procedure is also scheduled as terminal, so all required non-terminal duties must be done first, including a purchase approval (L1774-1777).

**S14. Terminal-description regex blocks ordinary tools.** A description mentioning `checkout`, "place an order" or "end the session" blocks any non-buy tool (L1755-1757).
*Verified:* `add_to_cart` described as "…paid at checkout" is refused.

**S15. The best/cheapest gate needs every candidate resolved plus a coverage proof.** See F2. This is Critical for this family.

**S16. Four withheld actions in a row crash the episode.** On the actor path, 4 withheld actions or 3 replies without a tool call raise `RuntimeError` (L1927-1929, L1946-1949). Expected guard refusals (S15) make this likely in comparison tasks.

**S17. The profile's new-domain revision trigger never fires.** `ingest` builds a fresh `Product` each time, so `_domain(record)` is always unknown. `new_domain` (L180) never fires and labels are lost on re-open. *Verified.* `ToolCatalog.profiling_tools` (L314) is unused.

**S18. Fixed question template exposes the internal item ID and raw keys (new).** `question_text` (L1146) produces text like "For requested item 1, do you have a requirement for <raw flattened key>?", with one attempt per property.

**S19. A later message can relax a query-sourced hard constraint.** Only rewrites citing `source_id == 'query'` are blocked (L1288). Citing any substring of a later shopper message can change the value or set `hard:false`. Soft requirements are ignored by `evaluate` (L780).

---

## 6. Confirmed working (no action needed)

- Feasibility comes before ranking. An infeasible high-scoring candidate never ranks (L816-842).
- Pareto filtering is correct on the feasible set (L846-847), and lexicographic order follows the request's criteria tuple (L793-809).
- Basket checks: exact Decimal totals, per-item quantity match, unexpected items, missing required items, one seller, and voucher threshold, cap and eligible-key scope (L897-990). A final total can only raise the computed cost.
- Cost evidence is scoped to exact lines, SKUs, quantities, currency and revisions. Step-based validity is honoured (L1513-1515, L1523-1529).
- Schema validation before every call. No replay of mutating calls. Exact procedure binding. A property-question "yes" is never treated as approval.

---

## 7. Suggested priority for the next development round

1. Make the run loop survive bad planner replies and failed inference (S1, S2, S16). Add a time-based finish reserve (S3).
2. Rework the best-choice gate (S15/F2): ignore the product-level key when variants exist, accept ties, and decide, with measurement, what to do when coverage can't be proven.
3. Keep several valid quotes at once (S12) by binding invalidation to the affected scope instead of bumping the requirement revision.
4. Remove side effects from guards and fix approval liveness (S5, S4). Make money parsing robust and allow corrections to protected rules (S7, S6).
5. Apply `same_seller` in the per-item views and the cart pre-add check (F4). Define a tie or question path for Pareto (F3).
6. Run the practice world comparing `multi_optimizer.v1` with the current candidate, broken down by "not the best option" and "did not finish".

## Appendix: offline probe summary

The probes loaded this bundle with a stub `src.agent.proxy_client` and called `StrategyEngine.evaluate/rank/preview_cart`, `LivePlan.apply/observe/guard/candidate_views/compile_costs` and `run_episode` with a scripted mock proxy. None of the archived winner code was imported or run.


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

다중 최적화형에서는 하드 적격성·현재 비용과 최적화 목적을 분리한다. Pareto의 여러 비지배 후보와 실제 단일 목적 동률은 정상 결과이며, 원문의 “Pareto tie handling 부재”를 일괄 결함으로 해석하지 않는다. 전역 최적 주장에 필요한 범위 증거는 유지한다.


## 현재 개발 후보의 최종 반영 결과

이 절이 위의 작업 중 상태를 갱신한다. 원 감사는 `5e7da36` 당시 기록으로 계속 보존한다.

- S1/S2/S3/S9/S10/S16: patch 원자 검증, 추론 전용 제한 재시도, 근거를 보존하는 제한 문맥, 실제 opening 출처, 대안 재계획과 종료 시간 배분을 연결했다.
- S4/S5/S12: 승인 fingerprint와 부작용 없는 구매 검사, cart 없는 직접 구매의 검증된 제안 lines, 독립적인 복수 견적을 연결했다.
- S6/S7/S8/S11/S19: 근거 있는 규칙 정정, 관측된 숫자 형식·단위·참조, 필드별 변경 시점, 조건·절차별 개정 권한을 연결했다. 정확 eq/ne를 전역 부분 일치로 바꾸지 않았다.
- S13/S14/S15: 구매/거절별 절차, 빈 검색·품절·예산 초과의 거절 근거, 동작에 따른 종료 판정, 실제 구매 적격성 후 순위 및 최상 동률 처리를 연결했다. 최적성 증거 관문은 유지한다.
- S17/S18 및 계열 연결: 근거 기반 프로필 재검토, 표시명·실제 unhelpful 답에 대한 제한 재질문, planner의 family·표본 안내와 대기 질문의 우선도 보완을 연결했다.

전체 변경·정정·미구현 범위는 [리뷰 보강 기록](../../notes/review-remediation-ko.md)을 따른다. 의미 추출의 모델 의존, 일반 호환 그래프·전역 장바구니 최적화·일반 서버 TTL·원자적 결제 상한은 남은 범위다. 실제 practice·유료 추론·실전 제출 및 보관 winner 실행은 하지 않았다.

검증: 오프라인 **344개 통과**(기존 226개에 리뷰 회귀 118개 추가). 현재 `agent.py`: **172,790 UTF-8 bytes**, SHA-256 `ee97bcbd16d9af21bd04e289210d1c8403feea3d1098185b5ce558d63e06e481`. 내부 한도 900,000 bytes 미만이며 `multi_optimizer.v1`는 변경하지 않았다. [검사·소스 해시](../../notes/offline-validation.json), [등록부](registry.json)를 함께 확인한다.
