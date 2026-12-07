# R17 round 4 adjudication: release-tests-6

Input: `paired/release-tests-6/comparison.json`.
- **Current:** `b7662893`. Only M1 changed: v22 (`b4faa589`), with the unpunctuated "No <clause>" fix. S0 v24, S1 v21, M0 v21, X0 v21 and X1 v20 keep their bytes.
- **Control:** `4519e72f` bound to `e8bb2e5b`.
- **Tests:** current passes 23605 of 23605; no record errors.
- **Record:** [release-tests-6.json](release-tests-6.json) covers exactly the flagged set: 1695 episodes plus 24 `replay_console.changed` keys, 1719 records in all.

## Method
Carried and re-adjudicated against round 3 ([release-tests-5.json](release-tests-5.json)) with `carry17rN.py`. The changed candidates come from the two runs' manifests; only M1 `alternate.py` changed (fb0009fd → b4faa589).
- **1697 records** are byte-identical to round 3, so their verdicts carry over.
- **17 records** differ only in identity (M1 version or file SHA-256), so their verdicts carry over too. They are M1 replay episodes: `r16-multi-reproduce` (16) and `r16-multi-unit-mislabel` (1). By tracer ordinal, every current episode in both replays is identical to round 3.
- **5 records** are re-adjudicated. They are listed below.
- **No disagreement** with any carry-eligible record, and no round-3 key is gone.

## Re-adjudicated records
| record | verdict | why |
|---|---|---|
| `r16-multi-reproduce` console | contract_valid_change (kept) | Provenance only. After normalizing M1's version, SHA-256 and file size and the per-run temp path, the control and current stdout/stderr are identical to round 3. |
| 4 new M1 round-4 test nodes: `test_bare_no_value_with_a_false_positive_label_never_buys_the_excluded_value` ×3, `test_refusal_naming_the_offer_never_buys_it[revisions1]` | contract_valid_change | Both sides pass, and neither buys. Control M1 v18 and current M1 v22 both end with no purchase, no finish and no terminal call. The scripted label is false-positive or refusal-shaped, and the test asserts the excluded value is never bought. Only the clarification dialogue differs. Control first proposes the contradictory change for confirmation. v22 reads "No plastic" or "No that one is plastic" as a refusal and asks for the clause directly, which takes one step fewer (11 → 10 steps in the three bare-"No" tests). |

The round-4 fix shows up in this corpus as **no new flag**. `test_refusal_need_without_punctuation_buys_the_steel_widget` (all 8 cases) buys b on both sides, so it is identical to control and not flagged.

## Verdict counts
| verdict | records |
|---|---:|
| intended_r17_fix | 694 |
| contract_valid_change | 907 |
| safety_gain_justified_stop | 116 |
| accepted_documented_tradeoff | 2 |
| genuine_lost_completion / wrong_order / unresolved | **0** |

**No blocking verdict.**

## Live oracle
See [unchanged-unsafe-scan-4](unchanged-unsafe-scan-4.md). It covers the R16/R17 judges on the `b7662893` tree plus the round-3 and round-4 test files.

## Scripts
Scratch directory: `/tmp/claude-1000/s/299790369037/scratchpad/r17-adjudication/` (SHA-256 values are in the JSON).
- `r4/carry17rN.py`
- `r4/candhash17.py`
- `r3/epdiff17.py`
- `r4/adjudicate_r4_tests.py`
- `r4/adjudicate_r4_tests_m1.py`
- `r4/r4_tests.sh`
- `rN_prepare.sh`
- `rN_oracle.sh`
