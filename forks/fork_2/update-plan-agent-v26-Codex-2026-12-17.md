# Fork 2 v26 update plan

December 17, 2026 · [Standing planning rules](../../AGENTS.md#test-for-regressions-before-finalizing-every-update-plan-user-december-17-2026) · [Frozen control](agent_v25.py) · [Paid analysis](paid-eval-agent-v25-Codex-2026-12-17.md) · [Evidence and reproduction](analysis/v26-plan/README.md)

**Decision.** Investigate one missing item while the ordinary decision is still open. Keep both ways of declining a purchase intact. A model or the finish routine must never find that a request to decline was silently replaced with a purchase. The experiments below exposed this risk even after the existing checkout checks ran. No v26 agent has been built or submitted. The scope of this plan is an isolated comparison and a test of how to pass its evidence to an existing decision. Promotion requires separate evidence.

## What the next update must preserve

The frozen control at commit `6abaa515b` is 899,846 bytes, SHA-256 `3bcd9f4e0fd144fd3905eb4f9d7ab0b03c2ea121a1b11d8d34faf9422ff02df3`. Keep v24 as the stronger comparison on overall completion and v18 as the stronger item-coverage comparison. Their matched observations come from [the earlier run](paid-eval-agent-v24-v18-Codex-2026-12-17.md). The shopper, store and ordered tasks were fixed. Model output varied between runs. All new experiments here were offline.

| Measure | v18 | v24 | v25 |
|---|---:|---:|---:|
| Full task credit | 46/74 | 52/74 | 47/74 |
| Ordinary single / with checkout event | 27 / 16 | 28 / 20 | 26 / 18 |
| Complete baskets | 3/14 | 4/14 | 3/14 |
| Credited basket positions | 52/72 | 41/72 | 29/72 |
| Over-budget orders / sold-out purchases | 2 / 2 | 0 / 0 | 0 / 0 |
| Calls / agent cost | 1,275 / $1.20535 | 1,379 / $1.21405 | 1,504 / $1.30069 |

Three extra declines explain 13 lost item credits, with one gain elsewhere. Five of six lost full-credit tasks also failed when v24 received the v25 replies on identical requests. Reverting v25 cannot be assumed to recover them. Preserve v25's correct distinction between an internal hold and a network failure. Preserve its 47 recorded successes and the 52 successful v24 histories, including 15 and 18 successful repeat checkouts respectively. Those are two separate recording sets with overlapping tasks.

## 1. Recover evidence for a single missing basket item

### Why this comes first

In two declines the agent already knew in-stock, affordable listings for the one missing item. It lacked the detailed evidence used by `proven_candidates`. A further search and permission to buy a partial basket are both unnecessary in these examples. An isolated comparison supplied the missing evidence. The two paths reach decline through different callers, [finish](agent_v25.py#L14418) and [carry_out](agent_v25.py#L15816). Changing only one caller misses the other path.

| Recorded state before decline | Six items beginning `t-a38af7fbd2` | Four beginning `t-b47de9595e` |
|---|---:|---:|
| Items held | 5/6 | 3/4 |
| Contacts used | 3/3 | 3/3 |
| Steps remaining / read allowance | 91 / 43 | 9 / 2 |
| Permitted comparison width | 2 | 4 |
| Proven candidates before → after | 0 → 1 | 0 → 4 |
| Diagnostic result with normal order checks | 6/6 | 4/4 |
| Matched model requests | 24 | 29 |

The [six-decline study](analysis/v26-plan/baskets-Codex.json) reconstructed 222 model requests and 701 earlier store operations. In these two cases one comparison, one cart addition and checkout replaced a decline. No extra inference or shopper contact was needed. Four other declines stayed unchanged. Deliberately sending the incomplete carts to the replica gave 5/6, 3/4 and 3/4 item coverage and zero complete orders. Never relax assignment, quantity or completeness checks to obtain item credit.

### Reject an automatic purchase at the point of refusal

The [first trial](analysis/v26-plan/selection-Codex.json) preserved all earlier credited histories and changed only two v25 declines. However, the [fault injections](analysis/v26-plan/guards-Codex.json) showed a late cancellation still allowed one edit on each branch. Checkout stopped, but the cart had already changed.

A [recheck after the read](analysis/v26-plan/recheck-Codex.json) prevented both edits and kept both positive outcomes. The [expanded trial](analysis/v26-plan/guards-recheck-Codex.json) covered 32 states per basket. It blocked direct stop and approval language, yet still purchased in four deliberately inconsistent states. Each of two paraphrases was present in the raw instruction and absent from the model's process summary. One prohibited ordering. The other reserved a review for the customer. An empty process list cannot establish permission. A final checkout veto can also occur after an edit. These failures rule out both versions of the automatic purchase path.

### Selected experiment before an ordinary decision

The [timing experiment](analysis/v26-plan/earlier-Codex.json) compared six triggers across 28 recorded baskets. It stops before the next model reply. The trigger is checked only when the ordinary loop has already admitted a call under its budget checks. No extra inference was requested.

| Trigger among eligible baskets | v24 reads | v25 reads | Newly proven additions | Previously credited histories touched |
|---|---:|---:|---:|---:|
| First opportunity | 3 | 3 | 2 | 1 |
| Second consecutive opportunity with the same cart and gap | 2 | 1 | 0 | 1 |
| Third consecutive opportunity | 0 | 0 | 0 | 0 |
| Existing soft spend threshold reached | 0 | 2 | 2 | 0 |
| Remaining read allowance at most the ending reserve plus two | 0 | 1 | 1 | 0 |
| Either resource condition | 0 | 2 | 2 | 0 |

**Use the existing soft spend threshold alone for the first isolated build trial.** It produced the same two opportunities as the combined resource condition with fewer ways to intervene. It must not encourage spending to reach a threshold. The condition is `cost >= limits.spend_soft` (about $0.03420 on these bytes). Two already-failed v24 basket histories diverged from v25 before a complete comparison was possible. All seven credited basket histories matched under the selected trigger. This is a feasibility observation from one seed.

The six-item case had matched 23 requests and 93 shop actions at the intervention, with $0.035030215 spent. The four-item case had matched 28 requests and 116 actions, with $0.034945590 spent. Both produced a proven addition with one read, without changing the cart, customer contact count or inference spend. In each, a hypothetical 98-byte note passed the existing pre-call cost check. Estimated call cost increased by approximately $0.000006 and $0.000012 respectively. These are estimates. No note was sent and neither continuation was scored.

1. **Isolate the read.** Restrict the trial to a multi-item basket with one unit per item, a confirmed cart containing all but one distinct item, no available proven replacement for the missing item, and no outstanding customer, refusal, stock, price, write or quote state. Require a supported comparison tool, no buffered dispatch and enough steps and wall time for the read, normal cart verification and a safe ending. Ambiguity means no new action.
2. **Choose without hidden information.** Take only IDs previously observed in the correct category with positive known price, an explicit item cap and current positive stock. Exclude held, opened and fully inspected listings. Respect the learned schema and comparison width, cap at four, require at least two, and try once per episode. Preserve the observed ordering. Never select by the later purchase, judge label, task identifier or archive position.
3. **Keep the result advisory.** Inspect the prospective evidence in isolation. Keep new lines out of the automatic finish candidate pool until an ordinary decision selects them. In particular, `open_rows` mutates the catalogue. The timing probe stops at that read and is not an implementation of isolation. In the build, verify the state before and after each read, including the cart revision, prices, stock, customer replies, remaining steps and budget. A changed condition or a failed read returns control to the existing policy without a repeat. Do not copy stale evidence back.
4. **Use only the already scheduled decision.** A compact fact about the observed candidate can accompany an ordinary model request. Never instruct the model to buy. Recompute the prompt cost, prefix reuse, tool list, resource reserve and deadline with the actual new message. Keep the ordinary path if it no longer fits. Do not start a new model turn to justify a comparison. Never supplement a pending decline, a refusal from the customer or a depleted finish path with an automatic purchase.
5. **Keep authority and execution separate.** A new line needs a fresh affirmative ordinary action and consistent customer instructions. Do not infer consent from unspent steps, a complete cart, a missing process entry, a preference reply or a store accepting an action. Cross-check prohibitions and review duties against the whole request and latest conversation. Preserve any explicit approval, choice or display requirement and its contact reserve. If material wording cannot be resolved, leave the original decision in force. Recompute cart coverage, quantities, buyer limits, repricing, stock and approval through the existing gates after every mutation. No automatic replacement of a held item.

## 2. Changes excluded from the build

| Intervention | Observed benefit | Reason to exclude it and evidence needed to reopen |
|---|---|---|
| Treat a timing suffix in a model summary as an optional invitation | Both footwear prefixes reached three contacts and one edit | The [permissive trial](analysis/v26-plan/invitation-Codex.json) exposed 14 purchases on restricted controls. The constrained version passed 36/36 exploratory cases but permitted writes in 7/10 [independent restrictions](analysis/v26-plan/challenge-Codex.json). Five untimed omissions also affect v25. Require independent evidence for the customer's intent, preserved approval and safe refusal on unseen paraphrases. |
| Match shortened product names by overlap or a qualified suffix | A six-item disclosure reached the intended pack-type question | First overlap made 14 unwarranted contacts. The [qualified trial](analysis/v26-plan/owner-Codex.json) passed 19/19, then misdirected 7/8 independent displays because a comma cut off the qualifier. Resolve the whole clause, including qualifiers, conflicts, exclusions and repeated scopes. A unique owner and the requested property must both be established before contact. |
| Rename an unknown property to the nearest supported one | Twelve cola options became eligible | The [field experiment](analysis/v26-plan/baskets-Codex.json) asked about colour, learned nothing relevant, cleared the duty and ended at 3/4. The 4/4 result needed an injected property hint. Require independent shelf evidence, a correctly targeted question and a relevant reply. No product-specific rule is justified. |
| Cut off repeated attempts globally or relax purchase holds | Fewer attempts could lower cost | The [replay](analysis/v26-plan/replay-Codex.json) includes successful repeated checkouts. Preserve the ability to recover after revised terms, including recoveries with no cart edit. Keep internal holds, failed dispatches and real network retries distinct. |

The [combined choice trial](analysis/v26-plan/matrix-Codex.json) retained all 67 duty and 56 local-hold results and all previously credited histories. Its changed requests were two footwear requests at call three and one six-item request at call four. Both new failure classes survived integration. The independent controls overrule the favorable aggregate result.

## 3. Size, shared code and integration order

The frozen file leaves only 153 bytes below the largest valid length of 899,999 bytes. The [cleanup control](analysis/v26-plan/matrix-Codex.py) used a property to retrieve the current trace append method at 253 sites. A cached bound method kept writing to the old list after replacement. The standalone exception decorator and unbound basket adapter retain direct access. The inverse transformation restores every original byte. All 1,255 prior signatures were preserved. The control saved 2,210 bytes and matched v25 on all 148 histories, including the same stopping points where v25 itself diverged from v24. This is a space experiment only.

| Stage | Bytes | Decision |
|---|---:|---|
| Frozen v25 | 899,846 | Keep unchanged |
| Shared logging control | 897,636 | Test independently before adding behavior |
| Both choice changes after cleanup | 899,735 | Reject on new failures |
| Automatic completion without cleanup | 902,125 | Oversize |
| Automatic completion after cleanup | 899,915 | Reject on late cancellation |
| Automatic completion with recheck | 899,980 | Reject on authority failures |
| Comparison method without automatic completion | 899,690 | Measurement only. The timing hook, isolation and evidence handoff still require space. |

The last row leaves 309 bytes. Do not assume integration fits. First remove any logic that served only the discarded automatic purchase experiment, then remeasure. Stage further cleanup separately if needed. No signature stripping, packed source, hidden fallbacks, reduced safety checks or bulk renaming. Roll back each space change that changes a trace, breaks an adapter or prevents meaningful review. A release must have a substantive reachable behavior change and pass the fork checks independently of any formatting savings.

## 4. Acceptance and rollback

| Risk | Required test and decision |
|---|---|
| Existing success displaced by a read | Compare frozen, cleanup, read-only and integrated arms on identical histories. Zero unexplained lost successes. A changed model request is unmeasured beyond that point. Capture the first differing request and verify a new continuation separately. |
| Cart or checkout changes without authority | Challenge both refusal callers, separate and shared ending tools, cancellation before and during the read, hidden or omitted process terms, changes to the chosen item, unanswered approvals, delegated preferences and a deferred review. No new cart write or purchase on a prohibited branch. Remove the handoff if any fail. |
| Missing-item evidence leaks across revisions | Test wrong subjects, twins, unavailable items, changed caps, repricing, shared IDs and quantities, recent checkout failures, pending writes, retries, incomplete observations and late vetoes. No additional unproved line, charge above a limit, duplicate order or sold-out repurchase. Disable the read if stale facts can reach finish. |
| Resource or communication regression | At most one extra store comparison, no extra model turn or customer contact for the feature, no repeated read on failure. Validate the final prompt and cached prefix, actual price, tail latency, failed calls, shared tool arguments, exactly one legal terminal action and a correct decline when no recovery exists. |
| Apparent gain from a weak test | Keep the adverse variants, including incomplete purchase, wrong subject, stale trace target and missing authority. Include independent language, unseen shopper seeds and reordered baskets with different prices and stock. Keep tuning cases distinct from acceptance cases. |

The [first verification](analysis/v26-plan/verification-Codex.json) and [second verification](analysis/v26-plan/verification-recheck-Codex.json) passed 49 current checks, preserved all five historical diagnostic results and matched the independent suite apart from source identity and machine-dependent measurements. This includes 672 recovery states, 21 paging cases and nine resource scenarios. The [first](analysis/v26-plan/team-Codex.txt) and [second](analysis/v26-plan/team-recheck-Codex.txt) comparisons found no new normalized function or long paragraph shared with 44 other sources after accounting for 353 public sources. Those checks apply to the two rejected experiments only. Repeat them on the actual build, along with the transport controls, the 67 duty cases, 56 local holds, 36 invitation cases, 19 ownership cases and all newly discovered counterexamples. Keep known baseline defects visible. A new failure or a hidden historical failure blocks the affected change.

**Before promotion**, require a separately authorized paid comparison with contemporaneous controls, the same 74 assignments and a distinct held-out set. Report every changed win and loss, missing label, fallback, partial basket, refusal and discretionary intervention. Repeat uncertain differences before attributing them to the code. Require at least 52/74 overall, 28/30 ordinary, 20/30 with events, 4/14 complete baskets and 41/72 basket positions, plus improvement in at least one basket measure. Report the gap to v18's 52/72 separately. Do not trade safety or a reproducible win for a higher total. Preserve the agent's exact per-episode ceiling (about $0.0489), its stricter internal limits and pre-call checks. Include $0.0067 per task for validator cost in projections against $2/30 and $5/90. Neither an offline branch nor a simulated score establishes main-race performance.

The [standing planning instructions](../../AGENTS.md#test-for-regressions-before-finalizing-every-update-plan-user-december-17-2026) apply to future plans. Record the controls, hazards, negative trials, independent tests, excluded options, unresolved evidence and rollback conditions before selecting any change.
