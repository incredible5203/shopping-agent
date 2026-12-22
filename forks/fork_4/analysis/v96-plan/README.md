# fork_4 v95 after freeze · Why an unavailable product can still be ordered

22 December 2026 · [v96 decision](../../update-plan-agent-v96-2026-12-22.md) · [Build review](../v95-build/README.md) · [Coverage and limits](out/coverage.csv) · [Reproduction](replay.md) · [Verified evidence](out/verified.json)

**Keep v95 on hold.** The new separation rule recovers real two-line requests in the harness, but also makes a previously unreachable checkout possible. A positive integer stock count and a distinct matching name do not establish that the store permits purchase. This affects the decision to transmit an order. We observed no real purchase or charge.

## What was measured

[Source](../../agent.py) `7801f11b85c864dd8ab527e916bb8464d78cc4d9`, [distribution](../../dist/agent.py) `824ef24500189cceacb19e75c6535c4816fad822` and [v95 archive](../../agent_v95.py) `9b3407fcb50eaefe000020d68b6db2f023ce0c82` have the same 899,583 bytes and SHA-256 `e3179b4170881e3ca7807e1e82e3154f91f9461dcc8390ff47d336b9e10d8603`. The [v94 control](../../agent_v94.py) is `3ac2223566a6057f211d1305d06586f794230d3a`. The experiments load the pinned archive in disposable processes. Trial letters are local to this review. A counterfactual customer or model response comes from the test harness at the new turn. No real transcript is continued across a changed request.

[Race 61](../v95-race61/README.md) measured Kite v2 on v83. It passed 24/180, with 62 procedure misses among 97 orders and 20 failures in 30 single-focus visits. Of 176 first contacts all were bundled, 60 replies asked for a split and 89 requested another formulation. That record identifies the cost of losing elementary requirements and duties. It supplies neither the exact private prompt nor a v95 result. The [world matrix](out/coverage.csv) separates one observed race epoch from controlled changes in products, shops, currency, schema, budget and order. The test labels below follow each fixture's explicit semantics. A withheld request does not prove a satisfactory decline.

## Trace from the request to the external effect

1. [Loom.run](../../agent_v95.py#L12527) starts an episode. [Request.ask_brief](../../agent_v95.py#L2628) gets an item proposal. [read_items](../../agent_v95.py#L2593) creates `items`, then [merge_twins](../../agent_v95.py#L2612) tests quantity, shelf and shared property conflicts. On the exact direct clause it keeps both numbers and sets the instance field `separate_pair`. The map `became`, the item lists and the binding in `bound` all survive. There is no per-turn reset of this marker. One request per instance is an assumption. The ordinary alternative, duplicate and revoked controls do not set it.
2. [needs_now](../../agent_v95.py#L2988) enumerates `musts + told` minus `dropped` under the current owner. Absence of a parsed property yields no pair in this list. An empty generator in the order check therefore returns true. A retained `bound` states that two lines need checking. It does not show that they fit. This is separate from loss of ownership, and separate again from commercial availability.
3. [CatalogRows.absorb](../../agent_v95.py#L3067) walks the response, learns the identifier and updates `rows`. The `flips` test looks for a boolean transition from True to False. An initially false flag has no earlier True. A configured `stock_key` also narrows that transition test. [sold_out](../../agent_v95.py#L3402) consults `unavailable` and `gone`. Neither set is a complete representation of a store's sale policy. A flat row can keep `stock=4` and `orderable=False` at once. The test traces confirm the false value survives in `rows`.
4. There are several routes to a write. [set_cart](../../agent_v95.py#L10143) shapes one or more requests from [cart_calls](../../agent_v95.py#L10192). Corrections, model tool proposals and rescue also reach the dispatch chain. Actual resolution is [HxDeadPage.act](../../agent_v95.py#L12926) → [HwLedger.act](../../agent_v95.py#L13019) → [Runtime.act](../../agent_v95.py#L1954). The wrappers can count, refuse or observe pages. The final implementation drops queued reads, checks choice and closure, and determines `od` and `decline`. An edit does not enter the order-only block. [The external call](../../agent_v95.py#L2041) can therefore change the cart first.
5. [CartLines.basket_effect](../../agent_v95.py#L10283) reconciles `cart_lines, options, cart_view, cart_seen_at, money, payable` and stock. Some notices write price, currency or stock straight to `rows`. A later receipt can correct or invalidate a listing. Rejecting a write may remove the only observation that would have revealed a correction. That fact cannot authorize an unsafe write.
6. On an order, [the v95 check](../../agent_v95.py#L1982) removes a unique matching identifier from a local `left` set for each `n,t`. Each `i` accesses a row `d`. It rejects nested, list, colliding, divergent, wrong-count, wrong-title, nonintegral-stock, insufficient-stock and named stale evidence. It checks all active name/value pairs for that owner. It never consults an independent purchase prohibition. This is the first missing checkout decision when all item facts are present. [Approval scope](../../agent_v95.py#L9385), [basket checks](../../agent_v95.py#L10538), duty, delivery, price and payment gates still run. They cannot reconstruct a missing product prohibition.
7. For example, [open the status ledger](out/transitions.csv) at `orders,0/orderable/plain`. The store has a pitch pipe and a tuning fork in the same collection. The second row has four units and a false orderable flag. Both edits reach the store. v94 holds after collapsing the items. v95 preserves them and sends the order. The proposed X keeps both objects and edits, blocks that order and exits after two additional inference calls. Changing the negative to a positive preserves the request. The [full before/after state](out/orders.csv.xz) includes actual arguments and responses. The [independent forms](out/boundary.csv.xz) put the signal on either item.

## What the status experiments rule out

| Trial | 168 visits, supported / unsupported / unknown requests | 176 independent visits, same order | Interpretation |
| --- | --- | --- | --- |
| Frozen v95 | 48 / 88 / 24 | 80 / 64 / 32 | Both sets include unambiguous product prohibitions. |
| E | 40 / 40 / 8 | — | Requiring literal True on five raw keys loses string confirmations. |
| A | 24 / 16 / 8 | — | Adding availability, stock status and record freshness rejects legal channel exceptions. |
| B | 16 / 16 / 0 | — | End-of-line goods can still be sellable. |
| F | 48 / 24 / 8 | 56 / 24 / 0 | A closed set of positive forms loses 24 purchases on numeric, translated or alternate positive values. |
| G | 48 / 0 / 8 | 40 / 24 / 0 | Extra availability checks look good on the first stores and lose another 16 on shipping and digital exceptions. |
| **X** | **48 / 24 / 24** | **80 / 24 / 32** | A narrowly defined contradiction veto preserves every observed valid order. It does not resolve unknown status. |

[Original and raw-key controls](out/availability.json) · [Positive-value trials](out/permission.json) · [Explicit negative trial](out/orders.json) · [New stores](out/boundary.json) · [Paired cases](out/transitions.csv)

X blocks **104** unsupported requests, preserves 128 supported ones and leaves 48 unsupported and 56 unknown. There are 112 holds including eight earlier holds. The 48 residuals split equally between `available, in_stock, is_current` and `cannot_buy, can_be_ordered, purchase_allowed`. A negative flag can concern a channel, an earlier state or a different SKU. A field such as `cannot_buy` also reverses polarity. A null, empty string, zero and unrecognized word remain unresolved. X does not upgrade them to evidence. The existing path may still order in these states. **This is a live-use blocker.**

Each changed visit uses two extra simulated model calls after `blocked('line uncertain')`. Calls increase from 1,224 to 1,352 and 1,232 to 1,312. All 344 episodes close, with zero contacts and the same 688 cart edits. Inspect prompt and schema costs on a fresh build before drawing any budget conclusion. The [retained groups](out/retained-X.json) and [full comparisons](out/controls.json) include existing failures. No score, live timing or price estimate follows from these counts.

## Which changes must be coupled

### Reading, ownership and proof form one decision

[New 180-visit comparison](out/clauses.json) · [Rows and prompt hashes](out/clauses.csv.xz) · [Independent 120-visit challenge](out/blind.json) · [Full state](out/blind.csv.xz)

A buyer asks for a pitch pipe and a separate tuning fork with color exactly green. A plausible brief supplies two valid product names but omits green. [reread_brief](../../agent_v95.py#L2653) checks missing roles, items and shared shelves. A second valid-looking proposal can lose another field. The complete-clause match at line 2617 fails once the extra property appears. The old merge can then consume the second item. If the requirement survives on the wrong object, later search, answers and checkout all see the wrong subject.

| Test policy | 180 visits, matching / unsupported | 120 changed visits, matching / unsupported |
| --- | --- | --- |
| Frozen v95 | 8 / 36 | 0 / 0 |
| U, allow an extra exact property without binding it | 28 / 32 | 24 / 56 |
| R, extract the literal on the second item | 28 / 4 | 24 / 24 |
| D, skip some flexible words | 28 / 4 | 24 / 24 |
| J, require agreement with the model | 16 / 4 | 16 / 0 |

The first panel leaves 60 visits ungraded for flexibility, polarity, cancellation, preference and extra obligations. The second keeps uncertain variant and label cases separate. U's 32 unsupported transmissions were all new relative to the original per-case paths. R's four remaining failures in the first panel concern an unfamiliar key. In the second, correct property recovery exposes three sale-status conflicts in eight visits each. J withholds valid purchases when the model omitted a fact. Do not select any of these parsers. Require an original span, subject, normalized property, polarity, operator, value and revision at every consumer. If two readings disagree, keep the old supported fact, preserve the unresolved conflict and spend at most a permitted targeted observation. Do not use prior shelf membership as a universal owner.

### An order check cannot simply be moved to the first write

[Per-task results](out/effect.json) · [Action counts](out/edits.csv) · [Changed traces](out/differences.csv.xz) · [72 recovery cases](out/recovery.json) · [Wire and state](out/recovery.csv.xz)

On the 192 build cases, positive quantity additions have 36 explicit conflicts and 36 unknowns. T refuses a changed title, S insufficient integer stock and P contradictory string values. Each removes 12 conflicting additions. TS removes 24. TSP removes 36 but produces 216 blocked attempts as the model repeats the proposal. In a separate panel the store can update the row when acknowledging the edit. T, S and P each lose eight previously supported final requests. TSP cuts 48 supported requests to 24 and raises calls from 552 to 648. The loss is still present with C. These cases measure the value of the later observation. They do not turn a bad initial mutation into a permissible diagnostic.

The next experiment must distinguish a new addition, a replacement, a count reduction, a removal and a repair. Obtain an authorized read or quote first where possible. If no such tool exists, retain uncertainty and preserve the ability to close lawfully. Dedupe retries on item, fact revision, operation and quantity. Reopen after material change. Preserve sale consent, seller and pack restrictions, cost, payment and exit checks following the response. A bulk tool or a delta quantity needs its own schema proof. The narrow single-SKU tests do not establish this.

### Cache correctness is independently reproducible

[Cache mismatch matrix](out/cache-results.json) · [Per-case outputs](out/cache.csv.xz) · [Aliasing](out/alias-cases.csv.xz) · [Rescan counts](out/cache-work.csv) · [CPU medians](out/median-N.csv) · [Measurements](out/cpu-N.csv)

`CatalogRows.absorb.walk` binds `old` to `rows[ident]`, updates it in place and shallow-copies it to `full` when [_fact_block](../../agent_v95.py#L1008) finds enough scalar values. Subsequent fragments update an existing full record. `rows_rev` increments after the walk. It protects category and title selection, while [Follow.record_words and unit_sizes](../../agent_v95.py#L8311) use only the count of full records. [HrTidy.hr_cache](../../agent_v95.py#L13595) uses the name, key, both counts and step. Replacing a gauge of 5 mm with a length of 2 m keeps all three caches warm in the same step. A later step repairs the text cache alone. `unit_up, amount_word, hr_store_phrases, hr_store_texts, hr_ground` and the anchor and vocabulary paths can then disagree with the actual record.

| Candidate | Stale after 112 ingested changes | Cost or failure |
| --- | ---: | --- |
| V | 60 | Length and step keys miss replacements. |
| K or W | 37 | Refreshing only the two Follow caches leaves text stale. |
| H or M | 48 | Refreshing only text leaves unit and word results stale. |
| KH or I | 0 | At 120 products, twelve price changes trigger 2,880 record visits. |
| L | 0 | Misses an input dictionary mutated in place and resubmitted. Equality also hides field order changes. |
| C | 0 | Copies incoming dictionaries and compares string forms of the merged row. Costly for wide records. |
| N | 0 | Copies immediate dictionaries. Compares selected scalar blocks and checks changed keys and types before mutating `old`. |

C and N preserve the old revision lifecycle and avoid full Follow rescans on pure price changes. N leaves 0 mismatches in 51 further ingestion and external-alias probes. All eight intentional direct replacements and another six direct mutations still break consistency. The [writer map](../v95-plan/out/resolved.csv) identifies `CatalogRows._state` and `absorb.walk` as the normal writers of `full`. [CartLines.basket_effect](../../agent_v95.py#L10283) also writes price and stock, and [Ending.rescue_plan](../../agent_v95.py#L11794) writes to `rows` without updating `full`. The injected direct mutation is a distinct hazard. It is not established as a routine catalog path. Deep descendants, alternative writers and changes to item membership still need coverage.

N's median on twelve 500-row wide refreshes is 88.74 ms of thread CPU against 416.26 for C and 40.85 for V in the same five-repeat batch. On twelve true content changes it is 211.41 ms against 0.18 for the stale baseline. Full rescans are the main remaining cost. The [earlier timing run](out/median.csv) is separate. Thread time excludes remote latency and does not establish a deadline guarantee. N alone passes the [retained tests](out/retained-N.json) and matches the [192](out/paired-N.csv.xz) and [72](out/recovery-N.csv.xz) paths. Combining N with X uses 900,171 bytes. Keep it separate and investigate per-record updates or a dirty revision consumed only when needed.

## Shared state audit and remaining independent work

[Complete method index](out/links.csv) · [Nested calls](out/lexical.csv) · [Actual class resolution](out/dispatch.csv) · [7,126 focused site references](out/state.csv.xz) · [Inventory](out/graph.json) · [Reproduced negative controls](out/residual.json)

All 1,441 named scopes, including 41 local definitions, are joined to the 80 classes and module functions. There are 2,359 code objects, 32,046 symbol records and 111,057 syntax sites. The index ranges are one-based data rows, excluding the header, in the frozen [sites](../v95-race61/out/trial-sites.csv.xz), [symbols](../v95-race61/out/trial-symbols.csv.xz) and [scopes](../v95-race61/out/trial-scopes.csv). The module/class bucket retains operations outside a named function. Site rows are expressions, not counts of distinct live variables. The graph reuses the matched [v94 function map](../v95-plan/out/function-paths.csv), adds local calls, the direct order-time use of `needs_now`, its property dispatch and normalization. Twenty functions directly call `needs_now`. The reverse graph reaches 423 other scopes, with a longest shortest path of 14. A possible static path is not a trace. Indirect extension methods, computed keys supplied by unseen stores and externally mutated objects remain open. No unmatched named scope was discarded.

| Failure | First wrong state, propagation and preservation test |
| --- | --- |
| Partial read and revision | The [36 readings](../v95-race61/out/reading.csv) reproduce missing finish, an incorrect glossy value, steel retained without finish, and a weak second read. `ask_brief → reread_brief → read_items → promote_wishes → bind_fits` can change both hardness and owner. Repeat the source-ledger experiment with unconstrained, quoted, conditional and withdrawn controls before allowing it to change a task. |
| Repeated questions | [set_lanes](../../agent_v95.py#L15735) builds `lane_used, lane_spent, lane_found`. [next_ask](../../agent_v95.py#L7234) and [finish_ask](../../agent_v95.py#L7167) use attempted labels, delivery and `field_done` differently. In [320 transitions](../v95-race61/out/interpreted.csv) a split or unclear answer can consume an optional topic. A required topic can remain unresolved after two tries. Track semantic topic, successful send, understood answer and duty completion separately. Permit a different formulation only within contact and ending reserves. Preserve explicit grouping. |
| Alias and record selection | [_fact_block](../../agent_v95.py#L1008) favors a large scalar dictionary over a singleton. [key_table](../../agent_v95.py#L3138), [twins](../../agent_v95.py#L3211), `done, per, plain, values` and `_FIRST_SPELLING` can suppress a directional property. The [76 alias records](../v95-race61/out/aliases.csv) reproduce this. Keep raw owner, path, source and axis. Reorder rows, switch shelves, alternate agents and check input versus output and packaging versus product. A named-field shortcut in the [earlier study](../v95-race61/dependencies.md) lost four brand cases. |
| Answer, amendment or drop assigned to the wrong product | `HeRelRef.hear → HeDropMap.hear → HrTidy.hear` can exit on a quiet reply. `HxAnchor.take_heard → HrTidy.take_heard` can set `accepted` before cleanup. [54 changes](../v95-race61/out/attribution.csv) include two guarded updates and four each via direct and catalog paths applied to the wrong second item. Validate speaker, owner and reversal before any change in [change_needs](../../agent_v95.py#L3857), [amend](../../agent_v95.py#L9787) or [regroup](../../agent_v95.py#L13830). Refresh `field_done, checked_at` and approval after a real change. |
| Numeric boundaries and links | [101 comparisons](../v95-race61/out/measurements.csv) cover 48 request, 48 reply and five linked exclusions. Each ordinary source yields 12 correct, 15 wrong, 11 abstentions on known values and ten overclaims. `_amounts, _limits, _same_amount, _hr_same_amount, _near_within` and `HwFacet.hr_need_verdict → HrProof.hr_need_verdict` must preserve dimension, direction, strict endpoints, range, pack basis and polarity. Keep currency and exploratory ranking separate. Test met, contradicted and unknown before any replacement. |
| Authority, budget and payment | The [632 budget visits](../v95-race61/out/coherent-budget.json) still include 364 unsupported requests. The [earlier payment analysis](../v95-plan/README.md) found 153 unsupported second requests among 273 cases. These counts do not establish double charges. Keep `approved_scope, order_key, stale_order, paid_at, paid_echo, paid_now` and exit authority tied to actual receipts. Require legitimate retries, corrections and lawful closure in a separate experiment. |

The five detailed panels behind the first five rows were rerun on v95 and N and matched the pinned data byte for byte. The budget comparison is also an exact replay. The full payment classification and historical public counts are prior evidence. [The earlier dependency review](../v95-race61/dependencies.md) gives the underlying counterexamples. These retained failures constrain future changes even when a panel reproduces perfectly.
