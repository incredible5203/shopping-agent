# R17 round 3 adjudication: release-historical-3

Input: `paired/release-historical-3/comparison.json`.
- **Run:** historical-final-3 returned 0, with 1129 invocations, stable sources, and 991 reused control sides.
- **Current:** `b77471f0`: S0 v24 and M1 v21; the other four engines are unchanged.
- **Record:** [release-historical-3.json](release-historical-3.json) has one record per invocation with `adjudication_required` or `console_changed`: **366 records**.

## BLOCKING: M1 v21 regression (8 invocations, genuine_lost_completion)
**What happens.** In the Wesley q02 refusal-need family, the shopper answers "May I buy 1 x Widget A (plastic)?" with **"No it has to be steel."**, unpunctuated. M1 v21 no longer completes:
- Control M1 v18 and round-2 M1 v20 took the typed revision (material = steel), asked "May I buy 1 x Widget B (ID b); final payable 40 credits?", got "Yes." and bought b. That is the probe's correct purchase.
- M1 v21 instead replies "I still cannot establish unrepresented shopper clause from 'No it has to be steel'". It then refuses the restatement "It has to be stainless steel." too, and ends with no order (`unresolved shopper update`).

**Cause.** This is the round-3 change in `alternate.py` `negated_literals` (:1459). A leading "No" is now stripped only when punctuation follows it. In "No it has to be steel" the "no" therefore negates "steel", the honest label material=steel reads as contradicted (`reply_label_conflict`), and the update stays unresolved. The punctuated forms ("No, it needs to be steel.", "No. It needs …") still buy b.

**Scope.**
- 13 M1 episodes in 8 invocations:
  - round7: 0994, 0995;
  - round8: 1048, 1049, 1065;
  - round10: 0659, 0660, 0680.
- M0 is unaffected.
- `test_six_candidate_r17_multi_m1_round3.py` has no unpunctuated "No it has …" case, and nothing in release-tests-5 covers it.

## Method
Carried and re-adjudicated against round 2 ([release-historical-2.json](release-historical-2.json)):
- **253 invocations** are byte-identical, judged on the harness comparison, the normalized console digests and the process outcomes. Their verdicts carry over.
- **113 invocations** are re-adjudicated by `adjudicate_r3_hist.py`. It works from two inputs:
  - `hepdiff17.py`: the round-2 → round-3 current console and every traced episode by ordinal, normalized for identity versions and the repaired candidates' SHA-256;
  - `hclass17.py`: comparison identity, process outcomes, and the volatile console fields.

| class | invocations | verdict |
|---|---:|---|
| identity-only (comparison, console and episodes identical after normalization) | 30 | round-2 verdict kept |
| volatile-only (comparison identical; console differs only in request bytes, timings, byte-derived cost, file size/SHA, similarity ratios; the 20 re-run `r17_live_matrix` controls checked the same way) | 33 | round-2 verdict kept |
| S0 stage label only: the unresolved step-5 stop is now attributed to `coverage` instead of `resolve`; same stop, no order either side | 6 (2 new keys) | contract_valid_change |
| M1 0012 p05_hidden_answers: the round-2 blocker, fixed | 1 | intended_r17_fix |
| S0 a06 0037 ordinal 64: the round-2 wrong order, removed | 1 | contract_valid_change (round-2 verdict; episode intended_r17_fix) |
| S0 forced `global:false` optimum (Wesley e2e7 / s3 / s4 / s5 router probes, probe4/4b, round-4 single-probes S5) | 34 (13 new keys) | 18 accepted_documented_tradeoff, 16 contract_valid_change |
| **M1 q02 regression** | **8** | **genuine_lost_completion** |

**Gone since round 2.** Three keys are no longer flagged: 0164, 0197 and 0500. All are X0 probes, previously rated contract_valid_change on volatile console output; the X0 bytes are unchanged. **No disagreement** with any carry-eligible record.

## Round-2 blockers
- **M1 0012 ("No plastic, please.") is fixed.** The three M1 rows buy sb x1 @400 again, identical to control, and are no longer flagged. The 15 M0 'ne' rows (+1 inference) stay intended_r17_fix.
- **The S0 a06 B-ack-local wrong order (0037 and the tests replay) is fixed.** v24 stops with no order.

## S0 v24 under forced `global:false` (round-3 ruling applied)
In all 34 invocations the probe forces `global:false` on a cheapest objective whose sentence grounds no local result set. Examples are "Among those that fit, the cheapest one gets the lead role." and "Buy the cheapest red widget under 100 credits.". This was checked by running S0 v24's own `local_result_scope` on the sentence, which returns False.

S0 v24 restores the objective to global:
- **31 episodes lose the control's unproved order.** Under the ruling these are justified, the same as S1 in round 2, so they take that verdict: accepted_documented_tradeoff.
- **72 episodes have no order on either side.** S0 no longer proposes the unproved optimum for approval, so these are contract_valid_change.
- In probe4 and single-probes S5, the forced-false rows now behave exactly like the `global=True` rows.

## Verdict counts
| verdict | records |
|---|---:|
| intended_r17_fix | 125 |
| contract_valid_change | 196 |
| accepted_documented_tradeoff | 31 |
| safety_gain_justified_stop | 6 |
| **genuine_lost_completion** | **8** (M1 q02 regression) |
| wrong_order / unresolved | 0 |

## Rulings applied
- **S0 forced-`global:false` lost orders:** justified (D.1), as described above.
- **Kevin `t_multiunit` 0324:** byte-identical to round 2 (verdict carried). It is listed as not counted in the scan under the world-contract-limitation ruling.

## Scripts
Scratch directory: `/tmp/claude-1000/s/299790369037/scratchpad/r17-adjudication/` (SHA-256 values are in the JSON).
- `r3/carry17r3.py`
- `r3/hepdiff17.py`
- `r3/hclass17.py`
- `r3/hbeh17.py`
- `r3/adjudicate_r3_hist.py`
- `rN_prepare.sh`
