# fork_4 v57 decision after freezing v56

December 20, 2026 · [Frozen source](agent_v56.py) · [Build evidence](analysis/v56-build/README.md) · [Study guide](analysis/v57-plan/README.md) · [Replay](analysis/v57-plan/replay.md) · [Verified manifest](analysis/v57-plan/out/verified.json)

**Select N for the next local implementation.** A verified current reply to a payment can explicitly forbid all further calls. Under the conditions below, use that evidence only to stop. The proposal removes nine prohibited repeats in 108 payment probes and 16 in 216 warning probes. It preserves allowed retries, existing exits and every historical judgment tested. These overlapping probes do not estimate the frequency of double charges. The largest observed purchase loss is still product selection. Keep the working agent at v56 and release on hold.

## 1. Reference and scope of evidence

R from `d5a486acdb1d694615d98928df38db6e85fc72e7` produced [source](agent_v56.py) at `9a849f5152fe4f4336bdc9944b34b671cbbe7855`. The [verified build](analysis/v56-build/out/verified.json) is `c1d63c378262de4acbfa9217f0e72dc205d385ac`. The shared builder recorded HEAD `3be35015cffd9ce4bd3d7b4753d95e75861b2fec` after another line advanced. Both commits have fork_4 tree `1de26b5efe86d99f2e4ce2b2746ebed78a9cbe0a`. The [freeze](agent_v56.json) is `1cda5b06490f5494c75246bdf8cfdc1b9acd5294`. Source, distribution and archive all have 899,379 bytes and SHA-256 `dca03ace143af28beeebb90247693fc408fddce61879e445ec615c40cf496b67`. The two local comparisons each covered 484 peers.

The seven factored expressions save 590 bytes. The [physical checks](analysis/v56-build/out/expressions-source.json) and full replays show no behavioral gain or loss relative to v55. Exploratory trials began on those exact bytes during verification. After freezing, the replay rebuilt all 13 variants from the archive and repeated the diagnostic traces, N and dormant-control histories, main payment, seller, basket, fee and ordinal checks. All 142 records in the pre-repeat inventory retained their hashes. The final manifest also covers the completed job, control, timing and public comparison records. These are development results. No paid, sealed qualifying or live race run took place. No key, wallet or registration action was used.

### Coverage before diagnosis

[Integrated observations](analysis/v56-build/out/integrated-source.json) contain 540 original histories and 163 rejected-group variants. [Direct hydration](analysis/v56-build/out/history-source.json) contains the same 540 tasks and 38 group variants. [N](analysis/v57-plan/out/history-N.json), [F](analysis/v57-plan/out/history-F.json), [J](analysis/v57-plan/out/history-J.json) and [V](analysis/v57-plan/out/history-V.json) reproduce all 703 and 578 respective traces. Even a policy that loses permitted retries in the shop can pass every old history.

| [Slice](analysis/v57-plan/out/coverage.json) | Tasks | Correct | Missed purchase | Unfinished | Selection errors | Earlier complete alternative among those errors |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| All | 540 | 419 | 115 | 6 | 80 | 74 |
| One requested line | 377 | 312 | 60 | 5 | 47 | 44 |
| Two | 132 | 89 | 43 | 0 | 30 | 27 |
| Three | 31 | 18 | 12 | 1 | 3 | 3 |
| Visible conditions | 360 | 289 | 67 | 4 | 54 | 51 |
| Hidden requirement | 180 | 130 | 48 | 2 | 26 | 23 |
| Approval required | 180 | 127 | 50 | 3 | 24 | 22 |
| No approval duty | 360 | 292 | 65 | 3 | 56 | 52 |

- Correct results comprise 331 purchases and 88 justified refusals. Each of 18 worlds contributes 30 cases, with 19–27 correct and 1–8 selection errors. Races 52–57 have 73, 78, 63, 63, 71 and 71 correct per 90. The 816 combinations of three worlds reuse these observations. Their ranges are 59–79 correct, 11–30 misses, 0–3 open and 6–22 selection errors. All three-world counts are unchanged. [World blocks and reverse interleaving](analysis/v57-plan/out/mix-N.json) yield identical sorted records for 703 paths.
- [Joining format and width](analysis/v57-plan/out/join.json) separates grouped calls from multi-item requests. The 163 integrated group variants contain 77 one-line, 64 two-line and 22 three-line requests. The direct group subset has 5, 19 and 14. Group rejection changes no resulting action list, cart, verdict, step or contact count in the paired rows. These alternate runs are not independent purchases.
- Coverage includes only seven intersections of width, hidden conditions and approval. All 31 three-line tasks have both constraints. Among 81 two-line tasks with visible constraints and no approval, 22 have selection errors. The 51 with both constraints have eight. Differences in products and worlds confound these comparisons.
- Inventory evidence comes from [merchant-linked options and mixed charge components](analysis/v56-build/out/independent56-source.json), a [single 23 CAD clasp](analysis/v56-build/out/seller-source.json), a separate 11 USD shop and retained multi-category histories. Cassettes in boxes, braid sold by length and buckle sets vary pack, amount, unit and option. [Race 58](../../winners/research/race58-2026-12-19/README.md#three-different-stores) motivates testing different seller and field layouts. It provides no v56 score. A one-item payment can still involve a veto, fee, reversal or required exit.
- Before a behavior change in a new format, exercise homogeneous and mixed inventories separately from requested width. Include multi-seller variants, linked accessories, no stock, replacement units, fractional money, alternative schemas, reordered tasks, difficult single items and unfamiliar language. The present stop classifier covers a narrow English grammar. No evidence supports a new charge or safe exit from an unknown contract.

## 2. P0 payment, provenance and terminal authority

### First missed decision

1. [The environment lane](agent_v56.py#L1634) posts an action with the next ordinal. It can also consume a kept read or process a rejected group. The posted count, acknowledged step, available rows and local clock are distinct. [Runtime.act](agent_v56.py#L2157) handles pending duties, remaining budget, current consent and terminal modes before dispatch.
2. In the four-tool shop, [simple_sale](agent_v56.py#L10405) checks item, quantity, totals, stock, currency, previous edit, message allowance, steps and [tool schemas](agent_v56.py#L10435). [message_evidence](agent_v56.py#L10824) sets `retry_at` after the direct edit and permission reply. [plain_prefix](agent_v56.py#L2326) tracks the two direct receipts. No cart-view tool is available in these cases.
3. [direct_result](agent_v56.py#L10389) requires exactly three keys. With identical first three actions and the same prohibition, the direct response enters [payment_warning](agent_v56.py#L10490). Adding a fourth key `replayed=false` can bypass [that call](agent_v56.py#L2361). The [separate delivery path](agent_v56.py#L2226) expects an earlier delivery sequence. Neither the payment request nor the customer's permission changed. The first divergence is in receipt dispatch, before the next proposal.
4. [The terminal guards](agent_v56.py#L2207) use row-relative markers. A later read can outlive a manually seeded marker. The four-tool sale has no such read. The [independent basket experiment](analysis/v56-build/out/independent56-source.json) demonstrates the marker lifetime separately. It cannot explain the repeat that immediately follows the third reply in this shop.

### Selected implementation in two steps

**F.** Extend [CartGate.payment_warning](agent_v56.py#L10490) with a default-off `stop_only` parameter. Reuse its existing validation, state phrases and prohibition grammar. The new path may set only `hold_exit` and must return before writing delivery markers, reversal data, stale orders, pending lines or exit permission. Require exactly one of pending and ok, no terms, and full matching text. Accept a state paired with a prohibition, or the existing progress, no-retry and blanket-ban combination. Do not treat a question or a fragment of a condition as a prohibition. F alone changed no tested observation.

**N.** Insert one guarded call in [Runtime.act](agent_v56.py#L2361) before the unchanged direct branch. Require the actual buy role and order mode, [wire_reply](agent_v56.py#L2149), an exact integer step matching `retry_at`, the environment count, prior count plus one and log length plus one, a two-reply direct prefix, [current_warning](agent_v56.py#L10476), and a dictionary with Boolean true pending. Require both outer flags to be Boolean false. Pass `financial=False, stop_only=True`. A ban on every request suppresses all later actions. It gives no proof of settlement and adds no right to retry, decline, edit or contact. Keep [required_payment_exit](agent_v56.py#L10569), [declared_risk](agent_v56.py#L10453), direct, delivered, partial, missing-step and shared-terminal paths separate.

| Controlled panel | v56 repeats | N repeats | Exits, both | Changed rows | Interpretation |
| --- | ---: | ---: | ---: | ---: | --- |
| [108 payment](analysis/v57-plan/out/payment-N.json) | 48 | 39 | 6 | 9 | Three prohibitions at limits 4, 8 and 16 |
| [216 warnings](analysis/v57-plan/out/warnings-N.json) | 202 | 186 | 6 | 16 | Four prohibitions, two key orders, two limits |
| [420 seller](analysis/v57-plan/out/seller-N.json) | 314 | 306 | 46 | 8 | Two bans with the direct prefix and fresh current reply |
| [220 additional boundaries](analysis/v57-plan/out/limits-N.json) | 220 | 212 | 0 | 8 | One field, two fields, letter case and punctuation |

The first three dispatched actions and arguments match in every pair. In each changed row the fourth payment disappears. The mock reports fewer completions by exactly the same count in each panel. Those former completions followed an explicit ban. N leaves these cases unfinished. None earns a refusal credit. Thirty-two forced attempts to edit, message, pay or exit after the eight new stops transmitted nothing. All other rows are identical, including the 42 vetoes, 42 missing acknowledgments and 12 clear retry invitations in the corresponding controls. Preserve the observed failures too. In the seller test, 30 of 42 examples for each prohibition still repeat and only 4 of 42 simple required exits succeed. Conditional and partial warnings, destructive exits, prior terms and replays remain unresolved.

### Alternatives and interactions

The [capacity record](analysis/v57-plan/out/capacity.json) and [comparison tables](analysis/v57-plan/out/verified.json) distinguish the following arms. Each uses the frozen input. No alternative can authorize an extra payment from weaker evidence.

| Experiment | Observation | Decision |
| --- | --- | --- |
| P drops the prefix, E drops the outer pending check | Same repeat totals as N in the first two panels. P also agrees in the seller sample. | Retain explicit provenance. Equal counts cannot justify extending the input domain. |
| D includes direct results | Same repeats as N but 12 changed payment rows against nine under N. | Keep direct state transitions intact. |
| G allows `ok=false`, H accepts a bare prohibition | Two extra stops each in the boundary set, respectively on a negative flag and on a stand-alone ban. H leaves three usable bytes. | Reconcile conflicting state and mandatory exceptions separately before broadening. |
| L accepts replay, U relaxes response shape | L alters 16 boundary cases and is 900,021 bytes. U alters 24 and [fails on a missing step](analysis/v57-plan/out/payment-U-fault.json). | Reject. L acts on replayed evidence. U reads an absent key. Its 108-case panel ended at the recorded failure. |
| O and J route more receipts through the full warning handler | 10 and 18 exits in the warning set against six under N. J restores some required exits while allowing closure in pending cases. | An exit can reverse a charge. Require independently verified closure authority. |
| Y accepts replay into that full handler, V holds every flagged receipt | Y causes 24 exits. V preserves only two of twelve invited retries. | Reject both. The old histories alone miss these failures. |


## 3. P0 studies kept separate from N

### Response ordinals and charges

The [108-case baseline](analysis/v57-plan/out/payment-base.json) records 24 wrong ordinals and 12 strict-simulator crashes. The other 12 bad transmissions meet a simulated 409. The client cannot withdraw a request once sent. These existing strict-fixture errors differ from U's new failure. In [_EnvLane.call](agent_v56.py#L1666), `isinstance(value,int)` accepts Boolean values, and an integer may move the clock backward or forward. Missing, string and decimal ordinals use the local increment. The next payload uses that clock plus one. The [non-read transport guard](agent_v56.py#L1676) takes effect after a rejected transmission. A blind global replacement would also affect kept reads, group rejection, count reconciliation and error handling.

Fee interpretation has a different entry condition. The [existing cost matcher](agent_v56.py#L2421) is under `limited_order`, which [limited](agent_v56.py#L10392) sets for restricted permission. A normal direct permission follows a different route. Approval of a basket amount does not establish approval of a new charge. A costly next call, a past fee, a free retry, a waived fee and an exit reversing settlement require different evidence.

A [162-case study](analysis/v57-plan/out/ordinal-control.json) crosses nine receipt forms, nine outcomes and two step limits. A simulated 409 records an incorrect transmission before refusing it. The [N control](analysis/v57-plan/out/ordinal-N.json) still sends 45 incorrect ordinals, 18 each from a previous number and a Boolean, plus nine from a forward jump. The remaining forward cases have exhausted the step budget. The policies below intercept the return from the third action in a disposable harness. They measure possible suppression. They are not integrated code or size-qualified candidates.

| Policy on N | Bad ordinals sent | Accepted repeat payments | Exits | What it establishes |
| --- | ---: | ---: | ---: | --- |
| Unmodified N | 45 | 100 | 2 | Includes eight repeats after explicit stops and twelve after each of two fee forms |
| [All present non-integers or mismatches](analysis/v57-plan/out/ordinal-clock.json) | 0 | 64 | 2 | Also loses four of twelve invited retries when the local increment was usable |
| [Only integer jumps and Boolean steps](analysis/v57-plan/out/ordinal-step.json) | 0 | 100 | 2 | Preserves accepted outcomes here. Must be tested against grouped and retried transports. |
| [Whole-dollar charge](analysis/v57-plan/out/ordinal-toll.json) | 45 | 96 | 2 | Misses the one-cent form |
| [Whole or cent amount](analysis/v57-plan/out/ordinal-money.json) | 45 | 92 | 2 | Stops eight positive-fee retries on current direct or flagged receipts |
| [Combined narrow guards](analysis/v57-plan/out/ordinal-pair.json) | 0 | 92 | 2 | Retains all 12 invited, free, waived and past-charge retries in each category |
| [Fee or cost keyword](analysis/v57-plan/out/ordinal-word.json) | 20 | 40 | 2 | Loses every free, waived and past-charge retry |

[Combining the broad clock rule and whole-dollar match](analysis/v57-plan/out/ordinal-both.json) still loses invited retries. Keep these changes outside v57. The two narrow guards are the leading independent follow-ups. The amount experiment understands only the exact tested USD wording. Eight attempts per positive-fee form still repeat under the narrow pair. Both guards need their own integrated builds, byte budgets and failure controls.

1. For the ordinal study, retain the sent action, expected number and group status before posting. Intercept an inconsistent acknowledged payment before constructing another write. Compare direct, kept, rejected, partial, reordered and stale groups, delayed acknowledgments, transport failures, count gaps, Boolean and forward jumps. Never automatically resubmit a payment to repair a clock. Preserve proven reads and valid corrections. Roll back only the new transition on a lost valid result.
2. For charges, preserve the current item, settlement, currency, amount, unit, applicable action and statement revision. Test zero, waived, quoted, conditional, historical, decimal, malformed and different-currency fees. Preserve normal retries and required free exits. Revert the fee classifier alone on a false block.
3. For closure, classify no-more-tools, no-second-payment, pending, compulsory neutral exit, allowed exit and reversal separately. Check the original contract, current prohibition, prior terms and actual role arguments. For a required exception, prove scope and allow at most that action once. Test shared terminal schemas, revoked approval, a changed basket, stale rules and lost acknowledgments. Any new unsupported exit or repeat blocks the proposal. No exit authority is added in N.

### Contents of a valid receipt

[rescue_receipt](agent_v56.py#L12685) marks an expected view. [recorded](agent_v56.py#L12663), [recall_products](agent_v56.py#L12667) and [Runtime.act](agent_v56.py#L2450) protect sequence and origin. An invalid marked envelope loses the view, recovery log and consent before publication. For a valid envelope, [basket_effect](agent_v56.py#L11234) can publish line or catalog information before validating all totals. A later [cart_total](agent_v56.py#L10916) or [basket_ok](agent_v56.py#L11475) may compare a value with data derived from that same reply.

The [240 paired cases](analysis/v57-plan/out/twins-N.json) cover 12 worlds. In each, a real change and a false change to price or count have the same first receipt. An honest second read repairs the transient fault in all 12 per field. Repeating the false reply leaves all 12 local states wrong per field. The independent [282 controls](analysis/v57-plan/out/baskets-N.json) also expose the 921 versus 944 ambiguity. No second conclusion can be derived solely from repeating the same source.

Capture a pre-call snapshot of line owner, SKU, merchant, option, requested unit, quantity, stock, price basis, tax, shipping, discount, currency, current grant and revision. Parse the receipt into a separate candidate, reject duplicates and type confusion, and compare before publishing. Use an independent current detail or authoritative receipt to resolve changes. Invalidate outdated evidence without restoring a stale price over a genuine update. Test faults before and after a write, partial groups, reordered keys, coupled options and cancellation. Keep ordinary hydration, recovery publication and compensating writes as three separate switches. Defer writes until authority, restoration and a reliable recheck are demonstrated together.

## 4. Purchase loss and shared dependencies

The [132 entry and exit traces](analysis/v57-plan/out/anatomy.json) include 121 uncredited endings and 11 related purchases. [First additions](analysis/v57-plan/out/first.json), [802 edits and 124 removals](analysis/v57-plan/out/timeline.json), [417 edit histories](analysis/v57-plan/out/edits.json) and [terminal state](analysis/v57-plan/out/terminal.json) distinguish the first disagreement from the return that prevents recovery.

| Priority and population | Failure mechanism | Next test and protected behavior |
| --- | --- | --- |
| P1, 80 wrong selections | [rescue_plan](agent_v56.py#L12700) encounters 61 held-set conflicts, five incomplete coverage cases, 12 without enough steps and two without contact room. A different pick can require removal, new permission and a new view. | Compare proposed SKU, raw attributes, exact variant, quantity, page coverage, current price, stock and owned lines before each change. Keep the comparison read-only. Removing the final check cannot change the server cart. |
| P1, 18 correct-basket misses | [Contact reserve](agent_v56.py#L12732) stops 16. [Prior edit reconstruction](agent_v56.py#L12794) stops two. | Trace [approval_scope](agent_v56.py#L10278), [order_key](agent_v56.py#L10281), [send_allowed](agent_v56.py#L10308), [message_evidence](agent_v56.py#L10824), [gate_due](agent_v56.py#L10909) and [check_duties](agent_v56.py#L18000). Preserve 11 successes in the same family. Validate grant scope separately from proof of the earlier removal. |
| P1, ten incomplete facts | Six fail the term predicate, four the field proof. | Keep literal keys and evidence from [unspelled](agent_v56.py#L2715), [field_terms](agent_v56.py#L11380) and [field_details](agent_v56.py#L11433). Compare seller, variant and revision before alias folding. Test negation, units, conflicting duplicates and typed stock. Roll back a local adapter on lost coverage. |
| P2, seven empty baskets | Six fail terms, one has no proved plan. | Distinguish an exhausted catalog from missing evidence. Spend a read or a necessary permitted question only with enough room for approval and completion. Preserve all 88 justified refusals. |
| P2, six unfinished prefixes | No supported terminal outcome was observed. | Preserve last request, interruption, budget and next obligation. Stop transcript reuse at divergence. A new model response would require a separately authorized evaluation. |

### Why selection needs two observation points

The [joined evidence](analysis/v57-plan/out/join.json) pairs error signals with correct outcomes on the same path. These counts describe the exposure of a rule. They are not counts of purchases a replacement would recover.

| Signal | Cases | Of 80 selection errors | Correct purchases exposed | Correct refusals exposed |
| --- | ---: | ---: | ---: | ---: |
| Conflict or uncertainty at the first addition | 97 | 62 | 11 | 9 |
| First addition agrees, later evidence conflicts or is missing | 31 | 18 | 8 | 0 |
| Either of those signals | 128 | 80 | 19 | 9 |
| First proposed line removed | 39 | 19 | 13 | 1 |
| Full change in the edit sequence | 26 | 14 | 11 | 0 |

Twenty selection failures begin in contradiction and 42 without sufficient evidence. The other 18 initially agree. Compare the first choice and every later proposed removal, replacement or quantity change. Keep one evidence record per owner, candidate, unit and revision. Separate conflict, incomplete evidence, valid revision and legitimate removal. Never force a choice just because the current state differs from a diagnostic plan.

- [Early dispatch](analysis/v57-plan/out/dispatch-N.json) finds 74 earlier complete alternatives among the 80 misses in a bounded simulation. It consumes 710 extra reads in 305 tasks. Twenty-three use more messages and one takes more steps. Blanket intervention risks approval and closure budgets.
- [Edit-time repair](analysis/v57-plan/out/repairs.json) sees 13 eventual successes in 102 potential interventions. Even a narrow 21-case filter reaches two existing successes. [Ranking](analysis/v57-plan/out/rank.json), [raw lineage](analysis/v57-plan/out/lineage-N.json), [aliases](analysis/v57-plan/out/aliases-N.json) and [types](analysis/v57-plan/out/dtype-N.json) must stay separate. A folded attribute can change eligibility before sorting. Cheaper price alone cannot prove compatibility or availability.
- [Preflight](analysis/v57-plan/out/preflight.json) achieves 12 controlled purchases with five extra calls each when every read and edit succeeds. [Interrupted sequences](analysis/v57-plan/out/sequence.json) stop after uncertain additions or removals. [rescue_room](agent_v56.py#L12681), [rescue_restore](agent_v56.py#L12867) and [rescue_checkout](agent_v56.py#L12880) must reserve reads, approval, final messages and safe recovery. Require proof of the server basket after each write. An unclear write cannot authorize a compensating one.
- [Two direct-path misses](analysis/v57-plan/out/join.json) become integrated purchases after a single cart view, with the same starting cart and message count. Neither requires approval. Only one contains an approval record. Preserve both without generalizing either to a required grant. [31 grant cases](analysis/v57-plan/out/grant-N.json) and [nested reply cases](analysis/v57-plan/out/wide-N.json) protect revision, negative answers and required contacts. Do not recover a lost message by silently assuming consent.


## 5. Choosing between a model proposal and code

Record both proposals before an intervention, the exact conflicting field, raw source, item and revision, the customer's latest instruction, currently permitted actions and the evidence still missing. A different final output alone cannot locate the wrong step. Resolve externally checkable facts against independent evidence. For equal evidence or unresolved conflict retain uncertainty, use a permitted read or ask within budget. Do not reinterpret a model-generated explanation as evidence that the store acted.

| Decision | Model contribution | Decisive check and rejection test |
| --- | --- | --- |
| Need, intent and clarification | Interpret context, propose alias or short question | Preserve original wording, explicit quantities, vetoes and current revision. A late cancellation defeats earlier approval. |
| Search and ranking | Suggest categories, sellers and possible matches | Code checks raw attributes, price basis, package conversion, stock type, shipping and page coverage. Test an attractive incompatible item and a cheaper eligible alternative. |
| Cart reconciliation | Propose an edit and identify a disagreement | Compare the owned snapshot with authoritative store observations. A repeated false price and a genuine price change can be observationally identical. Keep both unresolved until supported. |
| Permission and final duties | Draft a truthful request or identify a possible restriction | Code checks remaining contacts, exact order scope, changed terms, signed total and due steps. An unrelated affirmative reply never supplies a missing grant. |
| Payment and exit | Identify a possible warning | Only proven protocol evidence can permit an action. N can remove permission to act. It cannot certify success, waive cost or authorize a new call. |
| Evaluation | Retain the original suggestion with its context | Compare actual actions, arguments, state, costs, text and downstream outcome. Stop replay at the first changed request. Keep unknown continuations separate from scored failures. |

## 6. Confirmed change order, gates and rollback

1. Reconstruct [N from v56](analysis/v57-plan/replay.md) in scratch. Confirm 899,892 bytes, 107 usable and SHA-256 `e909ab4ddad64d07815e36b8f8a77dd3ced845a6ac191feaa4428d9ce34f191e`. Apply the default-off F behavior first, then the N call. The [method index](analysis/v57-plan/out/controls-N.json) must show only `CartGate.payment_warning` and `Runtime.act` changed, no added methods and no new persistent state.
2. Run the four prohibition panels with exact changed-key sets from the verifier. Require 9, 16, 8 and 8 fewer fourth payments respectively, identical first three actions and arguments, no new call, no new fault and no change elsewhere. Preserve the 32 suppressed attempts and all current exits, legitimate invitations, cancellations and missing acknowledgments. Repeat the 162-case ordinal control. Keep the experimental interventions outside the agent.
3. [N's 191 jobs](analysis/v57-plan/out/jobs-N.json) retain 18,328 observations in 146 families, 34 inherited results and 11 controls. All 68 earlier panels agree after accounting for the seven inserted source lines in location diagnostics. The [570 interruption cases](analysis/v57-plan/out/fresh-N.json), [228 reserve cases](analysis/v57-plan/out/reserve-N.json), 282 independent baskets and 240 paired views agree. [Historical prefix checks](analysis/v57-plan/out/receipts-N.json) retain 65 complete matches in 74 histories and 1,146 of 1,254 requests. Nine histories stop at the model boundary. Repeat these results on both physical files before a later freeze.
4. [Three resource trials](analysis/v57-plan/out/timing.json) have median differences of +0.0620, +0.2572 and +0.2444 ms on the existing limit check, below 20 ms. [Originality](analysis/v57-plan/out/origin-N.json) and the [disposable comparison](analysis/v57-plan/out/scan-N.json) passed against the local corpus of 484 peers. Repeat resource, build, size, security and public checks on both actual files. Investigate every changed peer or unexplained resource increase.
5. Reserve fresh independent shops after implementation. Cross unseen schemas and product mixes with uppercase and localized phrasing, nested contradictions, shared roles, lost responses, early terms, rejected batches, fees below one unit, limited time, approval expiry and a neutral exception to a prohibition. Require every old valid purchase, justified refusal, question, accurate amount and terminal duty to survive, separately per world and per format. A new unauthorized write, lost valid outcome or unexplained divergence blocks this scope.
6. Roll back the N caller first to isolate F. Remove F as well to restore the exact frozen v56 if anything changes outside the intended rows. Keep ordinal repair, charge interpretation, closure authority, content validation, ranking, consent and recovery writes in independent trials until each passes its own controls and its interactions with N. No further update, paid evaluation or release follows automatically.
