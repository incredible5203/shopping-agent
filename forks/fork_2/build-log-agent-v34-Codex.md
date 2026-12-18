# Fork 2 v34 development build

December 18, 2026 in Berlin · [Approved plan](update-plan-agent-v34-Codex-2026-12-18.md) · [Independent evidence](analysis/v34-build/README.md) · [Audit](analysis/v34-build/audit-Codex.json)

**Keep v34 for evaluation only. Unauthorized checkout and cart writes remain reproducible.** No new paid run, qualification, registration or submission was performed.

## Installed changes

The two files at `331a517fd` matched [v33](agent_v33.py), 899,995 bytes. The [working source](agent.py) and [distribution](dist/agent.py) now match the proposed 899,816-byte source exactly. Its SHA-256 is `8a508aa754cfc8553013a533afbeefd04015453cea0ab125cc768f11c9a35d25`. There are 183 usable bytes below the strict ceiling.

- A verified header layout change recovers 1,741 bytes. [Structural verification](analysis/v34-plan/structure-Codex.json) identifies only three changed method bodies. All signatures, imports and formatted strings survive.
- [Request.record_spending](agent.py#L2587) retains the checkout condition on ordinary factual shop observations. It preserves the earlier ledger and permits narrowly worded relayed changes. It cannot authenticate the origin of a quoted instruction.
- [Interview.offer_choices](agent.py#L8011) restores an existing condition after an exact short displayed basic color or finish. [Interview.note_reply](agent.py#L8636) records a verified condition's turn and can install a contiguous replacement. It recognizes the supported early joint denial, handles explicit stock or price duties, retains certain post-event restrictions and recognizes preparation without permission to pay.
- The [repository build](analysis/v34-build/build-Codex.json) passed 35 comparisons. Worst unpublished structural and prompt similarities were 0.322695 and 0.708569. The comparison list now includes the frozen fork 4 v12 in the last displayed position previously occupied by its distribution. Both entries have the same displayed similarity measures. Nothing in that fork was changed here.

## What was observed

Three [independent stores](analysis/v34-build/README.md) preserved all earlier clean public traces, with 19, 46 and 120 valid purchases respectively. The 40 candle paths improved from 24 to 38 clean outcomes. All 440 steps in aggregate were preserved, contacts fell from 45 to 37 and scripted requests rose from 715 to 749, costing an extra simulated $0.0119. Two routes could no longer receive a second reply because it required a forbidden switch. The 141 ottoman scripts improved from 74 to 103, retaining 300 contacts and reducing actions from 1,042 to 1,032. The 260 journal paths improved from 124 to 204 with 450 contacts and 1,908 actions versus 1,916. Persistent restrictions lost 13 clean ottoman orders and 40 journal orders. None of those alternative policies was installed.

The [comparison records](analysis/v34-plan/README.md) include all 16 combinations, component removals, 49 older groups, 1,318 earlier trajectories, 792 paired variants, 672 recovery cases and comparisons against the frozen recordings. The older 49 groups improved from 3,159 to 3,177 of 4,156. The six corrected end paths consumed extra calls. All 74 v29 recordings matched the previous 51 credited outcomes. In v24–v27, 288 of 296 complete paths retained 201 recorded wins. Eight pre-existing partial histories remain ungraded after divergence.

**Residual risk.** The independent journal shop still recorded 56 forbidden payments and four prohibited edit paths. The ottoman shop recorded 30 prohibited charges and eight edit faults. Both newly tested compound candle replies resulted in a charge. The three panels check different decisions. They cannot establish a main-race score or the mandatory qualification threshold. A separate [release check](analysis/v34-build/audit-Codex.py) rejects this version.
