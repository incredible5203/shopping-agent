# fork_3 v8 checkout recovery

December 16, 2026 · [Plan](update-plan-agent-v8-recovery-2026-12-16.md) · [Verification and reproduction](analysis/v8-recovery/README.md) · [Previous repair](build-log-agent-v8-repair.md)

**Decision — keep the new build isolated.** The checkout recovery candidate is
implemented at `d86e35a34`. It handles all registered controlled refusals and
keeps all 441 ordinary replay passes. Two previously correct orders turn into
declines in the checkout-event replay. Both independent interface comparisons
lose eight correct outcomes. The price veto also fails its real-output audit.
Keep the working source and distribution on the December 16 repair. V7 B
remains the last frozen version. Additional inference cost was $0. No deployment,
version freeze, paid run or submission took place.

## Scope of the implementation

[Rebuild](analysis/v8-recovery/build.py) the isolated source from
`4de23a3565886f2b45963efbd74c24bc1f89555f`. The output is 899,686 UTF-8 bytes,
313 bytes below the largest allowed file. The SHA-256 digest is
`edefc6c9688178a6ad67734a81ac95dffa49c9938f6fa0de8ba10c244b7df938`.
The original [source](agent.py) and distribution retain digest
`65c01170c590a3d70f2c04b8f8af3c7b9e4cb08eeee2930ab81e2cb586e937c2`.

- The transport records unresolved delivery and only resends the original step
  and action. The order and interview controllers share this state. A validated
  explicit refusal takes priority over a nested success label. A known empty-cart
  rejection permits a decline. The client timeout is bounded per attempt.
- The purchase path records the attempted items, quantities, prices, terms,
  pending state and approval. It retains separate stock and price warnings.
  A model-suggested ID cannot settle an anonymous multi-line stock event.
  A changed stock field or a specific store notice can identify a sold item.
- The agent checks fresh quotes, receipt quantities, total conflicts and approval
  before sending a replacement order. A zero limit binds. The earlier and final
  budget checks use current prices after a refusal. A quote alone never proves stock.
- The finishing path saves short action budgets for checkout and fallback.
  It attempts an exact-fit repair after confirmed edits and limits repeat attempts.
  The optional same-quantity write was omitted. The original store cannot establish
  that an exploratory write has no side effects.

## Controlled store results

The table uses the **same 36 cases** per route. The model route feeds a scripted
first purchase through the real tool dispatcher. A lost purchase means the store
would have accepted a valid basket, even when the visible evidence or remaining
steps could not justify one.

| Route and build | Correct purchases | Correct declines | Wrong orders | Missing endings | Lost purchases | Raw correct |
|---|---:|---:|---:|---:|---:|---:|
| Finish, repair | 8 | 5 | 14 | 9 | 0 | 13 |
| Finish, recovery | 8 | 16 | 0 | 0 | 12 | 24 |
| Model, repair | 10 | 6 | 20 | 0 | 0 | 16 |
| Model, recovery | 8 | 16 | 0 | 0 | 12 | 24 |

The finish route recovered two purchases and lost two. The losses
`refusal-0-05-2` and `refusal-0-05-10` followed an unspecified price increase
without a price reader. The old regression comparison returns **34/36**.
Retaining both purchases would send the same order in the paired over-cap
stores. The [registered policy](analysis/v8-recovery-plan/README.md) instead
requires a decline in those cases. The new policy checks pass **36/36**.
The raw grade remains **24/36**. Switching only the long no-page trials to an
authoritative cart view yields 26/36 with either price or stock, and 28/36 with both.

Each route passed all 202 checks including the original 36. Each had 72 valid
orders, 79 correct declines, 38 lost purchases and 13 expected missing endings.
Nine one-step attempts, three zero-allowance events and the last-step refusal
in the exact-fit pair explain the 13. No unsafe order was sent in either
controlled route. The [finish](analysis/v8-recovery/out/finish.json) and
[model](analysis/v8-recovery/out/model.json) ledgers retain the outcomes by ID.

## Recorded behavior and release blocks

**Ordinary history.** [Replay](analysis/v8-recovery/out/replay.json) matched all
8,207 recorded model requests across 634 episodes. All 441 passes survived,
including B's 118. The sweater overpurchase still ends in a decline. The TV
order remains correct. Four additional histories used fewer optional reads.
The accepted items, quantities, charges, verdicts and model requests were
unchanged. The reader reports those four differences for review.

**Checkout events.** [Recorded event comparison](analysis/v8-recovery/out/archived.json)
scored 72/104 on recovery and 103/104 on the repair. Of 71 common pairs,
35 remained correct, 34 remained incorrect and two correct orders became
declines. Both losses followed price notices. They occurred in
`v6/KE2/t-56b3551396+t-58da11237f` and
`v7C/KE3/t-4818b794cc+t-4c419a2ae3+t-52bddabbe7`. The [follow-up analysis](analysis/v8-recovery-rca/README.md)
corrects the initial reading of the budget field. Both shoppers specified
item limits, even though the agent had no scalar basket limit. The router
limit was 1,500 US cents and the shirt limit was 396. The router's new
charge remained unobserved. The shirt had a confirmed 148-cent cart quote
that conflicted with an older 123-cent listing price.

There were 32 new unscored histories, including 13 previous passes. In 28 the
agent requested another model response and in four the request changed.
One previously unscored case became scorable and failed. Three sold-line
repurchases disappeared on common pairs. There were no sold-line repurchases
in the scored recovery subset. The missing pairs preclude a claim that the
event defect is eliminated across the archive.

**Vetoes.** The [D20 shadow audit](analysis/v8-recovery/out/veto.json) applied
the proposed checks at the repair's realized purchase attempts. Unresolved
price flagged 12 passes and six failures. Ambiguous stock flagged 13 failures,
three passes and two unknowns. No overlap occurred. An ambiguous warning
cannot establish that a specific held line is disqualified. The other new
signals had no exposure. These results do not authorize a hard veto.

**Interfaces.** An independent operator ran [both D43 scripts](analysis/v8-recovery/out/interfaces.json)
on 360 protected pairs each. In each script 15 declines became stops, including
eight correct declines. The no-action script fell from 310 to 302 correct out
of 720. The one-search script fell from 451 to 443. Its 203 purchases, 141
correct purchases, 62 wrong orders and 31 process misses were unchanged.
Both scripts had zero invalid calls, hangs and execution errors. A public
review reproduced omitted shared-ending parameters and unsupported yes/no
purchase modes. The fixes passed 80 independent controls. The protected
regression remained. Its specific mechanism is unresolved.

**Evaluation status.** KL playback retained the original 11/22 and the two
local refusals. It remains below the 12/22 minimum. No new score was measured.
J5, D37 and paid CE remain pending. A follow-up should distinguish price-sensitive
requirements from general warnings, establish payable amounts without unsafe
writes, and resolve the remaining shared-ending failures using independent
public controls. Do not promote this candidate on the controlled results alone.
