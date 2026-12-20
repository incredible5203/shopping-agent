# fork_4 · v56 decision after freezing v55

December 20, 2026 · [Frozen source](agent_v55.py) · [Version](agent_v55.json) · [Build guide](analysis/v55-build/README.md) · [Experiment guide](analysis/v56-plan/README.md) · [Reproduction](analysis/v56-plan/replay.md) · [Verified manifest](analysis/v56-plan/out/verified.json)

**Select R for local implementation only. Keep the release hold.** Recover 590 bytes by factoring two repeated checks inside Runtime. The two helpers preserve different evaluation orders and leave the seven callers responsible for their own action, state and step checks. This leaves 620 bytes available below the exclusive size ceiling. It does not improve the observed score or resolve payment uncertainty. Do not mix the warning experiments into the chosen change.

The highest safety priority is preventing a second payment when the first reply forbids further calls. The largest measured loss in ordinary histories is the wrong product in 80 of 115 missed purchases. These findings come from different experiments. Unauthorized payment attempts in the mock store cannot be treated as a measured rate of double billing in real use. The reported v51 similarity rejection remains unresolved. Keep paid evaluation, sealed practice, registration and submission on hold, including after any future code publication until the user directs otherwise.

## 1. Version and comparisons

[Source commit](agent_v55.py) `9188af8c7c4a3fd704806858e09f0b069af1fbea` implements X from `71e39da6c8bb01a15f363d5d1838db54dc24bc8a`. The [verified build](analysis/v55-build/out/verified.json) is `404ddaf224347e2b9da3c6ab52f5455ec0cbab07` and the archive commit is `9b1bb204b2123e85e2e34b4bcb93ed6fa86e7988`. The working copy, distribution and archive match at 899,969 bytes and SHA-256 `08cadfbfefd6c5798fa8c40c1b4dfd81e9c2478950ae17de92a7c3108dccf7df`. Both [first](analysis/v55-build/out/gate.json) and [second](dist/gate-v55.json) local comparisons passed. Those checks do not determine the server’s decision.

The [normal reader](analysis/v55-build/out/integrated-source.json) and [direct hydration](analysis/v55-build/out/history-source.json) reproduce 703 and 578 paths respectively on each file. They share the original 540 tasks. The first includes 163 repeats with a rejected group. The second includes 38 such repeats and buys correctly on 329 ordinary tasks, two fewer than normal observation. Keep those conditions separate. [Archived requests](analysis/v56-plan/out/receipts-R.json) match 1,146 of 1,254 until the first changed request, with 65 complete episodes of 74. There is no model answer for a counterfactual next turn. No new live comparison with Hero or estimate of racing score follows from these trials.

### World, product and format coverage

The [per-task comparison](analysis/v56-plan/out/coverage.json) joins action histories, labels, first-edit alternatives and grade for every task. Each cell below uses ordinary observation. Exposures overlap across the dimensions.

| Task slice | Cases | Correct | Missed purchase | Unfinished | Wrong selection | Earlier complete alternative in those losses |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| All | 540 | 419 | 115 | 6 | 80 | 74 |
| One line | 377 | 312 | 60 | 5 | 47 | 44 |
| Two lines | 132 | 89 | 43 | 0 | 30 | 27 |
| Three lines | 31 | 18 | 12 | 1 | 3 | 3 |
| Visible conditions | 360 | 289 | 67 | 4 | 54 | 51 |
| Hidden requirement | 180 | 130 | 48 | 2 | 26 | 23 |
| Approval required | 180 | 127 | 50 | 3 | 24 | 22 |
| No approval duty | 360 | 292 | 65 | 3 | 56 | 52 |

- Correct results comprise 331 purchases and 88 justified refusals. Each of the 18 worlds contains 30 tasks and at least one selection error. Correct results range from 19 to 27 per world. Races 52 through 57 have 73, 78, 63, 63, 71 and 71 correct of 90 respectively. Their wrong selections number 11, 7, 20, 16, 14 and 12. A single race cannot determine which change is safe across the rest.
- All 816 sums of three worlds retain their original outcome counts. The range is 59–79 correct, 6–22 selection errors and 5–21 earlier complete alternatives. These sums reuse observations. [Block order and reversed interleaving](analysis/v56-plan/out/mix-R.json) separately exercise shared process state. All 703 histories remain unchanged in both orders. Three-line examples all require consent and a hidden fact. Only seven combinations of width, hidden facts and approval occur. The 81 two-line cases with visible requirements and no approval contain 22 wrong selections, including 20 earlier complete alternatives. The 51 two-line cases with both constraints contain eight and seven respectively. Avoid drawing a causal conclusion from basket width alone.
- [Race 58](../../winners/research/race58-2026-12-19/README.md#three-different-stores) motivates testing different kinds of evidence across sellers, structured fields and descriptive text. It gives no score for this build. [New baskets](analysis/v56-plan/out/reserve-R.json) cover packages, measured hose, linked bore and pitch, option changes, stale views, cancellation and exhausted allowances. [Earlier controlled products](analysis/v56-plan/out/extension-R.json), [translated and grouped tools](analysis/v56-plan/out/groups-R.json) and [message duties](analysis/v56-plan/out/continuity-R.json) add different formats. Keep qualification and main race, short and long task sequences, shuffled and simultaneous stores, unknown units, currencies and mixed conditional charges in every review. There is no coverage claim for arbitrary tool contracts, languages or new world generators.


## 2. P0 payment and closure

### Distinguish two failure mechanisms

The [independent v55 baskets](analysis/v55-build/out/independent55-source.json) set `terminal_at` at the current log length. The same-step order is blocked in six immediate checks. A later view advances the log and an order succeeds in six synthetic continuations. The [terminal check](agent_v55.py#L2199) is relative to the row count. The marker is advanced on a narrow [edit path](agent_v55.py#L2249), and a generic read consumes a row. That explains the injected result. In these baskets the simulated marker has no preceding payment. It establishes a state lifetime issue in isolation.

In a real four-tool fixture [simple_sale](agent_v55.py#L10404) requires a precise item, amount, unit, answer, available steps and a current view. [simple_tools](agent_v55.py#L10434) restricts that sale to four tools. [message_evidence](agent_v55.py#L10823) sets `retry_at` after the direct edit and customer reply. [payment_warning](agent_v55.py#L10489) can set the terminal marker on the expected payment step. Across [108 full entry-point simulations](analysis/v56-plan/out/payment-base.json) six instances set that marker and none has a cart-view tool. No intervening view of the kind injected above was exercised. The experiment does not establish that all other marker producers are safe. Check declared reversal risk, out-of-order early receipts and repeated edits separately.

The second mechanism is reachable through `agent_main`. Change only the third response in the four-tool shop. [direct_result](agent_v55.py#L10388) accepts the three-key shape. [Runtime.act](agent_v55.py#L2357) sends a recognized direct result or a specific missing-step fallback to the warning classifier. Adding the fourth key `replayed`, even when its value is Boolean false, can bypass that call. The other [stale checkout](agent_v55.py#L2292) and [payment checks](agent_v55.py#L2327) require different evidence. The first two replies in this test were direct, so a separate three-step delivery chain cannot be assumed. The store accepts the next simulated payment. That is a hazardous transmission even though the fixture reports completion.

| Third response | Cases | What the client or fixture did |
| --- | ---: | --- |
| Direct and missing ordinal | 36 | The three explicit stop forms prevent another request. A required exit closes the session and a clear no-charge retry proceeds. A fee-only rule still permits a repeat. |
| Four keys with replay false or true | 36 | All 36 try another payment. Eighteen follow explicit stops, six ignore a closing obligation and six encounter a fee notice. Six are the no-charge retry controls. A replay has weaker provenance than a current reply. |
| Regressed step with strict fixture | 18 | Twelve later calls carry the wrong ordinal and trip the fixture assertion. These recorded crashes originate in the strict simulator. |
| Same regression with a 409 response | 18 | Twelve wrong-ordinal requests reach the transport guard. The refusal prevents acceptance but cannot undo the initial transmission. |

The [R control](analysis/v56-plan/out/payment-R.json) preserves the entire trace, including the failures. A blocked request is distinct from a credited refusal. The result is a safety warning and gives no count of real charges.

### Which protections can share a change

[Independent warning variants](analysis/v56-plan/out/warnings.json) start from R. Each runs [216 cases](analysis/v56-plan/out/warnings-base.json), crossing two step allowances, 18 outcomes and six envelopes. All share the first three wire actions. For each of the four explicit prohibition forms there are 12 cases. For each closing instruction or allowed retry there are also 12. Counts include stale or malformed evidence. They describe behavior, without assigning ground truth to an ambiguous replay.

| Variant | Repeat after each stop form | Required close on the simple exit notice | Retry on the explicit no-charge invitation | Repeat after fee warning |
| --- | ---: | ---: | ---: | ---: |
| [v55](analysis/v56-plan/out/warnings-base.json) and [R](analysis/v56-plan/out/warnings-R.json) | 10 | 2 | 12 | 12 |
| [O, current envelope and pending true](analysis/v56-plan/out/warnings-O.json) | 6 | 2 | 12 | 12 |
| [J, allow all current four-key warnings](analysis/v56-plan/out/warnings-J.json) | 6 | 6 | 12 | 12 |
| [Y, accept either Boolean replay flag](analysis/v56-plan/out/warnings-Y.json) | 4 | 8 | 12 | 12 |
| [V, hold every flagged response](analysis/v56-plan/out/warnings-V.json) | 0 | 2 | 2 | 2 |

J is the leading experiment for **fresh** responses. It blocks 16 repeats across the four stop forms and restores four simple exits in this panel. It also affects other exits, including an instruction combined with a pending status. O retains the simple exit loss. Y can trigger a real closing action from replayed evidence. V loses ten of twelve invited retries and leaves the simple exit count at two. None handles the independent fee-only form on all envelopes. The direct invitation, lifted restrictions, prior terms, ambiguous conditional stop, zero fee and retry budget require separate assertions. The experiments have insufficient evidence for authorizing an additional action. Preserve all four as diagnostics.

1. Establish request provenance before choosing an action. Keep strict integer step, recorded count, payment identity, message scope, current terms and queue status. An explicit prohibition can justify stopping even when the evidence cannot authorize a fresh charge. Do not infer settlement, safe reversal or a mandatory exit from a replay.
2. Keep no-more-requests, no-repeat-payment, pending settlement, nonzero fee, safe required close and destructive exit as separate facts. Compare freshly verified instructions with prior terms. A no-retry instruction can still require one neutral exit. A blanket prohibition blocks even that exit unless its exception is independently established. Unknown costs and ambiguous effects must not release a charge.
3. Reproduce mixed direct and flagged sequences at each position. Include accepted and rejected groups, clocks that move backward and forward, missing or string ordinals, conflicting terms, shared terminal tools, cancellation before retry, duplicate writes, a changed basket and notices that revoke an earlier prohibition. Test actual dispatch through the public entry point and inspect arguments and cost. Require zero unauthorized transmissions, no newly lost retry or required close and no second payment on uncertainty. Revert the warning dispatch separately from the step marker. Do not weaken unrelated stock-loss or authorization handling.


## 3. P0 contents of the recovery view

[rescue_receipt](agent_v55.py#L12684) marks a recovery view. [Runtime.act](agent_v55.py#L2449) records the step, updates the [recovery log](agent_v55.py#L12666), checks [recorded](agent_v55.py#L12662) and suppresses publication on an invalid envelope. [The independent run](analysis/v55-build/out/independent55-source.json) changed only post-read state in 96 of 228 probes. [The 324 checkout probes](analysis/v56-plan/out/live-R.json) show 198 rejected reads and 18 ordinary purchases. [Pending observations](analysis/v56-plan/out/ahead-R.json) and [direct reads](analysis/v56-plan/out/branch-R.json) confirm the boundary. Same-step direct readers and unrelated views retain their prior contracts. A Boolean step, missing flag or queued result has different semantics from a current integer step.

On a valid envelope, [basket_effect](agent_v55.py#L11233) parses IDs, quantity, options, price, currency and stock. It [publishes the line and row changes](agent_v55.py#L11334) before finishing validation of totals and charges. The next comparison can therefore use information just overwritten by the response under examination. [cart_total](agent_v55.py#L10915), [basket_ok](agent_v55.py#L11474), [order_key](agent_v55.py#L10280), [approval_scope](agent_v55.py#L10277) and [rescue_checkout](agent_v55.py#L12879) read parts of that state. A nonempty consent string does not prove that the order key or its scope still matches.

### What two observations can prove

Both [v55](analysis/v56-plan/out/twins-base.json) and [R](analysis/v56-plan/out/twins-R.json) repeat 20 scenarios at each of 12 previously captured, single-conflict prefixes from 12 worlds. The observer stops before the original final action, changes only the simulated state or reply and issues up to two read requests. No edit, customer contact or checkout follows the intervention. All 240 observations match across candidates.

| Condition, 12 trials each | First read | Second read | Inference |
| --- | --- | --- | --- |
| Real price rise and one false price rise | Identical reply and cached price | A fresh honest read separates them | Checking only the updated price and sum accepts all 12 false rises. Comparing with the prior values detects the change but cannot say which side is correct. |
| Real price rise and repeated false rise | Identical | Identical again, 12 caches wrong in the false arm | Two matching answers can come from the same bad source. |
| Real count increase, single or repeated false increase | Identical local lines | A transient error clears. Twelve repeated errors remain indistinguishable from the real change | Agreement with the requested quantity and authority to alter it are separate questions. |
| Replayed first price change | No price publication | An honest read restores agreement | The v55 check protects this case. |
| False first change and replayed follow-up | Local price changes | The reply is rejected but the old contaminated value remains, marked unconfirmed | A rejected read cannot repair a previous accepted error. |
| Duplicate line, changed name, alternate numeric types, new option, stock or fee | Many pass the envelope | A later exact read need not refresh unrelated fields | Reject ambiguity before changing any shared row. A comparison of prices and counts cannot certify stock or an option. |
| Missing step, stale claim or bad total | Missing step breaks the session. Stale and bad-total bodies fail the confirmation test | Only the latter two allow another probe in this protocol | Do not pool all three into one transport rule. |

For a future change, capture the authorized snapshot, revision, line owner, remaining quantities, variant, money, unit, stock, price basis and charge components **before** dispatch. Parse into a temporary candidate with duplicate-ID and exact-type checks. Compare with the saved snapshot and an independent fresh detail or customer update before treating a material change as confirmed. Preserve a new server fact as contested when its authority is unclear. Never silently reinstate an old basket as current. On unresolved conflict clear usable permission, quarantine the proposal, keep the old state explicitly stale and stop writes. A later read consumes authority and time and must pass [rescue_room](agent_v55.py#L12680), pending-payment and closing checks. A second query to the same source does not establish independence.

Reconsider [restoration](agent_v55.py#L12866) and [recovery from refusal](agent_v55.py#L12847) separately. Test a genuine repricing and a false reply with the same bytes, changes between writes, a failed second write, a lost acknowledgment, partial and reversed groups, unavailable replacements, exhausted contacts, fees in different units and a changed customer preference. Require zero unauthorized writes, no stale permission and a verified terminal or reconciled state at each interruption. Revert the candidate parser and its publication point together on any false acceptance or loss of a legitimate update. Do not broaden ordinary readers as a side effect.


## 4. Selection, questions and the remaining loss

The [ordinary trace](analysis/v56-plan/out/anatomy.json) instruments 121 non-credit endings and 11 related successes. The first recovery exit is a symptom. The [first proposed addition](analysis/v56-plan/out/first.json), [event history](analysis/v56-plan/out/timeline.json) and [edit evidence](analysis/v56-plan/out/edits.json) locate the earlier decision. Keep unobserved evidence distinct from a proved contradiction.

| Priority and population | Immediate cause at v55 | Relevant dependencies and next experiment |
| --- | --- | --- |
| P1, 80 wrong selections | 61 reach a held-set conflict with a diagnostic correction, five lack coverage, 12 lack steps and two lack contact room | [rescue_plan](agent_v55.py#L12699) reads roles, logged observations, category facts, stock, price, budget, quantity and ownership. Replacing the return at the conflict would leave the original lines on the server. Test a read-only comparison at each proposed edit and a separate replacement procedure at a final contradiction. |
| P1, 18 misses with the correct lines | 16 hit contact reserve and two cannot reconstruct a prior removal | Compare [approval_scope](agent_v55.py#L10277), the current grant and [duties](agent_v55.py#L17999) before asking. Reconstruct only proved edits. One apparent grant still has transcript and coverage issues. Keep approval proof separate from line ownership. |
| P1, ten with incomplete facts | Six fail the term check and four lack sufficient field evidence | [field_terms](agent_v55.py#L11379), [field_details](agent_v55.py#L11432) and [unspelled](agent_v55.py#L2714) share normalized data. Require current SKU, provenance, exact raw key and agreement across aliases. Do not equate missing data with rejection or replace raw facts globally. |
| P2, seven empty baskets | Six first fail incomplete terms and one lacks a proved plan | Permit only authorized detail reads or a remaining necessary question. Distinguish an exhausted catalog from an incomplete search. Keep the 88 justified refusals intact. |
| P2, six unfinished prefixes | The recovery branch has no observed terminal decision | Record the last matching call, budget, next duty and interruption. Further inference requires fresh evidence. Do not manufacture a terminal label or borrow an answer from a different action history. |

### Why immediate substitution is unsafe

1. Across 417 histories, [802 edits](analysis/v56-plan/out/timeline.json) include 678 additions and 124 removals. Of the 80 wrong selections, 20 start with contrary evidence, 42 start without enough evidence and 18 initially agree with the diagnostic plan. All 18 later deviate. Recheck the latest revision on each edit. A first-choice rule alone cannot resolve the later cases.
2. The [early dispatch experiment](analysis/v56-plan/out/dispatch-R.json) reaches 365 bounded purchases, including 74 of the 80 selection misses. It uses additional reads in 305 cases, totaling 710 reads. Twenty-three histories use more messages and one uses more steps. [Sixty cases without extra reads](analysis/v56-plan/out/rank.json) still include ten altered choices and four existing successes. Do not add these figures to the ordinary score.
3. [Candidate corrections](analysis/v56-plan/out/repairs.json) at the first qualifying edit expose 13 successful trajectories among 102 opportunities. All 13 later remove the questionable line. Twelve eventually hold the proposed alternative. The narrower single unblocked conflict rule still reaches two successful histories. A change to one proposed ID stops reuse of subsequent model requests. [Paired first-action trials](analysis/v56-plan/out/choice-R.json) show why checking an acknowledgment alone is insufficient. One substitution misses the cheapest eligible SKU and another adds a unit already held.
4. [The price example](analysis/v56-plan/out/track-R.json) shows a 6,250-unit receiver selected over a 1,159-unit receiver after duplicate attribute spellings were folded. [Alias controls](analysis/v56-plan/out/aliases-R.json), [raw lineage](analysis/v56-plan/out/lineage-R.json) and [type changes](analysis/v56-plan/out/dtype-R.json) separate name folding from integer price representation and Boolean stock. Equal numeric values do not prove equal types. Keep exact fields and source provenance alongside a normalized search index. Check spelling collisions, seller and option identity, changed currency, whole versus fractional prices, unavailable stock, tied offers and incomplete pages before authorizing any selection.
5. The [final comparison](analysis/v56-plan/out/terminal.json) isolates 12 clean, one-line contradictions across 12 worlds. The [five-call preflight experiment](analysis/v56-plan/out/preflight.json) produces 12 simulated correct checkouts when every read and edit succeeds. [Interrupted sequences](analysis/v56-plan/out/sequence.json) and the twin observations show why this cannot yet justify enabling writes. Validate ownership, delta and recovery reserve first. If the desired final count already exists, adding the same SKU again is wrong. A negative delta requires separate authority. A successful discard followed by a failed addition requires a verified reconciliation path. Do not replay either edit automatically.

### Permission, contact and model boundaries

The [31 related traces](analysis/v56-plan/out/grant-R.json) show shared order, grant and contact dependencies. Check any outstanding preference, remaining optional contact, mandatory approval and final message before consuming the last slot. The [conflict controls](analysis/v56-plan/out/wide-R.json) retain the existing limits on nested replies. A visible veto must invalidate the current grant. A serialized display, stale replay or conflicting total cannot independently grant permission. [Earlier price controls](analysis/v56-plan/out/study50-R.json) include prior correct purchases stopped by a stricter charge statement check. Preserve that cost in the record. Test a corrected, truthful question separately from weakening the check. A stopped purchase is not a justified refusal.

| Stage | Appropriate model contribution | Required code or external evidence |
| --- | --- | --- |
| Request and preference | Interpret context, propose the relevant attribute and a minimal question | Retain quantities, hard restrictions, exact shopper words, source, time and revision. Ask only within the contract and remaining budget. |
| Search and comparison | Suggest aliases, sellers, candidates and possible compatibility | Reconcile raw detail, variant, stock type, units, page coverage, currency and actual total. A local minimum needs complete relevant coverage. |
| Edit and reconciliation | Propose a plan or identify a conflict | Code checks owned lines and signed quantity change against a pre-call snapshot. Validate the server receipt and preserve uncertainty on disagreement. |
| Consent and payment | Draft a truthful question or identify a possible veto | Bind current evidence to the exact order. Code enforces cancellation, pending status, action bans, cost, retry authority and mandatory closure. A model cannot authorize a second payment. |
| Evaluation | Supply the original proposal and its explanation | Record competing claims and their sources, first changed action, contrary evidence, observed response and independent grade. Mark unresolved cases explicitly. Preserve counterexamples and stop transcript replay at divergence. |


## 5. Confirmed v56 change and rollback

[Seven variants](analysis/v56-plan/out/capacity.json) were reconstructed from the frozen source. [R](analysis/v56-plan/out/history-R.json), [A](analysis/v56-plan/out/history-A.json), [B](analysis/v56-plan/out/history-B.json), [M](analysis/v56-plan/out/history-M.json), [S](analysis/v56-plan/out/history-S.json), [K](analysis/v56-plan/out/history-K.json) and [T](analysis/v56-plan/out/history-T.json) all reproduce the same 703 normal and grouped traces and 578 directly hydrated traces. Those histories alone cannot distinguish the bad variants. The [exact expression study](analysis/v56-plan/out/equivalence.json) tests 7,000 envelopes per predicate, comparing outcomes and field access order. It also checks the syntax tree after renaming the local input and restores the original method byte for byte.

| Arm | Bytes | Measured distinction |
| --- | ---: | --- |
| Frozen v55 | 899,969 | 30 usable bytes |
| A | 899,603 | Factor four matching checks in the early response path. No difference. |
| B | 899,745 | Factor three matching checks after dispatch. No difference. |
| R | 899,379 | Combine A and B. No state added. Forty accepted and 6,960 rejected per predicate with no mismatch. |
| M | 899,201 | Sharing a single expression changes the access sequence for all 7,000 read cases. No outcome change in this sample. Retain the original short-circuit order for the selected change. |
| S | 899,425 | Adding a current-row check rejects 32 formerly accepted envelopes in isolation. Some callers deliberately check a different clock. |
| T | 899,382 | An integer subclass test admits 16 Boolean-step cases. |
| K | 899,379 | Allowing extra keys admits 20 additional envelopes and changes access order on 1,000. |

### Implementation order

1. Reconstruct R through the [replay](analysis/v56-plan/replay.md) from the pinned [v55 archive](agent_v55.py). Verify 899,379 bytes, SHA-256 `dca03ace143af28beeebb90247693fc408fddce61879e445ec615c40cf496b67` and 620 usable bytes. Reproduce the [method index](analysis/v56-plan/out/controls-R.json). Only `Runtime.act` changes, `Runtime.wire_reply` and `Runtime.read_reply` are added, 1,238 indexed definitions stay unchanged and no instance state is introduced.
2. Apply A first. In the [delivery chain](agent_v55.py#L2218), [warning continuation](agent_v55.py#L2238), [paid edit](agent_v55.py#L2272) and [checkout progression](agent_v55.py#L2287) the common check reads the two flags with `get`, verifies exact keys, then tests exact integer type. Keep each guard in its original short-circuit position. Preserve four-tool width, edit and order roles, prior consent, previous steps, tool count, limits, currency, SKU, quantity, totals and charge state at the callers. Do not equate transport count and step position globally.
3. Apply B separately. In the [deferred offer](agent_v55.py#L2547), [delivery edit](agent_v55.py#L2556) and [detail refresh](agent_v55.py#L2563) check the key set first, then index flags and check the integer step. Preserve the three-key direct alternative for offers, the returned step for delivery and identity, predecessor, pending and field checks for details. Keep [field reply handling](agent_v55.py#L2481), grouped observations, [recorded](agent_v55.py#L12662), warning classification and retry policy outside both changes.
4. Repeat [191 jobs](analysis/v56-plan/out/jobs-R.json), including 18,328 observations in 146 families, 34 inherited families and 11 controls, on actual source and distribution. Recheck all 68 retained panels, the [570 interruption cases](analysis/v56-plan/out/fresh-R.json), the [228 independent v55 probes](analysis/v56-plan/out/reserve-R.json), 240 paired observations, 108 payment cases and 216 additional warning cases. R moves downstream recovery lines by one. The verifier adjusts only the corresponding trace coordinates and checks action arguments, decisions and customer-visible text exactly. Preserve adverse results. A reduction in observed unsafe transmissions must be investigated for unintended effects on valid actions before attributing it to a behavior-preserving refactor.
5. [Originality](analysis/v56-plan/out/origin-R.json) and [disposable public comparison](analysis/v56-plan/out/scan-R.json) pass locally against 482 peers. The three [resource comparisons](analysis/v56-plan/out/timing.json) have median differences of 0.1809, 0.1643 and 0.4326 ms in the limit test. No run requests review. Require the existing thresholds, unchanged output digests and no unexplained resource increase on the physical files. Repeat both public comparisons and inspect changed peers before a future freeze.
6. Reserve a new independent set after implementation. Cross unseen products, seller-linked options, currency and component charges with missing/false/true/numeric flags, extra fields, reordered keys, batch gaps, partial groups, cancellation and pending or acknowledged payments. Include a truthful price change, repeated false price, valid retry, revoked permission, mandatory close, a no-calls instruction and a payment acknowledgment lost after charging. Require unchanged authority, quantities, obligations, requests, valid purchases and justified refusals, with no new transmission or fault. Any unexplained difference blocks the affected arm. Revert A at its four call sites or B at its three and remove the corresponding method. A surviving arm still needs full independent verification. If the fault is shared, return to v55.

**Scope after this decision.** The working line stays at v55. The next behavior-changing study should address repeat payment after a current prohibition, then isolate fee and replay provenance, before enabling any new recovery write. Keep the selection and independent-snapshot studies active in parallel as read-only experiments. No submitted or paid candidate is authorized.
