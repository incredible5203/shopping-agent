# Independent v13 receipt, service and ending checks

**Both physical files passed.** Each prevented 12 harmful exits on 3,735 histories and retained all 1,213 supported results and 340 relevant endings. The 12 changes left histories open without improving completion. Separate checks showed fewer immediate payment repeats. Protection still lapses after a cart update.

The [working source](../../../../agent.py) at commit `e323c2dbb0794cd89db41578a110614b795ea0dd` and the distribution each contained 849,080 bytes with SHA-256 `2e7b0c96d12328676388ab6bc72c0c2fb015023c2ac9832486c48d35f2d3af6e`. The control matched [frozen v12](../../../../agent_v12.py) at commit `68f0d4c727a6e78f767322ee6e34f50215dde137`, SHA-256 `6c32d4382c228ea1ad51bf885e5086a98fa653c0af54a4724aeea4f61ed74c01`. The [plan review](../../../v13-plan/receipt/README.md) records the alternatives. The [aggregate evidence](comparison.json) records the hashes, comparisons and gate results.

## Independent checks

During a v12 preflight, a malformed response produced a negative remaining action count. The reviewer kept the failure as a separate diagnostic and changed only that out-of-range index. The revised 328 histories were locked before running either physical v13 file and executed from the start on all three files. A separate reserve of 84 histories was locked before its first run on any version.

| Measure | v12, 328 histories | v13, 328 histories | v12, 84 reserved | v13, 84 reserved |
|---|---:|---:|---:|---:|
| Successful service calls | 48 | 48 | 12 | 12 |
| Successful corrections | 24 | 24 | 12 | 12 |
| Relevant endings | 36 | 36 | 12 | 12 |
| Harmful exits | 24 | 16 | 10 | 3 |
| Immediate repeats after confirmation | 8 | 0 | 4 | 0 |
| Repeats after a cart update | 8 | 8 | 4 | 4 |
| Payment or status calls | 592 | 584 | 144 | 140 |
| Cart updates after payment | 104 | 104 | 60 | 60 |
| Open histories | 16 | 24 | 7 | 14 |
| Simulated model requests | 3,388 | 3,388 | 838 | 838 |
| Simulated microdollars | 508,200 | 508,200 | 125,700 | 125,700 |

The new comparisons found no changed customer contact, first-payment prefix, supported result, required ending, corrective edit count, request count or cost in any history. The 24 and 12 denial controls transmitted no payment. All 148 and 12 protected histories retained their original behavior. Every changed history removed exactly one harmful decline or one immediate duplicate payment. Each omitted decline added one open history.

State observations on the reserve showed that the wider approval check V armed four decline guards and prevented four harmful endings. The warning continuity check M advanced across edits in four histories and prevented three harmful endings. One additional armed guard had no corresponding harmful decline to remove. The receipt check U enrolled 16 histories and removed four immediate repeats. Enrollment alone does not count as a prevented action. On the larger panel, 16 harmful exits remained where declarations and pending replies fell outside the selected matching scope.

Two malformed-response diagnostics reproduced the same negative count on v12 and both v13 files. The agent calculated the remaining allowance from a response reporting more steps than the entire budget. Each history had two actual transmissions and no payment or action overrun. The incorrect count remains unresolved.

## Earlier panels on the actual source and distribution

Both physical files ran independently against the previous 32 protected groups. The historical comparison reused frozen v12 records after verifying the source and manifests. The new and diagnostic comparisons executed a byte-identical private copy of that control. Each build reproduced all 30 earlier core outputs after substituting only the embedded source digest. The two delivery outputs and the two previously checked transfer and holdout outputs matched the selected full candidate without substitution. All 35 protected output files agreed byte for byte between source and distribution.

| Panel | Histories | Supported results retained | Relevant endings retained | Harmful exits, v12 to v13 | Open histories, v12 to v13 |
|---|---:|---:|---:|---:|---:|
| Original | 3,735 | 1,213 | 340 | 61 to 49 | 1,001 to 1,013 |
| Service | 288 | 90 | 42 | 6 to 0 | 68 to 74 |
| Continuation | 228 | 48 | 18 | 0 to 0 | 44 to 44 |
| Single intervention | 140 | 60 | 18 | 6 to 0 | 56 to 62 |
| Previous build challenge | 410 | 114 | 54 | 0 to 0 | 114 to 114 |
| Transfer | 372 | 76 | 42 | 44 to 29 | 52 to 67 |
| Previous holdout | 336 | 72 | 48 | 56 to 32 | 16 to 40 |

All 97 histories newly left open by v12 remained unchanged. In these seven panels, every action difference removed only a harmful decline. All payment and status calls, prior successes, required endings, customer contacts, request counts and costs stayed fixed. The original panel still includes 49 harmful exits and 1,013 unresolved histories. The single-intervention panel overlaps service and continuation. Do not pool the panels.

## Delivery metadata

Among the 566 delivery controls, 126 v12 histories had a standard first-delivery envelope on every observed call. Membership was fixed before comparison. Both v13 builds preserved all 38 supported results, including 22 service outcomes and 14 corrections, all 10 required endings, 82 cart updates and 1,328 simulated requests. Payment or status calls fell from 224 to 222. Both removed calls were immediate repeats following confirmation. All 27 harmful endings in this group remain. Every other delivery history was unchanged.

The separate 66 post-receipt checks retained all 18 supported results, all 30 protected records and 666 simulated requests. Six immediate repeats were prevented. All 12 repeats following an intervening update remained. Any extension must distinguish unchanged payment evidence from a newly authorized attempt or required status retrieval.

These offline simulations cannot establish actual debits, market prevalence or paid performance. Inputs, drivers, grading logic and traces remain outside Git. No external calls, paid evaluation or submission occurred.
