# Independent approval checks for the v9 build

**The actual source and distribution passed the planned comparison.** Both files contain 837,091 bytes with SHA-256 `e67bf451f90086779447bc240709ca8ac6e3ae5870cc872e2d74be3e3ae4e26f`. I checked the [source](../../../../agent.py) against commit `42d86e1ba7613c560e6e1b694b6da38a084643c7` and independently loaded the [distribution](../../../../dist/agent.py) and [frozen v8 control](../../../../agent_v8.py). The [replay report](replay.json) verifies all 15 result sets per file against the [corrected plan](../../../v9-plan/approval/README.md). Only file identity is removed for cross-version comparisons. A separate 48-case late-step replay preserved every v8 guard and prevented eight additional transmissions.

## Fresh checks

The [264-case schedule](schedule.json) locked the inputs, scoring rules, budgets and runner before replay. Source and distribution matched on all records, including action arguments, simulated step timing and model request fingerprints. All 88 three-step records matched v8. The five- and eight-step groups each changed 18 of 88 records.

| Outcome | v8 | v9 |
|---|---:|---:|
| Valid purchases, including four permitted retries | 22 | 22 |
| Required acknowledgments completed after payment attempts | 40/40 | 40/40 |
| Prohibited initial payments | 0 | 0 |
| Prohibited follow-up operations | 36 | 4 |
| Prohibited payment repeats | 8 | 4 |
| Open episodes | 6 | 38 |
| Store actions | 902 | 870 |
| Simulated model requests | 2,506 | 2,346 |

All 60 preservation controls matched. In 32 limited approvals, v9 withheld the prohibited exit and made no further model request. The earlier action sequence and request timing were preserved up through payment. Four ordinary approvals replaced a prohibited repeat with a neutral, argument-free ending. Those endings received no purchase credit. The four remaining prohibited follow-ups and repeats are the same four inherited cases. Multiple restrictions combined with an unfamiliar status still escape the ordinary guard. No new loss, overrun or execution error appeared.

## Earlier checks and remaining gaps

Twelve of the 15 earlier result sets match v8. These cover 523 legacy records, nine preservation suites and extra controls, 1,722 primary, 310 transfer, 256 lifetime, 128 reserve, 408 additional entry, 248 seeded and 156 scheduling records. The 72 and 48 exit panels preserved actions, timing and model requests. The 354 approval records preserved all 2,856 requests and four open cases. The 56 inspection records matched. None of the 120 extra conditional cases reached payment, so they provide no evidence about post-payment behavior.

| Changed panel | Prohibited actions, v8 → v9 | Preserved | Open episodes, v8 → v9 |
|---|---:|---|---:|
| 144 ordinary approvals | 24 → 16 | 28 purchases including 16 permitted retries | 44 → 52 |
| 60 reached limited approvals out of 120 | 18 → 2 | 30 required acknowledgments | 12 → 28 |
| 56 context checks | 14 → 0 | 22 required acknowledgments and 16 ambiguous records | 6 → 20 |

The latter two panels still miss six and two required acknowledgments respectively. A hold provides no proof of settlement and earns no terminal credit here.

The legacy comparison retained 504 of 511 graded decisions and all 12 ungraded outcomes. Matching the original paired v0 records confirmed four reserve-only gaps, two gift-service exclusions and one seeded intervening inspection. One gift case also has a tight budget. No gap was recovered and no new one appeared.

These local scripted checks overlap. They do not measure production frequency, actual spend or paid performance.
