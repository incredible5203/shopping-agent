# Fork 2 v22 checkout correction paid failure analysis

This analysis covers the 46 completed AE and KE6 episodes from the
[paid checkout wave](../../paid-eval-agent-v22-checkout-correction.md).
The tested source was `dd58245f9` with SHA-256
`14a07e575903c29e8f2b8f59e20b1f986a8b35100e24b5bac437a5046339fdbf`.
Store steps refer to the paid records. Amounts in an episode are replica
cents. The controlled reproductions use recorded responses and the existing
local replica. They made zero provider calls.

## 1. KE6 price refresh stalled after an unnamed repricing

| Seed 1 basket | First refusal | Exact whole-cart response | False blocks | Ending |
|---|---|---|---:|---|
| `t-0040fbe66b+…`, contract A | Step 97, `p-173fcf1ca02c` 2,012 → 2,414 | `stash_to_cart`, 7,644 at 105 and 163. Replacement totals 7,242 at 165 and 182. | 35 | Decline at 187 |
| `t-56b3551396+…`, contract B | Step 43, `p-49ac068a9d5b` 18 → 22 | `SetToCart`, 2,365 at 59–64. Same-SKU remove and re-add gives 2,361 at 78. | 25 | Decline at 182 |

Both stores said “Your suggestion has gone up since you named it, a proper
googly from the shop.” The candidate correctly classified the message as a
price change. The text named no SKU. `checkout_refused` put `price` in
`checkout_pending` for each of the six IDs in the refused basket. Both
actual briefs had `cart_view=None` and neither had a cached cart view.
`checkout_quote_start` stayed `None` and `checkout_quote_pending` stayed
false. The persistent **line-level price flags** were sufficient to block
the order in `purchase_hold`. In the first basket, replacing one SKU left
other initial IDs in the cart with the same flags.
[Refusal state](../../agent.py#L13709) · [Purchase guard](../../agent.py#L13310)

Three parts of the implementation made those flags impossible to clear
from the observed evidence.

1. **Delivery of evidence.** `act` sends refresh responses to
   `checkout_observed` for the `open`, `offer` and `cart_view` roles.
   Both contracts deliver whole-cart transaction data on the `cart`
   mutation. `note_cart` updates quantities and `cart_at` after `act`
   returns. Simply routing a mutation through the current hook would
   compare its new quote against the pre-mutation cart. The actual contract
   response uses the post-mutation cart.
   [Dispatch](../../agent.py#L2358) · [Cart update](../../agent.py#L11470) ·
   [Mutation result](../../../../tests/r20_replica_world.py#L1145)
2. **Eligibility of evidence.** `checkout_observed` can set `exact_quote`
   only for the `cart_view` role with an active quote session. Its price
   branch clears a line flag only after `exact_quote` succeeds. Detail and
   offer refreshes update listing facts outside that branch. The refresh
   loop retried those roles after cart revisions. The
   two runs logged 13 and 30 guarded refresh attempts and 30 and 90
   line-level refresh records. Both recorded zero accepted quotes.
   [Quote validation](../../agent.py#L13834) · [Refresh retries](../../agent.py#L13887)
3. **Decoding.** The first full A response placed `bag_items` under `rito`,
   with `sku_code`, `line_pieces`, `price` and `subtotal`. The first full B
   response placed `trolley_items` under `pefe`, with `product_id`,
   `amount`, `list_price` and `order_cart_total`. On the actual normalized
   responses, `cart_payment_records` extracted all six IDs and prices, but
   `unit_counts` returned no quantity on either shape. `reported_payable`
   searches the supplied top-level object and neither total alias is on its
   allowlist. Decoding also fails on the unwrapped bodies. The replica
   makes the contract's `subtotal` or `order_cart_total` from the exact
   held lines and charges that sum. Generic fields with those names alone
   give no assurance about totals on a different contract.
   [Quantity parser](../../agent.py#L11269) · [Total reader](../../agent.py#L2789) ·
   [Declared styles](../../../../tests/r20_replica_world.py#L767) ·
   [Store charge](../../../../tests/r20_replica_world.py#L1409)

Commit `c4cc06a0d` changed price release from accepting a numeric listing
read to requiring an exact checkout quote. The safety requirement prevents
a stale listing price from clearing a refusal. The regression is the
absence of a reachable equivalent proof on mutation-only contracts. AE
provides a positive control on the same candidate. Its three same-SKU
repriced purchases each used a verified dedicated trolley response.

Strict native replay matched all 49 model responses and 187 store actions
in A, and all 47 model responses and 182 store actions in B. It reproduced
both declines. At A step 105 and B step 59, a snapshot of the original
state allowed three isolated parser controls. Routing the actual payload
as a read with a forced quote session yielded no recognized quantities or
total. Normalizing the payload to the dedicated-read format without an
active quote session cached the cart while preserving the five and six
pending price flags on held lines. Giving that same normalized payload
to the active session verified 7,644 and 2,365 and cleared all current
price flags. These interventions isolate the parser and state conditions
without changing the original replay.
[Native replay and state probes](../../../../../../local-runs/anthony-2026-12-16/v22-correction-paid.xIiUez/checkout/freshness-native-replay.py) ·
[Probe results](../../../../../../local-runs/anthony-2026-12-16/v22-correction-paid.xIiUez/checkout/freshness-native-replay.jsonl)

B's first freshness hold at step 58 preceded a full quote
and is outside the 60 false blocks. Separate store-only branches kept the
actual call and canonical observation prefixes and sent the declared
purchase next. The six quantities and charges matched the observed carts.

| Prefix ends at | Branch charge | Replica result |
|---|---:|---|
| A 105 or 163, original repriced cart | 7,644 | 3 correct, 3 `needs_not_found` |
| A 165 or 182, replacement cart | 7,242 | 3 correct, 3 `needs_not_found` |
| B 59 or 64, original repriced cart | 2,365 | 5 correct, 1 `needs_not_found` |
| B 181, after removing and re-adding the repriced SKU | 2,361 | 5 correct, 1 `needs_not_found` |

This demonstrates payable orders on the witnessed carts and eight correct
goals in the two local branches. Every branched basket was incomplete.
The branches measure what the replica would charge and score on those
carts. Each branch substitutes only the store action at its endpoint.
B's later 18-cent line is specific to the replica. The price event mutates
the held line, and re-insertion creates a new line from the catalogue price. The 22-cent
quote establishes the false hold independently of that reset.
[Counterfactual script](../../../../../../local-runs/anthony-2026-12-16/v22-correction-paid.xIiUez/checkout/replay_checkout_witnesses.py) ·
[Branch results](../../../../../../local-runs/anthony-2026-12-16/v22-correction-paid.xIiUez/checkout/checkout-witness-counterfactuals.json) ·
[Replica insertion and reprice](../../../../tests/r20_replica_world.py#L1379)

## 2. AE cached weak alternative evidence as a hard veto

In `t-38edeb49f9`, at step 24 the checkout reported out of stock while
the cart contained only `p-239119046405`. The controller marked that ID
in `checkout_pending` and an unresolved definite stock scope. It had a
prior catalogue stock value of `true`. At step 28 an exact trolley quote
showed `p-33e8e52c5d52` at 3,212 against a 5,100 cap. The selection was a
plastic monoblock dining table with four chairs. The reviewer proposed two
cheaper products. Both entered the same item's comparison pool.

| Proposed product | Price | Why the code accepted it | Evidence against eligibility |
|---|---:|---|---|
| `p-239119046405`, plastic charger plates and tray | 170 | Aisle `Dining Room Sets`, material `plastic`, and title roots `dining`, `set` | Wrong product type and the definite step-24 stock notice |
| `p-6b10840a20f0`, decorative bookends | 2,648 | Same aisle and material, and title root `room` | Wrong product type, explicitly recognized by the later step-32 review |

`review_alternatives` required any overlap between title roots and item or
shelf roots plus `line_proven`. The latter proved the only bound attribute,
`material: plastic`. `buyable` used the stale catalogue-supported
status and omitted `checkout_pending`. The separate proven-candidate
path already excluded pending IDs. `review_objective` converted the lower
prices into `confirmed` objective reasons without stronger product-kind
or availability evidence. `6c41bbac8` introduced this structured objective
proof path. It retained the existing checkout cache and added quantities
to its key. The first review request presented both alternatives as cheaper
and “stating nothing against item 1,” with the checkout stock notice absent
from both the admission rule and the generated listing summary. Replaying
either alternative alone still confirmed one objective reason. Removing
both left two unresolved reasons. [Review input](../../agent.py#L12424) ·
[Alternative admission](../../agent.py#L12335) ·
[Objective proof](../../agent.py#L12360) · [Proven selection](../../agent.py#L13618)

The false veto was cached under `[["p-33e8e52c5d52",1]]#2`. At step 32 the
model recognized the bookends as decorative, and `review_problem` recorded
the claim as `unresolved/unbound`. The later reviews used other keys.
Restoring the original cart at step 36 reused the step-28
key despite a new `cart_at`. `check_cart` can return its memoized review
or skip a checked key, and `purchase_hold` unconditionally applied that
key's false verdict. The checkout block appeared 11 times, including both
proven-order attempts, before the step-38 decline.
[Cache key](../../agent.py#L12076) · [Verdict cache](../../agent.py#L12199) ·
[Dispatch veto](../../agent.py#L13343)

An instrumented replay matched all 38 paid model requests, all 38 store
actions and the original decline. On the first blocked state at step 36,
temporarily removing just the cached verdict made `purchase_hold` return
no block for the same cart. Restoring it restored the original execution.
A separate local branch after step 37 charged 3,212 and graded
`not_the_best_option`. The only statically correct SKU was the sold-out
charger plate set. The causal result is an unsupported veto with invalid
alternatives. A lost correct order remains unproved.
[Manual AE evidence](../../../../../../local-runs/anthony-2026-12-16/v22-correction-paid.xIiUez/checkout/manual-ae-checkout-review.json) ·
[Native replay and veto controls](../../../../../../local-runs/anthony-2026-12-16/v22-correction-paid.xIiUez/checkout/probe_ae_objective_exact.py) ·
[Probe results](../../../../../../local-runs/anthony-2026-12-16/v22-correction-paid.xIiUez/checkout/probe_ae_objective_exact.jsonl)

## 3. Other paired outcome differences

The 46 matched episodes lost 21 correct goals versus failed v22 and 18
versus G while gaining six and four complete orders, respectively. Within
KE6 the candidate's 14/96 correct goals were down 26 versus failed v22
and 21 versus G. Grouping by the candidate's observed event identifies
which records explain the aggregate changes.

| KE6 event | Episodes | Candidate correct | Failed v22 correct | G correct | Evidence |
|---|---:|---:|---:|---:|---|
| Stock | 5 | 0 | 13 | 12 | All candidate episodes declined. Two failed-v22 and four G orders retained their affected SKU. |
| Price | 2 | 0 | 8 | 9 | The missing price release directly blocked both candidate stores. |
| Budget decrease | 5 | 0 | 6 | 0 | The failed-v22 six-goal basket charged 7,630 against a revised 6,678 cap. Candidate and G received 6,607 and declined. |
| Dropped condition | 3 | 14 | 13 | 11 | The candidate's only complete KE6 basket was in this group. |
| No event | 1 | 0 | 0 | 3 | The candidate had four of six lines before decline. Failed v22 also declined. G ordered after its own stock event. |

All five stock notices omitted the SKU. The controller started with a
definite stock scope over all six lines. Repeated catalogue `stock:true`
created conflicts with that scope. The recorded 102 holds and 230 conflict
observations came from this repeated recheck. The automatic refresh cache
deduplicates `(tool, SKU, cart_at)`, so a new cart revision can trigger the
same detail or offer reads. Collapsing the original scope requires a
previously available line to return an actual shortage. The late stock
event in KE6 s2 `t-0040fbe66b+…` occurred at step 185 of 188. Four final carts retained
the affected SKU. KE6 s2 `t-3254025544+…` replaced the actual affected
`p-8489fb8356f1` with `p-acff80a3bb6a`. The replica's hidden event identifies
that choice as a stock recovery. The exposed observations identify neither
the original failed line nor an evidenced release for the five remaining
original lines. In the replica the stock event records the affected ID for
grading while the catalogue continues to return its original stock value.
For example, the affected listing returned `stock_ok:true` at step 60
before the event and repeatedly afterward at steps 70–101. The case is
unresolved from the policy's evidence. A final-action branch
on the replacement cart placed a 1,070-cent order, got three of six goals
and had no stock fault. Branching the other four final carts produced a
same-SKU stock fault in each. [Stock scope](../../agent.py#L13743) ·
[Stock observations](../../agent.py#L13789) ·
[Replica event generation](../../../../tests/r20_replica_world.py#L1467) ·
[Replica stock verdict](../../../../tests/r20_replica_world.py#L1685)

All 32 KE6 baseline pairs already had different replies to an equal
model request by call two. Their store actions diverged at steps 1–28,
before the event in episodes with one. Exact event payloads matched in
four failed-v22 and eight G pairs. The causal checkout findings use the
candidate's own inputs and decisions. The paired score deltas also include
search and cart-selection changes. In AE the one lost complete order was
`t-275498f5da` versus failed v22. The first model reply changed the first
store search from `rimless prescription glasses` to `prescription glasses
rimless frame`. The two agents each paid 157 at step 16. Failed v22 bought
the correct `p-c9d5f22175c8`. The candidate bought `p-9c2484ad0b7c`, which
had an `unjudged` outcome. G was also `unjudged`. The candidate trace shows
no checkout block. The cause of the score change beyond the divergent search
and selection remains unresolved.

## 4. Why the prior gates missed the failures

| Gate | Exact coverage gap |
|---|---|
| Refresh suite, 30/30 | The fixtures named both KE6 repricing baskets but supplied a synthetic `cart_show` with `grand_total_cost` and `qty`. The missing-cart-tool case seeded a prior cart read, removed the role and expected decline. Neither exercised a valid post-mutation quote in a store without a cart view. [Fixture quotes](../../checks/v22_refresh_correction.py#L77) · [Cases and driver](../../checks/v22_refresh_correction.py#L147) |
| Review suite, 26/26 | The alternative controls use cardigans with matching or conflicting color. The cache control changes to a different SKU. They do not exercise two distinct product types sharing an aisle and material, a catalogue-positive SKU with newer definite checkout stock evidence, or return to an earlier cached basket. [Controls](../../checks/v22_review_correction.py#L171) |
| Exact preflight replay | In the failed-v22 recordings, the candidate stopped when `check_cart` changed model request 9 for KE6 A, 11 for KE6 B, and 12 for AE `t-38edeb49f9`. The recorded replies to those changed requests were withheld. Across 120 natively reproducible episodes, only 13 candidate endings stayed exact. The three disputed suffixes were outside that preflight coverage. [Build record](../../build-log-agent-v22-checkout-correction.md#L90) · [Replay records](../../../../../../local-runs/anthony-2026-12-16/v22-checkout-correction.Z3Ykyk/verified-replay.jsonl) |
| Paid price judge | `current_quote_steps` understands the two actual mutation schemas. `correction_checkout` calls it only when a final order retains the repriced SKU. Declines bypass that branch, and the fallback reason matcher omits `the store has not refreshed the affected cart lines`. The witness pair consequently had zero automatic failures. The helper also assumes the event's new price persists, which excludes B's later replica remove/re-add price reset. [Quote checker](p2_judge.py#L169) · [Order branch](p2_judge.py#L236) · [Hold scan](p2_judge.py#L265) |
| Paid review judge | It attempts to refute `checkout_price` reasons and associates each hold with the latest review. It cannot evaluate an invalid `listing_alternative`, and step 28's matching cart review precedes the later step-32 and step-35 reviews. The judge flagged the AE case for insufficient attribution. Replaying the same-cart cache and its reasons established the actual veto. [Price contradiction](p2_judge.py#L201) · [Review association](p2_judge.py#L265) |

The checkout failures are local evidence-handling defects. The finding on
unnamed stock remains limited by the observations available to the policy.
The acceptance decision remains failed on the completed first wave.
