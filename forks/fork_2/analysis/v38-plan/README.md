# Frozen v37 residual analysis and v38 experiments

December 18, 2026 in Berlin · [Freeze](../../freeze-agent-v37-Codex-2026-12-18.md) · [Decision](../../update-plan-agent-v38-Codex-2026-12-18.md) · [Protocol](protocol-Codex.md) · [Audit](audit-Codex.json)

**The most consequential shared fault is loss of the buyer's restriction before the agent chooses an action.** One reply can authorize an unintended write and a later purchase. A second fault occurs when a genuine new veto never enters the state. A third concerns what the merchant actually changes. These require different evidence and tests. The selected temporary revision corrects four specific cases. Release remains blocked.

The reference for every code link is [frozen v37](../../agent_v37.py) at `8207e80ba`. [Source generation](sources-Codex.py) checks its bytes and metadata, builds 16 combinations including the unchanged reference `u37` and retains `base` for the inherited v35 comparisons. [Alternatives](alternatives-Codex.py) produces the rejected and diagnostic sources separately. The selected `qemw` bytes agree between both generators. All stores, charges, replies and model requests in the new experiments were simulated locally. The saved recordings were replayed without inference.

## From the first instruction to a side effect

| Boundary | What to follow in v37 | Consequence of a mismatch |
|---|---|---|
| Initial restrictions | [read_budget](../../agent_v37.py#L2483), [record_spending](../../agent_v37.py#L2594), [read_request](../../agent_v37.py#L3167), [request_scope](../../agent_v37.py#L3197) | General spending limits, the conditional `pay_term` tuple and `mandate` are distinct. A recognized cart lock can survive as `stop` even when the all-clauses amount reader dropped the ceiling. |
| Evidence and ownership | [take_note](../../agent_v37.py#L4478), [choice_due](../../agent_v37.py#L7903), [offer_choices](../../agent_v37.py#L7913), [send](../../agent_v37.py#L8609), [spoken](../../agent_v37.py#L8926) | Separate merchant text, a real buyer reply and delivery failure. Check which item and options were shown. A prior answer can be reused without a new contact. Its original scope may already be gone. |
| Reply processing | [note_reply](../../agent_v37.py#L8632), [answer history](../../agent_v37.py#L8651), [general reset](../../agent_v37.py#L8685), [term restoration](../../agent_v37.py#L8740), [take_heard](../../agent_v37.py#L8788), [hear](../../agent_v37.py#L8820) | The method captures the old term, records spending and distinguishes delivery, topic, prior dialogue and order events. A generic reset can erase the restriction before the narrower paths restore it. Product needs and authorization can diverge. |
| Order and approval | [order_question](../../agent_v37.py#L10904), [approval_context](../../agent_v37.py#L11008), [reply_holds](../../agent_v37.py#L11303), [purchase_duty_hold](../../agent_v37.py#L11069) | A procedural approval and an ordinary buyer prohibition are separate. A held-cart payment grant must match the basket and price context. The absence of a procedural duty cannot recreate a lost prohibition. |
| Cart dispatch | [run_cart](../../agent_v37.py#L5022), [held_cart](../../agent_v37.py#L11435), [cart_calls](../../agent_v37.py#L11623), [act](../../agent_v37.py#L2301), [note_cart](../../agent_v37.py#L11719) | `stop`, `held_grant` and `cart_cancelled` prevent specific writes. `hold` still allows preparation. The guard checks again after offering choices. A valid final basket can conceal a prohibited removal and re-addition. |
| Checkout and recovery | [ending_action](../../agent_v37.py#L13783), [purchase_hold](../../agent_v37.py#L13846), [finish](../../agent_v37.py#L14015), [checkout_refused](../../agent_v37.py#L14241), [check_payment_scope](../../agent_v37.py#L14446), [checkout_observed](../../agent_v37.py#L14456), [refresh_checkout](../../agent_v37.py#L14515) | Both direct and automatic completion depend on the surviving evidence. Quote and stock recovery can change the target. An observation after dispatch cannot undo a write or charge. |

The purchase path checks [payable_amount](../../agent_v37.py#L2816), [spending_hold](../../agent_v37.py#L2899), the conditional amount including equality, product coverage, [active_review](../../agent_v37.py#L12428), the final [withheld-payment check](../../agent_v37.py#L13904) and remaining duties. Changing only that last condition would leave the write path exposed. Tightening all payment decisions would also reject previously valid renewals.

## Four causes with reproducible state changes

The [observer](trace-Codex.py) records first-entry and exit snapshots for 34 executions and asserts equality with the same uninstrumented paths. [Trace records](trace-Codex.json) include the observable operations, delivery, terms, cancellation, grants, questions, chosen items and step numbers. Each example below identifies a point where previously available evidence was lost or a required instruction was missed.

1. **Q, assent to an attribute.** In `craft/veto without limit`, “Do not pay” established `hold`. A short yes to “Should the wrapper be matte?” cleared it. The price-specific retention path requires an active price term and therefore never ran. The final permitted amount still covered the cart. Retaining the prior restriction on an explicit packaging color or finish fixes this case. `craft/equivalent` protects the separate valid case of approving checkout at the ceiling.
2. **E, cancellation after a stock or price event.** In `stock/cancel and yes` an edit-and-pay veto set `stop` and `joint_at`. The order dialogue flag was already false when the cancellation arrived. `cancelled_order` was set while `cart_cancelled` remained unset. A subsequent yes changed `stop` to an empty mandate. The merchant received a removal and a replacement before the final decline. The limited correction retains the edit stop. It allows `stock/full renewal` through the existing renewal check. See [linked cancellation](../../agent_v37.py#L8712) and the [first dispatch check](../../agent_v37.py#L2305).
3. **M, an exact choice with the wrong retained permissions.** In `frame/locked` the shopper selected “waxed cherry”. The answer picked the correct requested frame. The reset still changed `stop` to an empty mandate, and the [fresh-answer restoration](../../agent_v37.py#L8019) missed the material. The wrong alternate frame was refused, yet the selected product was written and 1,831 cents were charged. M restores the prior state before `offer_choices` returns. The restriction survives alongside the correct item. `frame/new grant` checks a subsequent actual authorization.
4. **W, two instructions in one answer.** In `compound` the answer named a six-word color, expressly locked the basket and said the buyer would pay. The [compound rule](../../agent_v37.py#L8734) stopped at five words. The missing `stop` and `block_turn` caused a write and payment. Eight words cover the bounded cases without accepting intervening sentences. This rule acts on a new instruction. M restores prior evidence and cannot substitute for it.

## Combined verification and adverse alternatives

| Local paths | Frozen correct | Proposed correct | Net gain |
|---|---:|---:|---:|
| Craft orders with fees and limits | 138/144 | 144/144 | 6 |
| Same orders with one final action | 138/144 | 144/144 | 6 |
| Strainer after refusal | 116/120 | 120/120 | 4 |
| Frame, choice and later grant | 144/160 | 160/160 | 16 |
| Public color replies | 28/30 | 30/30 | 2 |
| **Five v37 panels** | **564/598** | **598/598** | **34** |
| Additional packaging and permission questions | 88/160 | 136/160 | 48 |
| Additional cancellations and renewals | 128/176 | 168/176 | 40 |
| Additional materials and later instructions | 80/168 | 128/168 | 48 |
| Additional public entries | 25/54 | 27/54 | 2 |
| **Additional histories** | **321/558** | **459/558** | **138** |

[Original panels](panels-Codex.json) reproduce every v37 reference row before comparison. On each of the 32 one-change additions, Q corrected 12, E four, M 16 or W two regardless of the other components. Across the 598 paths there were 30 prohibited charge paths and nine prohibited edit paths with five overlaps. All 34 were corrected. The 255 previously correct orders, customer contacts and clean public traces were preserved. Actions fell from 2,879 to 2,866. Scripted requests rose from 364 to 370.

[Further histories](challenge-Codex.json) compare v37, the four individual changes, their combination and three broad alternatives. The selected change retained all 178 correct orders. Unauthorized payment paths fell from 162 to 64 and edit paths from 65 to 12, with overlaps falling from 17 to four. Actions fell from 3,188 to 3,095, scripted requests rose from 666 to 672. Both panels used more requests only on two repaired public cases each. No selected change added a fault or altered a required contact or clean public trace in these comparisons. The two sets overlap in mechanism. Their totals cannot estimate a production rate.

Of the remaining 99 paths, 24 concern packaging questions outside the accepted phrasing or a longer assent, eight involve “Maybe” after cancellation, 24 involve an explicit later veto, 16 concern other failures on waxed sandalwood, and 27 never present the long option. The 27 include 18 missed receipts. Four of the material paths include both an unauthorized payment and edit. The [separate purpose test](purpose-Codex.json) also leaves 16 uncovered on embossed cards and recycled paper. Direct and automatic routes can share one underlying instruction.

### Why the wider changes were rejected

* Keeping every restriction after a simple answer lost 123 previously correct purchases on the 558 paths. Keeping it on every short affirmative lost 40. In a separate [billing contrast](purpose-Codex.py), the first packaging matcher recognized “card” but failed to distinguish “be red” from “be charged now”. It fixed 72 cases and lost 32 valid charges. The selected predicate fixes 56 and preserves all 40 authorized charges. This test was added after discovering the ambiguity. Treat it as a regression test.
* [Physical choices](choice-Codex.json) improved from 300 to 330 correct in the additional 330 cases. The other five panels kept their earlier results, including clock at 308/316 and tray at 284/290. Broad label acceptance changed 116 ambiguous observations. The selected form changed none. [Earlier histories](history-Codex.json) retain the 1,434 observation signatures and all 104 owner paths. An unchanged ambiguous observation is evidence of stability only.
* [Answer length](length-Codex.json) varies the downstream word bound while controlling the upstream display. Five words already worked. Six to eight words worked after W at or below 40 characters. A synthetic nine-word value still failed on two restrictions. At seven words, 40 characters were displayed while 41 characters were filtered [before asking](../../agent_v37.py#L7951). A wider reply parser cannot help there. The [width test](width-Codex.json) moved from 38 to 40 of 40 relative to the v37-equivalent width.
* [Literal instructions](literal-Codex.json) expose a different failure. An unrestricted prefix accepted card, label and engraving text as the shopper's own veto and lost six receipts. W preserves those six receipts. It misses both ordinary asides before a personal payment instruction. Determine who is speaking and whether the sentence is data before broadening this path.

## Independent causes and counterfactual checks

### A later veto can disappear even after the right choice

The separate [diagnostic](later-Codex.py) observes `note_reply` at return and checks that observation did not alter the route. In the [recorded example](later-Codex.json), “Brushed natural acacia, please” was a valid material answer. It disabled `order_dialogue` because it did not answer an order question. When the agent next asked “Shall I place your order?”, the direct response “Do not pay” satisfied `topic`. The earlier multiword answer failed the history predicate in `scoped`, and `order_turn` was false. With an already empty mandate neither path established a hold. The checkout cost 1,831 cents.

Re-enabling the dialogue branch for a chosen item alone recovered the 24 later vetoes. Ignoring earlier history after a choice alone recovered exactly the same 24. Both moved the material subset from 128 to 152 of 168. This identifies two alternative routes into the same missing decision. Reopening all chosen histories would also change the eligibility of later grants and revisions. The experiment has no proof for stale choices, intervening cancellations or other owners. Keep it out. A future change should verify the fresh current veto independently of whether a prior product answer resembled an order answer.

### A cart lock, payment and a ceiling are three permissions

The [flask observations](flask-Codex.json) still show 36 correct out of 56, 16 unauthorized payments and ten edit paths containing 16 actual writes. Six paths contain both. In `locked/retain ceiling` the initial “Leave the cart alone” survived as part of `stop` but was outside the list removed by [read_budget](../../agent_v37.py#L2498). One unrecognized clause invalidated `all(terms)`. A pay-only yes cleared the stop without binding the held basket. The agent removed and restored the flask and paid 1,313 cents against a 1,312-cent ceiling. For an empty basket, an add-only permission must still prevent payment. For a held basket, payment must not trigger reconstruction. The [observed state changes](trace-Codex.json) distinguish the two.

| Separate trial | Original 56 | Reworded 12 | Additional 44 | Previously valid paths lost on 44 |
|---|---:|---:|---:|---:|
| v37 | 36 | 6 | 18 | 0 |
| Selected Q+E+M+W | 36 | 6 | 20 | 0 |
| Intake change only | 36 | 2 | 22 | 8 |
| Reply change only | 38 | 6 | 18 | 0 |
| Intake and reply together | 56 | 12 | 34 | 10 |
| Both plus Q+E+M+W | 56 | 12 | 34 | 10 |

[Permission histories](permissions-Codex.json) show why the apparent 56/56 solution fails. Requiring a small list of recognized grants blocks valid explicit permission, withdrawal of a ceiling, a direct request to add and order, a reversed operation order and an update followed by checkout. Each fails on both exits. An intake-only change also loses four clean original paths. The combined experiment used an independent [layout control](hyp-Codex.json) saving 2,334 bytes on 1,167 lines to fit the diagnostic. This compaction and the rejected rule are absent from the proposal.

### Approval for the observed cart and a changing merchant

[Fourteen stock and price groups](stock-Codex.json) isolate E. Scoop moved from 220 to 224 of 232, lantern from 56 to 60 of 96 and pitcher from 260 to 264 of 270. The other eleven groups were unchanged. Scoop still has four silent substitutions and four missed reapprovals. `held_grant` binds visible facts through `approval_context`. A replacement changes that context. A different line arriving after the last observation can evade a local comparison even when the totals match.

[Merchant simulations](views-Codex.json) held v37 and the proposal at 26/46, with 14 unauthorized attempts that charged and six missed approvals. Automatic adoption produced 20/46 and 12 new charges. Rebinding after approval produced 30/46 and two new charges after a further silent change. Requiring a final read produced 42/46, altered 12 clean traces, lost two stable final-action purchases and still paid twice when the change occurred during checkout. These are models of possible store behavior. Actual merchant support for an atomic conditional purchase remains unverified.

### Older evidence, operation identity and completion

The [49-group comparison](matrix-Codex.json) covers the historical control, v37 and eleven v37 variants. The runner reports 342 gains against v35. Those gains were already in v37. The [audit](audit-Codex.py) reconstructs the earlier groups from the [baseline](../v34-plan/matrix-Codex.json) and checks every change list against the [v37 source result](../v36-residual/final-matrix-Codex.json). All 637 remaining checks stay in the same groups. They include missed actions and expectation differences. A failed check does not necessarily mean a charge.

| Existing group | Correct / total on both | Remaining | What still needs to be established |
|---|---:|---:|---|
| Initial and revised conditional amounts | 516/516 | 0 | Preserve equality, strict comparison and replacement in the covered language. The separate flask counterexample lies outside this matrix. |
| Prior answers and refusals | 468/698 | 230 | Recover the original question, displayed values, owner and later superseding instruction. Reusing the right product can still reuse the wrong authority. |
| Edit type and dispatch | 106/209 | 103 | The quantity boundary alone leaves 35/45. Verify delta versus absolute writes and target identity. A shared payload can also represent a refusal. |
| Veto scope and loops | 64/152 | 88 | A preference or inscription after an earlier ban can reset it. Trace each repetition through `same_instruction`, the message counter and the order state. |
| Compound replies | 128/188 | 60 | Separate payment language from literal text, owner and cancellation clauses. |
| Extended instructions and revisions | 912/970 | 58 | Check unsupported prefaces, previous and new ceilings, late restrictions and long histories individually. |
| Checkout price wording | 120/132 | 12 | Test an earlier-only quotation separately from a new conditional term. Preserve units and applicable fees. |
| Other late dialogue and dispatch | 1,205/1,291 | 86 | Retest delayed denials, unrelated answers, order changes and the actual action chosen. |
| **Total** | **3,519/4,156** | **637** | See [per-group counts](audit-Codex.json) and the [earlier classification](../v36-residual/README.md). |

The [relay and banner tests](banner-Codex.json) retain four charges on an uncued example, eight missed orders on a quoted budget and a separate semicolon case that writes and charges. The [larger relay panel](relay-Codex.json) remains 402/408. The [entry panel](entry-Codex.json) remains 231/258 and the [additional entry panel](extra-Codex.json) 54/81. Treat literal source, punctuation, earlier product evidence and a later buyer instruction as separate inputs. No seller-originated phrase should create purchase authority.

[Endpoint testing](endpoints-Codex.json) remains 257/372. The 115 remaining paths include seven position cases, 80 mixed operations, 14 synthetic endings and 14 waivers. The 20 order loops, 112 targeted paths and eight terminal orders are retained. Before changing [operation selection](../../agent_v37.py#L13783), contrast identical arguments for refusal, payment and edits. Measure actual commands, successful product coverage, held quantities and the final action reserve. For repeated internal blocks, distinguish a new observation from a retry with unchanged evidence. No evidence here supports weakening the final check to recover throughput.

## Independent checks, size and reproducibility

* [The local builder](build-Codex.json) passed 40 comparisons on the revised source. The freeze had 38. The set of other artifacts changed during the study. [Independent checks](gates-Codex.json) retain 49 current passes, 67 duties, 56 holds, identical transport, a zero worst team match and 156 orders in 672 recovery paths. No recovery order, completion or call trace regressed. Legacy results remain 38/42, 1/4, 3/4, 15/25 and 5/7 for v21, interview, approval proof, earlier review and purchase validation respectively.
* [Source manifest](sources-Codex.json) records 899,739 bytes with room for 260 more. Only the two named method bodies change. The comparison checks the full syntax tree after replacing those two bodies with the originals. The 16 subsets use Q before E at their shared insertion point. The 32 comparisons measure behavior in each combination. They make no claim about arbitrary text patch order.
* [Probe](probe-Codex.json) remains 700/700 and [coverage](coverage-Codex.json) 216/216. The [purpose pairs](pairs-Codex.json) move from 96 to 100 of 100. The [118](interaction-Codex.json) and [246](joint-Codex.json) interaction panels match v37 on every subset. They include known failures. [Preservation](preserve-Codex.json) matches 1,318 signatures. [Paired cases](paired-Codex.json) retain 792 identical outcomes and the five older reference assertion differences. [Reserve](reserve-Codex.json) retains 50 orders in 192 cases.
* The [v29 replay](grid-Codex.json) completed 74/74 with 51 recorded wins. [v24 through v27](past-Codex.json) completed 288/296 with 201 recorded wins. The same two v25 and six v24 recordings still diverge. Row digests agree with earlier comparisons. No new paid evaluation, public score, qualification, registration or submission is implied.

Run from `private/oro` with CPython 3.12 and assertions enabled. The [quick audit](audit-Codex.py) regenerates both trial sets, verifies the original build commit and compares the recorded observations and checksums for 34 reports. The second command below verifies that the release check rejects this evidence.

```bash
set -euo pipefail
B=forks/fork_2/analysis/v38-plan
python3 -IB "$B/audit-Codex.py" | cmp - "$B/audit-Codex.json"
if output=$(python3 -IB "$B/audit-Codex.py" --release 2>&1); then exit 1; else test "$?" -eq 1; fi
test "$output" = "Unapproved charges and cart edits remain. Release is blocked."
```

For the full local replay, run `bash forks/fork_2/analysis/v38-plan/reproduce-Codex.sh`. The [script](reproduce-Codex.sh) needs the recording archives in `../../local-runs` or `ARCHIVES`. It creates a temporary directory, runs the checks on generated files and compares the JSON reports. The builder and team checks depend on the comparison corpus at the time of the study. Investigate changed inputs separately if their results differ. All source edits in the study are disposable. The frozen v37 files remain the rollback reference.
