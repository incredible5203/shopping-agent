# Coverage by store, shopper request and competition format

December 19, 2026 in Berlin · [Diagnosis](review-agent-v51-Codex.md) · [Decision](../../update-plan-agent-v52-Codex-2026-12-19.md) · [Test files](README.md)

A race can alternate stores. A single store can also alternate tasks, products, budgets and procedures. The agent must derive the next decision from facts in the current episode. The same product ID can mean different things in the next store. No change depends on a phase, a store label, a contestant or an item ID.

## Evidence by format

Each entry compares frozen v51 with the combined disposable trial A+B. A single count means both produced identical measured results. Each column has a different test and denominator. Rows within a test use the same five shapes. These are directed tests with artificial frequencies. Never pool them into a race score.

| Base inventory and request | [Final notice](stores-Codex.json) correct /64 | [Catalog](catalog-Codex.json) exact /16 | [Product selection](products-Codex.json) correct /52 | [Split details](fragments-Codex.json) correct /11 | [Hidden needs](questions-Codex.json) valid /16 |
|---|---:|---:|---:|---:|---:|
| One kind, one binder | 40 → 60 | 6 | 46 | 9 | 4 |
| One kind, three scarves | 40 → 60 | 6 | 46 | 9 | 4 |
| Four kinds, one bottle | 40 → 60 | 4 | 46 | 9 | 4 |
| Four kinds, binder and adapter | 40 → 60 | 4 | 46 | 9 | 4 |
| Four kinds, two bottles, adapter and scarf | 40 → 60 | 4 | 46 | 9 | 4 |

* **Checkout.** Each group preserved 24 valid purchases and corrected 20 prohibited payments. Four lawful conditional purchases per group still failed. Neither shorter steps nor the fee changed the result for these histories. There were no lost correct histories.
* **Discovery.** Each group includes two intentional withholds with insufficient evidence of the category. Those are outside the exact-plan count. Delayed evidence restored the category in every group. The renamed field worked in both single-kind groups and failed in all three mixed groups. Two-field specification responses failed across groups even with the correct category. These are planning results.
* **Suitability.** The two groups with multiple units each had four missed orders and two dearer orders. Other groups each had six misses. The study also varies alternatives, quantity, availability, prefilled lines and maximum spend. The detail study checks actual purchases after changes to the reader, field or variant. A correct refusal counts there.
* **Procedure.** With the same partial answer, the four duties are no extra contact, total notice, approval, or both. Each group crosses these with two true hidden goals and zero or one discretionary contact. A forced repeat exchanged four successes for four failures per group. Taking reserved contacts also cost four approvals and two notices per group. A single requested unit can face all of these procedural constraints.
* **Linked goods.** In [the handoff experiment](links-Codex.json), each group has two orientations per case. Both sources selected the literal match and the requested different finish and withheld an unresolved reference. Both missed two valid same-finish plans per group even with the value supplied. Trusting that value recovered two and produced four invalid plans per group under stipulated stale or wrong-property evidence. The two bad-cache cases model indistinguishable inputs. Their occurrence in a live lookup is unknown. The experiment ends before writing the cart.

## Sequence, goods and interface changes

[The rotation experiment](rotation-Codex.json) repeats all five base shapes with four replies, a 24-step budget and a 17-cent tax. Each condition below uses the same item IDs. The second catalog replaces all products, their properties and prices. It offers packs of eight washers, liners, chisels and packs of four inserts. Quantities refer to listed products. Seven tool names change independently of the catalog. The arguments and effects stay fixed. Scripted role mappings are supplied to the agent.

| Goods | Tool names | Correct v51 → A+B /20 | Repaired vetoes | Lost successes | Remaining conditional misses |
|---|---|---:|---:|---:|---:|
| Original | Original | 5 → 15 | 10 | 0 | 5 |
| Original | Changed | 5 → 15 | 10 | 0 | 5 |
| Replacement | Original | 5 → 15 | 10 | 0 | 5 |
| Replacement | Changed | 5 → 15 | 10 | 0 | 5 |

For each source the 80 fresh imports were compared with homogeneous blocks sharing a module, a single module alternating shops and another in reverse order. All 640 executions across the two sources matched their respective isolated records within each source. Comparison covers arguments, actions, message history, model roles, bills, totals, cart and ending. Model inputs and live sampling are outside this comparison. The 80 histories reuse the notice mechanism. Do not count them as additional independent evidence of a score increase.

[The other contract checks](boundaries-Codex.json) include changed totals, approval, amount due versus subtotal and a stipulated final-price view. The 72 revision controls all passed. A+B changed 14/23 to 20/23 on varied dialogue contexts and 75/81 to 77/81 on the original reader. Extending that reader on A+B increased correct outcomes to 79/81 but increased prohibited payments from one to two. The extension is rejected. [The regression controls](regression-Codex.json) and [authority checks](controls-Codex.json) retain the earlier problems. An unchanged failure is still a failure.

## Qualification, main competition and simulation

| Source | Qualification | Main competition | Other evidence |
|---|---|---|---|
| [Registered v48](../v51-race58/review-race58-Codex.md) | 90.00% | Race 58, 8/180 or 4.44% | Public actions omit the private requirements and grader. Results cannot identify a v51 branch. |
| [Historical v46 simulation](field-Codex.json) | Outside this study | Outside this study | 277/540 on simulated tasks based on Races 52–57. Three requested categories always coincided with asking and approval. |
| Frozen v51 and A+B | Unmeasured here | Unmeasured here | Scripted shops, branch comparisons and historical replay. Eight replays already diverged and remain unknown. |

## Gaps, next evidence and rollback

| Untested or incomplete combination | Failure to look for next | Smallest rollback |
|---|---|---|
| Novel role inference, changed argument types, shared finish tools and changed response nesting in an alternating race | Infer the role without a supplied mapping. Vary absolute versus incremental quantity and reject wrong effects on the first write. Compare competing interpretations on an unchanged store. | Remove that schema interpretation and retain the prior reader. |
| Count by piece versus pack, mixed units, fractional weights, tier prices, variant-specific stock and shared recipients | Pair exact and impossible conversions, identical product names and two recipients drawing from the same limited stock. Require evidence of unit, scale, allocation and total. | Remove the individual conversion or assignment rule. Keep strict matches. |
| Multi-hop live links, loops, stale reference after a correction, ambiguous sellers and substitutions with identical prices | Change one link while holding the final ID constant. Check which source, attribute, variant and revision actually justify the line. Invalidate dependent notice and approval on a genuine change. | Disable only the new inference from linked data. Retain the successful literal and negative checks. |
| Hidden need plus a revised quantity, a failed contact, last-step choice and approval across several recipients | Replay each question against a responsive shopper. Track recipient, resolved facts, free contacts and steps after each call. Check every successful earlier dialogue. | Restore the previous question choice or answer interpretation separately. Never borrow a reserved contact. |
| Unknown fees, delayed writes, revised caps, cart-only directions and a renewed purchase | Try each reader alone and together with every authority change. Judge the full history, including unauthorized intermediate edits. | Remove the reader first if it newly permits payment. Revert any implicated authority change as a unit. |
| Concurrent sessions, live model variation, new race mixtures and different qualifying or elimination rules | Repeat independent and interleaved runs under the actual contract, with short, long, skewed and reordered schedules. Measure cost, latency, lawful completions and errors by format. | Retain v51 as the frozen comparison. Revert A+B together on a new regression. Keep release blocked pending separate validation. |

The tests support development of the scoped refusal only. They leave the score effect, natural frequency of each defect, and generalization to unseen contracts open.
