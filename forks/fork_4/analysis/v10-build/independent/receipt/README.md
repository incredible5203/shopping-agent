# Independent v10 payment and exit checks

The [frozen v9 reference](../../../../agent_v9.py) matched commit `714f539328e71a21d9bf8971416c6ecd61a5f343`. The [actual source](../../../../agent.py) at `36841a08dfe64d0bfd1fd9968f545d99492bf346` and the [distribution](../../../../dist/agent.py) matched the [selected KNFA plan](../../../v10-plan/receipt/README.md), SHA-256 `f3fa340a8e2848dbe19c72227b6ebf6344cfd0c2e536c5400bdb2c95c454c7b5` (838,145 bytes).

Each artifact ran separately offline on 3,096 observations. The 2,904 planning observations and 24 local dispatch checks reproduced their protected planning results byte for byte. The independent panel and its v9 results were locked before running either v10 artifact. All 19 protected result files from source and distribution matched byte for byte. The [aggregate evidence](comparison.json) includes the three artifact identities, lock digests and paired results.

| Metric | Planning v9 | Planning v10 | Independent v9 | Independent v10 |
|---|---:|---:|---:|---:|
| Observations | 2,904 | 2,904 | 168 | 168 |
| Supported purchases or polls | 878 | 878 | 65 | 65 |
| Relevant endings | 266 | 266 | 16 | 16 |
| Repeated submissions including polls | 1,602 | 1,562 | 120 | 100 |
| Harmful exits | 207 | 191 | 27 | 17 |
| Terminal responses | 2,249 | 2,233 | 150 | 140 |
| Scripted model requests | 26,022 | 25,944 | 1,736 | 1,696 |

The separate 24 dispatch checks retained all 18 recoveries following a local veto and all six controls without one. These deliberately supplied states are excluded from the table.

The independent panel preserved eight initial purchases, 32 authorized follow-up calls and 25 successful corrections. All 16 denials or withdrawals prevented payment. The 16 unclassified histories were unchanged. Of the 20 suppressed repeats, ten also avoided a harmful exit and four retained a required ending. Customer contact and the actions and request counts through the first payment stayed unchanged. No individual history added a repeat, harmful exit, request or cost.

**Residual risk.** Seven of 32 corrective scenarios still failed to recover. The independent panel retains 31 unsupported repeat submissions and 17 harmful exits, including unresolved financial consequences of closing a session. Across the two panels 26 harmful endings were withheld. An unresolved hold earns no purchase credit. These related offline observations measure attempted actions and scripted responses. They cannot establish actual duplicate charges, prevalence or race performance. Protected inputs and individual traces remain outside Git.
