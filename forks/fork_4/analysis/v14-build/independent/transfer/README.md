# Independent v14 transfer and action-limit verification

The [source](../../../../agent.py) and [distribution](../../../../dist/agent.py) were loaded separately from disk after both matched the [planned DKATVRHL variant](../../../v14-plan/transfer/README.md). Each is 857,045 bytes at SHA-256 `7c24ce08f72cc7987f66f6e6f1fd25d51233b44658a041c6b98790b25e200654`. The source commit is `c8e9f44c887e8217136fe4c2c27d9ee9adada82d`. The control is a verified byte copy of [frozen v13](../../../../agent_v13.py) from `c1376095a243d3b2492145590bbf4e4775344099`, SHA-256 `2e7b0c96d12328676388ab6bc72c0c2fb015023c2ac9832486c48d35f2d3af6e`. The [aggregate evidence](aggregate.json) records the source, driver, control, label and trace hashes.

**Verdict.** Both files passed this offline review. No lost supported recovery, added unauthorized payment or unexplained resource increase was observed. The original grading discrepancy and residual clock limits remain visible below.

## Fresh checks

The 698 inputs and grades were fixed before this comparison. Fifty checks ran autonomously. The other 648 began at public entry, then prescribed continuations through the actual action guard. Completions are measured only on the autonomous runs. Both v14 files produced the same ordered traces, including internal observations.

| Measurement | Frozen v13 | Each v14 file |
|---|---:|---:|
| Graded prohibited repeats | 54 | 0 |
| Recoveries and polls | 260 | 260 |
| Exact public histories on the 270 preservation controls | 270 | 267 |
| Autonomous completions | 36 | 36 |
| Over-limit histories in the permissive service | 48 | 0 |
| Store refusals at the action ceiling | 64 | 8 |
| Ordinal refusals | 48 | 48 |
| Recorded actions | 4,546 | 4,459 |
| Scripted model requests | 4,966 | 4,966 |
| Simulated microdollars | 744,900 | 744,900 |

The [positive receipt guard](../../../../agent.py#L2214) stopped 36 graded repeat charges directly. A prescribed finish used an empty neutral exit in another 18. The marker advanced across identical edits in 248 histories. Sixty later recovered after the marker had advanced, which checks that corrective evidence can still release the order. The [delayed budget guard](../../../../agent.py#L2296) marked exactly 104 histories exhausted. The in-budget action sequence stayed unchanged in all 104. Eight ceiling rejections remain under uncertain delivery evidence. In both versions 232 histories contained a nonsequential wire step.

Of the 161 changed public records, 54 belong to the graded repeats and 104 to the budget checks. The remaining three are the preservation disagreements examined below. First-payment decisions, customer messages, model requests and all 14 unfinished autonomous outcomes matched. There were no new actions beyond the original sequence length, added payment attempts, faults or cost increases.

## Preservation disagreement

The original grades are intact. Three intended currency changes assigned the same currency already present. They left identical paid baskets. V13 allowed another payment and v14 withheld it. The controls therefore failed to exercise the intended change. All three are still reported as preservation disagreements.

A separate 72-case supplement fixed its inputs before replay and measured whether the currency really changed. It reproduced all six earlier currency controls, including the three ineffective assignments. Each file preserved all 36 histories with an actual change or an omitted currency and all 18 qualified polls. The 18 unchanged paid baskets blocked repeats. This is diagnostic evidence after inspecting the original results.

## Earlier comparisons and limits

Both files exactly reproduced the planned 820 cases and 4,302 earlier focused checks, totaling 40,926 scripted requests per file. This includes the planned loss of two apparent completions that previously ended on a prohibited payment. The underlying [planning results](../../../v14-plan/transfer/aggregate.json) retain the original grades and residual risks.

Both files also reproduced the complete manifest on 22 further panels with 6,831 histories and 54,306 scripted calls each. No concurrent request needed reordering. In all, each file ran 11,953 prior records, 698 new checks and 72 diagnostic comparisons. The panels overlap.

Verify the external input locks, control paths and plan digests, then compare each physical file separately with the pinned traces. Examine store arguments, messages, state, completion and request order. Keep any first discrepancy and verify concurrent request order separately. No response was transferred across a changed request. The simulated services exercise different action, clock and replay rules. They cannot establish a live score. No public validator, archive path, paid inference, external service, wallet or submission was executed.
