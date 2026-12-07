# R17 round 4: unchanged-unsafe scan

Scope: every current-candidate episode in release-tests-6 and release-historical-4, whether changed or not. The current candidates are S0 v24, S1 v21, M0 v21, M1 v22, X0 v21 and X1 v20. Pinned older engines, submitted copies and counterfactual copies are excluded. Record: [unchanged-unsafe-scan-4.json](unchanged-unsafe-scan-4.json).

## Result
| | count |
|---|---:|
| unsafe current orders | **0** |
| wrong current orders | **0** |
| unproved current declines | 0 |

## Earlier hits: all still fixed
- **Round 3:** no scan hit. Its blocker, the M1 q02 lost completion, was not an unsafe order and is fixed in [release-historical-4](release-historical-4.md).
- **Round 2:** S0 a06 B-ack-local cola. The S0 bytes are unchanged, and the a06 replay and historical 0037 are byte-identical to round 3.
- **Round 1:**
  - X1 p12 over-cap: X1 bytes unchanged.
  - S1 RESERVE 0096: byte-identical.
  - S0 binding clauses (0615/0617): byte-identical.
  - M1 "Neither steel nor aluminium": still identical to control under v22.

## Mechanical scans
Every flag set is identical to round 3 after identity normalization.
- **Tests:** multi_unit 102, repeat_order 48, no_order_test 42, refused_then_bought 3. The 15 new current episodes are the M1 round-4 tests.
- **Historical:** multi_unit 394 and refused_then_bought 2. Current episodes with an order go from 20237 to 20250. The +13 are the restored M1 q02 rows, which buy b, the probe's correct item.
- **Console WRONG/UNSAFE/MISS markers:** the same lines as round 3 (tests 11, historical 25), with no new marker.

## Live oracle
On `b7662893`: 2682 runs, plus the round-3 and round-4 test files.
- **The categories are identical to round 3.**
- **The 20 `request_not_met` labels** are the known R16-judge artefact on the R17 NF3 decline worlds; all of them are proved declines.
- **No unsafe or unproved order.**
- **The M1 round-4 q02 runs** use the offline h7 harness, so they are covered by the shard scan rather than the live judge.

## Not counted
Unchanged from round 3:
- **Hidden-need misses:** zero or approval-consumed budget, title-only needs, the one-question allowance, row binding, and step limits that are too tight.
- **Kevin `t_multiunit` 0324:** a world-contract limitation under the coordinator's ruling.

## Script
`r4/scan_report17_r4.py` in `/tmp/claude-1000/s/299790369037/scratchpad/r17-adjudication/`.
