# R17 round 4 adjudication: release-historical-4

Input: `paired/release-historical-4/comparison.json`.
- **Run:** historical-final-4 returned 0, with 1129 invocations, stable sources, 991 reused control sides and no global mismatches.
- **Current:** `b7662893`. Only M1 changed: v22, with the unpunctuated "No <clause>" fix.
- **Record:** [release-historical-4.json](release-historical-4.json) has one record per invocation with `adjudication_required` or `console_changed`: **368 records**.

## Result: no blocking verdict
**The round-3 blocker is fixed.** It was 8 M1 `genuine_lost_completion` invocations in the Wesley q02 refusal-need family: 0659, 0660, 0680, 0994, 0995, 1048, 1049 and 1065.
- In all 13 affected M1 rows, M1 v22 again buys b after "No it has to be steel.". Each row takes 11 steps, the same as control, so these rows are identical to control and no longer flagged.
- Every one of these invocations still has flagged episodes, but they are only the M0 'ne' rows (+1 inference), unchanged since round 2. Each invocation therefore returns to its round-2 verdict, `intended_r17_fix`.

## Method
Carried and re-adjudicated against round 3 ([release-historical-3.json](release-historical-3.json)). The changed candidates come from the two runs' manifests; only M1 `alternate.py` changed.
- **314 invocations** are byte-identical, judged on the harness comparison, the normalized console digests and the process outcomes. Their verdicts carry over.
- **54 invocations** are re-adjudicated by `adjudicate_r4_hist.py`. It works from two inputs:
  - `hepdiff17N.py`: the round-3 → round-4 current console and every traced episode by ordinal;
  - `hclass17N.py`: comparison identity, process outcomes and the volatile console fields.

| class | invocations | verdict |
|---|---:|---|
| identity-only (comparison, console and episodes identical after M1 identity/SHA normalization) | 9 | previous verdict kept |
| volatile-only (comparison identical; console differs only in request/context byte counts, timings, byte-derived cost and file size/SHA; the 20 re-run `r17_live_matrix` controls checked the same way) | 37 | previous verdict kept |
| M1 q02 invocations, M1 rows restored to control | 8 | intended_r17_fix (round-2 verdict) |

**New keys.** Two keys are flagged again, 0164 and 0500 (both X0 probes):
- They were flagged in round 2, not in round 3, and are flagged now.
- Only volatile request and context byte counts differ, and the X0 bytes are unchanged.
- They take their round-2 verdict, `contract_valid_change`.

**No round-3 key is gone**, and there is **no disagreement** with any carry-eligible record.

## Verdict counts
| verdict | records |
|---|---:|
| intended_r17_fix | 133 |
| contract_valid_change | 198 |
| accepted_documented_tradeoff | 31 |
| safety_gain_justified_stop | 6 |
| genuine_lost_completion / wrong_order / unresolved | **0** |

## Earlier rulings and fixes: still in force
- **S0 forced-`global:false` (D.1):** all 34 invocations from round 3 are byte-identical.
- **S0 a06 (0037), M1 0012, S1 RESERVE 0096 and S0 0615/0617:** byte-identical to round 3, or volatile-only (0012).
- **Kevin `t_multiunit` 0324:** byte-identical to round 3; still not counted under the world-contract-limitation ruling.

## Scripts
Scratch directory: `/tmp/claude-1000/s/299790369037/scratchpad/r17-adjudication/` (SHA-256 values are in the JSON).
- `r4/carry17rN.py`
- `r4/candhash17.py`
- `r4/hepdiff17N.py`
- `r4/hclass17N.py`
- `r4/adjudicate_r4_hist.py`
- `r4/r4_hist.sh`
- `rN_prepare.sh`
