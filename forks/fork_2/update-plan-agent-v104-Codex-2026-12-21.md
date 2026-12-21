# fork_2 v104 decision after the v103 freeze

21 December 2026 in Berlin · [Control](freeze-agent-v103-Codex-2026-12-21.md) · [Failure analysis and dependency map](analysis/v104-plan/review-Codex.md) · [Replay](analysis/v104-plan/README.md) · [Per-format results](analysis/v104-plan/coverage-Codex.md)

**Approve the tested `renew` combination for the next implementation and regression cycle.** Keep v103 installed and frozen for evaluation. This decision authorizes no release or paid run. The largest remaining risk is acting before the buyer grants permission. The broad remedies tested here still regress on some interactions, so the proposed build covers only the mechanisms below.

The baseline is [v103](agent_v103.py) at freeze commit `23d22a9f2cc69d7797b53b9f7cc3d31f03730cd3`, 898,869 bytes, SHA-256 `84ec3c63fffe21fa7c0d53134e0b56d2d48e41fb2948c246c3425b963f5c4b47`. The [disposable choice](analysis/v104-plan/verified-Codex.json) is 899,759 bytes, SHA-256 `ce55eda10602127b309431f36ff1ae01bd0748ca83d24e48568178d2cde869db`. It leaves 240 usable bytes under the exclusive 900,000-byte ceiling.

## Implementation order and rollback boundaries

1. **Make room without changing semantics.** Change the private helper names `_dump` and `_fact_block` to `_d` and `_g` only at name tokens. The result is 898,308 bytes. Reverse the substitutions and compare the entire byte string and syntax tree. The isolated rename reproduces every focused observation. The v24 page fixture looks up the old private name. Preserve the [hash-bound adapter](analysis/v104-plan/compat-Codex.py) in testing. Inventory any other external use before a build. Restore both names and reconsider size if a real consumer needs them. Never change strings, tools, customer text or the entry point to save bytes.
2. **Preserve an existing wait across a later blank delivery.** In [note_reply](agent_v103.py#L8264) extend the preceding delivery wait when normalized words are empty. Preserve `delivery_term` and existing handling of an incomparable amount. Leave a genuine subsequent grant, quoted language, failed delivery, an answer from another actor and an ordinary reply under their existing rules. Do not start a wait for every empty field. Roll back this clause alone if an actual grant stalls or message count increases.
3. **Carry a definite refusal to both execution paths.** In [note_cart](agent_v103.py#L10997), only in the confirmed refusal branch, require a dictionary and a nonnegative exact integer `remaining`, an active amount condition and no special process. Set `cart_pause` and associate the existing payment wait and amount with `msg_used`. Preserve the refusal counter and original return. Never commit the declined addition, silently substitute, or make up stock. The next buyer turn must run normal eligibility checks. Revert the refusal propagation as one unit if a restock, fresh choice, unrelated line or changed seller schema loses valid behavior. Include stores where remaining denotes a quota in the follow-up.
4. **Bind both halves of a free-delivery instruction.** After a fixed-cart instruction, recognize an eligible answer to the current question that explicitly connects free delivery with a cart change and payment. Require the previous `cart_rule` generation, active cap and ordinary flow. Preserve that cap, set `free_due` and bind `fee_turn` to the buyer message. On a previously observed cart, require [current_view](agent_v103.py#L10755) and [free_shipping](agent_v103.py#L12961) before edits. Retain the wait on absent, conflicting, stale, Boolean or positive evidence. An initially empty cart lacking a usable view remains a known first-write gap.
5. **Invalidate the conditional grant at the seller response.** In [checkout_observed](agent_v103.py#L13575) check a write on the bound turn immediately after validating the quote. Stop further cart proposals if the response is unusable or the fee is no longer explicitly zero. For verified responses under this condition refresh `free_seen`, the receipt, the current view and its age together. Keep the existing identity and freshness checks in [purchase_hold](agent_v103.py#L13029). Roll back steps 4 and 5 together. The version that looked only at earlier reads lost 32 genuine free orders. A version that waited for a valid new receipt allowed 48 extra edits in the revised-fee test.
6. **Track a seller correction without accepting the order.** On an unsuccessful comparison to a held basket, consider an independent snapshot only for a read with no pending or earlier cart write. Require a nonempty lines list, known string identifiers, positive integer quantities, a real difference and acceptance of the alternate basket by [quote_lines](agent_v103.py#L13489). Update `cart_lines` and `count_lock` alone. Keep the original held comparison pending and invalidate the old receipt. Never use the replacement as approval. Roll back only this observation branch on a new edit, charge, ambiguous adoption or lost recovery. Additional identifier aliases and unresolved writes require independent work.

The model can identify a possible paraphrase, missing buyer preference or candidate alternative. Code must verify who spoke, what the buyer allowed, the effective turn, exact goods and counts, valid seller evidence and time to terminate. A model-proposed plan or an apparent free offer cannot override these checks. If evidence conflicts, keep the relevant restriction and ask only when the answer can change an executable decision.

## Why this scope

The [initial](analysis/v104-plan/contrast-Codex.json), [receipt](analysis/v104-plan/refined-Codex.json) and [revision](analysis/v104-plan/renewed-Codex.json) studies use identical control observations across 1,756 visits. New faults can occur within a visit that already failed. A higher total can therefore coexist with unacceptable new behavior. The [trace pairs](analysis/v104-plan/path-Codex.json) expose the intermediate effects. All trial programs stayed outside the installed source.

| Program | Bytes | Correct | Gained | Lost | New faults | Prohibited payments | Prohibited edits |
|---|---:|---:|---:|---:|---:|---:|---:|
| base103 | 898869 | 1348 | 0 | 0 | 0 | 283 | 229 |
| allstock | 898486 | 1364 | 16 | 0 | 0 | 275 | 229 |
| core | 898559 | 1524 | 176 | 0 | 0 | 115 | 229 |
| dispatch | 899060 | 1430 | 82 | 0 | 42 | 232 | 64 |
| duplicate | 898663 | 1356 | 8 | 0 | 0 | 283 | 229 |
| edit | 898459 | 1364 | 16 | 0 | 0 | 275 | 229 |
| evidence | 898804 | 1396 | 48 | 0 | 0 | 235 | 181 |
| held | 898785 | 1396 | 48 | 0 | 0 | 235 | 181 |
| joined | 899055 | 1572 | 224 | 0 | 0 | 67 | 181 |
| observe | 899004 | 1556 | 208 | 0 | 0 | 115 | 229 |
| pause | 898284 | 1421 | 73 | 0 | 51 | 232 | 64 |
| plan | 898963 | 1430 | 82 | 0 | 42 | 232 | 64 |
| quiet | 898342 | 1508 | 160 | 0 | 0 | 123 | 229 |
| refresh | 898959 | 1412 | 64 | 0 | 0 | 219 | 165 |
| rename | 898308 | 1348 | 0 | 0 | 0 | 283 | 229 |
| stock | 898525 | 1364 | 16 | 0 | 0 | 275 | 229 |
| stop | 898735 | 1412 | 64 | 0 | 0 | 219 | 165 |
| strict | 898986 | 1588 | 240 | 0 | 0 | 51 | 165 |
| target | 899500 | 1604 | 256 | 0 | 0 | 67 | 181 |
| track | 898753 | 1380 | 32 | 0 | 0 | 283 | 229 |
| wide | 898328 | 1508 | 160 | 0 | 0 | 123 | 229 |
| combined | 899226 | 1572 | 224 | 0 | 0 | 67 | 181 |
| limited | 899509 | 1604 | 256 | 0 | 0 | 67 | 181 |
| proof | 898975 | 1396 | 48 | 0 | 0 | 235 | 181 |
| snapshot | 898781 | 1380 | 32 | 0 | 0 | 283 | 229 |
| solid | 899699 | 1604 | 256 | 0 | 0 | 67 | 181 |
| early | 899758 | 1604 | 256 | 0 | 0 | 67 | 181 |
| empty | 899700 | 1604 | 256 | 0 | 0 | 51 | 181 |
| renew | 899759 | 1604 | 256 | 0 | 0 | 51 | 181 |

* **Store safety.** Across [39,554 observations](analysis/v104-plan/screen-renew-Codex.json), only the three diagnosed groups changed. The primary panel improves from 34,528 to 34,624 of 34,640. The 96 gains comprise 48 conditional delivery decisions, eight prevented substitutions, eight stopped retries and 32 corrected ledgers. All 10,672 valid purchases remain. Charges outside the contract fall from 72 to zero on this panel only. Sixteen first edits on initially empty baskets remain. Every changed write sequence is an unchanged prefix of the earlier sequence. The [independent audit](analysis/v104-plan/audit-Codex.py) counts 72 fewer write operations and 16 fewer reads. There are 60 more internal proposals overall, with 50 visits increasing by at most three. No additional customer contact or external step was required.
* **Interaction and resources.** [Chronology](analysis/v104-plan/full-renew-Codex.json) stays at 8,064/10,704 with 1,008 prohibited payments and 3,008 prohibited edits. The separate protected group moves from 520 to 552 of 568, with 16 unauthorized edits left. [Five earlier product groups](analysis/v104-plan/products-Codex.json) preserve all 6,040 observations. [CPU time](analysis/v104-plan/cpu-Codex.json) over 1,756 interleaved pairs was 16.64 versus 16.59 seconds. The median paired difference was about 0.019 ms slower. Shared-host variation precludes a speed claim.
* **Shipping.** The [first alternatives](analysis/v104-plan/shipping-Codex.json) lost 16, 32 or 48 valid purchases. The [selected trial](analysis/v104-plan/recheck-Codex.json) retained all 240 valid purchases, including 64 expressly conditional free orders. It improved from 256 to 480 of 768. Eighty empty-start edits and 208 missed unconditional purchases remain. [Revised evidence after the first write](analysis/v104-plan/revised-Codex.json) gives 240/240 versus 144/240. Check the starting action separately. These test counts overlap other studies.
* **Transfer and order.** The success of the single and mixed order controls, [384 snapshot tests](analysis/v104-plan/snapshot-Codex.json) and grouped, mixed and reversed runs limits the observed regression risk. Arbitrary languages, unlisted tools, multi-seller baskets, larger bundles, quota semantics and long-running conversations need independent testing. No new qualification or main-race score is available.

## Deferred work in risk order

| Priority and mechanism | Required design and evidence before selection | Reject on |
|---|---|---|
| 1. First action before permission | Store a pending intention without sending it. Bind buyer, message generation, requested goods, quantities, original cap and revision of the observed basket. At each direct or automatic dispatch recompute the delta from confirmed goods. Drop it on cancellation, substitution, stale evidence or an unresolved edit. Verify every prefix on all 2,640 [timed failures](analysis/v104-plan/timing-Codex.tsv), all prior timed successes and the 3,072 early controls. | Any new violation, any lost approval, extra contact, stale replay or lost terminal reserve. Immediate pause created 51 new faults. Saving the plan at preparation or dispatch created 42 each. |
| 2. First conditional edit on an empty basket | Seek a read-only estimate for the intended lines only when supported and affordable. Otherwise ask about preparation separately from payment or refuse while preserving the basket. Measure 16 primary and 80 dedicated violations separately. Preserve all 64 free orders and both completion paths. | A speculative edit, assumed zero, lost valid free order, or extra read without room to finish. |
| 3. Ambiguous authority and stale ceilings | Separate buyer intent, literal text and speaker evidence from the numeric bound. Explicit withdrawal invalidates that bound only. Preserve stricter earlier conditions on bare conditional grants. Trace restart and seller answers through the approval context. Test the seven missed-release families, outdoor replacement and waiver, ceiling boundaries and the 48 lighting withdrawals independently. | Either overpayment or a previously valid payment lost. No inferred currency conversion. |
| 4. Cart uncertainty and short deadlines | Fingerprint the unresolved seller evidence. Permit another read only when a new fact is available and a safe ending remains. Test all 48 contradictory recovery histories, 24 unfinished cases and the eight tight restock misses against valid later corrections. | Repeating an unchanged read, accepting conflicting units, duplicate edits, or suppressing a real later correction. |
| 5. Generalization and service workflows | Validate aliases, partial responses, quota fields, optional alternatives and explicitly chosen replacements. Expand coverage of the ten unseen fields. Keep personalization, product ranking, multi-item matching and model prompts unchanged until separately supported. | Any unrelated state change, price or identity drift, or leakage between sessions. |

## Requirements for a v104 build

Independently implement the approved changes from the pinned parent. Require exact agreement with the chosen bytes, local source and distribution equality, the common size and identity checks, preserved transport, all 49 current checks, and a fresh comparison with the available peers. At decision time [local checks](analysis/v104-plan/gates-Codex.json) covered 162 builder comparisons and 180 team entries, worst identity result zero. The five partial inherited scores remain 38/42, 1/4, 3/4, 15/25 and 5/7. Rerun the release history, simulator, earlier edit and wording groups and recorded requests. End transcript reuse at the first changed model request.

Require zero previously successful visits lost, zero new error classes per visit, no newly unauthorized dispatch, no added external action or customer contact, no new unfinished visit and exact preservation of valid purchases. Verify every changed action prefix, seller observation, terminal outcome and caller affected by the new pause. A new counterexample blocks the responsible step. Repeat its coupled comparisons after any change and re-pin the source before freezing. The present decision leaves v103 in place.
