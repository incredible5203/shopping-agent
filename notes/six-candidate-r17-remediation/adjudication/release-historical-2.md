# R17 round 2 adjudication: release-historical-2

Input: `paired/release-historical-2/comparison.json`, covering 1129 invocations.

- **Control:** `4519e72f` bound to `e8bb2e5b`. Control-side reuse: 991 reused and 138 fresh (53 `env_changed`, 78 `input_changed`, 7 nondeterministic sweeps). The global mismatches are empty.
- **Current:** `cf1bee0a`.
- **Record:** [release-historical-2.json](release-historical-2.json). It has one record per invocation with `adjudication_required` OR `console_changed`: 354 records. Each carries `episode_index` -1, the worst verdict, and per-episode verdicts for all 7150 flagged episodes.

## Method

I compared every record with round 1 ([release-historical.json](release-historical.json)) using `carry17.py`. For each invocation it compares the whole comparison record plus the normalized console digests of both sides.

| class | invocations |
|---|---:|
| carried unchanged (byte-identical) | 21 |
| re-adjudicated by the round-1 rule libraries; byte-identical to round 1 and the same verdict (0 disagreements) | 206 |
| changed and re-adjudicated | 127 |

The 127 changed invocations were handled as follows:

| family | invocations | how |
|---:|---:|---|
| SINGLE | 60 | new script `r2/adjudicate_r2_hist_single.py` |
| CROSS | 3 | same script |
| MIXED | 40 | round-1 MIXED rule library re-run |
| RESERVE | 17 | round-1 RESERVE rule library re-run |
| MULTI | 7 | round-1 MULTI rule library re-run, plus a manual re-derivation of 0053 and 0012 (`r2/override_r2_multi.py`) |

Two round-1 keys are gone: 0312 and 0370. Both M1 orders are restored, those invocations are now identical, and they are no longer flagged. 26 keys are new.

## Verdict counts

| family | verdicts |
|---|---|
| MIXED (124) | contract_valid 67, intended_r17_fix 46, accepted 6, safety_gain 5 |
| MULTI (111) | intended_r17_fix 63, contract_valid 45, accepted 1, safety_gain 1, **genuine_lost_completion 1** |
| SINGLE (81) | contract_valid 47, accepted 21, intended_r17_fix 13 |
| RESERVE (35) | contract_valid 19, intended_r17_fix 14, accepted 2 |
| CROSS (3) | contract_valid 3 |

Episodes: intended_r17_fix 3867, contract_valid_change 2789, safety_gain_justified_stop 383, accepted_documented_tradeoff 108, genuine_lost_completion 3.

## Blocking item: new in round 2

**MULTI 0012, Anthony `p05_hidden_answers.py`: `genuine_lost_completion` (3 episodes).**
- **What changed:** for the reply "No plastic, please." the hidden need is "material ≠ plastic", and the honest label is `ne plastic`. Three rows (`hidden q=None`, `q=1`, `q=2`) no longer complete.
  - Control and round-1 M1 v19 bought the correct sb @400 (RIGHT).
  - M1 v20 asks "I still cannot establish unrepresented shopper clause from 'No plastic, please'…" and stops with `unresolved shopper update`.
- **Likely cause** (identified while re-adjudicating the tests corpus): in `alternate.py`, `negated_literals` (:1458) strips a leading "no" as if it were a reply particle. `reply_label_conflict` (:1470) then flags the honest `ne` label as contradicted.
- **Scope:** other negative replies still buy, and so does M0. No test pins a bare "No <value>" exclusion.
- **No ruling covers it.** The MULTI report's round-two note that "the polarity reader … fails toward stopping" states a limit; it does not rule that this loss is allowed.

## Round-1 blocking items: all fixed

- **RESERVE 0096, S1 non-cheapest order under a false `global:false`:** S1 v21 now stops at limits 12, 10, 8 and 6 (`coverage_unreachable_within_limits`). At limit 60 it buys the cheapest, @750.
- **MULTI 0053, 0312 and 0370, M1 lost orders:**
  - 0053: M1 now gets every G8 Pareto row RIGHT, buying p-a5, including the row with weights as "9.5 kg" strings. M1 RIGHT goes from 85 to 109.
  - 0312 and 0370: identical to control.
- **SINGLE 0056, 0057 and 0618, S0 cart add/remove loop:** gone in S0 v23.
  - 0056/0057 have no repeat adds, and S0 PASS goes 227 → 243 and 50 → 54.
  - In 0618 fieldnamed, all 30 S0 jobs are judged correct.
- **S0 binding-clause orders (0615/0617, section G):** S0 v23 now refuses at compile, and "wrong (accepted mislabel)" falls to 0. This is a safety gain.

## Non-blocking rulings

- **S1 forced-`global:false` lost orders (70), under your ruling (unproved optimum under a mislabelled scope, D.1):**
  - 68 are `accepted_documented_tradeoff`: Wesley `e2e7` ×14 invocations, `s3_heldout_property` ×2, `s5_nopref_isolate`, and Kevin `exp2_cheapest_topk`.
  - 2 are a06 B-local rows (0037) where the control order p01 @300 was actually wrong, because the gold is p05 @260. Those are safety gains.
- **Unchanged from round 1:**
  - The MIXED, MULTI and RESERVE rulings from round 1 hold for byte-identical records: the h1-r @470 safety gains, K-keylimit@3, "dollars" kept literal, Wesley bare-yes x5, the matrix empty-unit chunks, membership-policy stops, and the adopted reserve fixes 3 and 4(b).
  - The SINGLE paging, cart-probe and continuation-read resource increases are attributed and non-blocking.

## Scripts

All scripts are in the scratch directory `/tmp/claude-1000/s/299790369037/scratchpad/r17-adjudication/`; their SHA-256 values are in the JSON:
- `carry17.py`
- `r2/adjudicate_r2_hist_single.py`
- `r2/override_r2_multi.py`
- the round-1 MIXED, RESERVE and MULTI rule libraries, copied into `r2/` with round-2 paths and identities
- `r2_prepare.sh`
