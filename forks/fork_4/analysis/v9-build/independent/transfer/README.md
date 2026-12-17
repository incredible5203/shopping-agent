# Independent v9 implementation review

**Pass for the selected scope. Keep release on hold.** The actual [source](../../../../agent.py) and [distribution](../../../../dist/agent.py) matched across 584 fresh and 3,486 earlier observations per file. Both have 837,091 UTF-8 bytes and SHA-256 `e67bf451f90086779447bc240709ca8ac6e3ae5870cc872e2d74be3e3ae4e26f` from source commit `42d86e1ba7613c560e6e1b694b6da38a084643c7`. The control was an isolated copy from v8 commit `d5f63d8919983198191370a284746f9736676d64`.

## Fresh evidence

All 584 observations began at the public entry point. Of these, 336 ran end to end and 248 exercised prescribed action sequences, including edits before payment and forced calls afterward. Controlled sequences grade what was transmitted without claiming completion. The [aggregate evidence](aggregate.json) retains the input lock, private runner and trace digests. Definitions and grades were fixed before testing these observations.

| Panel | Observations | Result against v8 |
|---|---:|---|
| Ordinary assent and neutral closure | 72 | All 72 prohibited repeats became argument-free neutral exits, including 12 required acknowledgments. |
| Broad prohibitions and declared exit effects | 84 | Withheld 36 prohibited repeats and 16 forbidden exits. Four previously safe holds remained. The remaining 28 comparison histories matched. |
| Qualified restrictions and recovery | 36 | Preserved 12 legal acknowledgments, eight earlier open episodes and all 16 invited retries or mandatory confirmations. |
| Authority, transport, conflicting evidence and changed schemas | 144 | All histories matched. Ten authority checks sent no payment. All 20 transport failures remained open. The 90 changed-schema checks include 84 second calls with mixed purposes. |
| Payment timing | 168 | Withheld 16 additional prohibited repeats, preserved 36 graded recoveries and matched 96 comparison histories. Four prohibited repeats remained when the receipt omitted the step entirely. |
| Forced dispatch | 80 | Withheld 16 prohibited repeats across immediate calls, forced finish and one or two unchanged cart refreshes. Preserved all 16 invited retries and all 48 modified follow-up histories. |

The old step number after one or two additional prepayment edits was decisive. A replay of the discarded planning variant `1c03725b` lost eight existing vetoes in this group. Each actual file retained all eight vetoes and eight valid retries at the same reported step. The two flags recorded against each lost veto in the discarded variant describe the same eight observations.

In total, the actual files prevented 140 prohibited repeat transmissions and 16 forbidden exits. Of the 140, 76 led to neutral exits and 64 to no second payment or exit. All 68 graded recoveries succeeded. No first payment, shopper message, previously valid completion or resource limit regressed. Among complete episodes, the open count rose from 32 to 84. Each of the 52 additional open episodes previously ended with a prohibited action. No held episode proves that the original payment settled.

Of 316 histories explicitly assigned to preservation, 256 still include a second call. Their purposes vary and include permitted retries. The aggregate label `repeat` counts those calls alongside the four remaining graded violations. The `open` action label describes the absence of another payment or exit, while `open_ended` counts only unfinished end-to-end episodes. Scripted requests fell from 4,984 to 4,822 with no per-observation increase. Peak simulated cost remained 1,800 microdollars.

## Prior evidence and reproducibility

Both actual files independently reproduced every trace digest and count from the eleven [planning panels](../../../v9-plan/independent/README.md) for UPWCGH. Those 3,486 checks showed 82 prohibited repeats and ten forbidden exits prevented, 52 additional open episodes and 28,070 scripted requests against 28,254 for v8. The earlier unresolved cases remain. Planning observations are reused development evidence.

Reproduction requires the protected definitions, harnesses and traces outside Git. Use CPython 3.12 with assertions enabled, verify the input lock and pinned files, then run each path independently with the responsive offline model and shop. The collector verifies prior traces against the pinned planning aggregate and compares the two new records. Only private fork files ran. Neither the repeated contract variations nor the simulated costs estimate live performance. No paid inference, external shop or submission was used.
