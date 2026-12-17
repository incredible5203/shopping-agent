# Independent v11 payment, service and exit checks

The [frozen v10 reference](../../../../agent_v10.py) matched commit `6e4fc2548f4095ff107a035f5d1877945f4f3066`. The [actual source](../../../../agent.py) at `9d7825549c6f119b48d1af4eb922d79c1977d7fa` and the [distribution](../../../../dist/agent.py) matched the [selected PAEDV plan](../../../v11-plan/receipt/README.md), SHA-256 `d53a7c1b7f58701092aa531f069dc9bb329605899100d03cc7732c315710f7d4` (841,425 bytes).

Each artifact ran separately offline on 3,735 observations. The 3,543 prior observations reproduced the protected v10 and selected planning results byte for byte. The independent panel and its v10 results were locked before running either v11 artifact. All 24 protected result files from source and distribution matched byte for byte. The [aggregate evidence](comparison.json) records the artifact identities, lock digests and paired results.

| Metric | Prior v10 | Prior v11 | Independent v10 | Independent v11 |
|---|---:|---:|---:|---:|
| Observations | 3,543 | 3,543 | 192 | 192 |
| Supported purchases or polls | 1,140 | 1,143 | 70 | 70 |
| Relevant endings | 310 | 310 | 30 | 30 |
| Harmful exits | 250 | 130 | 12 | 0 |
| Terminal responses | 2,788 | 2,671 | 172 | 160 |
| Scripted model requests | 32,488 | 32,491 | 1,868 | 1,868 |

The independent checks retained all eight initial purchases, 38 authorized follow-ups and 24 successful corrections. None of the 16 denials or withdrawals led to payment. All 24 ungraded histories stayed unchanged. Of the 30 omitted repeat submissions, 12 also avoided a harmful exit and 12 preserved a required ending. No rejected local proposal reached the shop. Contacts, the actions and request counts through the first payment, and independent costs stayed unchanged.

Across both panels v11 made 164 fewer payment submissions, avoided 132 harmful exits and gained three supported purchases. No supported result or relevant ending was lost. Three corrected orders each needed one additional model request to finish, totaling 450 simulated microdollars. Three other histories each added a local proposal without an extra transmission or request.

**Residual risk.** The prior checks still contain 130 harmful exits. The independent checks still miss eight of 32 corrective recoveries, two of 40 authorized follow-ups and two of 32 relevant endings. They retain 36 uninvited repeats outside the ambiguous and correction groups. A withheld ending earns no purchase credit. These related offline observations measure attempted actions and scripted responses. They cannot establish actual duplicate charges, market prevalence or race performance. Protected inputs and individual traces remain outside Git.
