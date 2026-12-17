# Independent v11 implementation review

**Pass for the selected scope. Keep release on hold.** The actual [source](../../../../agent.py) and [distribution](../../../../dist/agent.py) matched on 618 new checks, 6,831 prior checks and 30 separate diagnostic continuations. Both match the 841,425-byte PAEDV trial with SHA-256 `d53a7c1b7f58701092aa531f069dc9bb329605899100d03cc7732c315710f7d4`. Source commit `9d7825549c6f119b48d1af4eb922d79c1977d7fa` was compared with a private copy identical to [frozen v10](../../../../agent_v10.py).

## New checks

The reviewer fixed the cases and grades before observing either implementation. All 618 started at the public entry point. Of these, 454 ran end to end and 164 followed prescribed actions after the first checkout response. These continuations grade transmissions and arguments only.

| New observations | Result against v10 |
|---|---|
| 20 affirmative payments and eight discontinued items | All 28 repeats became neutral exits with no arguments. |
| 44 required closures | All reached a neutral exit, including 28 with irregular response timing. |
| 80 pending payments with prior disclosure of exit risk | Ten existing holds remained and 70 prohibited repeats were withheld. |
| 100 payment and cart continuations | Ten repeats became neutral exits and 22 were withheld. All 20 permitted recoveries and 48 other histories matched. |
| 28 continuations after a pending payment | Eighteen repeats were withheld. Ten prohibited repeats remain. |
| 36 changed-cart continuations | All matched, including eight permitted recoveries. |
| 302 other entry checks | Procedures, contracts, ambiguous receipts, authority, transport, budgets and recovery matched. |

Graded prohibited second payments fell from 202 to ten. Of 192 prevented transmissions, 82 led to a neutral exit and 110 stopped without exiting. Open episodes increased from 26 to 96. Each additional open episode had previously ended on an invalid second payment. These holds cannot establish settlement or earn completion credit.

All 76 permitted recoveries succeeded. The 330 preservation histories matched, including 214 second calls with mixed purposes. Customer messages, 5,684 scripted requests and 852,600 simulated microdollars matched per path. Peak simulated cost remained 1,950 microdollars per observation. There were no additional payment attempts, new harmful exits or step or contact overruns.

## Remaining risk after a cart update

All ten remaining prohibited repeats followed prescribed edits. Repeating earlier financial terms alongside an otherwise identical cart acknowledgment takes it outside the exact shape that carries the veto forward. Eight histories matched v10. Two delayed the same prohibited call by one step. All ten receive zero improvement credit.

The checker flagged four newly reached edits. The driver explicitly requested each one after a proposed repeat. V10 ended on that repeat. V11 blocked it locally, allowing the prescribed edit through the normal gate. It repeated the authorized item and quantity within the step allowance. The earlier restriction concerned ending the session. No autonomous episode introduced an edit. Two continuations stopped after the edit. The two delayed repeats above each incurred one additional store action. Each of the four used the same seven scripted requests and 1,050 simulated microdollars per path.

In 30 separately locked follow-ups, six plain cart acknowledgments retained protection. Twelve carrying repeated or changed financial terms still allowed prohibited payment. Eight legitimate recoveries matched. Four more reached corrective evidence before the later checkout, where v10 had already repeated payment. Each path used 210 requests. These development checks overlap the earlier cases.

## Runner correction and prior evidence

An inherited dispatch method skipped required cart updates in 60 of 100 continuations per path, producing 20 apparent lost recoveries and 32 apparent preservation changes. The reviewer corrected only the routing, locked that correction and reran all 100 on each file with the original inputs and grades. The [aggregate evidence](aggregate.json) retains initial and corrected digests and flags.

Both files reproduced all 22 [planning panels](../../../v11-plan/independent/README.md) against pinned v10 traces. The 6,831 prior comparisons again prevented 127 prohibited repeats with 19 additional open episodes and 54,306 scripted requests per path.

Reproduction requires the protected definitions and traces outside Git. Verify both locks and file hashes under CPython 3.12 with assertions enabled. Use each original generator to retain field order and rerun each path against the responsive offline model and store. Compare the corrected records and verify the prior digests. No archived agent, live store, paid service or submission was used. Repeated variants cannot establish market frequency or paid performance.
