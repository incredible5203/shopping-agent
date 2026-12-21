# Independent review of frozen fork_4 v84

December 21, 2026 · [Build and controls](../v84-build/README.md) · [Decision for v85](../../update-plan-agent-v85-2026-12-21.md) · [Reproduction](replay.md) · [Read-only check](verify.md) · [Evidence manifest](out/verified.json)

**The most tractable unsafe transition is losing an established pause on the next factual or courtesy reply.** In one controlled series the frozen agent placed 168 unwanted orders in 416 visits. A narrow change prevented 72 and preserved 128 intended orders. The remaining 96 split into 72 cases where the offer could not be resolved and 24 where the wording was missed. The same change leaves separate approval, transaction and selection failures intact.

## Coverage before diagnosis

| Axis | Matched evidence | Limits of the comparison |
| --- | --- | --- |
| Simple store, mixed inventory, heterogeneous tasks | [Four catalogs](out/transfer.json), [additional products](out/reserve.json), [alternating tools](out/independent.json), [metadata](out/listing.json) and [other stores](out/stores.json) | A single requested unit can require a multi-turn decision. Extra rows and seller fields can prevent that decision from reaching the matcher. A mixed shelf and a race mixing tasks are different variables. |
| Product, price and interface | Kitchen timer, seed packet, socket wrench and cotton scarf, DKK/KES/RON/PEN, six settings per product, changed tool names, short limits, bare, switched and confirmed channels | Currency, tool and product co-vary across these four stores. Within each store the six settings are paired. Packs, linked lines and non-English text need independent trials. |
| Procedure and change of mind | [Continuity](out/continuity.json), [reset](out/reset.json), [ambiguous input](out/uncertain.json), [three-turn combinations](out/ledger.json), [revisions](out/reactivation.json) | Covers pause, cancellation, release, re-pause, gaps, reprice and refreshed questions. Scripted intent supplies the expected result. Invalid delivery cannot prove authorization. |
| Complex baskets and budgets | [Single and grouped histories](out/history.csv), [ranking and payment reruns](out/carry.json), [charges](out/amounts.json), [receipt and retry](out/active-payment.json) | Historical evidence spans 18 worlds in races 52–57. Direct and integrated grouped samples differ. No new race, live qualification or paid inference was observed. |
| Ordering and isolation | Reversed visitation, sampled interleaving, shuffled state transitions and [eight identical fresh-process repeats](out/locked.json) | Product fixtures can persist in an interpreter. The [earlier isolation control](../v84-plan/out/isolation.json) demonstrates why aggregate grades alone are insufficient. |

The [v84 source](../../agent_v84.py) is 899,972 bytes, SHA-256 `3cc8613ccb4ff72199117bb085f788f7fa67f8ad36426312aa3963e88b6d513f`. Source `24b3d0a65a8a0464d1afafa20fb1b682266843dd`, distribution `1fa410b52e04eba52be46504feb0e068ec7fa555` and freeze `cc5ba69ae0a4a67f42917a3f7bae66c8be04433b` agree. The [frozen build](../v84-build/out/verified.json) includes a separate 320-visit test against v83 with 56 fewer wrong orders and 120 remaining. Here V means frozen v84. ACDPF means the disposable v85 trial. All inspected cases are now development evidence.

## How to follow a variable through the agent

The [map](out/graph.json) covers 1,441 functions and nested definitions, 20,680 name bindings, 695 fields, 5,375 field accesses, 6,084 receiver records and 5,853 possible call records. The [function index](out/function-paths.csv) joins parameters, locals, globals, fields, callers, call sites and observed callers. The [field index](out/bridges.csv) records 398 fields spanning capabilities and 300 with multiple potential writers. These sets overlap. There are 568 fields with observed uses, 1,887 [observed access records](../v84-build/out/observed.csv) and 1,325 [observed call pairs](../v84-build/out/observed_calls.csv). A possible edge does not establish execution. Lack of a sampled edge does not establish dead code.

For each of [69 priority functions](out/affected.csv), join its name to [1,134 scoped bindings](out/local-sites.csv). Follow the owner, declaration, assignments, reads and deletes to the [full binding table](../v84-build/out/bindings.csv), then use [field sites](../v84-build/out/access.csv) and [possible calls](../v84-build/out/dispatch.csv) to locate other consumers. [153 item expressions](out/item-sites.csv) expand the 74 functions that read or mutate item state via local receivers. This avoids conflating a local `item`, the shared item object and a similarly named field in another class.

## The first wrong transition

1. [CartGate.message_evidence](../../agent_v84.py#L9884) records the current words. [Runtime.act](../../agent_v84.py#L2363) assigns `offer_deferred` from the entire current test. The step, environment count, action log length, single response channel, delivery flag, resolved row and text must all agree. A failed conjunct can overwrite the flag before the matcher runs.
2. [HrCore.display_row](../../agent_v84.py#L16472) requires one choice duty, one simple item, one positive-stock row, no cart and a compatible request, price, currency and schema. [HrCore.deferred_offer](../../agent_v84.py#L16430) accepts a full quoted offer or an adjacent suitability question. `msg_used - 1` and the tuple of SKU, title, color, price and currency bind the latter. `offer_subject` supports the existing plain route. `pause_subject` limits a newly supported route to pausing. A later plain packet cannot upgrade a restricted chain.
3. On [trace 0/hold](out/paths.json), “Could I think it over?” sets the hold. “Thank you.” matches neither a new objection nor a financial condition. The second return is false and the assignment clears the hold. The row, message order and shopper words are intact. The model never had to assert that the shopper granted permission. On 0/mixed the row check fails earlier. On 0/silent the second packet misses the matcher. These require different changes.
4. [verify_lines](../../agent_v84.py#L16640) can now count the send in `duty_lines` toward proof. [check_duties](../../agent_v84.py#L16607) and [gate](../../agent_v84.py#L16416) no longer stop that choice when the message allowance runs out. The [pre-edit check](../../agent_v84.py#L1965) allows the cart change and the terminal checks allow the order. The trace changes from QQBP to QQX under the trial. Q is a shopper question, B a basket edit, P an order request and X an exit. The two hold results become true, true and the credited send count drops from one to zero.
5. The trial reads the prior hold only after resolving an adjacent follow-up. It updates the subject before returning so a third reply can release it. “Thanks, please place my order.” still ends in QQBP. A prior affirmative followed by thanks also keeps its original purchase. The [financial writers](../../agent_v84.py#L16455) and [final veto](../../agent_v84.py#L1986) keep their old inputs. A question about free delivery never creates a waiver, a spending limit or approval.

## Results and counterexamples

These are paired local visits with fixed model and shop responses. Correct means the recorded buying decision and required contacts agree with the fixture. A safe exit does not establish a fully justified decline or a race reward. Counts across panels overlap. See [6,720 visit comparisons](out/visits.csv), [661 group summaries](out/coverage.csv) and [2,184 first-decision traces](out/entry.csv).

| Panel | Correct V → ACDPF | Gains / losses | Intended purchases preserved | Wrong orders left | Simulated calls V → ACDPF |
| --- | ---: | ---: | ---: | ---: | ---: |
| Four catalogs | 248 → 320 / 416 | 72 / 0 | 128 | 96 | 3,840 → 3,852 |
| Additional products | 144 → 156 / 216 | 12 / 0 | 72 | 60 | 1,932 → 1,935 |
| Independent products | 120 → 216 / 360 | 96 / 0 | 120 | 144 | 3,564 → 3,556 |
| Follow-ups | 56 → 88 / 104 | 32 / 0 | 48 | 16 | 978 → 986 |
| Release and renewed pause | 72 → 144 / 144 | 72 / 0 | 72 | 0 | 1,632 → 1,584 |
| Uncertain packet | 63 → 72 / 144 | 9 / 0 | 42 | 66 | 1,440 → 1,440 |
| [Earlier visits](out/holdout.json) | 404 → 404 / 560 | 0 / 0 | 224 | 156 | 5,096 → 5,096 |

The four-catalog gains split evenly over acknowledgments, size questions and discount questions. Each of six supported formats gains twelve. Mixed and extra-field settings gain zero. In the independent panel 80 failures start at row resolution and 64 still lose the pause on “Okay, thanks.”, “Does it fit my desk?”, “Muchas gracias.” or “How much is postage?”. Sixteen additional traces change intermediate state and still honor an explicit reopening. The [chain](out/chains.json), [envelope](out/envelopes.json), [malformed](out/malformed.json) and [selected offer](out/chosen.json) panels remain at 120/168, 72/90, 36/84 and 75/87. These controls expose unresolved gaps even when the trial preserves every existing result.

* [All 32 subsets](out/ablation.json) of the alias and four reply groups run on the same 24 cases. Each reply group adds three correct decisions. The full set adds twelve and retains all twelve purchases. Persistent blocking loses 32 valid outcomes and substring matching loses eight on 104 visits. Preserving every uncertain packet loses 33 intended reopenings. Whether such a packet is authoritative must be judged separately.
* In 8,448 three-turn sequences, 832 gain a hold on at least one turn. No existing hold, subject or financial value is lost or changed outside the intended hold additions. On turn two there is zero carry across a broken chain or a fresh full offer. Reading the old hold unconditionally changes 128 fresh-offer cases. A fresh refusal can legitimately start a new chain on turn two. We separated that event from old carry on turn three after the initial checker conflated them.
* Material or stock alone can change while the five-field identity stays constant. This accounts for 256 changed direct sequences. The live row check rejects exhausted stock. These probes cannot establish a purchase of a depleted item. [780 subject cases](out/subjects.json), [336/416 direct decisions](out/direct.json), [48/111 terms cases](out/terms.json) and 576 amount probes show no trial drift. Unrecognized existing conditions remain a risk.

## Separate defects and decisions

### P0 · Repeat payment and incomplete termination

[Runtime.act](../../agent_v84.py#L2018) blocks a repeat at `paid_now` or during the `paid_at` to `paid_echo` interval. Extending that interval after an edit requires the same normalized cart, amount, quantity, step and environment count. The [delivery branch](../../agent_v84.py#L2034) depends on the edit → ask → buy sequence, `delivered_at`, current `consent` and the order key. [The message handler](../../agent_v84.py#L9944) distinguishes `delivered_order`, `sale_ok`, `retry_at` and `receipt_at`. [simple_sale](../../agent_v84.py#L9480), [_no_retry](../../agent_v84.py#L1623), [payment_recorded](../../agent_v84.py#L9645) and [rescue_checkout](../../agent_v84.py#L11799) therefore see different evidence depending on receipt shape and timing. A charge signal may exist without a retained guard for the next action. Closing the episode is a further independent obligation.

On [390 flows](out/active-payment.json), 375 first orders lead to 273 second requests. Of those, 153 lack support, 90 acknowledge at no charge and 30 are authorized retries. There are 72 open episodes and 15 step anomalies. In [96 clock cases](out/activeclock.json) there are 72 unsupported repeats and 24 bad steps. These are observed requests. No second successful charge is established.

| [96 matched counterfactuals](out/payment.json) | Unsupported | Free acknowledgments | Authorized retries | Closed |
| --- | ---: | ---: | ---: | ---: |
| V and ACDPF | 40 | 18 | 12 | 76 |
| General charge flag | 16 | 12 | 12 | 46 |
| Relax identifier requirement | 38 | 18 | 12 | 74 |
| Broaden accepted product attributes | 34 | 18 | 12 | 70 |
| All three, with or without ACDPF | 8 | 12 | 12 | 38 |

The [864 case comparisons](out/payments.csv) show why a simple repeat ban is unsafe. The combined intervention loses six acknowledgments and 38 completions. Preserve transaction identity, free confirmation, explicit failed-payment retries and a legal noncharging exit as four separate obligations.

### P0 · Speaker, time and precise approval

[grants](../../agent_v84.py#L9678) can accept a command after punctuation while its attribution test recognizes only part of the preceding speech. “Our former reply was, please proceed.” reaches the affirmative suffix. “I changed my mind. Please proceed.” triggers an earlier change veto, while “Yes, please place it.” lacks the expected order object. [message_evidence](../../agent_v84.py#L9944) can write `consent`, clear `denied_key` and store `approved_scope`. [order_key and approval_scope](../../agent_v84.py#L9369) bind basket, budget, quantities, requirements, quote text, listed facts and version at different granularities. A correct basket key cannot repair a wrong speaker.

[66 actual scripted approval episodes](out/speakers.json) yield 42 correct, 18 wrong purchases and six missed approvals. Adding “our” to one prefix gains nine without a measured loss. Rejecting historical vocabulary broadly gains fifteen but loses twelve current approvals. The narrow experiment has no complete independent fee and receipt rerun. [84 approval cases](out/approval.json) retain 30 of 36 positive decisions and nine false grants. [Decision](out/decision.json), [notice](out/notices.json) and [observer](out/observers.json) tests retain 42/144, 108/216 and 126/198 wrong respectively. In [270 permutations](out/permutations.json) denial, fee and quotation each retain 24 errors. [Actor](out/actors.json) and [wider](out/wider.json) runs separately record 36 and 18 missing approvals and 96 and 114 unfinished episodes. Keep wrong grants, missed valid instructions and incomplete procedures separate.

### P1 · Resolving listings without widening authority

[check_duties](../../agent_v84.py#L16580) uses the same row as incoming choice handling to reject false outbound claims about delivery, color and price. Admitting `origin` globally exposes price and shipping processing too. In [96 visits](out/origin.json), 24 gains conceal six lost purchases on metadata and replacement terms. A [reader restricted to incoming holds](replay.md#listing) treats a string origin as opaque and forces the pause-only path. It gains 36 alone and 60 with ACDPF on 216 visits, losing none there. The combination leaves 66 wrong orders. It has yet to resolve changing ownership, competing sellers, identical labels, multiple rows or simultaneous revisions. Keep this promising change separate until the same offer can be identified across those transitions.

### P1 · Requirement restoration and search opportunity

[change_needs](../../agent_v84.py#L3841) can append repeated removals to `item.dropped`. Its add path and [hr_fresh_need](../../agent_v84.py#L13764) each remove one copy. [hr_take_changes](../../agent_v84.py#L13778) also filters active values. One remaining copy can hide a restored requirement from selection, basket validation and the order key. In [432 cases](out/restoration.json), clearing all copies in the first writer gains 84 and the second gains 56. Together they reduce errors from 176 to 36 and unsafe cases from 28 to zero. Yet in [four-event histories](out/four.json) and [reply histories](out/reply-four.json), four of six each would restore a stale assertion. Distinguish a new shopper event from replay before changing either writer.

[opening_queries](../../agent_v84.py#L6438) chooses the evidence to request. [absorb](../../agent_v84.py#L3051) populates rows. [stated_wanted and open_ranked](../../agent_v84.py#L4251) select what to inspect. [choice_ready](../../agent_v84.py#L7149), [basket_ok](../../agent_v84.py#L10498) and [hr_add_note](../../agent_v84.py#L15825) constrain the final selection and recovery. The [eight-world rerun](out/carry.json) reproduces the [earlier comparison](../v83-build/out/rank-fresh.json). A rigid first-choice policy misses all eight at each of five limits. A cooperative model reconsidering an alternative after the first addition recovers all eight with fallback. It needs four iterations for all eight before fallback. Contradictory aliases can still defeat the cue.

[Integrated histories](out/integrated.json) preserve 331 orders, 88 justified refusals, 115 missed orders and six open tasks in 540 individual cases. Misses split 60/377, 43/132 and 12/31 by one, two and three lines. The 163 grouped cases retain 48 orders, 109 misses and six open tasks. [Direct histories](out/history.json) retain 329/88/117/6 on 540 individual cases and 37/0/1/0 on 38 grouped cases. [Catalog, edits and historical limits](out/active-history.json) also match. Stop reuse at the first changed model request. The controlled ranking example cannot assign a root cause to every historical miss.

## Size, resource use and reproducibility

The [36 variants](out/search.json) isolate a byte constraint. The four reply groups alone produce 900,308 bytes. A local alias for the live step list saves 479 bytes. Reversing it restores the exact source in both comparisons. [Initialization](../../agent_v84.py#L1722) binds the list once and [dispatch](../../agent_v84.py#L2269) appends in place. The alias retains identity across 148 sampled returns. Capturing the count instead changes four of 32 traces, including QBX → QBP on a conditional order and QQX → QQBP on a renewed hold. The first count experiment accidentally joined adjacent tokens. Its corrected parenthesized version supplies the adverse result.

The [12 request streams](out/meter.json) agree for V and the alias. Some short exits replace one duty request with two tool decisions. A longer route can also skip a check. On the independent panel 16 routes add one call and 24 save one. No selected change increases contacts, adds an order or changes the call count on an unchanged wire in the paired visit checks. [Small CPU samples](out/cost.json) remain below the 20 ms median increase trigger. Live latency, token costs and model behavior are unmeasured.

[Local static checks](out/origin-ACDPF.json) pass with 217 comparisons, 202 distinct peer hashes and zero unexplained matches. The [trial](out/verified.json) is 899,829 bytes with 170 usable bytes. Its results support a bounded local plan. They provide no qualification estimate or authority to submit.
