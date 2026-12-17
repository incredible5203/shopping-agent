# fork_4 v2 update plan · 2026-12-17

**Proposed scope A–D.** Keep v1's working paths. Change how required permission is established, how a later customer instruction invalidates it and when a second recovery loop is provably unable to obtain it. Keep question order and width, search, product ranking, the spend cap and other checkout conditions unchanged. The proposal is ready for an implementation review. V1 remains the working agent.

[Planning procedure](AGENTS.md) · [Evidence and reproduction](analysis/v2-plan/README.md) · [Prior build](analysis/v1-build/README.md) · [Hero cause audit](analysis/v0-audit/README.md)

## 1. Baseline and priority

| Control | Bytes | SHA-256 |
| --- | ---: | --- |
| [Hero copy, v0](agent_v0.py) from `c510d5c21`, preserved at `4b4ade96f` | 900,852 | `050a07efbd371cf12b466de93fbcfadd13c89fd1fbf5a4a308c9fc3f69ae4e8f` |
| [v1 source](agent.py) at `63c0c26a2` and [distribution](dist/agent.py) at `e471ca0d2` | 898,354 | `1667a461cc897cc57cf0a4e6cfd0ada4babad95a765090eee09068a4d3105a75` |
| A+B+C, temporary `binding` | 899,230 | `110b2b38c9b9c0b3d6c85508d57ba588a5b68f562a2d22e3d52f0bb6b08cc62a` |
| A+B+C+D, temporary `bounded` | 899,904 | `fbdd6972308e9fce5052968364e24a44ef8c7c9043b55035ab1643795d90563f` |

**P0 covers the final purchase.** A wrong payment is irreversible within the tested protocol. A restrictive response reader can also turn a valid order into an unnecessary decline. V1's 60 original order episodes had no unsafe purchases. Separate wording and follow-up checks exposed both errors. The evidence supports a change to the permission record and its scope. It cannot establish the race frequency of this defect. The [public audit](analysis/v0-audit/README.md) found five direct permission requests and no clear cancellation in the visible replies across 549 purchases. The original requests were unavailable.

**P1 covers resources and information.** V1 spends more calls in recovery when evidence is unavailable. An early exit helps only if no lawful purchase path remains. Question quality has substantial potential race impact given Hero's 300 procedure failures in 720 released episodes. Changing question priority or width failed the preservation comparisons below. Continue that investigation independently. Preserve the existing work on eligible products, incomplete coverage, price optimization and warranted declines.

## 2. Compare before choosing

The following counts use actual shop transmissions. Each wording is counted once when all tested readers and step limits agree. The 16 original replies ran under four settings. Each challenge and transfer reply ran twice. The latter panels exclude four and two ambiguous replies respectively. Each seeded row checks the entire expected action sequence from an initialized state. These panels overlap in mechanism. Keep their denominators separate.

| Development panel | v1 | Selected A–D | What remains |
| --- | ---: | ---: | --- |
| Original USD replies | 9/16 | 16/16 | Legal purchases 4→8 of 8. Required blocks 5→8 of 8 |
| USD challenge | 14/32 | 25/32 | 8/15 legal purchases, 17/17 blocks |
| EUR transfer | 4/14 | 9/14 | 2/7 legal purchases, 7/7 blocks |
| Changed quote, inventory, clarification and reapproval | 17/20 | 19/20 | One scoped approval missed |
| Prior consent followed by another message or a replacement | 6/9 | 9/9 | Includes preservation after unrelated contact |
| Single mug, scope and amendments | 9/22 | 20/22 | Two valid permissions missed |
| Receipt changes and currency checks | 13/20 | 20/20 | Keep receipt edits separate from product edits |
| CAD bowl | 6/15 | 14/15 | One valid payment instruction missed |
| Everyday grants, unrelated follow-ups and reversals | 12/20 | 20/20 | The strict grammar lost 11 v1 successes here |
| Later independent audit, now a development set | 5/12 | 12/12 | First blind attempt 9/12, one regression and two unsafe payments |
| [Same intents in three new stores](analysis/v2-plan/invariance.json) | 12/21 | 21/21 | Parameter changes only. Retained all 12 approved purchases |

[Per-case results](analysis/v2-plan/recheck.json) show no lost v1 success and no unauthorized transmission **on these graded cases**. The selected trial still purchased on the ambiguous response “Okay.” Treat that behavior as unresolved. A blocked payment says nothing about whether a particular explanation or refusal was appropriate. These are development results. They include tests examined during iteration and give no blind estimate of qualification or race score.

**The late independent test changed the decision.** The [first proposed combination](analysis/v2-plan/audit-compact.json) passed 9/12 against [v1's 5/12](analysis/v2-plan/audit-v1.json), gaining five but losing one. Its permission rule recognized “buy it” but rejected “Go ahead and buy the mug.” It also transmitted a stale order when the shopper reduced their spending limit to 8 USD or changed the quantity to two. Reject that combination. In the [separate rechecks](analysis/v2-plan/recheck.json), matching the action object to the active product recovered the valid grant. Checking changes expressed as spending constraints and quantity instructions stopped both stale sends. Recombination retained the gains and met all 12 expectations. This rerun used known cases. Require a new independent test on the implemented hash.

**Why simpler fixes were rejected**

- [Widening the prefix](analysis/v2-plan/observations.json) recovered the original four missed orders but retained all three unsafe purchases. Combining it with a short veto list passed the original 16 while still buying on five of 17 prohibited USD challenge replies. A stricter whole-reply grammar improved total passes on some panels but rejected legal orders. It also lost the normal one-unit edit before reapproval.
- [The CAD transfer](analysis/v2-plan/followup.json) exposed a 6→8/15 improvement that concealed one lost success and three remaining unauthorized payments. [Additional controls](analysis/v2-plan/boundaries.json) exposed receipt edits mistaken for product changes and a refusal of a price previously quoted by the agent. Require the object and terms of the instruction to be identified. A list of learned customer sentences is unsuitable for production.
- [Suppressing every recovery](analysis/v2-plan/spend.json) reduced 459 calls to 405 but removed three of six viable recoveries. A [reprice from 9 to 8 USD](analysis/v2-plan/price-recovery.json) lost a legal checkout after fresh permission. Extending the narrower suppression to inert two-step caches saved 18 calls on the 60 orders. In combination the source became 900,414 bytes and depended on a second reconstruction of the gate prompt. Leave that branch out.
- [Question experiments](analysis/v2-plan/topic-contrasts.json) compare three catalogs and four possible target attributes each. Reordering broke three former successes while recovering three. Appending a fourth topic lifted the cooperative panel from 9 to 12 of 12, then fell to 0/12 when the shopper requested smaller groups. A tight tool limit gave F 9, G 7 and append 9. The three-topic sensitivity is a stress assumption. Retain F and its pacing, per-item targeting and message reserve.

## 3. Implementation sequence

### A. Create room without changing decisions

Use named aliases only for repeated, deferred type annotations. The [temporary transformer](analysis/v2-plan/proposals.py) checked for existing names and annotation consumers, expanded the aliases and recovered the original AST. The isolated file was 896,005 bytes, saving 2,349. This changes annotation spelling and introduces module names. Check runtime import, introspection, namespace collisions, evaluation of annotations and all action traces again in the built source. No prompt shortening, packing, formatting tricks, removal of fallback behavior or originality credit for this step. If equivalence fails, revert A and recalculate feasible scope.

### B. Bind the shopper's reply to the requested action

[The current reader](agent.py#L9767) accepts a leading affirmation and scans for exclusions. A matching quote constrains terms but cannot identify which proposition the shopper accepted. Once [due](agent.py#L9793) clears that permission, [check_duties](agent.py#L16370) may exit before another model review. Running a faithful and a permissive reader produced identical outcomes on the 16 original replies. Changing the review prompt alone cannot repair that earlier state transition.

- Keep [send eligibility](agent.py#L9727), delivery validation, the original question, the complete reply and the current [order key](agent.py#L9700) together. Distinguish acknowledgement, direct permission, refusal or withdrawal, changed terms and unresolved evidence. A plain answer is meaningful only in response to an eligible, unambiguous purchase question. Keep an existing clear purchase instruction even when it includes courtesy words. Resolve a named product or pronoun against the actual basket. Absence of a unique referent must never permit substitution. A later clause can narrow or withdraw it. An instruction to send a receipt or a price confirmation cannot grant purchase authority.
- Check SKU, options, quantity, payable including charges and currency on both sides. A reference to the quoted price needs a matching current quote. A newly specified price needs positive evidence. Mismatched, unparsed or conditional terms must remain unresolved until verified. A quantity word, currency symbol or secondary fee must never silently change scope. Leave general conditional acceptance and optional-service exclusions for separate trials.
- Do not let a generic completion row, model advice, a truncated message or a total notice supply permission. Preserve v1's behavior when approval was never required, including prohibited contact and optional preferences. Keep separate duties for notice, approval and ending.

### C. Recheck later instructions on every route

[The basket key](agent.py#L10131) can change on a merchant observation. The shopper can also revise a limit or withdraw authority while the basket stays byte-identical. An optional receipt answer previously left that authority alive. Changing the cart hash alone cannot detect this.

- Check every delivered shopper turn for an amendment to the active purchase, even after the permission duty closed. A definite cancellation stops further purchase attempts. A withdrawal denies the covered order. Read limits and requested quantities even if expressed as verbs or without field labels. A changed item, amount, budget or quantity suspends the old authorization, updates the actual request and requires a newly valid basket and fresh approval where applicable. Do not silently restore the old key or solicit permission again after a refusal. Retain the original evidence for audit.
- Resolve the **object** of the change. Receipt delivery, a different order and an unchanged inspection preserve valid permission. Never treat a generic “instead”, a historical price or unrelated merchandise as sufficient. A clause with both a receipt choice and a changed purchase must preserve the purchase amendment. Test both clause orders, pronouns, plural items, two-product carts, and renewed permission after a substitution.
- Keep the final [transmission check](agent.py#L2008) local and free of model calls. Exercise direct calls, gate edits, forced and bare finishes, replacement, recheckout, shared terminal modes and uncertain writes. Preserve the environment's actual action arguments, no duplicate mutation after ambiguous delivery, and legal completion or a recorded unresolved stop. The seeded checks establish suppression of stale sends. They do not prove full renegotiation after every revision.

### D. Skip only recovery with no remaining contact

Across the [18 no-proof orders](analysis/v2-plan/spend.json), requests rose from 126 on v0 to 201 on v1. General-loop requests went from 54 to 135 while gate requests fell from 30 to 24. Other purposes were unchanged. [Forced finishing](agent.py#L11703) returns a pending order, [end_episode](agent.py#L12162) restarts work, and [turns](agent.py#L12192) starts its idle counter over. The increase came from additional ordinary work.

At that one restart boundary, skip only the extra loop if contact is exhausted, a single explicit order permission is still due, there is no valid consent, the single-item basket is sound, no pending observations remain, a legal refusal exists and the shop has exactly the four distinct message, cart, buy and decline roles. Retain the first gate, final finish and all applicable closing duties. Never derive a no-fit conclusion from missing approval. If facts, obligations, or the end route are uncertain, leave recovery available. Do not read trace strings to control execution.

| Model requests across all settings | v1 | B+C with A | A–D |
| --- | ---: | ---: | ---: |
| 60 original orders | 459 | 459 | 459 |
| 18 no-proof orders, included above | 201 | 201 | 201 |
| 24 renamed-tool episodes | 174 | 174 | 168 |
| Original wording panel | 514 | 504 | 468 |
| USD challenge including observations | 627 | 637 | 556 |
| EUR transfer including observations | 312 | 336 | 252 |

D removes the extra calls introduced on two wording panels. It **does not resolve the 18 no-proof cases** where contact remains possible. Preserve direct constrained questions, retry after transient errors, edits, repricing, and all six legal recoveries. The [paired controls](analysis/v2-plan/rechecked-guards.json) measure model requests and simulated fees. Actual latency, token costs and provider behavior remain unverified.

## 4. Regression gates and rollback

| Area and possible harm | Required check on every candidate hash | Failure response |
| --- | --- | --- |
| A changes runtime or increases source size | Exact expanded AST, unchanged neutral actions and prompts, import and annotation checks. UTF-8 below 900,000 bytes first. The A–D trial has only 95 spare bytes. | Revert A on any behavioral difference. Drop D first for size, then recheck the B+C call increases. Hold if the essential protections cannot fit. |
| B loses a lawful order or accepts a different proposition | Retain every existing success by row, clear the original 8 approvals and block the 8 prohibited replies. Zero new or known unsafe payments in graded panels. Test new independently written approvals, false grants, mixed clauses and unsupported price units. | Isolate B. Remove the affected extension or repair the evidence rule. A failing safeguard holds the build. |
| C invalidates unrelated evidence or allows stale purchase | Preserve unchanged reads, receipts and other orders. Verify changed stock, SKU, quantity, options, charges, budget and currency before dispatch. Test single and multi-item correction, reapproval and refusal deadlines. | Revert C in isolation to diagnose. Do not release with a known stale-send path. |
| D displaces a legitimate recovery or a required end | Preserve the six viable recoveries, both nonpurchase controls, the stale and renewed price paths, all required messages, steps and terminal results. Compare per-case requests, bounded charges and elapsed time. | Restore the second loop. Do not merge a B+C call regression without resolving its impact. |
| Unchanged features weaken on a shared path | [Rerun all nine suites](analysis/v2-plan/preservation.py). Keep 60 completions, 18 original positive action sequences, 12 quantity repairs, 13 seeded paths, 23 order controls, 13 interviews and 34 components, 62 basket cases, 10 routes, 23 interactions, 43 independent checks and 24 renamed episodes. Compare question content, actual arguments, legal declines, coverage, best eligible choice and every lost success separately. | Bisect the latest interaction. Preserve the last passing version. Existing fixtures do not establish full search or ranking coverage. |
| Spending or timing safeguards weaken | No new dispatch beyond 48,855 microdollars. Keep 30 call purposes at six balances, 97,712 rounding checks, startup ownership, retry, cache and time controls. Preserve 18 ordinary completions. Two forced startup overcharges must stop without checkout and remain reported as unfinished. | Revert the implicated change. Never raise the cap or spend ending reserves to mask a regression. |

The revised trial still misses seven valid approvals in the USD challenge and five in the EUR transfer. Preserve their exact failures as open work. Treat the observed bounds as development floors. Require generalization to fresh customer wording and interfaces.

The [static trial scan](analysis/v2-plan/static.json) for the revised sources passed against 91 peer inputs with 77 distinct hashes. For the actual build repeat size, then [originality and provenance](../../AGENTS.md#rules), reachable-change, identity, security and full artifact checks. Re-run every control on committed-input output. Freeze input and grading before independent review. An inspected test is a regression control for subsequent attempts. Stop replay at the first changed model request. Record losses, divergent arguments and untested routes even when totals improve.

Apply D20 to inferred vetoes using graded real outputs. D34 and D43 require independent interface evidence with only permitted aggregate findings returned to the builder. Hero-compatible held-out coverage and the D37 real-output check remain unverified. Under D44 do not run the practice world. Real-output qualification at 0.55 and expected main-race gains remain open. No payment, freeze, submission or release is authorized by this plan.
