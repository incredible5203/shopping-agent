# R17 paired release adjudication: release-tests-2 (kept for the record)

Input: `paired/release-tests-2/comparison.json`. It covers 1698 adjudication-required episodes plus 24 `replay_console.changed` keys, 1722 records in [release-tests-2.json](release-tests-2.json). [release-tests-3](release-tests-3.md) supersedes it.

| verdict | records |
|---|---:|
| intended_r17_fix | 679 |
| contract_valid_change | 860 |
| safety_gain_justified_stop | 96 |
| accepted_documented_tradeoff | 2 |
| wrong_order | 6 |
| unresolved | 79 |

The blocking items are the same as in release-tests-3:
- the X1 p12 receipt wrong orders: 4 episodes plus 2 console keys;
- the M1 neither/nor false label: 1;
- the S1 paging loop: 2.

The other 76 `unresolved` rows are the `r17-assessment-single` record error. That replay raised on the current side, which therefore has no rows for its budget-ownership cases. In release-tests-3 the replay is adapted and those cases are re-adjudicated.

I carried 1622 episode verdicts and 23 console verdicts to release-tests-3 because their records are byte-identical.
