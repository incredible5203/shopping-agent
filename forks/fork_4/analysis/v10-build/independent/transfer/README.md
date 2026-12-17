# Independent v10 implementation review

**Pass for the approved scope. Keep release on hold.** The actual [source](../../../../agent.py) and [distribution](../../../../dist/agent.py) produced identical records on 6,083 checks per path. Each file contains 838,145 UTF-8 bytes with SHA-256 `f3fa340a8e2848dbe19c72227b6ebf6344cfd0c2e536c5400bdb2c95c454c7b5`. The source commit is `36841a08dfe64d0bfd1fd9968f545d99492bf346`. The private control extracted from commit `714f539328e71a21d9bf8971416c6ecd61a5f343` matched the [frozen v9 file](../../../../agent_v9.py) byte for byte.

## New checks

The reviewer fixed 502 inputs, expected outcomes and grading rules before executing either actual file. All started at the public entry point. Of these, 310 ran end to end and 192 followed prescribed actions after the first real checkout response. These continuations grade transmissions and arguments without assigning an episode score. The [aggregate evidence](aggregate.json) records the inputs and runners by digest.

| New observations | Result against v9 |
|---|---|
| 24 adverse responses with Boolean evidence | All 24 prohibited second payments became neutral, argument-free exits. |
| 50 explicit holds and 20 required endings | V10 withheld all further calls in all 50 holds, preserving six previous successes. It restored 16 missed acknowledgments and preserved the other four. |
| 50 authorized repeats and status checks | All 50 succeeded with identical histories. An invited retry and a read-only poll have different purposes. |
| 120 controlled cart continuations | Twelve additional prohibited repeats were withheld. All 16 graded recoveries and the 92 other histories matched, including changes to quote, currency, item and settlement evidence. |
| 72 controlled dispatch and final-action sequences | Ten additional repeats were withheld and four became neutral exits. The 12 permitted repeat sequences and all 36 preservation histories matched. |
| 72 altered contracts, 50 scope checks and 22 uncertain replies | All histories matched. This includes changed terminal roles, mixed evidence, retractions, financial effects and untyped values. |
| Eight consent checks, eight transport failures and six tight budgets | All matched. No purchase followed a withheld approval. |

V10 prevented 110 prohibited repeats on these checks. Of those, 44 led to a neutral exit, 44 stopped after an explicit prohibition and 22 stopped during a controlled continuation. End-to-end episodes left open increased from 20 to 64. Each newly open episode had previously closed on a prohibited second payment. These holds leave settlement unknown. No valid completion, permitted recovery, required acknowledgment or contact was lost.

All 78 graded recoveries succeeded and all 294 preservation histories matched. The latter include 192 second calls with mixed purposes. Their preservation does not prove that those calls are safe. Scripted requests fell from 4,518 to 4,350. No observation used more requests, exceeded the step or contact limit, or produced a fault. Peak simulated cost remained 1,650 microdollars.

## Earlier observations and reproduction

Both paths reproduced every expected digest across the 19 [planning panels](../../../v10-plan/independent/README.md). The 4,070 earlier checks, 1,451 planning checks and 60 follow-up checks again prevented six, 79 and nine prohibited repeats respectively. Fifteen additional episodes remained open after a previously invalid ending. Scripted requests fell from 44,860 to 44,812. The unresolved payment and exit risks documented in planning remain.

In an initial replay, reading saved objects in sorted key order changed model request hashes on 302 of 662 older entry cases and 126 of 584 earlier implementation cases per actual file. All other fields matched. The reviewer reran each panel with the original generators after verifying equality with the locked inputs. That restored the exact historical request order. In two v9 control observations the initial pair of requests also arrived in reverse order. Their contents and every subsequent field matched. Separate reruns of both panels reproduced the original digests. The aggregate retains the initial ordering checks separately.

Reproduction requires the protected definitions, harnesses and traces outside Git. Verify the input lock, file hashes and planning aggregate under CPython 3.12 with assertions enabled. Use each original generator to preserve field order. Run each path independently against the responsive offline model and shop, then compare the paired records, including request hashes, shopper text, action arguments, completion and costs. No paid inference, live transaction, archived agent or submission was used. Repeated contract variants do not estimate live performance.
