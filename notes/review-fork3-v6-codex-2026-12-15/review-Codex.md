# fork_3 v6 freeze review by Codex

15 December 2026 · [Candidate](../../forks/fork_3/agent_v6.py) · [Approved plan](../../forks/fork_3/update-plan-agent-v6-2026-12-15.md) · [Build record](../../forks/fork_3/build-log-agent-v6.md) · [Reproduction](reproduce-Codex.md)

**Recommendation — preserve freeze `e0be5a85a` and hold staging for a purchase-correctness decision.** I verified the frozen file byte for byte and reproduced the playback counts and evaluation totals. The approved purchase requirements remain open. With the frozen code a correctly parsed lower budget still permits an oversized multi-unit order, an approval for exactly 10 can authorize 15, and an unrelated item can be purchased alongside the two requested ones. A binding checkout-refusal test was omitted. The user waived two C3 synonym classifications. The additional findings below have different causes.

## 1. What changed and what reproduced

I rebuilt the file in a temporary directory from v5 using the [builder](../../forks/fork_3/analysis/v6-build/make_v6.py). The result matches the build, freeze-time source, [version record](../../forks/fork_3/agent_v6.json) and [archived gate](../../forks/fork_3/dist/gate-v6.json). It is 896,882 bytes, up 6,320. The strict limit permits adding 3,117 bytes. Seven functions changed, nine were added and 22 duplicate methods now share the same implementation. I did not rerun public-source similarity or the submission gate. [Identity checks and test output](out/checks.txt)

- The new receipt reader correctly handles the count and price ordering that broke v5. I reran the race 50–54 check. v5 refuses 1,542 of 40,805 additions with positive evidence. v6 accepts all 40,805. The 12,345 exact unique whole-cart maps, 1,307 repeated-ID writes and 32 partial removals reproduce.
- The [history harness](../../forks/fork_3/analysis/v6-build/race_check/receipt_race_check.py#L165) seeds each edit with the reconstructed prior. Its positive group allows a true flag or the requested IDs in a reply. Only 23,123 of those 40,805 responses show the requested counts. This check measures immediate interpretation. It cannot certify the cart after a chain of ambiguous edits.
- I regenerated the five groups of inputs for the 69 checks, including the actual purchase maps. All 69 pass, as do the earlier 42. The v4 suite reports 23/24. Its [old removal test](../../forks/fork_3/analysis/v4-build/guard_fixtures_v4.py#L198) claims the removed line is absent while returning it at one unit. Treating the write as refused is appropriate.
- The three saved evaluation readers reproduce exactly. JC3 correctly keeps the optional interview change out under its registered rule. Its weighted disclosure change is −6.40 on new seeds and −3.20 pooled, below the required +8. [JC3 results](../../forks/fork_3/analysis/v6-build/out/jc3_read_v6.out)

## 2. Purchase failures reproduced on frozen v6

These are controlled store and model responses with v5 controls. They establish reachable behavior. They do not measure race incidence.

### P1 · The final check misses invalid lines and totals after repair

[The plan](../../forks/fork_3/update-plan-agent-v6-2026-12-15.md#L56) requires the requested quantities, no unowned line and no firm contradiction. [Cairn.act](../../forks/fork_3/agent_v6.py#L5536) centrally invokes [buy_faults](../../forks/fork_3/agent_v6.py#L9036). That function delegates quantity checks to [count_fixes](../../forks/fork_3/agent_v6.py#L9167), which only identifies one line with one owner. It ignores an extra unowned line and multiple lines for the same owner. The loop skips owners it cannot resolve, checks a limited class of exclusions and property limits, and has no final check of the charged total.

| Store setup | v6 outcome |
|---|---|
| One red bowl and one blue cup, total 21 | Correct order at 21 |
| Same cart plus an unrelated spoon or second cup listing | Buys all three for 30 |
| Cup explicitly green, blue requested | Buys it even though `states_needs` fails |
| Two cups requested, one held, cap 25 | Repairs quantity, then buys for 32 |
| Same quantity request without cap | Correctly buys two when confirmed, stops when refused |

[Order and cart evidence](out/cart.txt#L19) separates the inherited wrong orders from the new repair outcome. In the 25-cap case v5 buys one cup short for 21. v6 fixes the count and creates a different violation. Recheck the entire request against the projected and confirmed basket after every repair. Treat an unowned line separately from an ambiguous assignment. Test both a store that rejects invalid orders and a store that accepts them.

### P1 · Checkout-refusal coverage is incomplete and the budget case fails

The [approved offline test](../../forks/fork_3/update-plan-agent-v6-2026-12-15.md#L241) requires stock, budget, price and dropped requirements, with actual orders checked. The [build log](../../forks/fork_3/build-log-agent-v6.md#L113) explicitly leaves the fixtures out. I used the unmodified [fork_2 I9 store](../../forks/fork_2/analysis/v21-instruments/fixture_store.py) with a thin tool adapter and a scripted, correct model interpretation of the new budget.

Two writes set one bowl at 10 and two cups at 11. The original cap is 40. Checkout refuses the 32 basket with a new cap of **31**. The agent records 31 and pays **32** on retry, in tests starting with either two or ten actions left. This happens on both versions. With one cup, a full receipt and a reduction from 40 to 20, v6 correctly declines the 21 basket. A bare success flag permits both overages. Fresh cart and offer evidence stops both. Exact ceilings of 21 and 32 permit the intended orders. [Cases and controls](out/cart-budget.txt#L25)

[The earlier budget guard](../../forks/fork_3/agent_v6.py#L1441) uses a receipt price only for one unit. Missing offer evidence exits before comparing the store total. A new ceiling must remain active across the retry, even when the agent needs a fresh read to establish the charge. Restore all four fixture groups, with affordable alternatives, no alternative, equality, multi-unit lines and late retries.

### P1 · A failed read can clear an unresolved write

After a store applies a change from one to two cups and returns an empty reply, the requested quantity is still one. With no view v6 safely declines. An accurate view leads to a repair and a correct purchase. An error on the read can instead classify the write as refused. A second vague read can remove the pending line. Both paths **buy two**. [Four matched read paths](out/cart-pending.txt#L5)

[Receipt handling](../../forks/fork_3/agent_v6.py#L8976) conflates failure of a subsequent read with refusal of the earlier write. [Pending reconciliation](../../forks/fork_3/agent_v6.py#L9019) treats an absent ID as zero in any later view. Require a successfully decoded complete snapshot before using absence as evidence. Keep unknown writes pending across errors and partial reads.

There is also a direct false acknowledgement. A rejected add with `success=false` plus the requested ID, a row-level error with quantity, or `applied=false` together with `in_stock=true` can all be counted as accepted. The store then sells only the bowl. A plain error and a blank reply both stop the purchase. [Conflicting flags](out/cart.txt#L29) exercise [the receipt decision](../../forks/fork_3/agent_v6.py#L1223). Prioritize write-specific failures over echoes and unrelated flags.

### P1 · Approval can survive a price change or be proved by the wrong reply

**Accurate gate control.** The customer authorizes exactly 10. Checkout is refused and returns the same product at 15. The next checkout sees 15 and pays it without another approval. Keeping the price at 10 succeeds appropriately. Both versions exhibit the price-change failure. The [signature](../../forks/fork_3/agent_v6.py#L1141) remains `B100*1`. [Price retry evidence](out/approval-retry.txt)

**Faulty model evidence.** With a gate that incorrectly reports a step complete, plain “No”, “I need more time” and a stock-only citation stop a purchase. A wrapped refusal, failed delivery or “Yes” to a gift bag after “No” to the order can still authorize it. Even separate, correctly indexed citations fail when combined. [Proof validation](../../forks/fork_3/agent_v6.py#L8358) pools citations and accepts a reply that escapes the deferral expression. With no proof at all, the recognized approval control stops but “Get my OK before checkout” and “Get a yes from me before you buy” both bypass [duty recognition](../../forks/fork_3/agent_v6.py#L1148). [End-to-end controls](out/approval.txt#L24)

Bind the authorization to its specific question, latest delivered decision, quantities and charge. Invalidate it on a material change to the terms. Require distinct evidence for distinct obligations. Test that reading stock leaves the approval intact and a later unrelated reply cannot release a refusal.

### P1 · The exclusion waiver covers only part of the checkout behavior

I tested all 157 pre-labelled listing and wording pairs with a single available listing, both from an empty cart and already held. [Results by label](out/approval-exclusions.txt)

| Excluded examples purchased, out of 52 | v5 | v6 |
|---|---:|---:|
| Start empty | 10 | 2 |
| Start held | 52 | 17 |

The two purchases from empty are the waived “full sleeve” synonyms. Of the 15 additional held failures, **five are explicitly rejected by the ordinary classifier**. Two lace-up listings, one 100% cotton and two cotton-spandex listings become undecided in [the final check](../../forks/fork_3/agent_v6.py#L9056). The other ten require better handling of unclear values. All 79 allowed held controls are bought. From empty, allowed purchases fall from 66 to 63. Keep the approved qualified-material controls such as PU leather. Judge the final purchased map in both initial states and report unresolved cases apart from classifier acceptance.

## 3. What the saved results show

| Measure | v5 | v6 | Paired v6 wins / losses |
|---|---:|---:|---:|
| One-item successes | 91/120 | 93/120 | 10 / 8 |
| Complete K2–K3 baskets | 12/22 | 13/22 | 3 / 2 |
| Complete K4–K5 baskets | 4/11 | 2/11 | 0 / 2 |
| **Combined** | **107/153** | **108/153** | **13 / 12** |
| Correct individual basket goals | 80/102 | 76/102 | — |

The combined result clears the registered floor of 102. Seven v6 singles and nine v5 singles were unjudged. The [paired recount](out/outcomes.txt) and [strict playback](out/playback.txt) give a more useful interpretation of the one-case gain. Every v5 recording reproduces on v6 (153/153). Every v6 recording reproduces on v5, including all 153 J5 episodes and 22 CE1 episodes. The comparison checks request bodies, store calls, orders, declines and verdicts. There is no observed decision change from the patch on those inputs. Separate model runs can produce different choices.

Both lost complete baskets are in K4. One selects a children's dress for a bookkeeper at an awards dinner despite the adult dress appearing in the same model input. The other selects a sweatshirt with conflicting size fields and no sleeve-length field in the review record. Both final reviews return `ok=true`. The dress also misses in K5, where the cola already fails. Charging both lost baskets to the dress would misdirect v7. [Decision traces](out/outcomes.txt#L17)

CE1 completes 8/22 baskets and 33/53 parts. The sole lower-budget event ends in a decline. Seven of nine stock events reorder the affected line, with the replica's stale stock evidence limiting interpretation. Rechecking prices against the owning task gives zero overages. No C0 block or approval duty occurs in the playback. The B3 result has no refusal opportunity and the reader explicitly skips B1. The J5 K4 episode at 0.051799 exceeds the ceiling by 0.002943, within its last estimate of 0.0188. Its actual last bill was 0.023433. One KE3 episode also exceeds the ceiling, by about 0.000721. Neither exceeds it by more than the last estimate.

## 4. The freeze checklist can pass incomplete evidence

[The plan](../../forks/fork_3/update-plan-agent-v6-2026-12-15.md#L297) calls for counts, exit status, outcome assertions and candidate, script and input hashes. [The actual checker](../../forks/fork_3/analysis/v6-build/freeze_check.py#L14) mainly tests text fragments and a shared candidate marker. In separate temporary copies it passes an empty C1 report, a CE1 result for an unrelated artifact, one playback entry where two are required, and a J5 report explicitly failing coverage with an error. [The CE1 reader](../../forks/fork_3/analysis/v6-build/ce1_read_v6.py#L50) prints B2 and B3 passes even on an empty directory. [Negative controls](out/checks.txt#L18)

The original reports exist and their measurements reproduced. The concern is what would survive an incomplete future run. Require a per-run manifest with exact jobs, hashes, exit status, coverage and structured outcomes. Record the C3 waiver explicitly. Validate store replay against the saved result, fail missing inputs and distinguish zero opportunity from a tested pass.

## 5. Decision before staging

Keep the planned [race 55 checks](../../forks/fork_3/analysis/race56/preregistration-race56-v6.md#L66). Add price-only approval changes, unverified readbacks, underfilled or extra lines, and retries after a multi-unit limit reduction to the review. Public records can support a count of exposures. They cannot rule out the reproduced failures when the relevant conditions are absent. Prioritize a separately versioned correction and regression checks before staging. See the [v7 draft review](../review-fork3-v7-plan-codex-2026-12-15/review-Codex.md) for the corresponding plan changes.
