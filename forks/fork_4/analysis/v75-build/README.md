# fork_4 v75 · Give the buyer time to decide

December 21, 2026 · [Reconfirmed decision](../../update-plan-agent-v75-2026-12-21.md) · [Control](../../agent_v74.json) · [Replay](replay.md) · [Manifest](out/verified.json) · [Record](../../agent_v75.json)

**Local freeze. Keep release on hold.** A buyer can ask to decide later without cancelling the request. For example, “May we decide later?” pauses the current supported offer. “Could you deliver tomorrow? Please order it” still concerns delivery. A later attributable order request goes through the existing checks. This change confers no payment permission.

| Input | Commit | Bytes | SHA-256 or scope |
| --- | --- | ---: | --- |
| Frozen v74 | `00ac445894d4746786df6d192f2fa6f17cac9e06` | 899,871 | `7d3909a1793d7e48ec32938e725959c7502c0b420b09184957fee1528d3d8ac9` |
| [Original selection](../v75-plan/out/verified.json) | `61b7a12984d051fccdb87dce70f38076c972dc8c` | 899,912 | A and H together, selected from eight bodies |
| [Independent review](../v74-independent-review/README.md) | `d6e255e7dcdeb1d71ebe777ea9c2bcf46a41dd48` | | Public visits, payment attempts and first product decisions |
| [Reassessment](../v75-recheck/README.md) | `3730f2ae80abf8c8924357bd6de8d6f8c57a5205` | | Prioritize payment protections. Keep AH isolated for local work |
| Working source | `04fb41f756f1d018e78774f778d8f0fe1c7e5d4f` | 899,912 | `23283053d8ebd15d5ae56e9a12ae9e43af96f4e2f809aa364292edaff86f4c0d` |

## Implementation boundary

Rebuild AH from the pinned plan. Compare the complete bytes, class methods and module functions. Only [HrCore.deferred_offer](../../agent_v75.py#L16429) changes among 1,242 class methods. The body grows by 41 bytes and has 87 usable bytes under the strict limit.

- A uses the same captured suffix for “included” and “free” delivery with a total condition. The punctuation, bound, amount, unit, writing order and fee waiver logic remain intact. The [format grid](../v75-plan/out/structure75.json) covers both forms.
- H adds two full reply patterns after identification of the product and price. They cover deciding tomorrow, later or next week, and asking for another day or more time to decide. [Offer matching](../../agent_v75.py#L16429), the prior subject, the contact allowance, the [public condition boundary](../../agent_v75.py#L16449), payment state and all product edits retain their previous rules.
- The [physical challenge](challenge.md) uses the frozen control and each physical path. Before running it we verified the review input files against their commit. Each public episode drives a local merchant and scripted model. Paths include actual transmitted calls, independently graded buyer outcomes and finish status. No live shop, provider, paid evaluation or submission was used.

## Evidence checked on both physical paths

| Measurement | Result |
| --- | --- |
| [New scenarios](out/challenge.json) | Seed tray in AUD, coffee mill in EUR and rain gauge in SGD with different action names. Correct outcomes rise from 45 to 66 of 96. All 39 supported purchases remain. Unsupported purchases fall from 51 to 30. Seven gains per shop, no loss, 96 closed, 114 contacts and 885 → 882 simulated calls. Reverse order and 18 repeated probes agree. |
| [Review scenarios](out/challenge.json) | Correct 129 → 132 of 219. All 69 supported purchases remain. One wording in three stores accounts for all three gains. Contacts stay at 222 and calls at 1,917. In the 63 separate post-charge cases, second requests stay at 39 and 45 close. The merchants refuse the repeated requests. |
| [Wording](out/voice-fresh.json) and [neighboring turns](../v75-plan/out/transfer75.json) | The wording panel goes from 30 to 60 correct of 87 with all 27 supported orders, 108 contacts and 810 → 807 calls. On 72 adjacent-turn cases, 30 → 36 correct and all 24 supported orders remain. Public controller 48 → 51 of 60 and actual edits 72 → 76 of 96. |
| [History](out/integrated-source.json) and [distribution](out/integrated-distribution.json) | 18 worlds, 540 individual histories, 331 orders, 88 justified refusals, 115 missed orders and six open. All 163 matched groups agree including 48 successful recoveries. These tests hold proposals fixed. |
| [Source](out/origin-source.json), [distribution](out/origin-distribution.json), [first builder](out/gate.json) and [freeze gate](../../dist/gate-v75.json) | 209 inventory comparisons and 194 distinct hashes per path with no unexplained unique match. The first shared builder compares 519 peers. Rerun independently against the committed distribution and lab before archiving. |
| [Physical checks](out/paired.json) and [inherited outcomes](out/inherited.json) | 28 decision checks per path. Preserve the functional portion of the action chain test. Measure time separately. Validate both earlier cancellation and choice results. |
| [Source jobs](out/jobs-source.json) and [distribution jobs](out/jobs-distribution.json) | 191 per path, including 146 direct jobs with 18,328 counted observations and 34 retained results rebuilt from pinned records. Verify 45 controls and 68 earlier panels on each path. |
| [Summary](out/verified.json), [traces](out/reachability.json) and [formulas](out/formula.json) | 1,692 matched and 1,185 supplemental records per file. One insertion shifts 68 caller locations on two unchanged statements in 13 traces. All 2,319 formula observations agree. |
| [Financial evidence](out/verified.json) | 16 groups with 2,232 records and 6,912 grammar facts agree. The warning fixture still reports 180 second attempts in 216 cases. These panels overlap. |
| [First timing](out/clock-busy.json) and [repeat](out/clock-repeat.json) | Across two series of twelve pairs, maximum median increases are 3.18 ms wall time and 0.22 ms CPU, within the 20 ms review threshold. |

## Audit notes and limits

The initial physical harness expected a working v74 control for the causes test. Bind only that control to the archive and keep AH on each physical input. Reuse an earlier result only where the complete program key and reference digest match. A process stopped after 337 of 378 non-timing jobs. Rerun the 41 missing jobs with five workers, then verify every receipt and repeat. No expected verdict or grading rule changed.

The [authorization panel](out/pay-fresh.json) still shows 15 out-of-scope first purchases and six missed grants in 48 cases. Nine of 15 additional payment cases retry. The [product ranking panel](out/rank-fresh.json) still depends on the proposal policy and final recovery. In the new 96 cases, unanswered pauses, altered titles, extra metadata, mixed listings, delivery cost and strict public limits still lead to unsupported purchases. These overlapping local tests do not measure main-race or qualifying performance. Release remains blocked.
