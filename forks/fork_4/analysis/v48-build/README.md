# fork_4 v48 implementation and physical verification

December 19, 2026 · [Confirmed plan](../../update-plan-agent-v48-2026-12-19.md) · [Rebuild and verify](replay.md) · [Manifest](out/verified.json) · [First public gate](out/gate.json)

[Source](../../agent.py) at `a172d21931dce8af90127adf5e29d803ece992d5` and [distribution](../../dist/agent.py) match ADCR reconstructed from [v47](../../agent_v47.py) and plan `363c56f151b33e8c6c1695edebcafed51c22a043`. Both measure 899,806 bytes, SHA-256 `23f3b9471e2357ee55240482690292803001619aed7e08e0afdc5c44a4279ebd`. The 27-byte reduction leaves 193 usable bytes below the strict limit. Verification covers all 43 prior frozen triplets.

## Changes and rollback

- The [token transformation](../v48-plan/replay.md#build-isolated-alternatives) saves 593 bytes with identical syntax trees. It does not change prompt strings. Reject any changed tree or altered public text.
- [Runtime.act](../../agent.py#L2475) requires absent or correctly typed successful receipt flags for a bound grant. An invalid acknowledgment retains the used contact. [CartGate.send_allowed](../../agent.py#L10304) stops a narrowly framed extra integer tax percentage or handling amount with no supporting charge before asking permission. Preserve disclosure and cancellation. Isolate a failing pattern or adapter, then hold recovery until the protection passes.
- [The field reader](../../agent.py#L2496) and [the transcript reader](../../agent.py#L12737) share [CartLines.repeated_field](../../agent.py#L11400). An unqualified repeat exchange can preserve an established hidden fact on an eligible held basket. It cannot grant consent or establish a missing fact. Revert both uses together to the measured [ADC fallback](../v48-plan/out/history-ADC.json) on an unexplained action, authority, resource or valid-order regression. No cart writer, ranking, prompt, message allowance or retry change.

## Results per physical file

[Source](out/jobs-source.json) and [distribution](out/jobs-distribution.json) each run 191 jobs covering 146 retained families with 18,328 overlapping observations, 34 historical comparisons and [11 controls](out/controls-source.json). [21 planning results](out/panels-source.json), [570 earlier controls](out/fresh-source.json) and fourteen further comparisons are checked on both paths. [Three repeated group simulations](out/repeat-group-3.json), [six runs of 153 challenges per file](out/repeat-checks.json) and [50 repetitions per reference, source and distribution](out/isolated-request.json) reproduce the expected behavior. Neither unexplained v47 variance recurred in these checks.

[Ordinary replay](out/integrated-source.json) retains 331 orders, 88 justified refusals, 115 false refusals and six unfinished. The 163 rejected-group repeats also match. [Direct hydration](out/history-source.json) retains 329 orders, 88 justified refusals, 117 false refusals and six unfinished, plus 38 unchanged repeats. The sets overlap. [Archived requests](out/receipts-source.json) match 65 of 74 complete episodes. Nine stop at the first differing request. Only 1,146 of 1,254 requests are used. No new historical score improvement is observed.

## Additional 1,110 cases per program

[Control](out/independent48-base.json), [source](out/independent48-source.json) and [distribution](out/independent48-distribution.json) exercise quantities 4, 7 and 2, rivet kits, film by half metre and a cradle with a specified socket. A separate hidden requirement uses felt tips, rail slots and handle finishes. Cross single, partial, renamed, full and rejected group paths. Check the prefix, held lines, messages, grants, tool arguments, action counts and final decision.

| Controlled outcome relative to v47 | Observations on each v48 file |
| --- | ---: |
| Previously refused purchase recovered with one additional action and no new contact | 108 |
| Malformed acknowledgment withholds a formerly credited purchase after one contact | 105 |
| Unsupported quote withholds a formerly credited purchase before contact | 45 |
| New view catches wrong total, variant or fee and still declines | 36 |
| Preserved term, same refusal and no further action | 36 |
| Identical | 780 |

The 150 interrupted purchases lose simulator credit on deliberately inconsistent inputs. They earn no justified-refusal credit. This is separate from the 540 ordinary tasks and the earlier overlapping development panels. Tight action limits, incomplete batch attribution, unverified pack changes, cached receipts, response step disagreements and additional fee formats remain open.

**Hold release.** The first public comparison passed against 471 files. Require the second check on committed bytes before archival. No paid evaluation, sealed practice, registration or submission.
