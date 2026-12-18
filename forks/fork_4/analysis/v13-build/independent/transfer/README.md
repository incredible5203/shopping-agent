# Independent v13 transfer and state review

This review covers the actual [source](../../../../agent.py) and [distribution](../../../../dist/agent.py) at source commit `e323c2dbb0794cd89db41578a110614b795ea0dd`. Each file matches the 849,080-byte CNQELVMU candidate with SHA-256 `2e7b0c96d12328676388ab6bc72c0c2fb015023c2ac9832486c48d35f2d3af6e`. The control is a verified byte copy of [frozen v12](../../../../agent_v12.py) at `68f0d4c727a6e78f767322ee6e34f50215dde137`, SHA-256 `6c32d4382c228ea1ad51bf885e5086a98fa653c0af54a4724aeea4f61ed74c01`. The [aggregate evidence](aggregate.json) contains the private input, driver, control and trace digests.

**Verdict.** Both files passed this offline review. No new in-budget loss, unsupported action or unexplained resource increase was observed. The open risks below remain.

## New build controls

Inputs and grades were fixed before testing either implementation. The three paths started at public entry. Of 516 checks, 318 ran autonomously and 198 continued with prescribed proposals after a checkout. The latter test actual runtime gates and transmissions. They do not predict autonomous action selection or completion. The simulator enforced the action allowance but let nonsequential ordinals through for separate measurement.

| Observation | Frozen v12 | Each v13 file |
|---|---:|---:|
| Graded prohibited repeat payments | 104 | 48 |
| Harmful exits | 6 | 0 |
| Supported recoveries and status checks | 176 | 176 |
| Unchanged preservation histories | 166 | 166 |
| Autonomous completions | 268 | 268 |
| Attempts rejected beyond the action allowance | 32 | 0 |
| Histories with a nonsequential ordinal | 104 | 104 |
| Accepted store actions | 2,206 | 2,168 |
| Scripted model requests | 4,464 | 4,400 |
| Simulated microdollars | 669,600 | 660,000 |

Both v13 files produced identical ordered records. Ninety-four public histories changed. Sixteen autonomous repeat charges became neutral exits with no arguments. In the prescribed continuations, another eight repeats became neutral exits, eight adjacent repeats were withheld, and the edit guard prevented 24 repeats and six harmful exits. These account for 62 changed action histories. In 32 more histories the local allowance stopped an extra proposal that the store had previously rejected. The accepted action sequence on those histories stayed fixed. The 24 shorter request histories were exact prefixes.

All first payment decisions and customer messages matched. The same 50 autonomous runs stayed unfinished. No history gained an extra accepted action, payment attempt, quota overrun, fault or cost increase. Peak simulated cost stayed at 1,650 microdollars. These results establish neither store acceptance of a nonsequential ordinal nor a gain in live score.

### Direct state evidence and remaining risk

On both actual files 64 prescribed controls reached the [first-delivery branch](../../../../agent.py#L2166) with consent and an affirmative payment. All 64 retained a stale basket mark for the immediate decision without retaining a pending basket for later edits. In 48 controls a later edit cleared the mark. Twenty-four had a valid correction or poll and recovered. The other 24 repeated an affirmative payment. The state distinction prevents using a permanent hold as a substitute for checking later evidence.

In a separate 36 histories the [unchanged-edit guard](../../../../agent.py#L2176) advanced the veto beyond the original payment position. Thirty withheld a harmful repeat or exit. Six released the mark after a correction and completed the supported retry. Blocked actions receive no purchase credit.

The 48 remaining prohibited repeats split into 14 autonomous histories and 34 prescribed continuations. Ten autonomous repeats followed an earlier financial risk and four followed an instruction about ending. The prescribed repeats consist of the 24 post-edit cases above and ten with earlier financial risk. The zero harmful exits on this panel do not resolve other contract shapes or first-payment authority.

## Earlier controls

Both physical files matched the [v13 planning review](../../../v13-plan/independent/README.md) exactly on ten focused panels covering 3,786 records and 30,710 scripted calls per file. Its 312 first-delivery checks use the U reference. The other transfer records use the pre-delivery core to detect unintended changes. The suites overlap and have different labels.

| Panel | Acceptance evidence |
|---|---|
| 312 delivery-envelope checks | Ten neutral exits retained, 94 valid recoveries preserved and 48 prohibited repeats still present. |
| 746 timing and 522 typed checks | All 92 and 120 valid recoveries survived. Twelve and 20 permissive over-limit histories remain. Two prohibited repeats remain on the typed panel. |
| 618 transfer, 30 follow-up, 208 state and 36 diagnostic checks | Recorded actions and correction behavior matched v12. |
| 548 earlier permissive and 542 bounded histories | All 68 and 46 recoveries survived, as did 140 bounded completions. |
| 224 currency checks | The selected core matched, including unresolved explicit charge conflicts. The optional veto remains outside the build. |

Compared with v12, permissive autonomous completion counts fell from 80 to 60 on the timing checks, 48 to 44 on the typed checks and 84 to 82 on the earlier permissive comparisons. All lost completions needed an action outside the allowance. These losses remain visible under their original grades.

On 22 further panels each file reproduced the complete v12 and planning trace manifest, including all 6,831 records and 54,306 scripted calls. No concurrent pair arrived in a different order. No repeat or normalization was required.

## Reproduction and limits

Use the protected material outside Git. Verify both planning aggregates, the byte references and the new lock. Regenerate each ordered set with its original driver and compare each actual path separately. Inspect actions and arguments, customer-visible traffic, delivery markers, veto positions, completion and costs. Preserve the first difference and do not transfer a response across changed requests. Recheck a concurrent ordering discrepancy in isolation and retain its original and replay hashes.

All testing was offline with responsive scripted services. No archived implementation, public validator, remote submission, wallet or paid service was executed.
