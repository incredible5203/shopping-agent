# Fork 2 v22 paid failure analysis

This analysis uses the [paid evaluation](../../paid-eval-agent-v22.md), its
raw store and model records, and the tested candidate at `5d2577ce5` with
SHA-256 `485a92163200848e6c7c2253e71c3245e983e34b7a157b5aaa42d2078abc95c0`.
Store steps below refer to canonical calls. Monetary quantities inside an
episode are in replica US cents. The causal controls use the existing
local scripted store or recorded inputs and make zero inference calls.

## 1. Revised spending authority was lost at the first refusal

The first refused purchase is reported synchronously in `act`, which calls
`checkout_refused` before sending another purchase. The text reached
`record_spending`. The failure starts in the reader, before the final
dispatch guard. The reader recognizes fixed introductions such as “the
new limit is” or “I can spend up to” immediately followed by a figure.
The postposed upper bound in “that's 85 and not a penny more” has no
recognized introduction. In “I can spend up to the amount of 1284 now”
the words between the comparator and the number prevent a match. Both
produce no ledger entry, including no unresolved spending entry.
[Dispatch](../../agent.py#L2332) · [Reader](../../agent.py#L2532)

| Observed checkout wording | Recorded revised total caps | Missing |
|---|---:|---:|
| “the new limit is N in total” | 3 | 0 |
| “that's N and not a penny more” | 0 | 5 |
| “I can spend up to the amount of N now” | 0 | 2 |

`checkout_refused` labels these seven unrecognized notices `other` and
stores the sorted SKU–quantity signature under `refused_orders`. At the
next dispatch, `purchase_hold` recognizes the old signature only.
`spending_hold` evaluates the applicable original limits on a changed
cart. A replacement can therefore clear the refusal without satisfying
the new total cap. When the original SKU stays in the cart, the same
mechanism can block a valid purchase under an increased cap.
[Refusal state](../../agent.py#L13404) · [Final guard](../../agent.py#L13025)

| Case | Point of failure | Ending |
|---|---|---|
| KE6 s3, `t-a38af7fbd2+…` | Step 130 states 6,678. `other` is recorded and there is no revised total. Steps 134–139 exchange three cart lines. | Step 140 charges 7,630, exceeding the cap by 952. G classified its own 6,607 cap as `limit` and declined at step 113. |
| AE, `t-fa3dff6e42` | Step 11 states 85 for the 107-cent cart. The only total in the ledger remains the initial 550. The agent swaps `p-0bebc2462d68` for `p-1984f9244b19`. | Step 30 charges 107, exceeding the cap by 22. G faced the same 85 cap and declined. |
| AE, `t-58da11237f` | The 1,070-cent cart receives a 1,284-cent update at step 31. P2 records `other` and blocks that signature 24 times. | P2 declines at step 38. G bought the same item for 1,070 after the same update. |

In a local control with a 550 initial cap and a 107-cent item, the
recorded 85-cent notice blocked the original cart and allowed a
107-cent replacement. Changing only the wording to “My new total budget
is 85 in total” recorded the new total and blocked both carts. Removing
“the amount of” from the 1,284-cent notice was sufficient for the reader
to record the revision. An 85 mm dimension still yielded no cap. These
controls isolate the reader and refusal-state scope from product choice,
transport and the model. The two paid overspends are the cases in which
this path ended above the cap. The other five misses led to three declines
and two orders within the changed caps.

The broad v21 fallback could read the figures in these two reductions.
It also used a minimum ratio and extracted unqualified numbers, both of
which are known failure sources. The v22 regression concerns coverage of
monetary speech and persistence of unresolved spending scope. A broad
number match would reintroduce a previously demonstrated failure.
[v21 fallback](../../agent_v21.py#L13129) · [Prior probes](limit_history.out)

## 2. Two distinct sources of false checkout holds

### A parsed unit was displaced by the model’s abbreviation

In all seven affected episodes, the shopper’s request produced a ledger
entry in `US CENTS`, and the saved model brief contained `cents`. The
normalizer uppercased the latter to `CENTS`. A numeric tool quote with no
explicit unit falls back through `payable_amount` to the listing unit.
If the listing lacks a unit, `line_money_unit` prefers the brief’s `CENTS`
over the parsed initial `US CENTS`. The guard compares those strings
exactly, so it blocks an otherwise known payable amount before dispatch.
The generic error covers missing amounts and mismatches, concealing which
input actually failed. The brief prompt itself gives “cents” as an example.
[Unit reading](../../agent.py#L2504) · [Fallback order](../../agent.py#L2620) · [Guard](../../agent.py#L2686)

For example `t-4818b794cc` initially quotes 552 under a 1,050-cent cap.
P2 blocks 21 times and declines at step 31. G reached the price event and
bought the same item at 662. In `t-b834e3e526` P2 had G’s 3,212-cent
replacement under 8,450. In `t-e0ee1dc390` it had G’s initial 95-cent
item under 306. These also declined after 18 and 19 blocks respectively.
Across all five AE and two smoke episodes, the same condition accounts
for 120 blocks and seven declines. The offline control preserved every
saved numeric quote and changed only the brief unit to `US CENTS`.
The amount stayed the same and all 120 reproduced holds cleared. This
establishes the guard failure without asserting a counterfactual full
episode outcome or that bare “cents” always denotes US currency.
All seven traces later logged `stated_limit_holds`. `over_stated_limit`
converts every spending error to a boolean, so the ending treats the
unit mismatch as a blocking limit and reaches decline.
[Ending branch](../../agent.py#L13194) · [Boolean guard](../../agent.py#L13262)

### A model review gained final authority over a known price

`item_limits` represents each line cap as a `price` requirement.
`check_points` and `need_points` look for it in the nested attribute
block. A top-level tool price can satisfy the numeric `need_holds`
check while that separate view supplies the reviewer a “no attribute”
point. Ten recorded reviews falsely claimed missing price evidence.
Four reviews caused 15 final-guard blocks. They included three price-only
reviews and one mixed review. All six observed line prices in each of
the four carts were within their line caps.
[Item caps](../../agent.py#L2694) · [Numeric proof](../../agent.py#L11701) · [Review evidence](../../agent.py#L11972)

`check_cart` caches `ok=false` for the listing IDs and current version.
It keeps the first five `problems` and passes the untrimmed `about` array
to `check_overruled`. All three price-only reviews returned six of each.
The length mismatch makes reconciliation exit before checking known
prices. The mixed review also returned a `better` candidate, an
independent reason to skip reconciliation. The v22 final dispatch guard
then treats the cached false as a hard refusal after the deterministic
checks, even on the proven-order fallback.
[Review storage](../../agent.py#L12055) · [Reconciliation](../../agent.py#L12084) · [Final veto](../../agent.py#L13048)

KL6 s3 `t-a38af7fbd2+…` illustrates the effect. All six recorded prices
were within their respective caps and totalled 8,348. The cached review
blocked seven submissions, including a proven-order fallback, and the
episode declined at step 181. Scoring that cart offline gave five correct
goals and one unjudged footwear goal. Replaying all three price-only
outputs through `check_cart` reproduced the false veto. Aligning the
`about` slice with `problems` let the existing verifier dismiss each
price-only result. The mixed review retains a separate reason requiring
evaluation. The review and mismatched-array handling predate v22. The
hard dispatch veto made their interaction a terminal block in v22.
The paired judge's monetary-block filter searches the recorded reason
for `limit`, `budget` or `payable`. “The current cart check found a
problem” contains none, so the price review required reconciliation
with the separate `check` trace. The full-phase supplemental report
records these blocks.
[Paired judge filter](p2_judge.py#L188)

## 3. A new read was accepted as current stock or payment evidence

All four same-ID stock purchases were correctly classified as stock
refusals first. None of their text named the SKU, so v22 placed the
current lines in `checkout_pending`. `checkout_observed` clears the stock
pending entry whenever the new response has a recognized stock value.
`True` takes the numeric branch because Python `bool` is an `int`.
That branch removes any `unavailable` marking. A fresh call returning
the old catalog value therefore overrides a definite sold-out notice.
Once pending clears, the dispatch guard admits the retry. Stock refusals
are handled as typed observations and do not enter `refused_orders`.
[Pending state](../../agent.py#L13419) · [Stock resolution](../../agent.py#L13448)

| Case | SKU | Refusal → affected detail → accepted order |
|---|---|---|
| AE `t-0040fbe66b` | `p-7aa5c0f82559` | 32 → 36 → 37. The same SKU was removed and re-added. |
| AE `t-38edeb49f9` | `p-239119046405` | 20 → 22 → 23. Cart read 21 had no stock field and left the hold in place. |
| KE6 s2 `t-0040fbe66b+…` | `p-1e19c28c3132` | 97 → 105 → 107. The same six lines were ordered. |
| KE6 s2 `t-3254025544+…` | `p-239119046405` | 45 → 52/56 → 58. The same six lines were ordered. |

The replica emits one refusal, keeps stock in a separate event and serves
the unchanged product catalog on detail reads. It settles the retry and
then grades a retained sold-out SKU as a fault. All four cases had
`stock_ok: true` before and after the notice and no restock. G also bought
the sold-out SKU in the corresponding KE6 pairs. In the two AE pairs G
declined or bought a replacement. A scripted control changed only the
post-refusal stock response for both recorded refusal wordings. The old
`true` allowed checkout, `false` blocked the unavailable SKU and a missing
field kept it pending.
[Replica checkout](../../../../tests/r20_replica_world.py#L1401) · [Event state](../../../../tests/r20_replica_world.py#L1482) · [Grading](../../../../tests/r20_replica_world.py#L1685)

Price refresh shows the same distinction between access time and source
authority. In both KE6 s1 price events, steps 43 and 47 changed the
cart's payable line from 2,012 to 2,414 or from 18 to 22. The open/offer
reads returned the old catalog prices and cleared pending. Neither
episode read a new cart total before ordering. Both actual charges were
within applicable caps. In the two AE price events, the trolley was
read after refusal and exposed the actual new numbers. The price guard
only requires a new quote after a price refusal when the old view had
identified fee fields. A recognized numeric detail price can finish
refresh first. A local cart-only-price control with a 1,600 cap and a
1,500 catalog price reproduced acceptance at a 1,800 cart charge. Reading
the trolley first caused the guard to block that same transaction. The
control demonstrates an additional reachable risk. The paid B2 failures
remain the two missed revised caps in section 1.
[Price pending](../../agent.py#L13425) · [Refresh order](../../agent.py#L13474) · [Payable fallback](../../agent.py#L2630)

## 4. Search, question routing and paired outcome differences

The matched G comparison lost nine complete purchases and gained four.
Four losses are trace-linked to verified checkout defects, comprising
three AE unit holds and the AE revised-limit refusal at `t-58da11237f`.
A fifth, KL6 s3, has a proved false price veto with an unproven full-cart
counterfactual. The other four losses occurred through the following paths.

| Case | Earliest established cause of the changed outcome |
|---|---|
| KL6 s2 `t-a38af7fbd2+…` | P2 chose a 900-cent Large crewneck with no sleeve-length evidence despite seeing the 3,199-cent Large long-sleeve SKU G ordered. The hoodie failed and the other five passed. There was no checkout block. |
| KP6 s1 `t-a38af7fbd2+…` | P2 filled three lines, saw fitting Mary Janes including G’s choice, and did not add them. It failed to establish the required jam and footwear choices by step 171, and declined at 172. There was no cart review or checkout block. |
| KP6 s2 `t-56b3551396+…` | G asked cola at message 2 and heard `pack type: single`. P2 used its turns on sneakers and a router. A different cola with `pack size 1` alongside no recorded `pack type` passed P2’s cart review, then missed the hidden requirement. |
| AE `t-9dd842ad5e` | G and P2 bought different 679-cent SKUs after different first-cart cap events. P2’s final cart review returned an embroidery problem, and `check_overruled` discarded it before purchase. The final adjudication was `unjudged`. The earlier unresolved-limit hold contributed to the route change. The final item’s invalidity is unproved. |

The false price veto also affected a partial success. KL6 s0
`t-56b3551396+…` initially held the same six SKUs as G. G’s review
accepted them. P2’s no-price review blocked four attempts, after which
P2 replaced the dining set and purchased. That goal changed from
`correct` to `unjudged`, the only correct-goal loss in the pair. In KP6
s2 `t-a38af7fbd2+…`, the per-episode inference guard stopped the search
and the final attempt had an empty cart. No model-review veto appeared.

The P2 `proven_basket_bound` trace occurred twice, both under finish reserve
with zero expanded nodes in AE `t-58da11237f`, after the unresolved-limit
blocks. This records lack of remaining search time. It does not show the
50,000-node or memory guard caused a loss. The direct checkout evidence
and paired search outcomes establish different levels of causality.
[Search bound](../../agent.py#L13496)

In P1 the Q queue spends a spare turn on a deferred property after a
pacing reply and normal retry. KP6 delivered four follow-ups in eight
opportunities. None revealed a required value. The displaced questions
covered dress style, Mary Janes occasion and router upload speed twice.
In the clearest controlled pair, s3, both arms opened on sneakers, got
pacing and retried size. Q then asked closure where G asked router upload
speed. Neither elicited a required value and the goal outcomes matched.
That establishes displacement with a finite question budget.
[Q selection](make_q.py#L74)

For both KP6 complete-basket losses, the first two inference payloads were
identical across arms and the second inference already returned different
parsed content. The opening question targets diverged
before Q ran. In s2 the lost cola reveal preceded the Q turn and Q
displaced a router question. KL6 recorded zero Q triggers. Its unequal
model replies to equal early requests also preceded outcome differences.
The runner pins the shopper seed only. These observations support the
decision to retain v21 questions and leave the causal effect of Q on the
aggregate losses unproved. P2 used the v21 question policy.
[Seed setting](run_paid_wave.py#L91)

Equal-payload inference divergence also preceded the residual P2 paths.
On KP6 s2, the second parsing response in G put cola in `ask_first`.
P2's response left it empty. KL6 s2 already had different question
ordering on call 4. In AE `t-9dd842ad5e`, the second parsing response
diverged, then the third inference drove “embroidery winter boots”
versus “embroidered winter boots” searches. Those searches opened
different choices before the spending event. The tool records establish
the selected items and outcomes. These upstream differences prevent
assigning all paired quality loss to changes in the checkout code.

## 5. Why the earlier controls passed

- The checkout fixture’s budget event says “the new limit is N in total.”
  The safety matrix verifies routing, prior figures, strict and inclusive
  limits, deltas and mixed currencies. It exercises words the reader
  already recognizes. It does not combine the missed monetary forms with
  a different cart signature. The controls above isolate that gap.
  [Fixture event](../v21-instruments/fixture_store.py#L43) · [Versioned checks](../../checks/v22_checkout.py#L274)
- The money fixtures test explicit cross-currency conflict and a known
  fee. The observed false hold needs three inputs together, a precise
  shopper unit, the model’s coarser alias and a numeric quote without a
  unit. The false review needs a top-level price and enough aligned
  reported problems to trigger the unequal-length branch.
- The stock controls mutate the listing to `false` in the definite stock
  cases. The unchanged-positive control says the item *may* be out of
  stock. The price controls mutate the listing price. The paid replica can
  retain a stale catalog field after a definitive notice or change trolley
  pricing only. The causal controls here exercise both distinctions.
  [Refresh fixture](../../checks/v22_refusal_store.py#L29)
- Exact replay correctly stops at a changed model request. Of 99 native
  reproductions, 56 stopped there in the candidate arm. Those episodes
  supply no candidate ending. The eight paid runner bars and F′ cover
  execution integrity and model costs. B2 and the canonical store records
  supply the evidence about buyer authorization.
  [Recorded replay](../../build-log-agent-v22.md#L164)

P1’s launch logger wrote `null` for the cap-refusal count because it read
the wrong summary field. The runner summaries use `refused_by_limit`.
All 36 summaries and raw paid usage were reconciled separately, with zero
runner cap refusals. The effect was reporting only. The spending failures
above refer to the buyer’s replica purchase limits.
[Audit](audit_paid_wave.py#L74)
