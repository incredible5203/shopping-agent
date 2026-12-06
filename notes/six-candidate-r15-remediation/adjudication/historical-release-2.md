# Adjudication of the R15 round-2 paired historical release (historical-release-2)

Input: [comparison.json](../paired/historical-release-2/comparison.json). It covers
all 785 historical driver invocations, with immutable `62b7640` as control and
round-2 commit `07fe5082` as current. Sources were stable and process-outcome pairs
are identical. 116 changed invocations (1363 changed episodes) require
adjudication.

Every verdict was re-derived from these records. The round-1 hard-coded overrides
were replaced by content-derived checks:

- target direction and SKU identity for every new or changed order, per family;
- refusal re-proposal counts in dialogue;
- quantity and payable deltas on same-target orders.

Any unmatched new order, unmapped lost completion or unverified target flip falls
to an explicit `unresolved`; none occurred. The line-level good→bad label scan was
rerun on the raw stdout, and its only flips are the accepted X1-A1 q=1 trade. The
per-invocation record, with per-episode verdicts, tagged-family results and input
hashes, is [historical-release-2.json](historical-release-2.json). The adjudicator
is [adjudicate_historical_release_2.py](adjudicate_historical_release_2.py).

| Verdict | Invocations (worst episode) | Episodes |
|---|---:|---:|
| wrong_order | **0** | **0** |
| genuine_lost_completion | **0** | **0** |
| unresolved | **0** | **0** |
| accepted_documented_tradeoff | 11 | 196 |
| contract_valid_change | 72 | 484 |
| intended_r15_fix | 29 | 513 |
| safety_gain_justified_stop | 4 | 170 |
| **Total** | **116** | **1363** |

## Round-1 blocking invocations

| Invocation | Round 1 | Round 2 |
|---|---|---|
| 0001 `anthony/mixed/p02_x0_hidden` | genuine_lost_completion (episode 41: uniform `options` crowded out the title question, `wb-a`→`wa-a`) | **Resolved.** Episode 41 is identical to control again ("E title q=2" CORRECT `wb-a`). The remaining changes are the `wa`→`wb` hidden-need fixes and +1 Haiku X3 act turns (worst: accepted). |
| 0003 `anthony/mixed/p04_x1_hidden` | genuine_lost_completion (A q=1 ×3 `wb-a`→`wa-a`; B q=2 ×2 no order) | **Resolved.** A q=1 and B q=2 `optional:false` are identical to control (CORRECT `wb-a`). B q=2 `optional:true` now buys `wb-a` where control deadlocked (intended). E is intended. B q=1 ×2 remain the accepted X1-A1 trade (approved `wa-a`; the hidden need cannot fit with the mandatory approval at q=1). |
| 0010 `anthony/multi/p03_tool_surfaces` | genuine_lost_completion (T5b both engines) | **Resolved.** T5b is identical to control (buys `sa`). New orders: T5a "every item" whole-cart and T7a/T7b/T7a-requires_cart_false, each one `sa` at 300 ≤ 500. |
| 0011 `anthony/multi/p04_changes` | genuine_lost_completion (C2 fall, C5 event/silent) | **Resolved.** Identical to control; no longer changed. |
| 0014 `anthony/single/d05_diagnostics` | unresolved (S0 re-proposed refused `p1`, 23 steps) | **Resolved.** `p1` is proposed once, then `p2` is approved but cannot be certified under the retained unresolved plain-field condition (A6). S0 stops explicitly (`approved_offer_not_certified_under_retained_conditions`) after 11 steps with no order, as in control. |
| 0355 `kevin/tf6/guard_check` | wrong_order (`nofb` V2S `1912750701-2` ×2) | **Resolved.** The current engines buy no V2S at all: all 8 new orders and 4 target changes are the preferred Disney BL22B red `4547174329-4`. Control's 4 V2S orders become BL22B (intended). The R13 reference rows inside the probe still show their historical V2S choice, unchanged in both trees. |

## Tagged families

| Family | Status |
|---|---|
| **Wesley q12/q12b** | **Resolved for the represented branch.** `q12b` (complete natural-sentence fallback with tiers, no typed trigger) recovers after the actual `h1-r` stockout to `h2-b`: BL22B beige, same model, other colour, in stock, 459. That is 4 new orders per round, all Wesley's "CORRECT h2-b", consistent with the recorded round-2 contract ruling. `q12_end_to_end`'s compile omits the branch, so its stockout row still stops (W13-q12 ruling). |
| **Kevin's older M1 loss (`exp5`)** | **Resolved to v15 parity.** `exp5` buys 6/9 and `exp5b` 9/9, each a red Disney BL22B (`p3-red`/`p0-red`; every product is model bl22b). That matches v15's 15/18; the 3 `exp5` stops are 8-variant rows where control and v15 also stop. In `exp5_both_engines`, M1 no-fallback buys `p3-red`; M0 acts but ends on its membership question in this witness-free harness, with no order either side. |
| **F1 trigger wording** | **Resolved for normal mode.** `p10` goes from 6/11 to 11/11 per engine and mode. `trigger_variants` antecedent normal orders go from 16 to 42 and consequence orders from 3 to 15 per engine; all are BL22B red `4547174329-4`. The remaining consequence rows are the deliberately blocked otherwise/tell-me tails. Stockout mode stays 0 in both trees ("no verified feasible basket" in Kevin's recorded-TF6 harness, in every MULTI version; the recorded verdict grades beige not in gold): a persisting finite limit, not a change. |
| **F2** | Repaired (unchanged from round 1). |
| **S-N5** | Repaired; identical diff to round 1. |
| **q05.2** | Repaired: correct `b` at 45 after a fresh approval. |
| **Strict money (r19)** | Repaired partially: 7 of 10; every new order oracle-correct after a fresh approval. |
| **m4 follow-ups** | Unchanged; identical to control. |
| **q04 E contrast** | Unchanged; still stops, as judged correct. |

## New orders (451) and the rest

Every new order was checked against the world data:

- **Loss-wording, `guard_check`, `p10`:** the preferred in-stock BL22B red at
  459 ≤ 459.
- **`q12b`:** BL22B beige `h2-b` after actual loss of the selected red.
- **`exp5`:** a red BL22B.
- **Whole-cart and ordinary cart wordings:** one `sa` at 300 ≤ 500.
- **X1:** `wb-a`, or the approved `wa-a`.
- **Money, appraisal and LED:** a fresh approval precedes each order, and the
  oracle marks it correct; LED buys `L02`.

All 170 remaining lost completions are safety gains: two-unit orders, ban rows,
non-consent replies, 559 vs 459 fee-inclusive payables, mauve value replies,
automatic-purchase reads, and `h04`'s hidden-need-failing buys. Of the 513 target
changes, 0 flip toward a wrong target. No same-target change alters quantity or
payable. The `exp8` probes now stage the preferred `p_red` before the same
no-order stop.

## Disclosed costs

- +1 Haiku act turn on unchanged X0 paths (X3).
- `d0_v1`: +2/+3 inference calls.
- Discovery questions before unavoidable stops:
  - SINGLE `e2e7`/`s3`: two questions;
  - M0 S160: two questions.
- M0 `exp5_both_engines` no-fallback: 10 steps before a membership-question stop.
- Persisting finite limits, unchanged from control:
  - MULTI stockout recovery in Kevin's recorded-TF6 harness;
  - the three 8-variant `exp5` rows;
  - `q12_end_to_end`'s omitted branch.
