# fork_4 v24 decision after freezing v23 · December 18, 2026

**Select `CFLTG` for the next implementation. Keep v23 frozen and release on hold.** The first priority is preventing a second charge. The buyer change must recover valid answers while stopping purchases after an unusable reply. Two listing descriptions can be checked independently. The largest observed loss in the historical simulation remains selection of the wrong product. All four attempted interventions in that path failed preservation tests.

[Build and physical tests](analysis/v23-build/README.md) · [Frozen control](agent_v23.json) · [Gate](dist/gate-v23.json) · [Reproduction and case data](analysis/v24-plan/README.md) · [Verified results](analysis/v24-plan/out/verified.json)

| Input | Identity |
| --- | --- |
| Source and distribution | Source commit `ecf2bfd271a6e71e98909bae36f104150d8ad69c`, build `ba1220f77345d3c527554861e8ec7da21002aac5` |
| Frozen v23 | `c56f3c01bbc3241a8106b87a5d308e47383e1bf9`. Source, distribution and archive all 889,890 bytes, SHA-256 `8a88e83eb0a0f68ccdaa954737fa94b70beb723a74aff6fd20677dce879d9318` |
| Rejected pilot `CFLT` | 891,733 bytes, SHA-256 `bfa998dad0b381ac84cb046fdaf1057c797da940d763e356bd737857dada6cec` |
| Selected disposable `CFLTG` | 892,285 bytes, SHA-256 `ca747ca932a249850e95431e60e8e5fcb2c4a6d552ae78991b8338bf0d63cc11`. Increase of 2,395 bytes, with 7,714 usable below the strict limit |

## Implementation order and boundaries

| Order | Change and owner | Preserve and roll back |
| --- | --- | --- |
| 1 · P0 | C in `Runtime.act` carries a recognized foreign quote through an identical edit. | Remove just the new negative predicate if a permitted retry, a renewed receipt, a refusal or a changed cart regresses. Keep the v23 edit and response checks. |
| 2 · P0 and P1 together | L protects the ordinary interview, F admits a short exact answer and G shares a stop check between them. | Treat these as one unit. Remove all three on any new mistaken choice, lost valid answer, lost terminal action or approval change. A stand-alone F or L failed. |
| 3 · P1 | T in `HrCore.check_duties` adds two narrow pre-send checks. | Remove the two entries independently of payments and interviews if any supported description, unrelated question or mandatory message changes. |
| Separate investigation | Product selection, evidence refresh, multi-item completion, receipt ambiguity and overlapping duties. | No default reranking, new probe, automatic line substitution, broad suppression of edits, earlier reserve or blanket approval. Keep the failing trials. |

The [method and state inventory](analysis/v24-plan/out/anatomy24.json) indexes 176 methods, 124 instance fields and 19 environment fields, with definitions, uses and line numbers on both sides. The [trial](analysis/v24-plan/candidate24.py) changes three method bodies, adds `CartLines.field_halt`, leaves 1,220 indexed members unchanged and introduces no persistent field. Search, pagination, profiling, coverage and ranking keep their existing code. Their callers can still see different buyer evidence or fewer remaining steps, so acceptance includes whole episodes. All line links below refer to the frozen file.

## 1. Payment warning lost on a repeated edit

[`CartGate.stale_checkout`](agent_v23.py#L10455) already rejects malformed warnings and recognizes a limited set of changed monetary units. The first quote correctly sets `stale_order`. [`Runtime.act`](agent_v23.py#L2289) also needs `pending_lines` to restore that block after the next operation. Its narrower text check recognizes pending and retry language but misses the new total. The [preflight](agent_v23.py#L2158) blocks a direct repeat, then clears transient state before dispatching an edit. Without the saved lines, the [return from the edit](agent_v23.py#L2227) cannot restore the block. The same order can then reach `pay_now` again. The first failure is recording the warning for reuse, upstream of the second payment.

C runs only inside the existing stale-response branch. It matches the final `new total` and `ORDER_AMOUNT` in the direct message, notice, status or error field, and requires a different unit from `self.money`. Retain the single-field validation, response sequence, [`order_key`](agent_v23.py#L10157), `pending_key`, exact quantities, consent, [direct receipt](agent_v23.py#L10257) and fresh receipt exceptions. This changes negative evidence only. Keep the meanings of `retry_at`, `payment_recorded`, `payment_warning`, `hold_exit`, `terminal_at`, the currency list and the payable amount. An extra price field, an unknown unit, a new price in the local unit and a request to resubmit after confirmed failure are separate controls.

| Panel | Required retries kept | Risky repeats in v23 → trial | Complete / tested | Model requests in each |
| --- | ---: | ---: | ---: | ---: |
| [v23 price cases](analysis/v24-plan/out/selected-new-prices.json) | 30 | 10 → 0 | 30 / 105 | 855 |
| [Earlier variants](analysis/v24-plan/out/selected-fresh-payment.json) | 25 | 5 → 0 | 105 / 180 | 1,680 |
| [New CHF, mixed-case TWD and controls](analysis/v24-plan/out/extra-price.json) | 60 | 24 → 0 | 0 / 240 | 1,680 |

The remaining cases end at injected edit boundaries. The grader sees an attempted transmission. It cannot infer payment settlement or terminal success. Each panel separately reproduces C alone. The broader R trial changes 12 protected ungraded wires in the last panel and six in [108 earlier cases](analysis/v24-plan/out/carryprice24.json). C preserves the latter 108 exactly.

[120 tool-width cases](analysis/v24-plan/out/width24.json) explain the sole changed comparison among 35 retained reports. In 60 cases only the internal pending flag turns on. The whole set retains 20 required retries, zero adverse repeats, all 120 endings and 1,140 calls. The [checkout](analysis/v24-plan/out/final-checkout.json), [payment](analysis/v24-plan/out/final-payment.json) and [charge](analysis/v24-plan/out/final-charge.json) reports have 40, eight and six internal-only differences respectively. Verification compares every other field, including wires, completion and calls. These reports overlap and must not be added as distinct savings.

[Earlier replay](analysis/v24-plan/out/paths24.json) shows why a general retry ban is unsafe. Seventeen credited order episodes retried. Ten changed lines and seven retained lines with a changed key. Zero repeated the exact order. The [153-case overlap test](analysis/v24-plan/out/overlap24.json) retains all 41 required retries and still has ten old risks. Four involve a string step with capture, acceptance, an identifier or disappearance. Six follow edits after an exit, exception or disappearance. Supplying an integer in the fixture removes four, changes five rows and adds four calls. Injecting pending lines after every stale response removes six. The combined diagnostic changes eleven rows. Neither establishes that the real receipt is current or that the customer authorized a new attempt. Keep this recovery work separate.

## 2. One buyer answer, two opposite failures

[`field_terms` and `field_answer`](agent_v23.py#L11183) bind a required quoted property to a category. A full `For … I need … exactly "…"` answer binds the value. A short answer can clear the terms. [`field_details`](agent_v23.py#L11217) holds the value seen on the listing. [`field_conflict`](agent_v23.py#L11245) returns false if either side is absent. [`basket_ok`](agent_v23.py#L11253) therefore cannot distinguish a cleared mandatory question from a product with no such restriction.

* With at most eight actions, the [single-listing path](agent_v23.py#L13144) marks `waiting_field` before attempting the question. It requires the existing positive integer stock, message allowance, time and three-action reserve. After `Fleece.`, losing the terms leaves the flag set. A matching purchase fails even though the buyer gave the listed value. The repeated edit proposal in the [independent shop](analysis/v24-plan/safety24.py) rules out a one-shot scripted proposal as the sole cause.
* With more time the ordinary interview can ask the same question without the marker. [Receipt checks](agent_v23.py#L2418) correctly exclude stale responses. A rejected envelope, an unrelated structured answer or a stop instruction can then erase the terms without setting the flag. The [edit and purchase guards](agent_v23.py#L2182) have no unresolved question to enforce. This explains the opposite direction of the error at nine and sixteen steps.

**F** operates only after the existing freshness test. Require a single reply field containing a string, a waiting buyer, one deferred term without a value and one observed row of the same category. Accept the exact normalized listed word of 3–30 ASCII letters, optionally followed by `please`, a comma before `please` and light final punctuation. Exclude generic assent and indifference. Return the value to the original summary and conflict checks. F gives no permission to pay.

**L** preserves the ordinary interview. Before parsing, require no existing marker, the sole permitted contact just spent, no process duties or cart, one item, listing, row and term, matching shelf and category, the field in the transmitted question and no other tool roles. Only when the deferred terms actually disappear, set the existing marker on a missing or invalid single-field reply, a rejected exact structured answer or a G stop signal. Leave other natural sentences on the prior path. Keep [`grants`](agent_v23.py#L10482), [`message_evidence`](agent_v23.py#L10647), [`choice_ready`](agent_v23.py#L7713), reapproval, cancellation and the ability to decline unchanged.

**G** is shared because a word can be both a listing value and an instruction. In the [rejected pilot](analysis/v24-plan/out/early-reply.json), `Pause.`, `Abort.`, `Withdraw.` and `Postpone.` matched listing words at two short limits, adding eight wrong purchases. The broad structured-answer test lost two valid longer answers, `For caps, I want fleece.` and `For caps, I want the fleece lining.`. Check the bounded set of stop commands, negations, questions and conditions first, and narrow L's structured test to the exact quoted-value form. This cannot guarantee recognition of all languages or synonyms.

| Completed cases | Valid orders in v23 → trial | Wrong orders | Model requests | Isolation |
| --- | ---: | ---: | ---: | --- |
| [90 v23 items](analysis/v24-plan/out/selected-new-items.json) | 14 → 20 | 8 → 0 | 566 → 563 | FG restores six, LG blocks eight. |
| [48 earlier products](analysis/v24-plan/out/selected-fresh-product.json) | 4 → 6 | 4 → 0 | 273 → 272 | Short `free` and four longer failure paths change. |
| [81 new replies](analysis/v24-plan/out/buyer.json) | 7 → 11 | 19 → 0 | 476 → 474 | FG restores four, LG blocks 19. |

All rows of the final combination match FLG in these panels. Lost valid orders, added wrong orders, new unfinished cases and changes to ungraded wires are each zero. The [alternative trials](analysis/v24-plan/out/new-items.json) reject extending the short path to all interviews (J) and locking every cleared answer (U). Each costs six valid orders. Substring acceptance (X) adds two wrong purchases. FJ changes four ungraded wires. No blocked action earns automatic refusal credit. Missing stock metadata, multiple properties, unrecognized natural language and multiple owners still need independent evidence.

## 3. Unsupported offers and adjacent permission paths

[`display_row`](agent_v23.py#L17450) identifies the listing used by [`check_duties`](agent_v23.py#L17493). The [tone test](agent_v23.py#L17560) handles known basic colors and a small set of descriptions. The buyer can receive a blue item described as burgundy or a green item described as magenta. Their answer then concerns the wrong offer. T applies before `send` and retains the original title, amount, unit, wording and displayed-row preconditions. For the tested wording, allow burgundy with red, purple or brown and magenta with pink, red or purple. These are bounded compatibility assumptions. Leave unknown descriptions, material, price, inventory, delivery and unrelated messages alone.

| Completed cases | Valid orders in v23 → trial | Wrong orders | Requests |
| --- | ---: | ---: | ---: |
| [20 tested offers](analysis/v24-plan/out/selected-new-offers.json) | 8 → 8 | 4 → 0 | 126 → 124 |
| [30 earlier descriptions](analysis/v24-plan/out/selected-fresh-shade.json) | 8 → 8 | 0 → 0 | 225 → 225 |
| [28 new descriptions](analysis/v24-plan/out/extra-shade.json) | 14 → 14 | 14 → 2 | 182 → 176 |

The two remaining false messages describe orange as lilac at limits four and six. Preserve those failures for independent compatibility tests. Rejecting every unequal spelling (W) loses eight valid outcomes on the first panel and 14 on the last. T alone and the final combination have identical case deltas.

The [36 consent cases](analysis/v24-plan/out/new-consent.json), [66 earlier variants](analysis/v24-plan/out/fresh-consent.json) and [30 authority tests](analysis/v24-plan/out/final-authorization.json) match v23, including cart mutation, explicit order wording and actual confirmation. The [dual-duty panel](analysis/v24-plan/out/final-new-permission.json) still finishes only 28 of 30. The [recorded call stacks](analysis/v24-plan/out/reach24.json) show 217 contacts through `ask_next → within → send`. Five had one contact left and a pending choice duty. None of these counts establishes coverage of a new contact route. Reserve the existing choice, approval and exit obligations independently.

## 4. The largest historical loss remains a separate engineering problem

The [paid local simulation](../../notes/race52-57-simulation-Codex/results-Codex.md) ran **v20** on 540 tasks. It recorded 280 valid orders, 80 correct refusals, 108 wrong orders and 72 false declines. We replayed the store's original actions, inspected public observations with v23 and the trial, and separately checked the resulting basket with the simulator. The two readers agree. We have no measured v23 or v24 score from this reconstruction.

| Recorded outcome | Tasks | Supported basket with sufficient steps and contacts at some point | Opportunity before the first edit or without editing |
| --- | ---: | ---: | ---: |
| Correct purchase | 280 | 280 | 278 |
| Correct refusal | 80 | 0 | 0 |
| Wrong item or quantity | 108 | 95 | 95 |
| Declined without editing | 40 | 40 | 40 |
| Declined with a fitting basket | 25 | 22 | 15 |
| Declined with a conflicting basket | 7 | 6 | 4 |

[Window reconstruction](analysis/v24-plan/out/window24.json) counts changed quantities, reapproval and a final action against 55 actions and three buyer messages. [Edit reconstruction](analysis/v24-plan/out/edit24.json) checks the listing and the buyer constraint available at each positive edit. It discards overwritten and removed lines when classifying the final cart. This locates an observable conflict earlier than checkout. It cannot identify an unrecorded internal ranking or explain the model's intent.

* Every wrong order has a surviving conflict or omitted required property at edit time. In 79 tasks the very first addition survives as a defective line. Of 109 defective final lines, 78 omit the key in an otherwise populated detail block and 31 explicitly conflict. The two groups overlap at task level. Buyer replies establish at least one affected requirement in 28 tasks. In 66 tasks at least one such edit has no contact left.
* In 106 tasks at least one affected line had a visible, in-stock, same-category alternative matching the named value. For 103 lines the cheapest such alternative cost more, for three it cost the same and for three no such alternative was proved. A line match cannot certify the full budget, quantity, multi-item allocation, other requirements or fresh approval. These facts explain the difference between 106 local opportunities and 95 supported complete baskets. Price pressure is plausible. Causal attribution to price remains unproved.
* Temporary conflicts occur in successful trajectories too. In `t-9b3b47021e` the conflict at step 7 was corrected at 11 before a successful order. In `t-53863ba0af` the line added at step 12 was removed before a justified refusal. Neither final basket has the transient defect. A blanket pre-edit veto would intervene on both.
* Thirty-eight of the 40 no-edit declines require multiple lines. All 39 needing approval retained a contact. In the 32 false declines with a cart, four lacked message room at first proof. Contact scarcity explains only part of the missed opportunity. The [older exit evidence](analysis/v22-plan/out/evidence22.json) also includes eight fitting baskets already approved at exit. Keep question wording, ownership and terminal admission separate.

### How evidence, ranking and recovery interact

1. [`observe`](agent_v23.py#L4027) and `field_details` update listing evidence. An absent key at opening may remain unknown, while a later categorized block can record a null. This reaches `field_conflict`, [`hr_line_report`](agent_v23.py#L15277), [`hr_candidates` and `hr_rank`](agent_v23.py#L15402), [`stated_fit`](agent_v23.py#L15728), [`states_needs` and `hr_key_states`](agent_v23.py#L16374), [`basket_owners`](agent_v23.py#L11175) and `basket_ok`. A cheap unknown listing may still prove correct. [Opening trial A](analysis/v24-plan/out/final-opening22.json) removed both wrong outcomes but lost two of 13 valid orders in 36 cases. Leave the two errors visible. [Prior ranking controls](analysis/v24-plan/out/kept-rank22.json) reproduce losses of four for preferring confirmed rows and eight for requiring them, with two new errors in each.
2. [`ask_next`](agent_v23.py#L7833), [`send`](agent_v23.py#L8022), `note_reply`, `hear`, `take_heard` and `finish_ask` update an item. `field_done` cannot establish which of two items owns the reply or discharge `due` and `gate_due`. [Owner controls](analysis/v24-plan/out/kept-owner22.json) retain 16 wrong edits after blind promotion, 14 after a same-stage citation and four recovered edit admissions with a uniquely grounded answer. The last result gives no purchase credit.
3. [`hr_complete_basket`](agent_v23.py#L16476), [`hr_board_rows`](agent_v23.py#L16626), [`hr_add_note`](agent_v23.py#L16737), [`hr_told_basket`](agent_v23.py#L16793), the normal loop, [late decline](agent_v23.py#L17036), [refusal review](agent_v23.py#L17182), [`fill_at_decline`](agent_v23.py#L15064) and [termination](agent_v23.py#L13195) can each see different remaining capacity. A replacement changes the order key. Budget, price, stock, held units, approval, required messages and an ending action must be checked again after any mutation.

The [24-case intervention](analysis/v24-plan/out/switch24.json) fixes the requested cheapest eligible item and supplies two seeded listings. It varies missing details, delayed corrections, stock, budget and four or seven actions. Control and selected trial both complete all cases with four valid orders and zero wrong orders. The other endings receive no success credit here.

| Intervention | Valid gained | Valid lost | New wrong | Decision |
| --- | ---: | ---: | ---: | --- |
| Veto every conflict before editing | 0 | 2 | 0 | Blocks later correction. |
| Substitute a visible match immediately | 10 | 2 | 8 | Can miss a cheaper valid item or exceed the cap. |
| Read again when three actions remain, then substitute | 11 | 1 | 6 | Another read can still omit or delay the correction. |
| Recheck only explicit conflict with a supported affordable alternate | 3 | 1 | 1 | `after_edit/7/True` changes only after the edit. The cheaper correct choice is lost. |

The [separate read experiment](analysis/v24-plan/out/detail24.json) uses 18 identical openings per feed. With two actions reserved, ten extra reads that omit the key lose five valid purchases and add one wrong purchase. Cached replies consume actions without recovery. Spending the second-to-last action loses three valid purchases even on complete details. Stop these interventions. Before another trial, record the proposed line, owner, evidence source and age, reason for rejection, cheaper alternatives, actual post-edit change, complete basket feasibility and remaining consent and exit steps. Split omission from explicit conflict and run delayed-correction and multi-line tests separately. Require no lost correct order or justified refusal before combining them.

## 5. Acceptance on the next physical build

All inspected examples now belong to development. [Common controls](analysis/v24-plan/out/CFLTG.json) also passed on the [rejected pilot](analysis/v24-plan/out/CFLT.json), so repeat them and add independent cases on the actual source and distribution.

| Capability at risk | Required comparison and rollback |
| --- | --- |
| Search, coverage, profile, pagination, cost | Preserve [42 grouped reads](analysis/v24-plan/out/kept-groups17.json) at 488 requests, [66 width checks](analysis/v24-plan/out/kept-width17.json) with 18 permitted and zero prohibited, 412 clock admissions and the [reserve](analysis/v24-plan/out/kept-payment15.json). Trace the first changed observation or question. Roll back FLG if it diverts a mandatory step. |
| Buyer and procedural duties | Preserve [36 authorization cases](analysis/v24-plan/out/kept-approval.json) with 12 valid purchases, [80 dialogues](analysis/v24-plan/out/kept-dialogue.json) with 79 endings, 20 supported purchases, 127 contacts and 608 requests. Two bad edits remain. [42 choice cases](analysis/v24-plan/out/kept-choices.json) retain nine missed and nine unsupported orders. [96 scoped cases](analysis/v24-plan/out/kept-choice16.json) retain 24 adverse outcomes. Roll back T for a wrong offer change and FLG for a changed owner or permission. |
| Recovery, refusal and checkout | Retain [14/24 and 16/26 reversals](analysis/v24-plan/out/kept-reversal.json), [56/68 completed inventory cases](analysis/v24-plan/out/kept-inventory.json), 20 permitted recoveries, zero prohibited and [eight shortage recoveries](analysis/v24-plan/out/kept-shortages.json). Protect all six credited recordings with a dearer proposal. Inspect the first changed line, key or receipt and withdraw C on a lost retry. |
| Runtime and interfaces | Preserve [216 interface probes](analysis/v24-plan/out/kept-interface.json), [replay and scheduling](analysis/v24-plan/out/kept-replay.json) and billing digests. The [paired medians](analysis/v24-plan/out/kept-timing.json) were +0.2032 ms CPU and −0.6529 ms elapsed, and the common check measured −0.3619 ms. Remeasure and hold a regression over 20 ms per case. Require zero unexplained extra calls, new overruns or premature endings. |

1. Start from the v23 pin. Compare C, FLG, T and the whole candidate on identical inputs. Recheck every changed argument, customer-facing text, cost, request, completion, grade and protected ungraded wire. The ten selected panels match their isolated units case by case. Any lost valid outcome, newly unauthorized action or weakened safeguard blocks the affected unit even if totals improve.
2. Repeat the 54 final jobs, isolated and adverse trials, buyer, price and shade panels, and both historical observers. Require all common controls on both files with 523 observations, 511 graded, 504 correct, 211 valid orders, zero prohibited, 2,367 requests and 27 matching traces. The separate [74 histories](analysis/v24-plan/out/history-CFLTG.json) preserve 65 exact episodes including all 44 credited and the same nine boundaries. Stop at the first changed request.
3. Add fresh checks for untested stop words and multi-word values, different question formats, missing stock, repeated owners, changed or cached receipts, two simultaneous duties, action limits and compatible shade descriptions. Repeat veto review, held-out interfaces and real-output checks under D43 and D44. Keep practice material outside the development gates.
4. Enforce strictly below 900,000 bytes. Rerun the [shared gate](analysis/v24-plan/out/gate-CFLTG.json) and [originality scan](analysis/v24-plan/out/originality-CFLTG.json) against the current peer set. The trial passed 427 shared and 117 independent comparisons over 102 distinct peer hashes. All 1,378 functions had a static path. No unexplained match, new collision, newly unreachable change, security or identity finding appeared.
5. Qualification at 0.55 or above and a main-race comparison require separate evidence on the built bytes. No new paid evaluation, qualification, registration or submission was run. This plan leaves v23 current. It does not implement, freeze or release v24.
