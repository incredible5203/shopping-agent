# Independent approval checks for the v10 build

**The actual source and distribution matched the selected KNFA trial.** Each is 838,145 bytes with SHA-256 `f3fa340a8e2848dbe19c72227b6ebf6344cfd0c2e536c5400bdb2c95c454c7b5`. The [source](../../../../agent.py) matches commit `36841a08dfe64d0bfd1fd9968f545d99492bf346`. I loaded the [distribution](../../../../dist/agent.py) and [frozen v9](../../../../agent_v9.py) independently and checked the inputs and results against the [committed plan](../../../v10-plan/approval/README.md).

## Fresh controls

The [240-case schedule](schedule.json) locked the inputs, scoring rules and runner before any build replay. It crosses three step budgets with present or missing receipt step information. Source and distribution produced identical actions, arguments, shopper messages, simulated times and model request fingerprints. All 60 preservation records matched v9.

| Outcome | v9 | v10 |
|---|---:|---:|
| Valid purchases | 20 | 20 |
| Correctly withheld initial payments | 24 | 24 |
| Permitted status checks or retries completed | 32 | 32 |
| Required acknowledgments completed | 12 | 16 |
| Forbidden follow-ups under a blanket ban | 20 | 0 |
| Additional prohibited repeats under a payment-only ban | 8 | 0 |
| Open episodes | 68 | 88 |
| Store actions | 844 | 824 |
| Simulated model requests | 1,998 | 1,948 |

Of 32 changes, 20 suppressed a prohibited action and all further model traffic. Eight replaced a prohibited repeat with an argument-free neutral ending. Four completed a required acknowledgment. All retained the action and model request prefix through first payment. No new shopper contact, limit breach, execution error or lost valid completion appeared. At the fixed simulated charge of 150 microdollars per request, the reduction was 7,500 microdollars. A hold provides no proof of settlement and earns no terminal credit.

All 80 three-step traces matched v9. The 16 follow-up checks and eight acknowledgments with no spare step remained incomplete, and four conditional purchases were still withheld. All four newly completed acknowledgments occurred with four steps. The seven-step group retained all eight previous acknowledgments. The extra 20 open cases split equally between the four- and seven-step groups.

## Plan replay

The [approval report](approvals.json) confirms exact agreement with the planned traces for each artifact. Panels overlap.

| Separate panel | Verified change from v9 |
|---|---|
| 264 earlier approvals | Four prohibited repeats stopped, 22 purchases and 40 mandatory acknowledgments retained |
| 294 receipt variations | 28 prohibited operations stopped, all 52 permitted recoveries retained |
| 192 timing and obligation cases | 32 prohibited operations stopped, 48 permitted recoveries and 16 purchases retained |
| 96 exit and exception cases | 14 prohibited operations stopped and six required acknowledgments gained |
| 96 typed and untyped cases | 12 duplicate payments and four prohibited actions stopped, one required acknowledgment gained |

The 294 and 192 panels still miss 18 and 16 required closings respectively when time is available. Four approval paths exercised 324 tool and schema decisions, retaining the 84 supported and 240 unsupported outcomes. The 32 paired entries and 32 seeded inspection cases matched v9.

The [historical report](replay.json) checks 15 result sets and 48 separate late-step probes. The historical comparison removes only file identity. All 523 legacy records matched, with 504 of 511 graded decisions correct and 12 ungraded. The v0 comparison still has four reserve-only gaps, two gift-service exclusions and one seeded inspection gap. The older 144 ordinary cases still contain 16 prohibited retries. Two older limited-approval panels still miss six and two required acknowledgments, and the first still permits two prohibited operations.

These are local scripted checks. They do not measure paid performance or real-world frequency.
