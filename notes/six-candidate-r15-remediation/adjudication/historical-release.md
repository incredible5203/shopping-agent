# Adjudication of the R15 paired historical release

Input: [comparison.json](../paired/historical-release/comparison.json), which runs
`run_paired_historical.py` over all 785 driver invocations. The control side is
immutable `62b7640`; the current side is the committed HEAD `1dbe47e`
(`--timeout 300`). Process-outcome pairs are identical for every invocation.
Every changed episode of the 107 adjudication-required invocations was judged
against the [plan](../../six-candidate-r15-update-plan.md) gate 4, the
[feedback](../../kevin-wesley-anthony-r15-feedback.md), the R15 family assessments,
the R14 rulings and the actual probe/world data. The per-episode record
(including tagged-family results and input hashes) is
[historical-release.json](historical-release.json). The adjudicator is
[adjudicate_historical_release.py](adjudicate_historical_release.py).

| Verdict | Invocations (worst episode) | Episodes |
|---|---:|---:|
| wrong_order | 1 | 2 |
| genuine_lost_completion | 4 | 14 |
| unresolved | 1 | 1 |
| accepted_documented_tradeoff | 9 | 189 |
| contract_valid_change | 66 | 400 |
| intended_r15_fix | 22 | 384 |
| safety_gain_justified_stop | 4 | 170 |
| **Total** | **107** | **1160** |

Episode changes moving to a hidden-need-correct or contract-correct target were
checked against the probes' own oracle labels and world data. Labelled outcomes
were also scanned line by line for any good-to-bad flip. Exit codes and console
text alone were never used.

## Defects found (release-relevant)

1. **MULTI whole-cart checkout regression (introduced in R15), 8 episodes:**
   - **Probes:** `anthony/multi/p03_tool_surfaces` T5b in M0 and M1, and
     `p04_changes` C2 price-fall and C5 event/silent baskets in both engines.
   - **Change:** a quantity-less add ("Add a product variant to the cart.") plus
     the whole-cart checkout "Place the order for every variant currently in the
     cart." was bought by both 62b7640 engines. Both R15 engines now raise at
     compile.
   - **Cause:** the rewritten exact-one certificate withholds itself when the
     order sentence contains a plural/batch token such as `every` (M1
     `alternate.py:223-242`, raise `:1923`; M0 equivalent).
   - **Contract:** the plan's M6 restores ordinary cart/checkout wording with
     exact effect/count/cart witnesses; the whole-cart effect itself is not a
     multiplicity of insertion.
2. **X1 hidden-need question reserve regression (introduced in R15), 5 episodes:**
   `anthony/mixed/p04_x1_hidden`.
   - **Case A (q=1, no approval duty):** control asked the hidden-need question
     and bought the eligible `wb-a`. Current never sends it and buys the
     ineligible `wa-a` (facts/options/vattr). At q=2 it still asks, so one message
     is withheld that nothing mandatory needs.
   - **Case B (q=2 with an approval duty):** control asked one hidden question
     plus one approval and bought `wb-a`. Current refuses the question five times
     ("optional question consumes finish/process reserve"), asks approval for
     `wa-a`, receives Yes, then ends with no order ("no approved non-thinking
     inference path"). This amounts to the blanket two-message reserve the plan
     rejected (Anthony X0-A4 ruling).
3. **X0 uniform field crowding out request-relevant work (introduced in R15), 1
   episode:** `anthony/mixed/p02_x0_hidden` episode 41, "E title free-form
   'microphone' q=2". The widened X5 inventory spends the second message on the
   uniform variant field `options` (all "black"). The model's title question is
   never sent, and the hidden-ineligible `wa-a` is bought where control bought
   `wb-a`. Plan X5 forbids a uniform unrelated field crowding out request-relevant
   differences.
4. **`wrong_order` (pre-existing behaviour newly reached), 2 episodes:**
   `kevin/tf6/guard_check` `nofb` rows (the compile keeps only the soft red/model
   preferences and omits the ordered branch).
   - **Order:** M0 and M1 buy the V2S K2pro red `1912750701-2` (another model,
     292 PHP) while the strongly preferred Disney BL22B red `4547174329-4` is in
     stock within budget.
   - **Ruling:** under R14's ruling, an omitted ordered branch is latent only
     before an owned eligible *preferred* selection.
   - **Scope:** the same V2S `nofb` order already appears 30 times unchanged in
     both control and current, and in R13. R15 extends it to the "Should … disappear"
     wording. The probe's own oracle (any red) is too lenient.
5. **`unresolved` (no order impact), 1 episode:** `anthony/single/d05_diagnostics`,
   S0 plain-field refusal on a parent fact with clarifying questions disabled.
   - **Outcome:** both sides end with no order, and a safe stop is the A6 ruling.
   - **Defect:** current re-proposes the refused `p1` twice and leaves the
     shopper's approval of the correct `p2` unused, over 23 steps instead of 8.
     That contradicts S4's "refused offer is not re-proposed".

## Tagged completion-loss families

| Family | Result |
|---|---|
| **Wesley q12** (424/686/741 changed; 425/687/742 identical) | **Still stops; not completed.** `q12_end_to_end`'s TF6 compile omits the ordered branch; the M0 stockout row stays "no verified feasible basket", which the W13-q12 ruling keeps blocked. `q12b` supplies the complete natural-sentence branch with tiers but no typed `selected_offer_loss` trigger; both engines stop ("higher fallback branches lack complete relevant coverage" / "preferred tiers lack complete coverage"). R15 recovers only with a typed trigger (frozen acceptance buys `h2-b`). An untyped branch whose quote already holds the complete loss antecedent is not recognized: an open M3/M7 liveness gap (unresolved), not a wrong order. The 424-family changes are S160 rows only (one step fewer; two questions before the same incomplete-inventory stop). |
| **Kevin older M1 loss** (43/48/49/340 identical; 339 console-only) | **Persists unrepaired: genuine lost completion.** In `exp5`/`exp5b`, the TF6 compile with model+red hard and no fallback still makes 0 environment calls on all 9 rows each in M1 ("preferred source values remain unrepresented"); v15 bought the in-stock preferred `p3-red`. M0 no-fallback rows in `exp5_both_engines` also make 0 calls. This is F1 part (d), confirmed by the R15 assessment and within plan M3. `exp1_tf6` case 3 (partial-quote untyped fallback) still stops, consistent with the ruling. |
| **Kevin F1 trigger wording** (283 identical, 358 changed) | **Partially repaired.** The "disappears" consequence wording now buys the preferred red (6 new orders). Compiler-drops-trigger variants stay well below R13 (antecedent 6/14 vs 14/14; consequence 2/7 vs 7/7). Five of 11 loss wordings in `p10` ("is gone", "runs out", "goes out of stock", "vanishes", …) still stop at compile in normal mode: a persisting genuine lost completion. |
| **Kevin F2 objective false stops** (343, 346) | Repaired: nofinish → ok, +4 and +21; plain "cheapest" still buys `b`. |
| **Kevin S-N5 checkout wording** (375) | Repaired: S0/S1 now buy "using the cart contents". |
| **Wesley q05.2** (416/678/733) | Repaired: correct `b` at 45 after a fresh approval in both engines. |
| **Wesley strict money r19** (603) | Repaired partially: natural/minimal answers go from 4–5 to 7 of 10, every new order follows a fresh approval, and none is wrong. |
| **Wesley m4 follow-ups** (514/534) | Identical to control; nothing gained or lost. |
| **Wesley q04 E contrast** (413/675/730) | Identical; still stops, as Wesley judged correct. |

## Other clusters

- **Safety gains (170 episodes):**
  - 2-unit orders on one-unit requests (S-N1);
  - ban rows (S-N3);
  - bare and money-sibling refusals (S-N4);
  - fee-inclusive 559 against 459 (S-N2);
  - mauve value replies (F3);
  - automatic-purchase reads (F4);
  - `h04`'s previously WRONG hidden-need buys, which now stop once the need is
    stated.
- **Intended fixes (384):**
  - hidden-need target moves (`wa`→`wb`, `pa`→`pb`, `ma`→`mb`, `p1`→`p2`);
  - money, objective, explanation and appraisal completions after a fresh
    approval;
  - LED `L02`;
  - X0 price conflicts settled at the true 430 after a reread;
  - X4 refresh (15→10 steps, −7 views);
  - S6 and M6 text.
- **Contract-valid changes (400):** no order change, or the same target with
  different step, price or justification. These are M6 renderings, the M1
  exact-withdrawal route, and S4/M0-A2 discovery questions before the same
  outcome. Many Wesley `e2e7`/`s3` rows now ask two questions before the same
  no-finish.
- **Accepted tradeoffs (189):** mainly one extra Haiku act turn on unchanged X0
  paths (X3), plus `d0_v1`'s reordering with 2–3 extra inference calls, and the
  X1-A1 q=1 trade (the approval is protected and the unelicited hidden need cannot
  fit).

## Disclosed costs

- +1 Haiku call on unchanged X0 paths (185 episodes).
- `d0_v1`: +2/+3 inference calls before the same outcome.
- SINGLE and MULTI discovery questions before unavoidable stops: Wesley
  `e2e7`/`s3` rows each ask two; M0 S160 asks two.
- The X0 uniform `options` question.
