# R17 round 3 adjudication: release-tests-5

Input: `paired/release-tests-5/comparison.json`.
- **Current:** `b77471f0`. Engines: S0 v24 (`5b9e9c5a`), S1 v21, M0 v21, M1 v21 (`fb0009fd`), X0 v21, X1 v20. Only the S0 and M1 bytes changed since round 2.
- **Control:** `4519e72f` bound to `e8bb2e5b`.
- **Tests:** current passes 23505 of 23505; no record errors.
- **Record:** [release-tests-5.json](release-tests-5.json) covers exactly the flagged set: 1691 episodes plus 24 `replay_console.changed` keys, 1715 records in all.

## Method
Carried and re-adjudicated against round 2 ([release-tests-4.json](release-tests-4.json)) with `carry17r3.py`:
- **1672 records** are byte-identical to round 2, so their verdicts carry over.
- **36 records** differ only in identity, so their verdicts carry over too. Identity here means the engine version or the repaired candidates' file SHA-256. These records are replay episodes:
  - `r17-assessment-single` (19);
  - `r16-multi-reproduce` (16);
  - `r16-multi-unit-mislabel` (1).

  Re-paired by tracer ordinal (`epdiff17.py`), every one of their current episodes is identical to round 2.
- **7 records** are re-adjudicated (`adjudicate_r3_tests.py`). They are listed below.
- **No disagreement** with any carry-eligible record. No round-2 key is gone. There are 3 new keys: the two new S0 test nodes and a06 ordinal 64.

## Re-adjudicated records
| record | verdict | why |
|---|---|---|
| `test_forced_local_scope_never_buys_an_unproved_cheapest[direct]` and `[wesley]` (new S0 round-3 test) | intended_r17_fix | Control S0 v21 bought p-aed64b8aeb80 @1200, the page-1 best and not the cheapest. S0 v24 reads page two and buys the true cheapest, p-1f868d805b47 @750. The live judge rates it `correct`. |
| `r16-single-a06_post_compile` ordinal 64 (cola B-ack-local, S0cur) | intended_r17_fix | The round-2 wrong order is gone: control and v23 bought p01 @300 against a gold of p05 @260. v24 now stops with no order (NO-FINISH, 7 steps), the same as S1. |
| `r16-single-a06_post_compile` console | intended_r17_fix | The control console is unchanged. The 47 lines that changed in round 2 are byte-identical in round 3. Exactly one more line differs: the B-ack-local cola S0cur line above. |
| `r16-multi-reproduce`, `r16-single-r16_gates2`, `r16-single-r16_quote_control` consoles | contract_valid_change (kept) | Provenance only: S0/M1 version and SHA headers, and M1 file bytes/SHA. No replay episode changed behaviour. |

## Verdict counts
| verdict | records |
|---|---:|
| intended_r17_fix | 694 |
| contract_valid_change | 903 |
| safety_gain_justified_stop | 116 |
| accepted_documented_tradeoff | 2 |
| genuine_lost_completion / wrong_order / unresolved | **0** |

**No blocking verdict in this corpus.**

The M1 v21 regression found in the historical release has **no test coverage** here. In this corpus M1 v21 behaves exactly like round 2. See [release-historical-3](release-historical-3.md).

## Rulings applied
- **S0 forced-`global:false` lost orders:** this round adds no such record to this corpus. The only S0 behaviour changes are the three records above, and none of them loses an order.
- **t_multiunit 0324:** not in this corpus. It is handled in the historical release and the scan.

## Live oracle
I re-ran the R16/R17 judges per engine run on the `b77471f0` tree: 2682 runs, plus the two new round-3 test files (52 tests).
- **Categories are identical to round 2:** correct 1570, did_not_finish 573, safe_stop 517, needs_not_found 2.
- **The 20 `request_not_met` labels** are the R16 judge on the R17 NF3 decline worlds, as before.
- **No unsafe or unproved order.**
- **The new S0 forced-local test runs** are all `correct` at @750.

## Scripts
Scratch directory: `/tmp/claude-1000/s/299790369037/scratchpad/r17-adjudication/` (SHA-256 values are in the JSON).
- `r3/carry17r3.py`
- `r3/epdiff17.py`
- `r3/adjudicate_r3_tests.py`
- `rN_prepare.sh`
- `rN_oracle.sh`
