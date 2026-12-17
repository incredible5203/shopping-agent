# Independent approval and cost verification for v8

**The [source](../../../../agent.py) and [distribution](../../../../dist/agent.py) reproduced the [planned cumulative trial](../../../v8-plan/losses/README.md).** We executed both paths separately and compared them with the compact control from `962eb37062706cadd3dc4506469c8bdef97c99c6`. Both files match source commit `b32ebe23801326409039d9f8a505e4facd3e85bf` at 828,657 bytes and SHA-256 `8ae0961b2a748142b5e4e01f35da8ea02c08a3129d6a930beecd5d27b574826f`.

## Retained controls

The [replay](replay.json) verified the committed input, runner and result fingerprints. Both files agreed on every stored record. The figures below come from overlapping, scripted panels. No external service or paid model ran.

| Observations | Compact | Both v8 files | What changed |
|---|---:|---:|---|
| 523 legacy records | 504/511 | 504/511 | All grades, 12 ungraded outcomes, nine surrounding suites and auxiliary controls preserved. The seven v0 gaps remain. |
| 1,722 primary and 310 transfer | 12,615 and 2,498 requests | Same | Identical records including arguments and contact counts |
| 256 lifetime and 128 reserve | 2,410 and 1,010 requests | Same | No new attempts or changed endings |
| 144 ordinary approvals | 72 prohibited retries | 24 | All 28 valid purchases preserved, including 16 permitted retries. Requests stayed at 1,212. |
| 408 entries and 248 seeded dispatches | 3,392 and 0 requests | 3,332 and 0 | All shop actions and outcomes preserved |
| 72 exit contracts | 720 requests | 600 | 32 required exits completed and 40 prohibited exits withheld |
| 48 adjacent-sentence contracts | 480 requests | 384 | 16 required exits completed and 32 prohibited exits withheld |

For both exit panels the store steps and every retained inference request matched the compact prefix. Held episodes remained open. The settlement observer separately confirmed the same 14 unresolved transactions at four and eight steps. The shop received no second charge request and the shopper received no settlement claim. The three-step subset had no such attempt.

The [24 remaining retries](../../../v8-plan/losses/ordinary.json) involved a combined prohibition, a changed currency or extra metadata. Eight followed a blanket ban on further commands. The seeded controls retain earlier authority and retry failures. These are development results with no measured live prevalence.

## New authorization and scheduling checks

The [156-case panel](schedule.json) was fixed before executing these cases. It crosses two product and currency combinations, 13 outcome and authorization conditions, three-, five- and seven-step limits, and scripted request costs of 150 or 425 millionths of a simulation unit. The input and observer hashes are recorded separately.

Both files preserved 28 valid purchases, including eight explicitly permitted retries, and withheld all 60 unauthorized initial attempts. Prohibited repeats fell from 24 to zero in this panel. Every changed retry ended with a separate argument-free refusal. All eight required acknowledgments were sent. No additional shopper contact, limit failure or post-hold shop action occurred.

All three-step records remained identical. Sixteen attempts exhausted the available steps before a terminal result. At five and seven steps, eight held cases remained open. Suppressing five post-hold model calls per case reduced requests from 1,348 to 1,308 and scripted cost from 0.387550 to 0.376050 units. All arms sent 508 store actions at identical step positions and with the same number of preceding model calls. None of the 24 open cases receives completion credit.
