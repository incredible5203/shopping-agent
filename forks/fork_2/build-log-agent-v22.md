# Fork 2 v22 working build · December 16, 2026

The [revised plan](update-plan-agent-v22-2026-12-16.md) starts at frozen v21,
SHA-256 `68b816451ce4161d27cac5efa0591e669c15eb4d371e5bea4b997fc4ad45dd08`.
The working source matched that artifact before edits. The [offline gate
record](analysis/v22-plan/offline-gates.md) defines the checkout and basket
criteria. Commit `b1f86a033` registers those fixtures before the checkout
implementation. The paid phases, v22 freeze, and submission require separate
decisions. The submitted version remains v18.

## P · Dispatch checks and current spending instructions

The common store dispatch classifies the ending call from the tool and its
arguments. It evaluates the current cart, applicable spending instructions,
and outstanding checkout duties before every purchase. Refusal state is
recorded at the store return before another dispatch. A decision exception
keeps explicit decline available. The shopper's spending instructions carry
their source text, monetary unit, scope, comparison, and turn in revision
order. A current payable total uses the cart's reported charges when present.

The first P build compiled from strict UTF-8 at 814,834 bytes. It passed
all 32 versioned checkout cases and all seven approval cases in the isolated
group. The unchanged historical suite moved from 42/42 to 38/42. The three
historical C expectations dispatch after an empty or polite reply even
though the brief demands explicit agreement. The fourth expects the agent
to order the 1,500 line under the shopper's 1,200 ceiling. The P build
declined those four purchases. The original expectations remain recorded
in their original fixtures.

## R′ · Refresh after checkout refusals

The [refresh controls](checks/v22_refusal_store.py) were committed at
`458ab19b8` before R′. The working build passed all eight. Frozen v21 passed
none of the refresh requirements. Frozen v18 predates the `starved` test
entrypoint, so the comparisons through that fixture are unavailable for it.

The working build refreshed a cheaper original line and bought a 1,700
replacement within a 2,000 cap after the original 1,500 line rose to 2,300.
It also repaired compound stock and budget refusals in both clause orders.
An unavailable tool or an unusable reply left the original line pending.
An uncertain stock report did not exclude a line confirmed available by
the listing tool. The versioned P suite stayed at 32/32 and the historical
suite retained the four explained differences above.

A ninth control confirmed that a 1,700 alternative remains available when
the refused line has no refresh tool. The current line stays pending and
the alternative still passes the shopper's 2,000 cap.

## L · Bounded basket selection

All 80 small comparisons matched the exhaustive reference. The three
additional cases exercised an 11-item solution, a search reaching 50,000
expanded nodes, and an immediate stop to preserve the finish reserve. The
50,000-node case used 4,752 bytes of added traced memory and 0.165 seconds
in the final local run. Both stopped searches recorded unknown feasibility.

The first strict replay also exposed an exception when an initial spending
instruction held the order and the later-limit field had never been set.
The working candidate now handles that case and uses established limits
when evaluating replacement baskets. M16 buys a 1,300 alternative when the
held 1,500 line equals a strict upper bound. The final targeted runs passed
33 checkout cases, nine refresh cases, and 83 basket cases. The seven
approval cases had identical results in the full and filtered runs.

## Isolated Q trial

The [Q builder](analysis/v22-plan/make_q.py) starts from verified frozen v21.
It produced 803,780 bytes, SHA-256
`dfe73fd0ec8ffce3de2fc5e6e96f992d38a85f5929045771cd51ccce08b7a031`.
The trial passed all 16 scripted cases, including exact question targets,
shortened lists, duplicate properties on separate items, interruption,
partial replies, and a reserved approval message. Both frozen inputs
passed the historical checks in the same fixture.

The scripted benefit and displacement are both observable. On one
basket Q hears the material requirement on the cardigan and buys the
matching line. On the competing case it spends the last free question on
the cardigan and misses the hoodie material requirement. Of the 16 KL6
recordings, 15 reproduced natively and had identical actions in the Q arm.
The remaining episode differed during native playback and has no Q verdict.
The working v22 candidate keeps v21's question policy. Q's adoption awaits
the separately authorized P1 paired run and the revised plan's guardrails.

## Corrections from recorded playback and the cart contract

In the first complete replay, the six-item basket shared by K6 seed 3 and
KP6 seed 0 lost two complete purchases. The shopper had provided an independent
cap for each of the six items. The ledger had applied the last cap to the
whole basket. The correction carries explicit item headings across the
following sentences and preserves independently bound item budgets when
the headings are absent. An explicit overall budget remains independent.
The recorded budgets use US cents. The corrected candidate retains that
unit as context for otherwise unlabeled scalar amounts, and both recorded
baskets again have all six goals correct with identical store actions.

The replica trolley view exposes line `id`, `qty`, and `price`, and a
`grand_total_cost`. The final refresh uses the existing quantity reader and
matches actual line IDs and quantities before accepting a refreshed cart
total. R10 covers the trolley view as the sole refresh source. M21 covers a
payable total above the cap despite line prices below it.

Independent review also reproduced a conditional yes being accepted when the
gate model was unavailable. The corrected guard waits on a conditional reply.
C17 declines the unmet silk condition. C18 purchases after unconditional
consent under the same scripted model outage.

The historical approval controls distinguish veto duties from explicit
consent. A change-specific veto message can clear a duty when it presents
the current basket and the shopper does not veto it. New requirements in
such a reply still need evidence for the same basket and payable amount.
The authority suite returns to 13/13, and the historical price-change duty
control again completes the order. The explicit-approval test still holds
the unmet condition.

The build produces 825,976 strict UTF-8 bytes at SHA-256
`485a92163200848e6c7c2253e71c3245e983e34b7a157b5aaa42d2078abc95c0`.
The [build report](analysis/v22-plan/build-gate-485a9216.json) passes the
size, static and similarity checks. `dist/agent.py` holds the same working
bytes. The frozen v18 and v21 files retain their original SHA-256 values.
The team comparison on those same working bytes found zero shared functions
and zero shared prompt paragraphs beyond public inheritance.
The final targeted runs passed 41 checkout cases, 10 refresh cases and 83
basket cases. The 10 approval cases agree in isolated and full runs. The
original v21 fixture retains the four explained expectation differences.

The older F9 checkout recovery control expects two attempts at the same
basket when the store refuses the first without a usable reason or cap.
The new dispatch holds that unchanged basket and ends explicitly. The
v19 spend-guard observations in the control remain separate from that
checkout expectation. Existing historical choose-stage misses are still
visible in `process_steps.py` and `purchase_validation.py`.

The 50 existing fork checks returned the same process exit statuses as
frozen v21. Forty-seven exited successfully and the same three returned
nonzero on both sources. Subcase counts changed in four scripts. The two
decreases are the older over-limit and identical-basket retry expectations
explained above. `purchase_validation.py` increased from 2/7 to 4/7 and
`review_v10_cases.py` increased from 12/25 to 13/25.

The repository-wide private suite did not pass. Collection from the root
picked up archived tests that require absent evidence inputs. A run scoped
to `tests/` reached 509 passes before the first failure in
`test_mixed_candidate_parity.py`. Its independent mixed agent called
`SetCart`, which that test world did not accept. The fork update does not
edit the mixed agent or its test fixtures.

## Development replay sample

The [label record](analysis/v22-plan/race-label-summary.jsonl) groups
recorded requests by task identity, since the public request text is absent,
and groups checkout refusals by template. It contains 5,263 passing placed
orders marked valid and 15,797 unknown outcomes. No faulty order was proved
under the narrow preregistered invalid-order rule. This is a label coverage
limit.

The [final stock playback](analysis/v22-plan/stock-replay-485a9216.out)
compares 192 task-stratified pairs across races 49–54 at the recorded end
reserve and at 20 steps. Every paired outcome matches frozen v21 at both
limits. The older instrument exercises inventory and ending behavior with
reconstructed observations. Payment, consent and unseen-race performance
require their own evidence. Race 55 has already been inspected for this
line and was kept out of the untouched evaluation.

## Strict replay of recorded model responses

The [replay record](analysis/v22-plan/recorded-replay-485a9216.jsonl) covers
110 episodes in 21 archived runs. Native playback reproduced 99 episodes.
Eight failed the native comparison and three had truncated responses.
Of the 99 reproducible episodes, the candidate kept the tools and ending
identical in 41. It stopped before reusing a mismatched model response in
56. The two remaining cases are from the F checkout-event recordings.

- KE6 seed 1 read the affected offer again before ordering. Its per-goal
  outcomes were unchanged, including the original undiscovered requirement.
- KE6 seed 3 changed a cart line after refusal and completed all six goals.
  The F purchase had missed one goal. Frozen G declined on that F recording.

Neither changed ending lost a complete recorded basket. Episodes stopped
on a changed request have no candidate ending from this test. Only the
KE6 runs recorded on G can serve as the G paid-phase baseline.

## Model outage probe

The [offline probe](analysis/v22-plan/outage_probe.py) reproduced a skipped
recovery search on v21 after a scripted 503. With one search and the
finishing reserve preserved, the comparison found the requested listing and
ordered it. This probe changes no production search logic.
