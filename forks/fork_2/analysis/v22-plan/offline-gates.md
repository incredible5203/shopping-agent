# Fork 2 v22 offline verification

The December 16 revised plan is the decision record. The starting working
source and frozen v21 both have SHA-256
`68b816451ce4161d27cac5efa0591e669c15eb4d371e5bea4b997fc4ad45dd08`.
Frozen v18 has SHA-256
`9ea1bde8769a937686a5c316140eea3629138006986c6cf15c098f341716b8d7`.
Preserve the original v21 fixtures and store. Run those and the versioned
v22 fixtures on both frozen inputs. Record historical failures and missing
interfaces separately from candidate failures. Run the new checkout C group
both alone and in the full group set and compare its individual results.

| Area | Pass criteria |
|---|---|
| Q | The first retry is unchanged. Record the actual sent properties, delivery and pacing evidence, the next item and question, any displaced question, and the final outcome. Ask one unsettled deferred property per free turn and preserve all reserves. Unpaced controls have identical action sequences. A changed model request ends recorded playback. |
| P | Count checkout attempts at the scripted store. Zero invalid dispatches after a known refusal, on retries, or on the last action. Every refused attempt is processed once before the next dispatch. Required consent is affirmative and current. Notification and veto keep their own contracts. Affordable controls complete. A3 has a terminal outcome. |
| Money | Amount, unit, strictness, scope and shopper wording support each active limit. A compatible new instruction replaces the earlier limit on that scope. Explicit limits can be zero. Ambiguity blocks only candidates that may violate a supported reading. Compare against payable evidence, including known mandatory fees. |
| R′ | No retry on stale affected evidence. Affected lines can be reused after a positive refresh. Only identified store evidence may exclude stock. A substitute above the previous subtotal remains eligible under the shopper's actual cap. Unknown refresh outcomes stay unknown. |
| L | Small-basket result matches exhaustive held-first, distinct-first, cost and tuple ordering. For eleven items, at most 50,000 expanded nodes, one second, and 64 MiB added working memory. An interrupted or reserve-limited attempt records an unknown outcome. |

For race replay, label outcomes `valid`, `invalid`, or `unknown` before
replay, grouping equivalent tasks and refusal templates across races 49–54.
An invalid label requires source evidence of a violated purchase requirement.
A valid label requires a proven correct purchase on current evidence. Keep
unknown cases and duplicates visible, use both specified step counts, and
separately report prevented violations and lost proven purchases. Race 55
already appears in the repository's readout, so its status as an untouched
evaluation set must be established for the particular analysis before use.

The Q test arm is separate from the working agent until the P1 pair set and
adoption criteria in the revised plan are satisfied. Controlled fixtures can
demonstrate behavior. A measured benefit requires that paired result. Paid
phases, freeze and submission each require their own authorization.

## Baseline observations

On frozen v21 the unchanged v21 suite passed 42 of 42. The first 32 v22
checkout cases passed 12. Several v18 cases fail because their v21 fixture
calls use interfaces that v18 predates, including `starved` and
`checkout_refused`. The small-basket comparisons pass on frozen v21, while
v18 differs on distinctness, cost ties and some recorded limits. The
large-basket cases are skipped on the frozen agents to avoid running the
unbounded enumeration.

Run the separate outage probe with `python3 -I -B
forks/fork_2/analysis/v22-plan/outage_probe.py forks/fork_2/agent_v21.py` from
the repository root. In both arms the shopper answered once and the model
returned six scripted 503 responses with inference spend below the search
trigger. `code_pass()` made zero calls. The original finishing path declined.
The comparison used one search before finishing, retained the checkout
reserve and bought the eligible 1,500 line. This synthetic witness shows the
effect of the spend predicate in this case. It does not measure typical
recovery or change the search policy.
