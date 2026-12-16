# Fork 2 v22 preservation review · December 16, 2026

**Decision.** Hold the reviewed candidate. Its write receipts recover
valid orders and its cache checks eliminate demonstrated stale decisions.
It also permits one over-limit order, blocks an affordable read and
drops eligible alternatives in controlled comparisons. The
[confirmed revision](../../update-plan-agent-v22-cart-evidence-2026-12-16.md)
retains the recovery paths and requires repairs before release.
The agent, distribution file and paid records are unchanged by this audit.

The comparison uses paid `dd58245f9` (`14a07e57`) and implemented
`97b8f55bf` (`59cc4d26`). [Evidence rows 1–7](preservation-evidence-59cc4d26.jsonl#L1)
contain full digests, original checks, coverage and diagnostic results.
The controlled tests made no model calls. The earlier paid measurements
belong only to their original builds.

## 1. What the old checks actually protect

[The paired runner](audit_preservation.py) extracts the seven unmodified
files from Git and verifies the shared fixture. That avoids awarding
credit solely through the updated tests. Results were stable on two runs.

| Unmodified check | Paid source | Reviewed source |
|---|---:|---:|
| Basket search and bounds | 83/83 | 83/83 |
| Checkout, duties, approvals and budgets | 41/41 | 41/41 |
| Holdout | 7/7 | 7/7 |
| Refusal store | 10/10 | 10/10 |
| Checkout refresh | 30/30 | 29/30 |
| Spending revision and amount | 24/24 | 24/24 |
| Review reconciliation | 26/26 | 26/26 |
| **Total** | **221/221** | **220/221** |

The earlier refresh test required a second `cart_show`. Both versions
received the first refusal at 1,500, replaced the same line and ordered
one identical SKU at 1,600. The new write already returned the full
quote. This is a changed interaction with no lost dispatch. Keep the
original result visible and require both receipt and acknowledgement
paths in [the new fixture](../../checks/v22_refresh_correction.py).

The [build record](../../build-log-agent-v22-cart-evidence.md) adds
261/261 expanded controls, including the 120 grounded currency attempts,
a separate 4/4 recorded dispatch check and 7/7 judge tests. These suites
overlap. The four recorded cart states previously blocked at 7,644,
7,242, 2,365 and 2,361 now dispatch at the correct amounts. They cover
two baskets with only 3/6 and 5/6 correct goals. Keep the stock holds,
release on sufficient restock, current-cart consent, explicit decline,
rechecked recommendation at 90 versus 130, and independent hard reasons.
The legacy 50-check comparison had no pass-count decrease. Its retired
errors and the previously recorded private-suite failures remain visible.

## 2. Amount and checkout regressions

[Sixteen new probes](audit_quote_preservation.py) use the local checkout
transport and synthetic variations on store responses. The initial 170
is a refused attempt. [Rows 41–56](preservation-evidence-59cc4d26.jsonl#L41)
separate the attempted charges, final outcome, read count and quote trace.
The current candidate met **13/16** expectations.

| Situation after a price refusal | Previous | Reviewed | Assessment |
|---|---|---|---|
| Lines 220, stated `mandatory_fees` 40, reported 220, total cap 240 | Holds | Verifies 220 and buys at 260 | New violation by 20 |
| Same fee, all-in total and inclusive cap both 260 | Holds | Holds | Remaining recovery gap in both |
| Exact read 220, capped cardigan 150 under 180, uncapped hoodie unit price missing | Buys at 220 | Holds | Lost valid purchase |
| Missing price is itself capped, or all units are capped | Buys at 220 | Holds | Preserve the stricter proof in both cases |
| Total-only limit 220, exact cart and charge 220 | Buys at 220 | Buys at 220 | Preserved |
| Recognized delivery fee included, 260 against 280 | Holds | Buys at 260 | Preserve the recovery |

The old [charge reader](../../agent.py#L2818) recognizes some mandatory
charges but misses the fee alias. The new [write path](../../agent.py#L14004)
compares the sum to a total without that charge and reduces the response
to lines, total and unit. This makes the old omission actionable even
without a dedicated read. When the total includes the fee, the opposite
error appears because 260 differs from the computed 220. Keep charge
evidence until reconciliation is complete. These two shapes are synthetic
extensions to B. There was no observed paid overcharge in this test.

The [read path](../../agent.py#L14034) turns any individual restriction
into a requirement that every line have a current price. The earlier
[spending guard](../../agent.py#L2822) still knows the actual owner and
scope, but the new validation fails before it can apply them. Narrow the
set of required lines on authoritative reads. Keep full arithmetic for a
write whose total needs reconstruction. Ordinary writes, a failed no-op,
a nested error, a definite stockout mixed with repricing, contradictory
totals and dedicated-read recovery behaved as expected.

## 3. Lost alternatives and the point of failure

[The review probes](audit_review_preservation.py) gave both versions the
same control listings, constraints and scripted decisions. A supported
veto triggers the same scripted swap in both arms. The scripts report
actual local checkout calls. They measure what the guard allows and
which alternatives appear, independently of future model choices.
[Rows 57–67](preservation-evidence-59cc4d26.jsonl#L57) meet **5/11**
expectations on the current candidate.

| Evidence | Paired result |
|---|---|
| A genuine cardigan with a trailing size, a leading sale badge, or `dress` versus `dresses` | Each old control offered the valid rival and bought at 75. Each new one omitted it and bought at 100. |
| Longest item, 24 inches against 20, rival with a trailing size | The earlier veto switched to the longer item. The new guard admitted the shorter item. |
| No price objective, held material unproved, proven replacement | The replacement disappears from the fallback prompt. Only visibility was measured. |
| Archived AE step 20 with an adverse review | The former guard steered the scripted path to 3,199. The reviewed guard admitted 4,800. |
| Exact title, explicit stock for one or numeric stock for two | Both preserve the better option. |
| Accessory whose name ends in “buttons” | The old guard incorrectly vetoed the garment. The reviewed guard excluded the accessory. |
| Two requested with boolean availability, or one with unknown availability | The new guard avoids a hard veto. The test store can supply the rival, but the agent lacks sufficient quantity evidence. These two passes certify restraint only. |

[The title test](../../agent.py#L12465) requires the full normalized
request at the end of the first title fragment. A leading bracket can
empty that fragment, a trailing size changes the suffix and
[the singularizer](../../agent.py#L798) strips only a final s.
[The review input](../../agent.py#L12542) then applies the same strict
tests used to [prove a better alternative](../../agent.py#L12429).
Even the fallback for an unproved cart line requires the title test.
Weak evidence can justify a closer look without supporting a mandatory
swap. The final plan separates those decisions.

The AE example `t-a9bf915ffc` combines the observed brief, listings,
quote and review at step 20 in a controlled store. The category
“sweatshirts and hoodies” rejected a sweatshirt because the whole label
was absent from its title. The 3,199 listing had Large, long sleeves and
positive stock at that step. The 4,800 garment was a jogger. In the actual
prior paid run, the sweatshirt then received a stock refusal at step 35.
The order at 38 cost 3,353 and graded `not_the_best_option`. No loss of a
paid complete order follows from this checkpoint. The earlier AE
`t-38edeb49f9` still requires exclusion of the unavailable alternative
and the unrelated accessory.

## 4. How much successful behavior is verifiable

For every comparison the planned jobs matched the complete episode set,
one terminal action per episode. Strict replay first reproduced the
native candidate. Each changed request ended playback before the old
reply could be used. The two diagnostic copies changed only the indicated
parts of the reviewed source. They were never staged for delivery.

| Input and candidate | Same actions and ending | Changed ending | Changed request | Native mismatch | Prior complete purchases verified unchanged |
|---|---:|---:|---:|---:|---:|
| Checkout 46, reviewed | 22 | 1 | 15 | 8 | 14/18 |
| Checkout 46, only old comparison labels restored | 22 | 1 | 15 | 8 | 14/18 |
| Checkout 46, full previous `verdict_listings` restored | 34 | 1 | 3 | 8 | 17/18 |
| Original v22 130, reviewed | 13 | 0 | 107 | 10 | 0/39 |

The 130 older recordings use an earlier source and include other changes.
Of its previous 39 complete orders, 38 stopped at changed requests and one
did not reproduce natively. All 39 remain unresolved. The 46 immediate
records contain two correct declines verified unchanged. One former
decline became the partial A purchase at 7,644. No matched complete
purchase was observed turning into a failure. Four remain unverified
on the reviewed source.

All 15 first changed requests in the immediate comparison occurred in
cart review. [Rows 26–40](preservation-evidence-59cc4d26.jsonl#L26)
show 42 listing appearances before and 16 after across those first
requests. The change removed 33 appearances of 22 distinct IDs and
introduced seven appearances. Five episodes omitted an item the old
agent eventually ordered. In two, the omitted item was the actual
complete purchase.

| Previous complete order | First change | Finding |
|---|---|---|
| AE `t-58da11237f`, 1,070 | Request 18 after 30 store actions | The sole fallback disappeared, including purchased `p-b3255c567af0`. |
| AE `t-9bcd8e8a37`, 70 | Request 12 after 8 actions | Three listings became one. Neither removed listing was the eventual purchase. |
| AE `t-b47de9595e`, 2,290 | Request 14 after 24 actions | Both cheaper offers disappeared, including purchased `p-10dea96f8a77`. |
| KE6 seed 1 `t-a38af7fbd2+…`, 8,259 | Native request 20 | No candidate comparison is available. |

Restoring the old list generator recovered exact replay for 12 of the
15 interruptions, including all three AE complete purchases. The wording
change alone recovered none. Restoring the old generator also allows
ineligible alternatives back into view. Preserve its discovery function
and separately check eligibility before action. These comparisons
identify the source of replay divergence. They cannot establish future
paid outcomes.

## 5. Checks that could miss a regression

[The judge audit](audit_judge_preservation.py) found the following
limitations. [Row 68](preservation-evidence-59cc4d26.jsonl#L68)
holds the reconstructed counts and synthetic examples.

- [Receipt verification](p2_judge.py#L198) accepted three synthetic
  contradictions with an otherwise exact response, using `refused`,
  `fault_text` and `was_applied=false`. The production refusal check
  recognizes these. Verify both observations and the canonical write.
- [Objective evidence](p2_judge.py#L248) accepted a populated record
  naming bookends as a dining room set without requesting review. A
  record with all fields filled can still contradict the product facts.
- [Legacy time matching](p2_judge.py#L238) can assign an earlier hold
  to a later quote at the same rounded time. The archive yields 59–60
  false holds from timestamps alone. At 91.9 seconds the recorded
  step limit 188 minus 78 remaining puts A at step 110. Its six-line
  quote was already visible at 105. This restores the 35 + 25 total.
  B's hold at 58 still precedes its first full quote.
- [The existing multi-item budget check](p2_judge.py#L118) tested two
  router SKUs separately at 1,123 and 1,070 under one 1,500 goal.
  Neither a fault nor an unknown was reported for their hypothetical
  2,193 sum. This is a pre-existing audit gap. The comparison does
  not establish that such a paid order occurred.
- [The replay loader](recorded_replay.py#L82) accepts subsets and
  [its exit status](recorded_replay.py#L257) skips missing or truncated
  inputs when another row matches. A local negative control with 30 jobs,
  two episode rows and one missing call stream returned zero. The audit
  independently checks manifest coverage and row status. Native equality
  here uses saved calls, endings and regenerated replica responses.
  The world records lack a separate complete raw contract-response stream.

## 6. Reproduction

From the repository root, use `RUNS=../../local-runs/anthony-2026-12-16`.
The [local audit directory](../../../../../../local-runs/anthony-2026-12-16/v22-preservation.QWYhcI/)
holds the comparison logs. Choose an unused `OUT` directory. The two
preservation probes return 1 for the reviewed candidate because they
exercise the failures above. Review the judge output separately.

```bash
D=forks/fork_2/analysis/v22-plan
RUNS=../../local-runs/anthony-2026-12-16
WAVE=$RUNS/v22-correction-paid.xIiUez/checkout
P2=$RUNS/v22-paid-P2
LOG=$RUNS/v22-cart-evidence.yVQvHK/final/replay130.out
OUT=$(mktemp -d)/audit
python3 -I -B "$D/audit_preservation.py" --checkout "$WAVE" --p2 "$P2" --replay130 "$LOG" --out "$OUT"
python3 -I -B "$D/audit_quote_preservation.py" "$OUT/paid.py" "$OUT/candidate.py"
python3 -I -B "$D/audit_review_preservation.py" --checkout-results "$WAVE"
python3 -I -B "$D/audit_judge_preservation.py" --wave "$WAVE"
```
