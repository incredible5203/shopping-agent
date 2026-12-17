# Fork 2 v25 update plan and regression analysis

December 17, 2026 · [Frozen control](freeze-agent-v24-Codex-2026-12-17.md) · [Paired paid results](paid-eval-agent-v24-v18-Codex-2026-12-17.md) · [Failure analysis](analysis/v24-paid/basket-and-blocking-Codex-2026-12-17.md) · [Offline experiments](analysis/v25-plan/README.md)

**Decision.** Start v25 by correcting which customer instructions are mandatory and which item each instruction concerns. Make a blocked action explain what is missing. Restrict automatic handoff to the final step when no permitted action can change the decision. Keep broader stock scheduling, partial basket review and size interpretation in independent experiments. Promote them separately only if each adds verified recoveries without losing an existing one.

This is a plan. The experiments below ran on frozen v24 and disposable variants. No functional v25 was built or scored. The control is [agent_v24.py](agent_v24.py) from `6a11fb36f331e84de99233030eca5fe309006153`, SHA-256 `21f30e2bfe00ee56b644112d3dd88d03ec3267c2adc7ec1bf97122f6436fcd51`. Keep it immutable. Task identifiers in this document identify tests only.

## 1. What needs to improve

| Local paid measure | v18 | v24 | Implication |
|---|---:|---:|---|
| Fully credited episodes | 46/74 | 52/74 | Protect the 46 correct purchases and six correct declines in v24. |
| Ordinary singles / singles with checkout events (AE) | 27/30, 16/30 | 28/30, 20/30 | A checkout change is often recoverable. |
| Fully credited baskets | 3/14 | 4/14 | Retain both six-item successes that asked about the right product. |
| Credited basket positions | 52/72 | 41/72 | Three declined baskets account for ten of the eleven lost credits. |
| Positions on the 11 baskets both versions ordered | 42/56 | 41/56 | Where both had a judge label, the result was 38/52 to 41/52. Track missing labels separately. |
| Purchases above a revised cap / purchases of a reported sold-out listing | 2 / 2 | 0 / 0 | Both must remain zero. |

These recordings reuse 30 underlying requests at one shopper seed. A declined basket gets zero item credits. The earlier agent failed the full-order test on all three disputed baskets too. For two of them v18 either exceeded the revised cap or bought a listing reported sold out. A change that restores partial credit by permitting either failure is unacceptable.

The three cases have different causes. In four items an instruction lost its subject. In six items with checkout events (KE6), one unidentified stock refusal left all six lines suspect. In the other KE6 case, the agent failed to inspect useful candidates before checkout. A separate weakness persists even when both versions order. In eight six-item runs v24 spent 24 customer messages on 16 of 48 positions. Ten replies requested one question at a time. Keep preference coverage as a separate outcome.

## 2. Interventions tested before planning the build

### A. Removing the choice check creates an unsafe purchase

[Scripted transactions](analysis/v25-plan/choice-Codex.json) passed all 27 existing choice controls. Four of eleven new unmodified cases failed. Two additional trials deliberately removed the choice obligation.

| Operation | Measured behavior | Design consequence |
|---|---|---|
| Ask to see options and “await my selection” or “let me decide” | After an unrelated weather reply v24 bought in both cases. The canonical “wait for my choice” stayed locked. | Detect explicit selection independently of the broad disclosure rule. Require a definite selection or a valid delegation. |
| Receive a color preference, then require both display and a question | The earlier answer led to purchase without showing the alternatives. Reuse was valid in the plain preference control. | Record which evidence discharged which obligation. |
| Allow questions and require purchase approval with one contact left | v24 declined. Removing the spurious duty reduced the step reserve from three to two and allowed approval and purchase. | Normalize the duty before computing reserves. Preserve the final approval contact. |
| Permit questions but explicitly require the customer to choose the color | v24 correctly declined with one contact. Removing all choice duties let order approval alone authorize the purchase. | An invitation in one clause cannot cancel a binding instruction in another. |

The two footwear recordings and the four-item recording contained **128 proposed cart edits, 89 direct local holds reported as network failures, 38 same-batch skips and one interview deferral**. No edit reached the store. A proposal, a local hold and a dispatched edit need separate counts.

### B. Several plausible retry rules would interrupt successful purchases

[Shadow replay](analysis/v25-plan/retries-Codex.json) matched all 74 v24 model and store sequences, including 681 turns containing tools. One replay needed a second clock estimate. Exactly **18 of 46** successful purchases submitted the same checkout arguments more than once. Eight did so without intervening cart writes. Revised prices, increased budgets and withdrawn conditions can make the same cart valid. A separate successful AE case repeated three identical quantity edits. Neither tool arguments nor cart identity are sufficient.

| Successively narrower trigger on adjacent turns | Overlapping pairs | Episodes | Credited episodes touched |
|---|---:|---:|---:|
| Store step unchanged | 111 | 8 | 1 |
| Selected state also unchanged | 111 | 8 | 1 |
| Same observed local choice or checkout hold | 93 | 5 | 0 |
| Same ordered tools and arguments | 80 | 5 | 0 |
| Only cart or checkout tools | 79 | 5 | 0 |

In AE `t-4c419a2ae3` two unsuccessful swap attempts preceded further reads, changes and a successful purchase. A rule based on unchanged state alone would trigger there. These are counts of exposure on the original histories. Pairs overlap. They cannot be counted as calls saved or future successes.

[Forced handoff experiment](analysis/v25-plan/handoff-Codex.json) left the model loop at the first qualifying pair and invoked the existing ending logic. All five branches ended without a purchase and retained their failing grades.

| Case at handoff | Store steps left | Recorded later requests omitted | What the branch establishes |
|---|---:|---:|---|
| Footwear, AE | 34 | 36 | Early termination leaves substantial room unused. |
| Footwear, ordinary | 12 | 21 | A clarification or evidence read may still fit. |
| Four items | 111 | 39 | Restore the correct item scope first. |
| Size review, AE | 1 | 5 | No extra read plus a terminal action fits. |
| Unresolved stock, KE6 | 1 | 18 | No refresh plus a terminal action fits. |

All five omitted tails sum to 119 recorded requests and $0.063015445. Only **23 requests and $0.012051500** belong to the two final-step branches. Those amounts describe archived calls. The experiment recovered zero orders and generated no new charges. Earlier feedback will change later model inputs, so these amounts are unsuitable as predicted savings.

### C. Reading more suggestions can spend the last comparison on the wrong item

In [two variants of the same six-item group](analysis/v25-plan/basket-Codex.json), simply relaxing [review_opened](agent_v24.py#L13937) used both comparison slots for already named item 3. Restricting the read to unique, uncovered owners exposed a suitable slip-on for item 6 at KE6 step 158. The suggested jam for item 4 was single-serve in both variants. The large-serve jam found retrospectively was outside the suggestions. The first changed model inputs were request 20 in K6 and 21 in KE6. No saved reply was used beyond either boundary. This test establishes an information gain for one item and leaves full order recovery open.

## 3. Build order and boundaries

### 0 — Establish space and an unchanged control

The maximum allowed length is 899,999 bytes. Frozen v24 uses 899,965. The [size probe](analysis/v25-plan/space-Codex.json) removed 43 redundant local annotations and 794 redundant pairs of parentheses in a scratch copy. The combined result used **897,562 bytes**, leaving **2,437 bytes**. Nested executable code matched under CPython 3.12.15 after excluding source locations. The [scratch check results](analysis/v25-plan/space-checks-Codex.json) matched all 54 frozen summaries after normalizing source labels and elapsed time. All 49 current checks passed. The five historical diagnostics retained their baseline behavior.

Reproduce this cleanup separately. Freeze the comparison hash for functional trials only after checking unchanged store ledgers, prompts, resource traces and the independent suite. Measure actual net bytes after every change, including the combined build. A broader trial stripping 441 internal method signatures of simple annotations freed another 4,948 bytes but changed executable structure and introspection. Exclude it. If space runs out, split the release at a tested boundary or prove another behavior-preserving consolidation first. Never remove a purchase check or compress customer-facing instructions to make room.

### 1 — Resolve customer duties before reducing retries

**1a. Prove what the shopper required.** In [read_request](agent_v24.py#L3160), item merging and separation precede [read_limits](agent_v24.py#L2528). Use the resulting item identities and original customer clauses when interpreting [read_process](agent_v24.py#L2988), before reserving messages. Limit the change to choice-related duties. The global [reply rule](agent_v24.py#L2513) also feeds notices and approvals. Leave its other callers and the brief prompt alone.

| Duty | Evidence required to proceed | Failure handling |
|---|---|---|
| Pure invitation to ask for information | Original clause positively permits optional questions, the brief is compatible and no competing requirement applies | Leave the ordinary interview available. Remove only the artificial mandatory choice reservation. If the evidence is ambiguous, keep the obligation. |
| Show or tell the available options | Confirmed delivery of the relevant current alternatives | A generic preference answer cannot substitute for display. Do not invent a veto for a pure notice. |
| Ask for a preference or wait for a selection | Definite applicable answer or explicit permitted delegation, including a display first if required | Retain the block on silence, topic mismatch, conditional language, postponement, cancellation, stale options or failed delivery. |
| Obtain authorization to order | Existing approval flow for the current cart, quote and conditions | A product choice cannot authorize payment. An order-only “yes” cannot choose a product. |

Preserve mixed clauses, negation, later corrections, conditional steps and forbidden actions. The forbidden-action parser currently runs after reservation. Do not infer permission from its as-yet empty results. Keep the duty when original text and summary disagree on an obligation. Test unsupported and previously unseen paraphrases. If the intended treatment cannot be established, leave the protected path in place.

**1b. Restore the subject locally.** [offer_choices](agent_v24.py#L8135) can fall back to needing exactly one candidate for every item. Use an unambiguous original reference to bind the duty to one final item and property when the brief drops the noun. An unrelated item's two valid candidates must not block that disclosure. Retain the existing group rule for genuinely collective requests. Never choose the first matching category or guess between duplicated item names. Preserve genuinely global “before any edit” duties. Require every outstanding duty at purchase even if an independent line was editable.

[choice_due](agent_v24.py#L8125), `chosen` and `choice_sent` use step text. Audit all three together. Identical phrasing for two products must keep two distinct obligations. Replaying a duplicate for the same item must not consume another contact. Validate prior answers against the item, property, displayed alternatives and order, relevant terms and current evidence. A plain preference can transfer only where its meaning still holds. An ordinal selection cannot transfer across a reordered offer. Test invalidation after replacement, stock changes and withdrawal.

**Protect resources.** [msgs_free and tail](agent_v24.py#L2165) feed both interview capacity and the final action reserve. [interview](agent_v24.py#L8297) marks the attempt before delivery. Do not reset `asked` in a loop or synthesize success from `choice_sent`. Retain approval, notice and end contacts. Exercise zero, one, two and three contacts with and without a mandatory approval. Leave the interview order and limit intact. The [earlier question study](update-plan-agent-v24-followup-Codex-2026-12-17.md) lost 160 of 1,280 disclosures under a two-message cap.

### 2 — Explain local failures without altering dispatch

Start with an observation-only variant and compare all store calls. Then change the model-facing reply only for proven local holds.

- [act](agent_v24.py#L2368) can return `None` after rejecting an edit, refreshing a pending write, holding checkout or trying the store. Set a per-call reason at the deciding branch. Reset it on entry, avoid stale results across nested refreshes, and require evidence of no dispatch before labeling a hold as local. Distinguish missing display, missing answer, conflict with an existing selection and unresolved checkout evidence.
- Keep the `None` contract and existing `failed_edits` and `refused_at` behavior. [run_calls](agent_v24.py#L15461) must still skip later writes and endings after a failed edit in that batch, allow legal reads and answer every tool ID. A skipped sibling is never a second failed turn. Leave the checkout reason used by [cart repair](agent_v24.py#L15070) intact.
- [carry_out](agent_v24.py#L15750) should report the unmet condition and the specific next useful action when known. Preserve authentic network retries, consumed and unconsumed refreshes, real store refusals and pending-write reconciliation. Keep ordinary replies byte-identical.
- Supply a consistent [step reminder](agent_v24.py#L3485) while a proven hold is active. The model sees [listed schemas](agent_v24.py#L15163) while [execution](agent_v24.py#L15490) filters by `offered()`. Avoid removing a schema shared by purchase and refusal. Never advertise an unavailable repair or direct the model to retry a known blocked checkout unchanged.

### 3 — Limit repetition only after classifying the failure

Test the following transition rules in [turns](agent_v24.py#L15959), after the whole tool batch is answered. Keep the existing idle, deadline and spend limits.

| State | Next behavior | Reset or exclusion |
|---|---|---|
| First confirmed local hold | Explain the missing evidence, keep normal recovery available | No forced finish. One K6 case recovered from a veto at step 172 and ordered at 175. |
| Two consecutive identical local holds, useful recovery still possible | Route once to an existing targeted clarification, evidence read or checkout repair that fits the remaining reserves. Otherwise keep alternative actions available and mark the unchanged proposal as blocked. | Never dispatch the blocked proposal or keep issuing the same automatic repair. Do not treat an alternative proposal as another identical failure. |
| Same confirmed checkout hold twice, exactly one store step left, no legal recovery or outstanding action that can change the decision | Return from the model loop to [end_episode](agent_v24.py#L15928). Verify its final checks again. | No direct forced buy or forced decline. Test [finish and bare_finish](agent_v24.py#L14334), exception recovery and shared ending tools. |
| Any new evidence, possible dispatch or uncertain state | Forget the streak and re-evaluate current permissions | Include buffered observations, customer replies, changed quotes or ceilings, approval state, stock, replacement, cart revision and changing eligible tools. |

Use the same ordered tool names and normalized arguments, same specific cause and affected lines or duty, and unchanged relevant evidence and action eligibility. Insist on two distinct consecutive model turns containing only edits or checkout, with a matching direct hold on both. Exclude mixed reads, joined or cached calls, notation swaps, pending writes, transport errors, real refusals and any observed side action. A coarse error string or unchanged step number cannot prove stasis. Keep an episode-local record. The offline probe's stack inspection and state dumps belong only in the harness.

For early holds, first measure whether steps 1 and 2 already break the loop. Enable the bounded repair only for a remaining reproduced case. Never add a paid call solely to diagnose a repeated action. If no safe repair exists before the final step, retain the existing limits and record residual repetitions. Do not broaden automatic termination on that evidence alone.

## 4. Separate experiments for the remaining basket losses

| Experiment | Coupled failure to prevent | Narrow trial and stopping rule |
|---|---|---|
| Stock evidence after an anonymous refusal | [checkout_refused](agent_v24.py#L14595) can mark every line. [refresh_checkout](agent_v24.py#L14888) can retry the same detail after cart edits. A persistent positive catalogue flag cannot clear a confirmed refusal. | Log each read by refusal, item, quantity, evidence source and relevant cart revision. First prioritize a current cart, explicit restock, a source identifying the affected item or a proven replacement. Test suppressing only repeated low-information detail reads within an unchanged refusal state. Reopen on new information, quantity, revision or event. Never suppress the authoritative cart refresh. |
| Partial review of missing products | [whole_order](agent_v24.py#L13945) rejects incomplete candidate sets. [unheld_items](agent_v24.py#L12341) and [item_number](agent_v24.py#L3877) alone cannot prove ownership for overlapping categories or quantity splits. An extra [audit_call](agent_v24.py#L14064) can also invoke another model. | Keep partial names only as search leads. Try at most one comparison batch, at most one unread suggestion per uniquely uncovered item. Check [comparison capacity](agent_v24.py#L4444), [read and finish reserves](agent_v24.py#L5656), actual dispatch count, time, contacts and model allowance including any second review. Skip an unbounded fallback. Recompute full evidence with the current cart. Stop if review costs increase without a verified new complete order. |
| Different representations of the requested size | [review_requirement](agent_v24.py#L13024) feeds both review and [assignment checks](agent_v24.py#L14150). Loosening string comparisons globally can admit a genuinely incompatible product. | Compare the requested value only within fields with the same meaning and explicit equivalence. Contrast “Large (L)” and “L” with a second field listing only small, unavailable sizes, different variants and ambiguous units. Retain the veto on contrary or uncertain evidence. The archived alternative lacked best-option credit even if its size was accepted. |
| Secondary preference coverage | A basket may use all three contacts on a few items. Global reordering can displace an explicit choice, later correction or approval. | First audit who received each question and what changed. Test one optional duplicate only after proof of the same delivered and resolved question. Keep the existing order elsewhere. Preserve subsequent preferences and single-question requests. |

The stock case had 79 detail reads of the same six products after an anonymous refusal, then 20 model calls at the last step. The final-step rule addresses only the tail. In the [earlier 672-state comparison](analysis/v24-plan/recovery-frontier-Codex.json), skipping the cart read gained two orders, lost 111 and changed nine purchased IDs. A proven alternative and a tight step budget still lost six orders. A separate [independent approval test](freeze-agent-v24-Codex-2026-12-17.md) lost seven of 54 cases by skipping apparently unaffordable approvals. Keep the opportunity for the shopper to raise the limit.

No experiment may use a partial review as authority to buy, waive a requirement, treat a stale offer as current, change the listing-count solver or bypass [purchase_hold](agent_v24.py#L14182). Repeat all checks after repricing, substitutions and customer revisions.

## 5. Integration and release decision

Build each experiment against the same cleaned control. Preserve the frozen file as a second reference. Run both individual changes and their combination for each row below. Use the same scripted store, model responses for identical inputs, shopper state, seed, clock and resource limits. Save the first differing request, tool results, cart revisions, messages, approvals, charge and terminal action. Revert the smallest offending change and repeat the comparison if a combined result is worse.

| Interaction to cross | Required cases | Reject if |
|---|---|---|
| Duty interpretation × item binding | 1, 4 and 6 items, original and reordered positions, twins, merged quantities, missing subject, whole-basket instruction, two equally plausible owners | Wrong item asked, two duties collapsed, an unrelated item prevents a uniquely bound disclosure, or an ambiguous duty passes silently |
| Duty correction × contact reserve | 0–3 contacts, approval plus display, later preference, revised cap, cancellation, refusal, failed contact, late quote | Wrong display or approval reused, reserve consumed by an optional question, contact overspend, or correct refusal lost |
| Failure cause × repeated-action control | First veto, exact repeats, changed argument, same-batch siblings, mixed reads, cached response, quantity increase, replacement, real network failure, grouped fallback and refused edit | A retryable action is suppressed, a local hold is called a network error, or calls are answered twice or left open |
| Handoff × checkout recovery | One step through one beyond the legal repair boundary, stock plus reprice with renewed approval, changed conditions without edits, shared end schema, exception fallback | Recovery lost, stale cart bought, order duplicated, notice omitted or no terminal action |
| Missing-item reads × stock and quantity | Scarce detail budget, ambiguous ownership, missing proof, same and distinct listings, partial stock, order change during review | Valid item displaced, evidence used after invalidation, new overcharge or loss of the finish reserve |

**Required offline evidence before candidate selection**

1. Pass all 27 original choice cases and all 11 unmodified extension cases. Keep the two intentional removals as negative controls. Add independent wording, one-message and end-to-end parsing tests outside these fixtures. Recover the ordinary interview in both footwear paths, direct the four-item disclosure to the right product, and retain both successful six-item disclosures. Verify the actual delivered message and cart outcome separately.
2. On unchanged inputs preserve the 18 successful repeat-checkout histories, including all eight without edits, and the recovered swap. In scripted repeats require truthful first feedback, no duplicate automatic repair, no extra model turn after the second qualifying final-step hold and no early termination while the three early cases still have time to recover. Count attempted actions, local holds, batch skips, real dispatches, repeats, correct purchases and correct declines separately.
3. Rerun the [frozen independent suite](analysis/v24-freeze/README.md) with candidate and control hashes verified. Keep both 240-case basket representations, 768 vetoes, 90 scope cases, 24 shared cases, 32 permutations, 64 empty-cart cases, 54 quote cases and 781 cart-reader cases intact. Retain the 74,896 integer allocations, dispatch matrices, 21 paging cases and nine resource timelines. Preserve known language and sparse-shelf baselines. Rerun the 672 recovery states and the later-preference controls against explicitly staged files. Check which source each older runner actually loads.
4. Require the 49 current checks to pass, report all five historical diagnostics separately and compare the 176 archive summaries with their native mismatches identified. On changed model input **stop strict replay**. Mark the continuation unmeasured and use an independent scripted branch or a new authorized run. A matching prefix cannot establish a recovered order.
5. On unaffected deterministic cases require identical store actions, ordered IDs and quantities, charge, customer contacts, prompts, outcomes and model calls. Investigate any extra review or inference. On affected cases require at least one newly verified correct outcome for a proposed recovery feature, or fewer calls with equivalent correct behavior for an efficiency change. Report tail as well as mean cost and time. Reject any new safety failure, lost reproducible success, unexplained dispatch change or oversize source. Check the actual final bytes with the existing local build and originality checks.

**If a later paid comparison is requested**, pair frozen v24 and the candidate on the same 74 cases and report a separate held-out set with new wording and shopper seeds. Screen against 52/74 overall, 28/30 ordinary, 20/30 AE, 4/14 complete baskets and 41/72 credited positions. Require improvement in at least one basket measure before claiming a basket gain. Show four-item, K6 and KE6 cells separately, including lost pairs, missing labels, fallback data, revised limits and anonymous stock events. Investigate changed wins individually and repeat uncertain differences before promotion. Preserve the fork's $0.0489 per-episode guard, lower internal limits and pre-call checks. Include the estimated $0.0067 validator share per task in $2/30 and $5/90 projections. No paid run or Race 56 performance claim is part of this plan.
