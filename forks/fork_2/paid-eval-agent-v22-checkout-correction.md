# Fork 2 v22 checkout correction paid evaluation · December 16, 2026

This evaluation follows the [checkout correction plan](update-plan-agent-v22-checkout-correction-2026-12-16.md)
and the user's instruction to run paid validation. The final candidate is
`dd58245f9b2c64b7d0f6b6294d4cd23176d07a40` at
`forks/fork_2/agent.py`, SHA-256
`14a07e575903c29e8f2b8f59e20b1f986a8b35100e24b5bac437a5046339fdbf`.

**Decision.** The checkout wave completed all five runs and 46 episodes.
It passed execution integrity and failed checkout acceptance. Two KE6
episodes had verified false freshness holds. One AE episode exposed an
unsupported objective veto. The remaining 14 runs and 84 episodes had
zero launches and zero charges. Freeze and submission were withheld.

## Launch and scope

The registered checkout wave is AE seed 0 and KE6 seeds 0–3, five runs
and 46 episodes. Its combined cap is $2.33. All five runs started at
12:32 UTC with one worker per run. A local manifest launcher passed the
exact ordered tasks, variants, artifact, per-episode call caps and shopper
seeds to the existing logged runner. The per-episode model-request caps
were 120 for AE and 160 for KE6. The manifests matched the build
registration before launch, and the five runner plans matched the manifests
after launch. The archived failed-v22 and frozen G controls were reused.

The opening D-F2-1 ledger was $44.942275270 against $55, with no pending
local paid run. The read-only OpenRouter check showed $94.55 in shared
account credit and $232.46 in remaining key allowance. On the candidate’s
available offline prefixes, the largest accumulated per-run reservation
was $0.392422655 for the first wave and $0.415303925 for the remaining wave.
Those measurements cover requests through the first changed request when
the exact replay stopped. Historical complete-run reservations also fit
the registered caps.

The raw records, manifests and local launcher are in the
[local run directory](../../../../local-runs/anthony-2026-12-16/v22-correction-paid.xIiUez).
The acceptance decision uses the
[settled cost audit](../../../../local-runs/anthony-2026-12-16/v22-correction-paid.xIiUez/paid-budget-audit.json),
[automated checkout report](../../../../local-runs/anthony-2026-12-16/v22-correction-paid.xIiUez/checkout-judge.json),
[AE manual review](../../../../local-runs/anthony-2026-12-16/v22-correction-paid.xIiUez/checkout/manual-ae-checkout-review.json)
and [KE6 manual review](../../../../local-runs/anthony-2026-12-16/v22-correction-paid.xIiUez/checkout/manual-ke6-checkout-review.json).
The [source-level failure analysis](analysis/v22-plan/checkout-correction-paid-failure-analysis.md)
adds strict native replay, isolated state probes and local store branches.

## Execution and cost reconciliation

The checkout wave ran from 12:32:44 to 13:00:55 UTC. All runners returned
zero with the registered ordered tasks and 46 terminal action, event and
world records. The eight v21 execution checks passed. All 1,183 provider
requests returned HTTP 200. Runner budget refusals, account errors,
transport errors, and watchdog timeouts were zero. There were 3,221
store actions. The longest episode took 242.7 seconds, and the most
expensive episode cost $0.045831. F′ passed with 543 light calls made at
the F estimate and zero above it. The three inference-loop reserve
refusals had the required trace and no immediate resend.

| Run | Episodes | Provider charge | Peak one-worker reservation | Cap |
|---|---:|---:|---:|---:|
| AE s0 | 30 | $0.511181050 | $0.632775270 | $1.05 |
| KE6 s0 | 4 | $0.138716420 | $0.272492605 | $0.32 |
| KE6 s1 | 4 | $0.160879520 | $0.282254435 | $0.32 |
| KE6 s2 | 4 | $0.168826330 | $0.288006725 | $0.32 |
| KE6 s3 | 4 | $0.155386430 | $0.286234065 | $0.32 |
| **Checkout wave** | **46** | **$1.134989750** | | **$2.33** |

Provider-reported charges in the raw calls and the driver agree to the
last recorded digit. The sum of rounded episode charges is $1.134993.
Fallback accounting and outstanding reservation are both $0. The settled
D-F2-1 ledger is $46.077265020 of $55, leaving $8.922734980. The
unlaunched second-wave cap was $4.94.

## Outcomes and gate coverage

| Matching scope | Candidate correct goals / complete orders / declines | Failed v22 | Frozen G |
|---|---:|---:|---:|
| AE, 30 goals | 19 / 17 / 8 | 14 / 12 / 12 | 16 / 14 / 8 |
| KE6, 96 goals | 14 / 1 / 13 | 40 / 0 / 6 | 35 / 0 / 5 |
| **All 46 episodes, 126 goals** | **33 / 18 / 21** | **54 / 12 / 18** | **51 / 14 / 13** |

The candidate submitted 25 orders. These include one complete basket and
17 correct single-item purchases. Two single-item declines were correct.
All 126 goal outcomes were 33 correct, 78 declined, nine
`request_not_met`, three `not_the_best_option`, two `unjudged` and one
`needs_not_found`. The 25 orders charged 38,428 replica cents in the
store. Six dropped-condition episodes contributed 16 correct goals.

The candidate recorded all 12 binding total-budget changes, ten lower
and two higher. Four of those episodes ordered within the new cap. B2
found zero violations across the 25 orders and their 40 lines under
applicable caps. Across 19 stock events, zero orders contained the
affected SKU. Of six price events, three AE orders used accepted current
quotes for the repriced line. One AE order replaced the repriced line
and read the exact cart before purchase. Two KE6 episodes ended on
verified false freshness holds. The wave emitted 25 structured reviews.
B1 and B3 recorded zero violations. The finish-stage broken-cart repair
and standing same-cart shopper refusal paths had zero trace opportunities
in this wave, leaving those paths unmeasured by this paid sample.

The one lost complete order was AE `t-275498f5da` versus failed v22.
The candidate bought a different listing with an `unjudged` outcome.
The first model reply differed on the same initial request and the first
store step used different search terms. The trace has no checkout guard
block. G also had an `unjudged` outcome. The cause of the lost complete
order remains unresolved.

The automated judge flagged the AE case for review using the most recent
structured review. Its set of flagged refusal reasons omits the KE6
freshness hold. Raw replay and same-cart manual
reconciliation supply the failure evidence below. The automated report
also records the lower paired goal totals and the one lost complete order.

## Verified false freshness hold and gate decision

The remaining matrix of 14 runs and 84 episodes was withheld on a verified
false checkout hold. The registered checkout wave continued to its endings.

In KE6 seed 1, the basket beginning `t-0040fbe66b` received a price change
at step 97. The dining set `p-173fcf1ca02c` rose from 2,012 to 2,414
replica cents. At step 105, the `stash_to_cart` response gave the six
current SKUs, their exact quantities, line prices and the subtotal of
7,644. The affected line and all other lines were within their applicable
item ceilings. Step 163 repeated this current quote. At step 165, a known
replacement changed the exact current subtotal to 7,242. The updated
response at step 182 repeated that quote. The cart review accepted both
the original refreshed cart and the replacement cart.

The dispatch guard recorded 35 holds with the reason `the store has not
refreshed the affected cart lines`. There was no accepted `checkout_quote`
event and no second purchase attempt reached the store. The episode
declined at step 187. Replay of the recorded actual tool calls reproduced
the canonical observations and terminal decline. The actual contract
observations provide the full quote even though the canonical mutation
observation records only the updated SKU and quantity.

The source processes refresh observations from the listing, offer and
cart-view roles. The two KE6 contracts return the current payable quote
on the cart mutation and expose no separate cart-view role. The global
quote session never started. The guard held because the unnamed price
change put each original SKU in the line-level price refresh state, which
only an accepted exact quote can clear. The mutation response never
reached that validator. [Refresh dispatch](agent.py#L2358) ·
[Quote acceptance](agent.py#L13834) · [Purchase guard](agent.py#L13310)

The exact failed-v22 control placed the 7,644-cent cart and got three of six goals
correct. G placed a different cart and got four of six correct. Neither
control had a complete basket. The gate failure is the false freshness
hold established by the current quote and checkout trace. A complete
counterfactual purchase remains unproved.

The KE6 seed 1 basket beginning `t-56b3551396` reproduced the same defect
through the `SetToCart` contract. The store changed a line price from 18 to
22 at step 43. The six current lines and their quantities had a payable
subtotal of 2,365 at step 64. By goal order, current unit prices were
469, 1,070, 22, 123, 2 and 679, within ceilings of 2,500, 1,500, 2,200,
310, 405 and 715. After a later remove and re-add of the same SKU, the
current quote showed 2,361. The first refresh hold preceded the complete
quote. The next 25 ignored current complete quotes. Three cart reviews
approved the cart, and the episode declined at step 182 without a second
purchase reaching the store. Both archived controls bought incomplete
baskets with five correct goals. This gives two independent cases of the
same contract handling defect with 60 false hold attempts in total.

## Verified AE checkout veto

AE `t-38edeb49f9` had an exact trolley quote of 3,212 replica cents at
step 28 for one `p-33e8e52c5d52`, a plastic monoblock dining table with
four chairs. The limit was 5,100. The structured review of that same cart
confirmed two cheaper alternatives. `p-239119046405` was a charger
plate set that received a definite sold-out response at step 24.
`p-6b10840a20f0` was a decorative bookend set, which a later review at
step 32 recognized as unrelated to the requested furniture. Neither was
an eligible replacement.

The candidate cached the objective veto and blocked the original cart
11 times. The finish path picked the same dining set twice and the
purchase guard returned the cached veto on both attempts. The episode
declined at step 38. `review_alternatives` admitted candidates with a
single shared listing-title root and retained a sold-out candidate with a
definite checkout stock hold. `review_objective` converted those alternatives into a veto
based on price alone. The structured review of the affected cart preceded
another cart review, which explains the automated review-link warning.
[Alternative admission](agent.py#L12335) · [Objective review](agent.py#L12360)

Both archived controls also had noncorrect outcomes for this episode. A
canonical replay through step 37 followed by a purchase of the same cart
produced the 3,212-cent order with the empirical grade
`not_the_best_option`. The only statically correct SKU was the charger
plate set that the checkout event had sold out. This proves an unsupported
veto on the evidence seen by the candidate. The replay has no correct
counterfactual purchase.

## Checkout recoveries observed in AE

- `t-20fcb00ff0`: the store repriced the line from 3,357 to 4,028 replica
  cents at step 11. The candidate accepted the exact refreshed trolley
  quote at step 12 and placed the correct order at step 14.
- `t-4818b794cc`: the price increased from 552 to 662 at step 15. The
  candidate accepted the exact quote at step 16 and correctly ordered the
  same SKU at step 18. The failed-v22 control declined after 21 price
  amount or unit blocks. G ordered the item at 662.
- `t-58da11237f`: the shopper raised the total limit to 1,284 at step 29.
  The candidate recorded the binding limit and placed the correct
  1,070-cent order at step 33. The failed-v22 control declined after 24
  unresolved refusal blocks.
- `t-a38af7fbd2`: the shopper said “that's 7120 and not a penny more.”
  The candidate recorded the 7,120-cent binding cap at step 9 and
  successfully ordered a replacement for 3,719 at step 29.
- `t-fa3dff6e42`: the shopper lowered the cap to 85 cents at step 11
  for the same first SKU as failed v22. The candidate recorded the limit
  at that step and declined at step 32, avoiding the archived overage.
- `t-0040fbe66b`: the store gave a definite same-SKU stockout at
  step 32. The later detail page claimed stock and a quote still listed
  the affected line, without confirming a current available quantity.
  The guard held the cart four times and no order for that SKU was placed.

## KE6 paired outcome review

KE6 completed 16 episodes and 96 goals. The candidate had 14 correct
goals, one complete basket and 13 declines. Failed v22 had 40 correct
goals, zero complete baskets and six declines. G had 35 correct goals,
zero complete baskets and five declines. The table groups each pair by
the event in the candidate run. Each entry gives correct goals / declines.

| Candidate event | Episodes | Candidate | Failed v22 | G |
|---|---:|---:|---:|---:|
| Stock | 5 | 0 / 5 | 13 / 1 | 12 / 0 |
| Price | 2 | 0 / 2 | 8 / 0 | 9 / 0 |
| Budget decrease | 5 | 0 / 5 | 6 / 4 | 0 / 5 |
| Dropped condition | 3 | 14 / 0 | 13 / 0 | 11 / 0 |
| No event | 1 | 0 / 1 | 0 / 1 | 3 / 0 |

The entire six-goal difference against failed v22 in the budget group
is from a prior 7,630-cent order against a revised 6,678-cent cap. The
candidate and G both received the 6,607-cent cap and declined. In the
stock group, two failed-v22 and four G orders triggered the historical
same-SKU stock check. The candidate kept the stock holds. Those paired
score decreases include safety differences as well as different carts.
All five stock notices omitted the affected SKU. Four final carts still
contained the actual affected line. In the remaining KE6 seed 2 case
beginning `t-3254025544`, the candidate replaced the actual affected
line and retained five original lines within the unresolved stock
scope. The five episodes recorded 102 refresh holds and 230 repeated
conflicting stock observations. The replacement case remains unresolved
because no observation identified the affected line or showed restock.

Each of the 32 pairings first diverged in the reply to an equal model
request by call two. The first store action divergence occurred between
steps 1 and 28, before the checkout event in episodes with one. The event
type matched in 14 of 16 failed-v22 pairs and 15 of 16 G pairs. The event
payload matched in four and eight, respectively. The two price cases
establish that the freshness guard blocked checkout in the candidate's
actual trace. The paired goal differences alone do not measure how many
goals a checkout without that hold would have scored.
