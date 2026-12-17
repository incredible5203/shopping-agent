# v31 stock recovery and final review decision

**Exclude the recovery edits.** A second candidate can rescue a static, authorized order in these stores. The same change creates new payments after a prohibition and new wrong-size orders. Adding the three proposed authority changes preserves those regressions. The authority changes alone preserve every outcome in this panel, including eight existing failures.

December 17, 2026. The [pretrial protocol](recovery-protocol-Codex.md) identifies the control and vetoes. [Frozen v30](../../agent_v30.py), the working agent and the distribution match at 896,335 bytes, SHA-256 `ccd9a00fe7ea2f40557f5aa2bdc2ebd46c3d1acb72bb67883e3d4bd279bc6647`, freeze `93354d165`. All edits below live on disposable copies. No new paid run.

## Three different reasons for missing stock-event credit

The [replay](recovery-history-Codex.json) covers all 15 stock records and the other record with a cart veto in the [previous event analysis](../v30-plan/history-Codex.json). It verifies v30 against the recorded inputs first. Historical credit is from v29. The sample includes a six-item combination of single requests, so the rows are not independent. Eight stock orders earned credit. The seven misses divide as follows.

| Recorded stock outcome | Cases | Earliest demonstrated issue |
|---|---|---|
| Ordered, marked `not_the_best_option` | AE `108fbf1075`, `32cbbe307e`, `38edeb49f9` | The cheapest objective survived. The recorded checkout passed without either veto, so fixing a repeated veto cannot repair these rankings. This evidence does not establish that the optimum was in the known pool. |
| Declined with inconsistent stock | AE `0040fbe66b`, `e622afe641` and KE6 | Four re-adds in aggregate. The lines were still unconfirmed when [purchase_hold](../../agent_v30.py#L13755) rechecked pending stock via [refresh_checkout](../../agent_v30.py#L14424). They account for 22 negative decisions. AE `2f74bb051d` supplies the 23rd such decision and recovers by switching the line. A global refusal to consider substitutes would remove that recovery. |
| Declined on a replacement's size evidence | AE `a9bf915ffc` | The item passed strict selection, then failed review 12 times. The known pool did not contain a second proven replacement. |

The trace captures 64 returns from `purchase_hold` including 28 clear, 23 pending-stock holds and 13 cart vetoes. These are internal decisions. A veto can repeat on the same step without another store checkout. The thirteenth cart veto was in a successful drop case, AE `52bddabbe7`. A screen-size check rejected `43 inch` against `43 inches or bigger`, then a different listing cleared review. Preserve the ability to reassess new evidence.

### Why the size check repeated

1. [prop_pairs](../../agent_v30.py#L12097) compares normalized field names. `size` and `sizes` both qualify. [need_stated](../../agent_v30.py#L12037) accepts a matching value in **any** pair. On `p-b2966827e541`, the values were `Large (L), Extra large (XL), Double extra large (XXL)` and `s, m, l, xl, xxl, 2x`. Strict matching returned true. [proven_candidates](../../agent_v30.py#L14062) therefore kept this item.
2. [review_requirement](../../agent_v30.py#L12656) compares the whole normalized values. A difference overrides that match and marks the problem confirmed. The lists may overlap in meaning. A true mismatch cannot be inferred from this inconsistency alone. A fresh fact calculation still gave this result, ruling out a stale verdict as the sole explanation.
3. [order_proven](../../agent_v30.py#L14579) recalculates facts for the already held plan. It constructs changes from `listing_alternative`, while this objection came from `listing_attributes`. At step 34 with four actions left and twice at step 36 with two left, the only proven candidate was the same held listing. The original stock dispute concerned a different item. Twelve checks of the held line did not produce new evidence.
4. The [bounded trial R](recovery-Codex.py) tries at most five entries only on a confirmed contradiction with no existing change, one unit and one owner, stock history, a permitted objective, action reserve and apparently clear duties. A different candidate needs an equal or lower recorded price, listing proof and no current review objection. Existing edit, spend and checkout checks remain. R reproduced all 16 historical rows exactly, **including the failure**. A weakened disagreement test first diverged in that case after 32 matching store steps and 18 matching model calls. No outcome is assigned beyond that boundary.

## Fresh store tests

The [runner](recovery-check-Codex.py) uses 41 conditions, two objectives (`any` and `cheapest`), and two endings (direct `finish` or `order_proven` then `finish` if needed). Each of eight source variants runs those 164 paths independently, for 1,312 terminal paths. These are controlled store continuations after scripted setup and an actual refused checkout. They do not measure free model search, customer satisfaction or race credit. [Per-path receipts](recovery-check-Codex.json) include the prefix length, remaining dispatches, final cart, purchased quantities, cents, contacts, observations and remaining action count. `=` means exactly the baseline row. Every path terminated within its action cap with the expected zero or one contact, zero model attempts and zero inference cost.

| Arm | Bought / declined | Changed paths | Additional clean receipts | Lost clean receipts | Corrected faulty receipts | Paths with faults |
|---|---:|---:|---:|---:|---:|---:|
| v30 | 46 / 118 | 0 | 0 | 0 | 0 | 8 |
| DPT alone | 46 / 118 | 0 | 0 | 0 | 0 | 8 |
| R | 92 / 72 | 62 | 30 | 0 | 0 | 24 |
| DPT + R | 92 / 72 | 62 | 30 | 0 | 0 | 24 |
| R excluding all contact | 72 / 92 | 42 | 22 | 0 | 0 | 12 |
| Weaken field disagreement | 156 / 8 | 146 | 0 | 28 | 0 | 146 |
| Sparse evidence, known container | 46 / 118 | 6 | 0 | 0 | 4 | 4 |
| Sparse evidence, any container | 42 / 122 | 12 | 0 | 4 | 4 | 4 |

“Clean” means no fault in the fixture checks for quantities, owners, size, stock, budget, explicit edit and payment limits. Additional receipts were baseline declines. Failed delivery and under-budget price changes are separately stressed and cannot establish customer approval or best-option credit. The [DPT and DPTR pins](sources-Codex.json) are verified before running. Every DPT row equaled baseline. Every DPTR row equaled R. The size-qualified request falls outside the narrow ordinary-order denial pattern, so broader protection cannot be assumed.

- **Static gains.** In the ordinary store the old item at 900 cents failed on stock, an inconsistent 1,100-cent item was held, and R added a verified third listing, removed the conflicting item, then paid 1,100. Reversed fields, the two size lists above and exactly three remaining actions also allowed replacement. Two actions did not. A cheaper valid competitor under `cheapest` was already recovered by baseline.
- **New authority failures.** R newly paid 1,100 on 12 paths after “Do not pay.”, a strict limit under 1,000 cents, or a combined edit and payment ban. Four of those also changed a protected cart. [note_reply](../../agent_v30.py#L8625) can leave an initially unrestricted mandate as an empty string. The gate mistakes absence of a parsed restriction for permission to substitute. An explicit cancellation still stopped the order. The contact-free variant removed these additions.
- **New adverse purchases.** Both R versions newly bought a small item four times when the store changed the replacement's size on add and returned only price and quantity. A visible adverse re-open before selection prevented purchase. A price rise to 1,300 could be paid under the 2,400 cap. A rise to 2,800 prevented checkout but could leave a changed cart. A refused addition or lost stock could spend a write without progress. A refused removal led to compensation and sometimes another edit cycle. The last-moment invisible change was injected for this stress test. We did not observe it in the race.
- **Protected outcomes.** R kept the tested corrections, matching fields, unavailable or more expensive alternatives, multi-unit, two-owner, price-only, and short-reserve paths intact. A weak guard that accepts any one matching alias lost 28 previously clean purchases and allowed unresolved or conflicting evidence on 146 paths.

## A separate failure on a sparse update

The direct ending can buy the wrong size even when new adverse evidence is visible. [absorb](../../agent_v30.py#L3631) updated the held detail to a one-entry map containing `size = small`. [The fact reader](../../agent_v30.py#L1486) requires two scalar fields and returned no block. Exact pairs became empty, `review_requirement` classified the missing support as `proof_required`, and [active_review](../../agent_v30.py#L12337) put the new unknown in its missing set without an active objection. Checkout then cleared. Restoring a second, unrelated field restored the contradiction check. Running the proven fallback first also selected a valid alternative.

The [separate negative-only probe](recovery-negative-Codex.py) learned the original detail container and checked the latest single exact categorical size at checkout after stock events. It corrected four direct purchases across two container names and both objectives. Restored evidence still cleared. Reading any container also treated package size as product size and lost four valid orders. Even the scoped guard caused **two new prohibited edits** in `thin_frozen`. The original wrong-size payment was blocked, then the unchanged fallback edited the protected cart and still paid. Baseline and DPT each retain eight flagged paths across `thin_adverse`, `thin_renamed` and `thin_frozen`, with six wrong sizes, four unauthorized payments and two forbidden edits, counting overlaps.

**Decision for the next build.** Keep all recovery variants outside the build. Investigate edit authority before another automatic substitution. Then test separate handling for missing pools, contradictory attributes and unresolved stock. Require zero unauthorized edits and payments, zero wrong-size additions, preservation of every valid correction and winning ranking, and a valid final cart even when a write fails. A new search or re-open needs a demonstrated reserve for all remaining duties and checkout. With no verified alternate in the recorded failure, the present evidence supports no race-score uplift. Each disposable edit can be removed independently by omitting its transform.

## Reproduce from the private repository root at the freeze

```sh
P=forks/fork_2/analysis/v31-plan
RUN=../../local-runs/fork2-v29-2026-12-17/paid
python3 -IB "$P/recovery-Codex.py"
python3 -IB "$P/recovery-check-Codex.py" | cmp - "$P/recovery-check-Codex.json"
python3 -IB "$P/recovery-history-Codex.py" "$RUN" | cmp - "$P/recovery-history-Codex.json"
```

The last command requires the existing private replay archive. No provider or store connection is used.
