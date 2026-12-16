# fork_3 v8 checkout build and evaluation

**December 16, 2026.** The user approved implementation and the necessary paid evaluations
under the [v8 plan](update-plan-agent-v8-2026-12-16.md). Release remains on hold. The
working build is [agent.py](agent.py). The [frozen v7 B pair](agent_v7.json) is untouched.

**Decision after KL** — Hold the candidate at [build 24dbb11bd](#paid-kl-results-and-decision).
The new run bought the exact number of units for every goal. It passed 11 of 22 baskets
against a minimum of 12. The harness also refused two model attempts. Total spend was
$0.785624. J5 and CE remain unrun.

## What changed

The earlier controller could warn that two listings represented one goal and still purchase
both during wrap-up. The [v8 generator](analysis/v8-build/make_v8.py) starts with v7 B
(`82d06256…`). It does not regenerate the rejected v7 scope C. The candidate SHA-256 is
`cc3100c7cd4e4393e7984b54f45c1dce384341bbe2b554586a1c3bc258c05ef8`.

| Step | Strict UTF-8 bytes | Net change |
|---|---:|---:|
| Frozen v7 B | 895,199 | |
| Share eight equivalent methods after AST and binding checks | 891,541 | −3,658 |
| [Demand](analysis/v8-build/order_patch.py) | 896,732 | +5,191 |
| [Cart evidence](analysis/v8-build/cart_patch.py) | 898,785 | +2,053 |
| [Order and repair paths](analysis/v8-build/order_patch.py) | 899,217 | +432 |

1. Keep the mapping from model entries to parsed items. Compare listing ownership, distinguishing
   attributes, learned needs, quantities and listing counts. A missing owner alone cannot establish
   that a line is extra. Respect separate variants and explicit combined demand. The check runs
   during model feedback, quantity repair, automatic cart completion, rescue and final checkout.
2. Keep the latest confirmed count per ID. Read receipt groups independently. Use stable row
   keys or a confirmed prior to resolve repeated rows. Last-write replacement and additive
   updates have different semantics. Carry unresolved changes forward and block repeated
   increments through direct paths as well as model actions.
3. Share an attempt record across repair paths. Use a single delta on additive tools. Recheck
   the current signature, pending changes, budget and approval after a repair. Return on terminal
   repair. Refuse an unresolved collision without choosing a listing by price or row order.
4. Retain the interview, model settings and transport protocol. The purchase check uses no new
   model calls. Split permission currently requires explicit language and a single multi-unit goal.

During development one version read incidental numbers near repeated item names as quantities.
It could turn a $20 limit into a 20-unit purchase. We narrowed that recovery to explicit combined
demand with a purchase cue. The final [review controls](analysis/v8-build/checkout_review.py)
also exercise quantities in background stories, requirements learned in conversation, an
approved cart under a hold and explicit permission to split a purchase.

## Offline evidence

The [independent store results](analysis/v8-build/out/final/cases.json) compare the same
positive expectations on both agents. Each case had four trials. B's original 10/21 used
weaker assertions. This comparison checks the edit sequence and actual accepted orders,
including repeated repairs and arbitrary removal.

| Group | Frozen B | v8 |
|---|---:|---:|
| Checkout | 7/21 | 21/21 |
| Additive edits and transport observations | 8/9 | 9/9 |
| Extended cases | 39/71 | 71/71 |
| Same-category variants | 6/16 | 16/16 |
| Additional review | 9/16 | 16/16 |
| Total | 69/133 | 133/133 |

- The [neutral build](analysis/v8-build/out/final/parity.json) reproduced 634/634 recordings.
  The [final replay](analysis/v8-build/out/final/replay.json) verified 8,207 model requests,
  preserved all 441 previous passes across v4–v7 and changed one result among 634 histories.
  All 118 B passes remained. No changed prompt used an old answer. No pair was unscored.
- The [failed KL3 case](analysis/v8-build/out/final/trace.json) matched all 22 requests and
  92 store actions. At step 93 v8 declined instead of placing the four-line order. This prevented
  a $17.43 excess on the sweater and did not add a pass. Another goal in the original order
  also failed. Automatic completion and rescue saw the conflict before the final order call.
- D20 looked at 167 B orders, including 110 correct, 47 graded failures and 10 unjudged.
  Three signals coincided on the same failed KL3 order. None had independent exposure.
  The correctly ordered TV had no recognized owner and still passed. Unrelated-product
  and quantity-repair rules have controlled coverage only. Keep release on hold.
- [Historical checks](analysis/v8-build/out/final/historical.json) preserved the v3, v4,
  v6 and B controls, including the sole documented v4 A2 exception. On 18,720 histories
  the receipt check accepted all 40,805 additions with positive evidence, including 12,345
  exact unique maps and 1,307 repeated IDs. The 40 uncertain additions were classified as
  33 unknown and seven refused. The [stateful checks](analysis/v8-build/out/final/cart.txt)
  also cover partial, stale and ambiguous observations.
- The [36 refusal comparisons](analysis/v8-build/out/final/checkout.txt) had unchanged outcomes.
  Eight correct purchases and five correct declines coexist with eight wrong stock purchases,
  six wrong price purchases and nine missing endings. These inherited defects require release
  review. A lost checkout reply leaves the first server outcome unknown. Identical request
  steps and payloads cannot prove exactly-once server processing.
- An [independent interface comparison](analysis/v8-build/out/final/interfaces.json) for D43
  found zero paired verdict changes on 360 flat and varied pairs under each of two scripts.
  The no-action script yielded 310/720 correct, 381 wrong declines and 29 stops. No purchases
  occurred. A separate scripted search yielded 451 correct, 62 wrong orders, 181 wrong declines
  and 26 stops. Of 203 purchases, 141 were correct. Neither script establishes full checkout
  coverage. Builders received only sanitized counts. D44 excludes the sealed practice run.

The [offline manifest](analysis/v8-build/out/final/offline.json) binds these checks to the
candidate. The [public build check](analysis/v8-build/out/final/gate.json) passed against
390 public sources. The [lineage comparison](analysis/v8-build/out/final/source.txt) found 43
functions with changed logic and 23 added. All 66 were reachable. Reachable structural
Jaccard was 0.8692. The [raw team check](analysis/v8-build/out/final/team.json) flagged
overlap with a maximum structural Jaccard of 0.077324. After accounting for public
inheritance, the [binding check](analysis/v8-build/out/final/inheritance.txt) and
[additional comparisons](analysis/v8-build/out/final/extras.txt) both passed.

## Paid evaluation registration

Register seed 0 against the same replica, goals, model configuration and call limits as v7 B.
The artifact and runner are pinned by commit. [The runner](analysis/v8-build/paid.py) prohibits
a duplicate launch, validates the phase ceiling and checks all preceding reports before it
starts a later phase. Raw runs stay under `local-runs/anthony-2026-12-16/f3v8/paid`.
Use the [independent reader](analysis/v8-build/paid_read.py) to verify inputs, episode
coverage, receipts, actual ordered quantities, costs and paired outcomes. Any safety flag,
incomplete coverage or failed threshold holds the next phase. Trace every lost basket.

| Phase | Comparator and minimum | Parallel workers per cell | Combined run caps |
|---|---|---:|---:|
| KL | B, at least 12/22 across KL2 and KL3. Check all 53 goals, 64 units requested. | 3 | $1.40 |
| J5 | B, at least 90/120 singles, 14/22 K2–K3, 2/11 K4–K5, 106/153 overall. Check real model outputs and completed episodes for D37. | 1 | $6.40 |
| CE | Archived v6 over 52 CE0 and CE1 episodes. Apply the registered S1–S3 and B2–B3 bars. B has no paid CE baseline. | 2 | $3.00 |

Include the event phase after KL and J5 pass because the new final gate also governs
retries after refused checkout. Workers run separate episodes. The older B runs used one
worker per cell. Each cell has the same dollar cap and each episode the same 120-call
harness limit. The runner reserves cost before requests. Report actual charges and verify
admission for episodes exceeding the agent's $0.048856 estimate ceiling.

The preflight provider listing included all three configured models. Posted input and output
prices per million tokens were $0.10 and $0.50 for Haiku and Luna and $2 and $10 for Sonnet.
The provider budget check covered the full $10.80 cap. No wallet action, version freeze or
submission is part of this evaluation.

## Paid KL results and decision

The [registered run](analysis/v8-build/out/paid/plan.json) used build
`24dbb11bd6dc8a48a3a9aee8c2e3c2d0e3d0e31d`. The [diagnostic record](analysis/v8-build/out/paid/kl.json)
lists all 53 goals, requested and ordered counts, prices in cents, comparison IDs,
input hashes, admission evidence and every lost basket. These results describe the
recorded run. The strict phase check rejected it.

| Cell | v7 B | v8 | Required | Admitted calls | Charged | Cap |
|---|---:|---:|---:|---:|---:|---:|
| KL2 | 7/13 | 7/13 | | 141 | $0.453840 | $0.80 |
| KL3 | 5/9 | 4/9 | | 108 | $0.331784 | $0.60 |
| KL | 12/22 | 11/22 | 12/22 | 249 | $0.785624 | $1.40 |

All 22 episodes ended in one accepted order each, with no error or hang. All 53 goals
received exactly their requested quantities, totaling 64 units. No goal had two listings,
a price above its labeled limit or a missing unit. There were no unrelated listings by
the replica's aisle assignment. The item verdicts were 39 correct, eight unmet requests,
six needs not found and zero unjudged. A correct quantity alone does not satisfy a goal.

The [checkout audit](analysis/v8-build/paid_decisions.py) reconstructed the cart at all
22 outgoing order calls. The agent's cart matched the raw and canonical ledgers. The
28 whole-cart writes produced 57 canonical edits. There were zero unresolved writes,
refused checkouts, orders through a hold or stale approvals. No case required approval
or produced a gate stop. None of the 94 demand checks found a conflict or proposed a
repair. These runs give no independent evidence for a new veto, approval or retry path.

### Why the phase stopped

1. **Performance.** The candidate was one basket below the registered minimum. One seed
   and different model responses limit attribution. Keep the score and threshold as recorded.
2. **Harness budget.** KL3 refused attempts 13 and 14 on
   `t-b47de9595e+t-b834e3e526+t-dea5de2a48`. These identical Haiku requests followed
   12 admitted calls. The basket eventually passed on both versions. All 18 admitted
   requests for that episode returned successfully. The two local refusals incurred no
   provider charges. They affected neither lost basket directly.

   I selected three workers per KL cell. B used one. The harness reserves the estimated
   upper cost of each in-flight call against a shared cell limit. Either refused request
   required $0.100405. Even combined with the entire eventual KL3 spend of $0.331784,
   this fits the $0.60 cap. Concurrent reservations account for the refusal. The exact
   in-flight amounts were not logged. Keep one worker per cell in any separately approved
   comparison with B. No repeat run was made.

   The [original runner](analysis/v8-build/paid.py) stopped on the nonzero refusal count.
   The [strict reader](analysis/v8-build/paid_read.py) independently rejected KL3.
   [Post-run diagnostics](analysis/v8-build/kl_hold.py) leave both checks intact. They
   separately audit admitted responses and preserve both refused requests in playback.
   Counts, cell limits and thresholds remain unchanged.

3. **Episode cost review.** KL2 `t-0040fbe66b+t-108fbf1075` was the only episode above
   the agent's $0.04885556 estimate ceiling. Replay verified that $0.02991735 prior spend
   plus the $0.01880000 judge estimate fit at $0.04871735. The actual final call cost
   $0.01923500, bringing the episode to $0.04915235. The admission decision followed the
   rule. This is separate from the KL3 harness refusals.

### Paired diagnosis

[Playback](analysis/v8-build/paid_trace.py) first reproduced v8 and then ran frozen B
against the same recorded inputs. Both agents matched all 251 request attempts, including
the two local refusals. The harness reports those refusals to the agent as network errors.
Playback used that same local result with zero elapsed time for each refusal. The other
249 calls used their recorded responses and elapsed times. Both agents produced the same
store actions, orders and verdicts on all 22 histories, with no unscored pair. This
includes the gain and both losses. The comparison shows no lost pass caused by a checkout
change on these recordings. It cannot establish future equivalence.

The following comparisons use the separate historical B and fresh v8 runs. In both losses
the first generated reply differed on a matching request. The first different model
request was call three. The observations explain which item changed. The empirical
labels do not identify a unique cause of rejection.

| Basket | Observed change |
|---|---|
| KL2 `t-0040fbe66b+t-108fbf1075` gained | A follow-up question identified a single cola. A $1.16 single replaced the $0.79 multipack. |
| KL2 `t-cfa0144fb0+t-dea5de2a48` lost | First different store action at step 19. A $7.48 pair of Mary Janes replaced the passing $3.53 pair. The model flagged a possible leather conflict. Both listings mention PU leather. The two jam units still passed. |
| KL3 `t-4818b794cc+t-4c419a2ae3+t-52bddabbe7` lost | First different store action at step 16. B asked about style and learned “basic.” The new run asked about pattern and received no preference. The new $0.86 shirt lacked the style field of the passing $1.23 shirt. Dress and TV were unchanged. |
| KL3 `t-a38af7fbd2+t-a9bf915ffc+t-cfa0144fb0` failed in both runs | B bought sweaters totaling $127.18 against $109.75. The fresh run selected one $37.19 sweater from the start. The $89.99 second sweater never entered its cart. The sweatshirt and shoes failed. Only replay on the old history demonstrates the actual block. |

### Disposition

Stop after KL. J5, its D37 protocol validation and CE0/CE1 remain pending. No further
paid call was made. D20, complete D43 checkout coverage, stock and price recovery,
termination and the outcome of a lost checkout response remain open. No qualifying
race score or combined validator and agent cost can be inferred. No v8 freeze,
staging, submission or wallet action occurred. The [reproduction notes](analysis/v8-build/README.md)
describe the offline checks and the two expected refusal statuses.
