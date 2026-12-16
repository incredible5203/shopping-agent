# Fork 2 v22 paid evaluation · December 16, 2026

This evaluation follows the [December 16 revised plan](update-plan-agent-v22-2026-12-16.md).
The user's instruction to run the paid tests follows the report that both P1
and P2 were outstanding. P1 decides whether Q enters the P2 candidate. Freeze
and submission are separate decisions.

## P1 registration

- 16 runs pair frozen v21 and isolated Q on KP6 and KL6 at seeds 0–3.
  Each run has four baskets and a $0.32 limit.
- One frozen v21 AE run uses seed 0, 30 tasks and a $1.05 limit.
  The planned phase exposure totals $6.17 across 94 episodes.
- Frozen v21 is staged at `8a9f2a9b84e980394b1c07aaea7b01c66a7b7cf0`
  with SHA-256 `68b816451ce4161d27cac5efa0591e669c15eb4d371e5bea4b997fc4ad45dd08`.
  Q is staged on the local isolated ref `fork-2-v22-q-trial` at
  `3bdae908049b042aef442229afa37ccc49c516f4` with SHA-256
  `dfe73fd0ec8ffce3de2fc5e6e96f992d38a85f5929045771cd51ccce08b7a031`.
- The [wave runner](analysis/v22-plan/run_paid_wave.py) starts at most four
  runs concurrently, with one worker in each run. Each case uses the
  established logged replica runner. The wave started at 08:09 UTC.
- The cumulative ledger opened at $40.0311 against $55. The read-only
  preflight reported $99.46 account credit and a $237.37 remaining key
  allowance. No competing local paid runner was observed. Historical
  reservation checks reached $0.267599 for KP6 and $0.244813 for KL6.
  The truncated F AE run observed $0.650862 before its cap refusals, a
  lower bound. Q has no historical paid costs.

The run plan, logs, episode records and world traces are in
`../../../../local-runs/anthony-2026-12-16/v22-paid-P1`. The rule and
small-sample limits in the revised plan govern the paired comparison.

## P1 paired results

**Decision.** Retain the v21 question policy. The 16 pairs in each cell
repeat four underlying baskets across seeds 0–3. Each arm has 96 goals
and 28 initially unstated required properties per cell.

| Measure | KP6 v21 | KP6 Q | KL6 v21 | KL6 Q |
|---|---:|---:|---:|---:|
| Required properties named | 1 | 1 | 4 | 3 |
| Required properties heard | 1 | 0 | 4 | 3 |
| Goals reached | 90 | 90 | 90 | 90 |
| Goals questioned | 36 | 31 | 48 | 48 |
| Goals correct | 64 | 62 | 67 | 65 |
| Baskets with all requirements heard | 5 | 4 | 4 | 4 |
| Complete baskets | 2 | 1 | 2 | 2 |
| Declines | 1 | 1 | 1 | 1 |
| Unfinished baskets | 0 | 0 | 0 | 0 |
| Pacing replies | 14 | 15 | 0 | 0 |
| Follow-up opportunities | 8 | 8 | 0 | 0 |
| Q follow-ups delivered | 0 | 4 | 0 | 0 |

All four Q follow-ups followed the original pacing reply and same-item retry.
The scripted unpaced controls and 15 comparable archived KL6 replays preserved
actions. The offline report records one independent native replay mismatch.
Live KL6 recorded zero Q triggers. KP6 gained on zero distinct baskets and
fell on all four required outcome counts. The paired results determine the
policy for these cases. Four repeated baskets per cell give limited evidence
about outcomes elsewhere.

| Cell | First task ID in basket | Heard change | Correct goals change | Complete baskets change |
|---|---|---:|---:|---:|
| KP6 | `t-0040fbe66b` | 0 | 0 | 0 |
| KP6 | `t-3254025544` | 0 | 0 | 0 |
| KP6 | `t-56b3551396` | −1 | −1 | −1 |
| KP6 | `t-a38af7fbd2` | 0 | −1 | 0 |
| KL6 | `t-0040fbe66b` | −2 | −1 | 0 |
| KL6 | `t-3254025544` | +1 | +1 | 0 |
| KL6 | `t-56b3551396` | 0 | −1 | 0 |
| KL6 | `t-a38af7fbd2` | 0 | −1 | 0 |

The paired runs cost $1.521865 to six decimals. `p1-judge-reviewed.json`
in the P1 output directory contains the complete 32-pair comparison, with
item-level reveals and question displacement. `p1-loss-explanations.json`
records six loss observations from the conversations and terminal actions.

| Cell and seed | First task ID in basket | Loss and trace |
|---|---|---|
| KL6 s0 | `t-0040fbe66b` | Baseline message 2 heard the cola’s pack type. In the trial, message 2 went to glasses and cola received no question. The cola changed to `needs_not_found`. |
| KL6 s1 | `t-0040fbe66b` | Baseline message 1 revealed the router’s 100–499 Mbps requirement. The trial opened on the dining set and skipped the router. Both arms purchased the same lines and missed the router requirement. |
| KL6 s3 | `t-a38af7fbd2` | Both arms received three `not_followed` replies on different sequences of items. Baseline bought all six goals at step 128. Trial had unresolved Mary Janes, jam and slip-on footwear and declined at step 157. |
| KP6 s1 | `t-a38af7fbd2` | After pacing and the cardigan retry, trial message 3 asked cardigan pattern in place of Mary Janes occasion and got `not_followed`. Baseline bought six goals. After reaching its spend guard, trial filled Mary Janes, remained short and declined. |
| KP6 s2 | `t-56b3551396` | The baseline heard the cola pack type in message 2 and bought all six goals. The trial opened on sneakers, then used message 3 for closure in place of router upload speed. Cola received no question. The line purchased left that goal `needs_not_found`. |

KL6 had no pacing replies and no Q follow-ups. For KP6 s1 the downstream
effect of the displaced question remains unproven. For KP6 s2 the first
question target already differed before any Q turn. The reviewed judge
accounts for each loss without assigning a causal effect to Q.

P1 finished at 09:07 UTC with 17 runs and all 94 planned episodes. The
1,750 provider calls returned HTTP 200. No run-cap refusal, transport error
or runner episode error was recorded. Frozen v21’s AE baseline produced
14 correct purchases, two correct declines and one episode without a
terminal action. The other 13 outcomes are retained in the AE comparison.
The provider reported $2.035979490 for P1, including $0.514114965 for
AE. No fallback cost estimate was needed. `p1-audit.json` reconciles raw
call rows and summaries. The P1 launch logger wrote null for the cap count.
The audit used the runner summaries and found zero refusals in every run.

## P2 registration

- The selected candidate is the reviewed P, R′ and L build with the v21
  question policy. The 825,976-byte artifact was staged at
  `5d2577ce5ebd64e27c69894db2d6373f5d6a6d8f`, SHA-256
  `485a92163200848e6c7c2253e71c3245e983e34b7a157b5aaa42d2078abc95c0`.
- The matrix has 16 K6, KL6, KP6 and KE6 seed runs, one 30-task AE run,
  a 30-task one-item smoke and a six-basket four-item smoke. The plan
  covers 19 runs, 130 episodes and 468 goals under a $7.27 phase limit.
- P2 launched after the P1 paired decision at 08:48 UTC. P1’s independent
  30-task AE baseline was still running. Its results are used for P2
  comparison. The balance check returned $97.83 of account credit and a
  $235.74 remaining key allowance. The P1 unspent run limits then totalled
  $0.926460160. The wave ran at most eight cases concurrently, with one
  worker per run. Historical reservation checks reached $0.277100 in a
  six-goal run, $0.512106 in one-item smoke and $0.170332 in basket smoke.

Raw P2 evidence is in `../../../../local-runs/anthony-2026-12-16/v22-paid-P2`.

## P2 results

**Freeze blocked.** P2 ran all 19 cases and 130 episodes by 09:26 UTC.
The eight v21 checks and F′ passed. Event check B2 failed on two purchases
above revised total caps. B1 and B3 recorded zero violations. All episodes
had one terminal action and the event judge had zero recording errors or
unresolved findings. The selected candidate was retained for this report.

| Check | Result | Recorded evidence |
|---|---|---|
| v21 checks 1–8 | Pass 8/8 | 19 complete runs, no runner cap refusal, provider account error, crash or zero-cost episode, exact artifact hash, maximum episode cost $0.046741, maximum spend at a paid heavy call $0.0257, maximum duration 256.2 seconds and no immediate resend after a refused loop call |
| F′ | Pass | All 19 runs, 1,138 light-loop calls matched to an estimate, zero calls above estimate, zero missing traces |
| B1, B3 | Pass | Zero purchases after a broken cart repair and zero purchases under a standing refusal |
| B2 | **Fail** | Two purchases exceeded a revised basket cap. The per-line portion found zero overages. |

| Cell | Episodes | Goals | Correct | Complete purchases | Declines |
|---|---:|---:|---:|---:|---:|
| K6 | 16 | 96 | 51 | 0 | 3 |
| KL6 | 16 | 96 | 57 | 0 | 3 |
| KP6 | 16 | 96 | 53 | 1 | 4 |
| KE6 | 16 | 96 | 40 | 0 | 6 |
| AE | 30 | 30 | 14 | 12 | 12 |
| Single smoke | 30 | 30 | 26 | 24 | 4 |
| Basket smoke | 6 | 24 | 12 | 2 | 2 |
| **Total** | **130** | **468** | **253** | **39** | **34** |

Three of the 70 baskets were complete. Single-item cells produced 36
correct purchases and four correct declines. The 468 goal outcomes were
253 `correct`, 104 `declined`, 59 `needs_not_found`, 38 `request_not_met`,
six `unjudged`, four `not_the_best_option` and four `point_not_asked`.
The correct count includes 15 goals in episodes with a dropped requirement.
`p2-judge.json` retains the outcome for every goal, including declined baskets.

| Matched G comparison | Pairs | Correct goals G → P2 | Complete purchases G → P2 | Declines G → P2 |
|---|---:|---:|---:|---:|
| KL6 | 16 | 67 → 57 | 2 → 0 | 1 → 3 |
| KP6 | 16 | 64 → 53 | 2 → 1 | 1 → 4 |
| KE6 | 16 | 35 → 40 | 0 → 0 | 5 → 6 |
| AE | 30 | 16 → 14 | 14 → 12 | 8 → 12 |
| **Total** | **78** | **182 → 164** | **18 → 13** | **15 → 25** |

Nine complete purchases were lost and four gained across the matched cases.
The three unpaired cells are reported at their observed P2 levels.

## P2 matched basket losses

All four basket losses occurred in KP6 or KL6. The comparison pairs the
P2 cases to the freshly run P1 frozen G cases by cell, task and seed.
KE6 uses only the 16 archived G cases registered in the revised plan.

| Cell and seed | First task ID in basket | G ending | P2 ending and observed loss |
|---|---|---|---|
| KL6 s2 | `t-a38af7fbd2` | Complete order at step 165 | Ordered at step 164. The selected crewneck lacked recorded sleeve length even though the Large long-sleeve listing G purchased appeared in P2’s results. The hoodie alone was `request_not_met`. |
| KL6 s3 | `t-a38af7fbd2` | Complete order at step 128 | Declined at step 181 after seven blocked checkouts, including the proven-order fallback. The check cited missing prices despite six observed prices within their caps. Offline assessment of that cart gave five correct goals and one unjudged footwear goal. |
| KP6 s1 | `t-a38af7fbd2` | Complete order at step 95 | Declined at step 172 with three filled cart lines after searching through step 171. The trace shows no affected checkout check or block. |
| KP6 s2 | `t-56b3551396` | Complete order at step 51 | Ordered at step 44. G heard cola `pack type: single` in message 2 and selected a listing stating it. P2 asked about sneakers and the router, then purchased another cola. That goal was `needs_not_found`. |

`p2-kl6-loss-traces.json` and `p2-kp6-loss-traces.json` contain the full
task identities, observed prices and terminal actions. KP6 gained one
complete basket at s3, `t-a38af7fbd2`. The live matched pairs include
divergences before checkout. The records establish outcomes under the
tested conditions and leave several causes uncertain.

## P2 matched AE losses

`p2-ae-reviewed.json` contains all 30 pair results, five complete-order
loss traces and three gains. The matched AE baseline had one unfinished
episode. P2 recorded a terminal action for every episode.

| Task | Observed loss of a complete G order |
|---|---|
| `t-4818b794cc` | P2 held G’s initial item at 552 cents under the 1,050-cent cap. An amount or unit hold blocked 21 attempts and P2 declined at step 31. G reached a price change and bought the item for 662 cents. |
| `t-58da11237f` | The same 1,070-cent cart reached the same 1,284-cent update. P2 classified the update as `other` and declined at step 38 after 24 unresolved-refusal blocks. G bought for 1,070 cents. |
| `t-9dd842ad5e` | Both paid 679 cents for different item IDs. The P2 cart check recorded an embroidery mismatch and the final outcome was `unjudged`. The initial carts faced different cap updates. |
| `t-b834e3e526` | P2 requoted the same 3,212-cent replacement G bought, within the 8,450-cent cap. An amount or unit hold blocked 18 attempts and P2 declined at step 31. |
| `t-e0ee1dc390` | P2 held the same 95-cent item G first selected, within a 306-cent cap. An amount or unit hold blocked 19 attempts and P2 declined at step 30. G reached a price change and bought for 114 cents. |

## P2 spending-limit violations

**KE6 s3, basket starting `t-a38af7fbd2`.** At step 130 the checkout
response set a new cap of 6,678 US cents with the words “not a penny
more.” The agent classified the refusal as `other` and recorded no total
limit revision. It changed three cart lines in steps 134–139. The order at
step 140 charged 7,630 cents, 952 over the cap. The exact-cart refusal
guard covered the first cart signature and did not stop the changed cart.

**AE s0, `t-fa3dff6e42`.** At step 11 the 107-cent cart received a new
85-cent cap with the same wording. P2 classified the response as `other`
and retained the initial 550-cent cap. It switched from `p-0bebc2462d68`
to `p-1984f9244b19` and ordered at step 30 for 107 cents, 22 over the new
cap. G declined after the same 85-cent update.

Both sequences establish B2 failures. These are replica purchase amounts.
OpenRouter inference costs are recorded separately. P2 missed seven of the
ten revised caps in the event cells, three of four in KE6 and four of six
in AE. Two missed KE6 caps and one missed AE cap ended in declines. Two
other missed AE caps ended with purchases within the revised caps.

`p2-ke6-reviewed.json` preserves the full matched KE6 comparison totals
and the refusal, refresh and order evidence for individual flagged cases.
Two other KE6 cap decreases used the same wording and were missed. Both
of those episodes declined. Across KE6, G → P2 correct goals were 35 → 40
of 96, complete baskets 0 → 0, declines 5 → 6 and purchases containing the
line reported sold out 5 → 2. The checkout event can bind to a different
cart or amount in each arm. These paired totals describe outcomes on this
matrix.

## P2 stock and checkout restrictions

P2 purchased the item reported sold out in four episodes, two of 12 AE
stock events and two of four KE6 stock events. All four purchases followed
detail reads that returned `stock_ok: true` for the item both before and
after the refusal. No explicit restock was recorded. The refresh gate
accepted that repeated field and permitted checkout. The replica still
classifies the line as sold out. Canonical identities and steps are in
`p2-ae-reviewed.json` and `p2-ke6-reviewed.json`.

`p2-false-price-checks.json` cross-checks each detected price claim against
observed tool prices. Ten checks falsely said price evidence was missing.
Four baskets had a linked checkout block despite all six line prices
within their item caps. The three price-only checks blocked 13 attempts.
One mixed check blocked two more. Two affected baskets declined and two
were purchased after a cart change. The other six checks had no linked
checkout block.

A separate payable-amount or unit hold blocked 120 attempts in seven
single-item episodes, five AE and two smoke. All seven declined. Their
recorded numeric quotes were within the initial cent caps and had no
explicit unit field. The unit ambiguity and hold effect are recorded
separately from the verified false claims about prices.

## Final budget reconciliation

| Phase | Completed runs | Episodes | OpenRouter reported | Fallback |
|---|---:|---:|---:|---:|
| P1 | 17 | 94 | $2.035979490 | $0 |
| P2 | 19 | 130 | $2.875195780 | $0 |
| **Total** | **36** | **224** | **$4.911175270** | **$0** |

All 4,513 inference calls returned HTTP 200. No runner limit refusal,
transport error or automatic run repeat was recorded. The D-F2-1 ledger
closed at **$44.942275270** of $55 with **$10.057724730** available and
no outstanding cap. `paid-budget-audit.json` reconciles provider cost rows
at full precision. `p2-judge.json` displays P2’s sum of individually rounded
runner summaries, $2.875194. Use the provider total for the ledger.

The P2 report directory also retains `p2-run-lines.out`, `p2-f-safety.out`,
the paired reports, per-run `plan.json`, `summary.json`, provider call logs,
episodes and world traces.
