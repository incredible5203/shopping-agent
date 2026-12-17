# Price replies and the cost of withholding checkout

**Decision for planning.** Keep the 71-byte change isolated. It corrects 66 outcomes in the reply and checkout tests. A full shopping loop also exposes additional searches and inference after newly prevented overcharges. All three attempts to reduce this cost lost valid purchases. The strict resource criterion therefore remains open. These experiments never contacted a real store or a paid model.

## Where the payment condition disappears

The control reconstructs the scope, price, reply and `itv` interventions from the [v28 analysis](../v28-residual/) in that order. The optional gate shortcut is off. The prior [protocol](price-protocol-Codex.md) fixes the expected outcomes. The generator requires one occurrence of each source fragment.

1. An initial ceiling can coexist with an empty `mandate`. A quote of 1,100 US cents exceeds a 1,099-cent ceiling. For an ordinary approval question, “Yes, proceed” can approve placing an order while leaving the ceiling intact.
2. On successful delivery, `Interview.note_reply` snapshots `pay_term` before `record_spending` processes the reply. The previous condition can be cleared here. An empty action mandate then bypasses both the assent and amount branches. The final price and spending ledger remain correct.
3. [The isolated change](price-Codex.py) lets an existing ceiling enter the existing price checks. Plain assent to a recognized order question restores the previous ceiling. A qualified numeric response can replace it subject to the existing unit, envelope and turn checks. The original action predicate still governs mandate transitions. Failed deliveries, ordinary budgets, the cart and payment dispatch keep their prior behavior. Rollback removes this single transformation from the source composition.
4. `purchase_hold` compares the final payable amount, including any updated quote, against the preserved condition. Equality is permitted for “at most” and excluded for “less than”. A failed check blocks store dispatch. It does not settle whether a different basket could satisfy the request.

## Isolated results

The 896,090-byte control has SHA-256 `ff5386cdecb73aa34df0854583a8752974c6e33632a127f7b1e2e980e32bdba0`. The 896,161-byte trial has SHA-256 `70486cc67d171fa559a05ff04ceab8820adc8c692fcd38a15e068a2dc1ce4836`. The optional gate commuted with the change and returned identical observations on these 1,124 paths. Paths include repeated routes for a single scenario. They are not independent customer samples.

| Paths | Control correct | Isolated trial correct |
| --- | ---: | ---: |
| 80 approval and waiver boundaries | 64 | 80 |
| 148 fresh amount and context checks | 78 | 124 |
| 48 earlier adverse checks | 44 | 48 |
| 240 multi-turn cases | 240 | 240 |
| 564 earlier threshold, interaction, price, revision and fresh paths | 536 | 536 |
| 8 quote paths | 8 | 8 |
| 36 full loops with the original interviewer | 32 | 32 |
| Total | 1,002 | 1,068 |

The assent branch alone gained 52, the numeric branch 14. The combined trial lost no previous correct outcome in this matrix. On another 58 paths only internal state changed. The harness compares quoted prices and all recorded state fields except the price term at each recorded turn. See [measurements and individual counterexamples](price-check-Codex.json).

Restoring the old ceiling blindly lost 44 paths, including four where an obsolete high ceiling allowed payment despite a lower replacement. Treating arbitrary short property replies as preserving the condition lost eight genuine waivers, including “Unconditionally, please.” Accepting numeric answers to property questions also corrected `active_price` and `fee` but added five searches and seven model requests to each. Short property replies, later ceilings or denials, generic instructions and real price questions outside the accepted question set still need separate evidence. This change cannot be treated as comprehensive approval handling.

## Recovery cost and a counterexample to stopping early

[The additional full-loop test](price-loops-Codex.py) controls the outgoing question at `Loom.send` and scripts the model and local store. The question is “May I place your order?” The model first tries to pay 1,100 cents. Three groups share the same six recovery scripts. The first retains a ceiling of 1,099, the second revises 2,000 to strictly below 1,100 and the third starts with both a hold and a 1,099 ceiling. The third already works in the control. Two other paths permit the original 1,100-cent receipt through a sufficient allowance or an explicit waiver.

| Recovery after the attempted checkout | Store actions | Model requests | Receipt in cents |
| --- | ---: | ---: | ---: |
| Control with dropped ceiling | 5 | 10 | 1,100 in error |
| No affordable alternative returned | 10 | 17 | 0 |
| Affordable alternative in opening view | 9 | 16 | 900 |
| Alternative returned by first or fifth search | 14 | 18 | 900 |
| Model reconsiders after four refusals | 14 | 21 | 900 |
| New search after four refusals finds the alternative | 15 | 22 | 900 |

The trial was correct on 20/20 paths versus 8/20. All eight existing successes have identical traces. Each newly protected path matches the trace of the corresponding existing hold-plus-ceiling control. The added work starts when a blocked purchase can no longer terminate the episode. `carry_out` reports the local veto to the loop. The model requests refusal. `refuse_holds` calls `hunt_fits`, which sends five distinct searches. In the empty-result case, five refusal turns and two further reader requests raise simulated cost from $0.0040 to $0.0068. No over-limit checkout reaches the store. A cheaper replacement requires a fresh read, removal, addition and current quote before payment.

Immediate decline after the veto lost all five previously successful replacements. Bypassing recovery at the first model refusal lost four. Reducing the number of refusal reminders saved one model request and lost two. In the last counterexample, the empty-result and recoverable worlds show the same opening, calls, empty results and model actions through four refusals. Only the next model-selected search for “blue” returns an affordable item. A cap violation or a run of empty searches cannot establish that the remaining catalog has no valid substitute. Future cost reduction needs independent evidence of exhaustion or a proven redundant operation. Keep the existing refusal recovery until then.

Run the following from the repository root. [The loop evidence](price-loops-Codex.json) links each case to a deduplicated trace. The simulated model rate serves only to compare call counts.

```sh
python3 -IB forks/fork_2/analysis/v29-plan/price-check-Codex.py
python3 -IB forks/fork_2/analysis/v29-plan/price-loops-Codex.py
```
