# From the first instruction to the last receipt in fork_4 v103

22 December 2026 · [Frozen program](../../agent_v103.py) · [Local freeze](../v103-build/README.md) · [v104 decision](../../update-plan-agent-v104-2026-12-22.md) · [Replay](replay.md) · [Manifest](out/verified.json)

The frozen source, distribution and versioned copy are identical at `d49ea49c844dc293a310e1d71d86ca50fa0a37c9`. Each is 898,698 bytes with SHA-256 `9879171805dbeca15fe5c73e040236a91158f7d58301624b11b61f06c59b4d44`. The [build record](../v103-build/out/verified.json) pins the original v102 control, final source and offline evidence. All probes here use simulated tools and controlled model replies. No production customer, payment or paid inference was involved.

**The first risk is loss of meaning as data changes representation.** A named demand becomes a numbered draft. A product observation becomes a mutable row. A customer response becomes a property on an item. A proposed cart operation becomes a quantity. A receipt becomes a total or permission to continue. Several consumers check only the resulting value. They cannot reconstruct a lost owner, a missing requirement, an earlier refusal or the authority of a price. The three remaining unsupported orders in the repeated panels are one consequence. Separate entry tests demonstrate wrong decisions even when the procedure is parsed correctly.

## How to inspect any function or variable

1. Start at `agent_main` in the [forward index](out/forward.csv.xz). The first 61 distinct calls on the selected clean entry path give observed order. The other route columns give possible paths, direct callers, downstream functions, reads, writes and possible access to an effect. The [chronology](../v103-build/out/sequence.csv.xz) retains 11,220 events from 66 entries. A new execution from the pinned file matched the chronology. These include opening and lookup paths, a completed environment and a deliberately incomplete mock.
2. Follow [method resolution](../v103-build/out/dispatch.csv) and [class bases](../v103-build/out/classes.csv) before selecting a method body. The file has 80 classes, 1,443 function definitions and 50 names with overrides. The index adds a module record. The static traversal reached 1,425 definitions. Inspect indirect sites separately. Of 15,735 [call sites](../v103-build/out/call-sites.csv.xz), 10,375 lack an explicit local target, including library and dynamic calls. A shortest path need not be the path used by a particular visit.
3. For each receiver, [lineage](out/lineage.csv.xz) gives the initial observation, possible writers, mutation sites, aliases, readers and readers on effect paths. Use [access sites](../v103-build/out/access.csv.xz) for the actual source location. The 706 entries include properties and inferred receivers. An absent initial value can mean late creation. An observed reader does not establish that it read every field during that execution.
4. The ranges in the index refer to the one-based data rows of [scopes](../v103-build/out/trial-scopes.csv.xz), [symbols](../v103-build/out/trial-symbols.csv.xz) and [sites](../v103-build/out/trial-sites.csv.xz). [Bindings](../v103-build/out/bindings.csv.xz) distinguishes same-spelled locals and nested scopes. All 2,376 scopes, 32,305 lexical entries and 112,152 sites were rematched. [Trial definitions](out/definitions.csv.xz), [changed sites](out/changed-sites.csv.xz) and [changed bindings](out/changed-bindings.csv.xz) retain six versions of the graph and the locations in affected definitions.
5. [Measured coverage](out/forward.json) marks 618 definitions seen across the entry and paired profiles. **825 have only static coverage in that measurement.** This is an inventory of the entire file with bounded execution evidence. It cannot certify every branch, exception, alias or future store format.

## Execution review

### 1. Environment, tool meaning and budgets

[Entry](../../agent_v103.py#L16857) creates `Heron`. [Runtime construction](../../agent_v103.py#L1685) reads `environment.policy_view`, `request`, `tools`, `schemas` and `uncertain_tools`. `start_counts` initializes time, cost, misses, pending amounts and caps. `_Limits`, `_EnvLane` and `_ModelLane` precede state initialization in Request, Catalog, Search, Interview, Chains, Follow, Cart, Ending and Loom. The names `_state` and `act` are shared across classes. Direct calls to individual initializers and virtual dispatch have different targets.

[Ingress probes](../v103-build/out/ingress.csv) cover 63 budget and schema variations. Duplicate tool definitions with conflicting contracts are excluded from dispatch. A valid name in `schemas` still says little about set versus delta, whether reads are safe to batch, or whether the same tool ends by buying or declining. A zero limit becomes 30, as do certain malformed values. This is a risk if zero means no steps. Its real interpretation depends on the store contract. Check absent, zero, negative, fractional, already closed and one remaining step independently. Do not assign new capacity to an explicit exhaustion signal.

[Loom.run](../../agent_v103.py#L12671) returns immediately when finished. Otherwise it reads the request, restores the opening, absorbs observations and may inspect fields before `SearchOpening.first_moves`. `left`, the ending reserve, the contact limit, `env.count`, `kept` and `ahead` affect early search and every later action. A read cached or prepared before a write must not become current evidence after that write.

### 2. Shopper text, required lines and procedure

[Draft extraction](../../agent_v103.py#L2700) uses `ask_brief` and sometimes `reread_brief`. [Request parsing](../../agent_v103.py#L2752) filters `roles` against schemas, separates end arguments and repairs a narrow sequence of affirmative clauses. `read_items → merge_twins → bind_fits` maps the result to item numbers, quantities and references. `unmix` and `read_limits` finish the pass. [needs_now](../../agent_v103.py#L3086) combines `musts` and `told` with drops. This same data controls search, judgments, questions, cart checks and the approval key.

* The freeze improved [literal requirements](../v103-build/out/requirements.csv) from 20/40 to 40/40. A [different 60 cases](out/obligations.csv) produced 24 mismatches. Natural modifiers, counts, spoken format, missing first line, second-only draft, duplicate, different name and repeated clauses each failed three times. An aligned prefix can recover a trailing item. A bad first owner prevents alignment, and a shared shelf cannot prove two demands identical. On this set, 33 proposals involving a mandatory condition reached the intercepted edit boundary. These groups overlap. A transmission is evidence of what the agent attempted.
* `command` folds case and spacing. The first `last` expression allows a limited product alphabet. Another expression accepts decimal points but recognizes a different list of prohibitions. In “Please buy one screen 15.6! Please do not purchase it.” neither expression establishes the stop. This explains the three extra-panel transmissions across repeated worlds. It also explains why fixing only decimal punctuation misses brackets and multiplication signs.
* [Procedure tests](out/procedure.csv) vary six names across six stop or wait instructions, four allowed or quoted instructions and two ambiguous reversals. The baseline sent 17 of 36 prohibited orders. Substring cancellation missed three and suppressed 18 of 24 legitimate orders. A decimal extension missed 12. The complete escaped subject retained the existing procedure rules. The [actual D source](out/exact-procedure.csv) stopped all 36 and kept 24/24 valid sends. The 12 ambiguous cases still sent and remain ungraded. No broader authority follows from this result.

### 3. Product observations, facts and changing stores

[CatalogRows.absorb](../../agent_v103.py#L3165) walks into observations and updates `rows[ident]`. `full`, `unavailable`, `seen_order`, `rows_rev` and views describe different kinds of evidence. A recursive child can lose its parent's partial, replay or revision flag. An in-place update retains omitted fields. A partial patch may need those fields. A replacement offer may make them false. A truthy sale flag can coexist with a current checkout veto because [Runtime.act](../../agent_v103.py#L1959) collects both directions and rejects only a particular flag set.

* [Fact selection](../../agent_v103.py#L1008) favors a large immediate scalar block. One true fact may be skipped, and packaging or a broad metadata block can win. In [48 field cases](../v103-build/out/facts.csv) 32 scoped positives were missed, 12 exposed fields lacked consistent proof and four were both exposed and supported. `full` is insufficient to certify any specific requirement.
* [key_table](../../agent_v103.py#L3239) and `twins` share word overlap and sample values. Product width and package width may agree by accident. [Alias controls](../v103-build/out/aliases.csv) found 17 false merges in 48 comparisons. A restrictive alternative avoided those merges but kept only eight of 20 semantic matches and lost two previously correct matches. Keep original key, object path, owner, unit and raw value even when grouping for display.
* [Unit comparisons](../v103-build/out/units.csv) disagree with the stated three-way expectation in 20/30 cases. `_amounts → _same_amount` and `_near_within` can lose the denominator or strictness. Ten centimetres violates “under 10 cm”. A length cannot prove a speed. The small dimensional and strict-bound comparator matched the set. Composite packaging, tolerances, rounding and unfamiliar units still require explicit evidence.

### 4. Search, page progress, product choice and revisits

`first_moves → read_shape/read_on → read_through → rank_pool/open_order` feeds item-specific comparisons. Late model calls can read the same evidence through `HrCore.call_reply` and `hr_turn_cache`. [Record words and unit sizes](../../agent_v103.py#L8409) now refresh in a changed-detail path. Other caches have independent identities. [Page controls](../v103-build/out/pages.csv) show unequal warm and cold summaries after a changed total or replacement rows, although an extra page, version or step can force recomputation.

[Row judgments](../../agent_v103.py#L5479) store `row_verdicts[ident] = needs, met, breaks`. Equal need text can recur on a different owner or changed product. `read_cache` stores request version, step and text against tool arguments. [fit_index](../../agent_v103.py#L10799) uses counts and `fit_leads`. Equal counts cannot encode new material or compatibility. A stale hit can suppress a page read, carry a former match into ranking, then put an invalid first choice into the cart.

[Seven interventions](out/revision.csv.xz) each used 44 scenarios. Baseline had 24 stale reads, eight inconsistent fit results and four wrong first choices. Bypassing reads and recomputing fit fixed their respective symptoms. Owner and content invalidation alone increased wrong first choices to eight. Removing stale judgments eliminated an accidental ranking preference. With all three invalidations the same eight remained. Adding a stable preference for verified current evidence removed all three discrepancies. Sorting alone left the two cache defects intact. Change invalidation and ordering together, preserving the user's objective among equally verified offers.

### 5. Questions, interpretation and contact reserve

`plan_lanes → next_ask → finish_ask` shares `lane_used`, `lane_spent`, `field_tries`, `msg_used`, `pending` and `lane_found`. [finish_ask](../../agent_v103.py#L7268) charges the sent question and filters model entries. `HxAnchor.take_heard → HrTidy.take_heard` can [mark a property accepted](../../agent_v103.py#L13920) before `hr_clean_need`, `hr_ground`, `hr_value_check` and `hr_fresh_need` finish. Pointed references take a separate branch. `HwReach.settle → HrPairFollow.settle → hr_settle_single` can then remove the unresolved field from future choices. Subsequent `needs_now`, comparison and checkout use the changed list.

In [five arms of 40 responses](out/answers.csv), the baseline accepted four invented, four wrongly attributed and four negated claims alongside four direct and four correctly restated answers. A literal guard eliminated invented and negated claims but lost all four restatements and kept two wrong owners. The combined trial kept “the surface should not shine” as a restatement of matte in this fixture and restored both valid groups. It still accepted two wrong owners. Reopening unresolved fields changed eligibility for another finish question from two to 26 cases. This is potential demand for contacts. The [160 reserve cases](../v103-build/out/questions.csv) are separate. The 3,512 panel visits contain no contacts and cannot prove that a new dialogue policy is affordable.

### 6. Turn execution, edit permission and the projected cart

[Loom.turns](../../agent_v103.py#L12767) passes proposals through `answer_turn` and [HrCore.call_reply](../../agent_v103.py#L16098). The `carry_out` method chain includes HxDeadPage, HwLedger, HrNotice, HxDeclineNote, HrEndgame, HrAddCheck and HrCore. Some branches return early. A model proposal, a cache hit, a blocked action and a transmitted operation have distinct effects. `Loom.cart_moves` and `HrUpgrade.hr_cart_call` also affect the cart path. The effective [act chain](../../agent_v103.py#L13070) runs HxDeadPage, HwLedger and Runtime before [the environment call](../../agent_v103.py#L1485). Inspect the final arguments even when an earlier wrapper approved a proposal.

[Cart checks](../../agent_v103.py#L10661) distinguish stock and explicit edit bans. `invalid_line` returns early on multiple owners before applying single-item quantity, title, budget and fact tests. A title sharing a word can still denote an accessory. A missing value does not contradict a key and can pass. Product facts in `specifications` fall outside the row and `facts` scan. `basket_owners` and `basket_ok` may reject a later order after an unwanted cart edit has already happened.

The [16 edit probes](out/cart.csv) compare intercepted `set_line` calls with a deliberately strict projection. Eleven sends disagree. These include unknown IDs, repeated entries, a Boolean quantity, a nested delta, competing IDs, a different color and removal of an unrelated pre-existing line. The comparator also rejects no-ops and requires exact titles. The 11 are audit disagreements, not 11 proven unauthorized cart changes. Require the exact operation contract, all proposed lines, projected totals and the customer's permission before sending. Retain the current cart until a current receipt proves what changed.

### 7. Charges, approval, terminal actions and exceptions

[price_figure](../../agent_v103.py#L3362) accepts a first numerical dictionary member and tolerates non-digit prefixes. [basket_effect](../../agent_v103.py#L10396) updates cart evidence, `charges`, `money`, `payable` and `unclear`. `cart_total` feeds affordability, messaging, quote scope and the retry identity. A valid final of 30 for three items costing 10 each can already include tax. A range with a minimum of 1 and a named tax amount of 2 must not silently become a charge of 1.

[120 price probes](out/money.csv) crossed 20 formats, three currencies and two unit prices. The current decision lost six tax-included and six named-amount cases, and accepted six signed and six untyped range cases. A role-specific Decimal check matched all 120 under the declared assumptions. It has no evidence for unfamiliar minor-unit conventions, localized separators or credits. Refetch a current typed quote under those conditions.

[CartGate.approval_scope, order_key and stopped](../../agent_v103.py#L9491) combine message text, order identity, version, budget, quantities, requirements and a selection of row fields. `message_evidence` must distinguish current approval of that exact action from an answer to a field question. A quoted refusal, a change to an offer and a direct cancellation are different transitions. Approval covers named fields including variant, seller ID and offer ID, but those names cannot cover arbitrary replacement schemas. A changed merchant, channel, currency, selected owner or nested hard fact must invalidate affected evidence even at the same price.

[Runtime.act](../../agent_v103.py#L2081) sets `edit_pending` and `order_outstanding` before sending. An edit acknowledgement with `ok=True` may clear the pending flag without proving the resulting lines. A checkout retry needs a matching current envelope, strict negative acceptance and charge, positive retry permission and the original `retry_order` scope. The [36 histories](../v103-build/out/checkout-history.csv) preserved all three authorized retries and eliminated 21 uncertain repeats. The [176 envelope cases](../v103-build/out/wire-orders.csv.xz) eliminated 157 second sends. Those sets have distinct grading rules.

[End of episode](../../agent_v103.py#L12740), [Ending.finish and bare_finish](../../agent_v103.py#L12257), rescue work inside `act` and the outer exception handlers return to the same decision boundary. Construction failure returns a crash record. A run failure can invoke both fallbacks. `record` can itself fail after an effect. Keep outstanding outcomes across that entire sequence. A blocked payment, a justified refusal, a closed environment and a confirmed completed purchase must be graded separately.

## Interactions and competing explanations

### Complete entry tests

[Entry traces](out/entry.csv.xz) contain 504 executions, six strategies × three products × 14 scenarios × opening or search. Each strategy has 78 labeled purchase decisions and six ungraded quotes. The controlled model is allowed to propose a bad action so that the final check is observable. These are deliberately concentrated counterexamples.

| Intervention | Wrong decisions / 78 | Interpretation |
| --- | ---: | --- |
| Frozen v103 | 42 | Six errors in each of seven families |
| Procedure correction | 36 | Stops the six missed prohibitions |
| Required facts and checkout veto | 24 | Addresses missing facts, nested conflict and contradictory permission |
| Price and quote freshness | 30 | Addresses missing and changed economics |
| All three | 6 | All six remaining errors select a cover for the item itself |
| Substring cancellation | 42 | Losses on legitimate label text offset gains |

[Exact D entry run](out/exact-entry.csv) used the proposed source with no corrective hook enabled. It changed only six action paths, eliminating both the cart edit and order on each. All 84 completed without recorded errors. The 36 wrong labeled decisions still include six each for conflicting checkout permission, accessory identity, nested contradiction, missing evidence, missing price evidence and changed quote. This isolates three independent responsibilities and the additional need to establish product function. The combined entry hooks remain diagnostic.

### Offer replacement, vetoes and ownership

[Scoped edits and checkout](out/scope.csv.xz) compare three policies across 84 cases each, including single and paired lines. Of 78 labeled decisions, 21 unsupported sends and 12 lost positives appear in the baseline. Blindly clearing an earlier ban creates 27 wrong sends. A scope-aware decision matches this bounded set. Broader tests below overturn its apparent sufficiency.

[Paired comparisons](out/comparison.csv) preserve unique opportunity keys and check the frozen path, action outcome and model-call count against the [v103 ledger](../v103-build/out/ledger.csv.xz). The 16 main and two additional groups remain separately visible in the file. The same 3,512 opportunities are measured once per source. Repeated arms provide comparisons, not new independent customers.

| Source | Supported | Unsupported | Ungraded | Held | Previously supported lost | Model calls |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| U, v103 | 1,414 | 3 | 370 | 1,725 | 0 | 23,834 |
| D, exact subject | 1,414 | 0 | 370 | 1,728 | 0 | 23,826 |
| S, clear stale sale flag on offer change | 1,420 | 3 | 370 | 1,719 | 0 | 23,822 |
| DS | 1,420 | 0 | 370 | 1,722 | 0 | 23,814 |
| DST, add envelope and checkout veto | 1,378 | 0 | 366 | 1,768 | 36 | 23,906 |
| DSTX, narrow the replacement boundary | 1,420 | 0 | 366 | 1,726 | 0 | 23,822 |

* [33 patch cases](out/generation.csv) show why DS is unsafe. Clearing the inherited flag on a leaf grant can authorize replayed, partial or older data and current bans. U and D make three errors, S and DS make 12. [DST](out/scoped-probe.csv) and [DSTX](out/replacement-probe.csv) pass these 33. DST carries an old veto into valid replacements, losing 36 supported sends in the paired comparison. DSTX also changes four ungraded decisions.
* [80 separately designed snapshot cases](out/unseen.csv.xz) vary omitted stock, price, currency, duplicate identities, older revisions, global restrictions and offer scope. U and D each miss 60. DSTX still misses 32. These 80 are now development data.
* [113 decisions under three contract assumptions](out/contract.csv) separate the two kinds of updates. Treating every observation as a patch authorizes four wrong sends. Treating every observation as a snapshot loses six valid sends. Choosing the correct contract externally gives zero errors on this set. This experiment supplies the contract to the checker. It does not show that the agent can infer it from an unknown interface.

The [results](out/results.json) deliberately retain disagreements. Only the exact subject correction has sufficient paired and focused evidence for the next implementation. Keep the remaining changes isolated until their missing dependencies and counterexamples are resolved.

### Task isolation

[Carryover check](out/carry.csv) compares 12 fresh module instances per source against the same 12 tasks run forward and backward in a shared module, for both frozen v103 and D. All 48 repeated observations matched the isolated reference in query, draft, product, proposed calls, model stages, wire arguments, final cart, closure and recorded errors. The visits reuse the same SKU across different products and alternate opening and lookup paths. This checks cross-episode state under those bindings. The same-SKU changes within a live visit still reproduce the stale-read and stale-fit defects above.
