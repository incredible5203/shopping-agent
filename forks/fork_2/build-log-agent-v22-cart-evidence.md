# Fork 2 v22 cart evidence build · December 16, 2026

The [update plan](update-plan-agent-v22-cart-evidence-2026-12-16.md)
addresses the [checkout evidence failures](analysis/v22-plan/checkout-correction-paid-failure-analysis.md)
observed on `14a07e57`. Commit `97b8f55bf8f6d4c6b6ab2734ea135dc9e0207d07`
contains the working source and distribution file. Both have 861,052 strict
UTF-8 bytes and SHA-256
`59cc4d26b7713c2cfb1d27efab7fd61841fd1e759c872e85740979f051ee2b5e`.
The [build gate](analysis/v22-plan/build-gate-59cc4d26.json) passed size,
entry point, static, identity, explanatory text and similarity checks.
The [team comparison](../../../../local-runs/anthony-2026-12-16/v22-cart-evidence.yVQvHK/final/team.out)
covered 1,189 normalized functions and 200 long prompt paragraphs.
Of these, 952 functions and 173 paragraphs occur in public agents.
After accounting for that inheritance, the comparison found zero
overlapping functions or prompt paragraphs with the other team agents.

**Decision.** Keep this as an unfrozen development candidate. The controlled
tests show that the agent can use the missing evidence. Neither of the
reconstructed baskets was fully correct. The paid first wave on the prior
candidate retains its failed decision. This update made no paid calls,
started no follow-up wave and submitted nothing.

## Checkout evidence

1. [Repricing](agent.py#L13834) opens a quote session even when the shop
   has no cart read. [A successful cart write](agent.py#L11485) first
   updates quantities. It then invalidates the previous revision and
   [checks the returned cart](agent.py#L13961). The returned line IDs,
   quantities, prices, units and charge must agree. A subtotal needs a
   declared cart total contract and consistent line arithmetic. Fees count
   toward the limit. A refused write cannot establish a fresh quote.
   [The payment guard](agent.py#L14014) keeps a missing line price
   unresolved where an item cap applies. Stock holds remain independent.
2. [Review eligibility](agent.py#L12465) requires the requested kind in
   the main title, evidence of the required attributes and current stock
   for the quantity. Review prompts and alternative comparisons use those
   checks. [Cached negative decisions](agent.py#L12104) repeat the
   objective comparison while preserving independent hard reasons.
   [Named recommendations](agent.py#L12154) retain the replaced listing
   for a new comparison on both selection and reuse. This last path
   failed locally at intermediate hash `46dc2d0c`. A rival rose from 75
   to 130 against the original 100. It was still bought both before
   and after shortcut approval. The final candidate blocks both purchases
   and keeps the shortcut at 90.
3. [The offline judge](analysis/v22-plan/p2_judge.py#L175) reconstructs
   prices at each step. It examines the newest successful write even at
   an unchanged quantity, handles re-insertion at the replica's reset
   price and checks both orders and declines. [Review attribution](analysis/v22-plan/p2_judge.py#L273)
   uses an explicit step and cart key for new traces and a time-bounded
   same-cart lookup on older traces. It separates confirmed failures
   from requests for human review.

The ASTs of `ask_next`, `next_ask`, `settle`, `gate`, `purchase_duty_hold`,
`proven_basket`, `code_pass`, `spending_hold` and `line_payment` match
the previous paid source. No changes were made to provider settings,
the replica, the grader or the stock release policy.

## Offline controls

| Agent controls | Previous paid candidate where rerun | Final candidate |
|---|---:|---:|
| [Basket](checks/v22_basket.py) | | 83/83 |
| [Checkout](checks/v22_checkout.py) | | 41/41 |
| [Checkout holdout](checks/v22_checkout_holdout.py) | | 7/7 |
| [Refused checkout](checks/v22_refusal_store.py) | | 10/10 |
| [Refresh](checks/v22_refresh_correction.py) | 30/31 | 31/31 |
| [Spending](checks/v22_spending_correction.py) | | 24/24 |
| [Alternative review](checks/v22_review_correction.py) | 27/37 | 37/37 |
| [Cart mutation contracts](checks/v22_mutation_quotes.py) | 15/28 | 28/28 |
| **Total** | | **261/261** |

The ten approval controls gave the same output in isolation and in the
full checkout suite. The earlier independent second holdout passed 8/8
with only its source hash pin updated locally. [Judge controls](checks/v22_checkout_judge.py)
passed 7/7. The refresh fixture previously required a separate read
after a successful replacement that had already returned a valid total.
It now requires a read after an acknowledgement and separately verifies
the exact changed lines, quantity and charge on a full write response.

The [historical comparison](../../../../local-runs/anthony-2026-12-16/v22-cart-evidence.yVQvHK/final/suite-report.out)
covered all 50 checks on each build. Forty-six active outputs matched.
The only changed output was `picks`, where the review prompt changed
and both agents passed 8/8. No reported pass count fell. Both builds
had 47 zero exits and the same three retired checks with nonzero exits,
`review_v9_cases`, `step_wordings` and `twin_pair`. Some active checks
retain unmet historical expectations despite exiting zero. These include
`end_path_cases` at 11/12, `overrule_strict` at 19/20 and
`selfcheck_v19` at 10/11.

## Observed behavior in saved worlds

[Four fixed-state checks](checks/v22_recorded_quotes.py) restore the
recorded first refusal, brief and cart, reproduce the intervening store
calls and canonical observations, then attempt the next purchase locally.
They require the exact basket and payment, zero model calls and no event
fault. The prior candidate blocked all four. The final candidate passed
all four. Each pair of rows belongs to the same underlying episode.

| Contract | Quote step | Purchase step | Charge in cents | Correct goals |
|---|---:|---:|---:|---:|
| A, original | 105 | 106 | 7,644 | 3/6 |
| A, replacement | 165 | 166 | 7,242 | 3/6 |
| B, original | 59 | 60 | 2,365 | 5/6 |
| B, re-inserted | 78 | 79 | 2,361 | 5/6 |

For AE `t-38edeb49f9` a separate control used the paid listings, stock
refusal and adverse review. Neither the unavailable offer nor the accessory
remained eligible. It dispatched the 3,212-cent purchase. The earlier
store branch graded this selection `not_the_best_option`, so a recovered
correct order remains unproved.

[Strict replay](analysis/v22-plan/recorded_replay.py) first verified the
original build and hash. Native mismatches involved changed request
messages. These episodes were excluded from candidate comparison.
Both runs returned status 1 to signal incomplete native reproduction.

| Paid inputs | Native equal | Native mismatch | Same ending and actions | Changed ending | Stopped at changed model request |
|---|---:|---:|---:|---:|---:|
| Original v22 | 120/130 | 10 | 13 | 0 | 107 |
| Checkout correction | 38/46 | 8 | 22 | 1 | 15 |

The one changed ending was A. After 12 matching model requests, the
candidate submitted at step 106 for 7,644 instead of opening another
listing. B stopped on model request 12 after 42 store steps. AE stopped
on request 18. No saved reply was used after those differences. Peak
recorded-prefix reservations were $0.188850600 and $0.155497880,
respectively. These estimates include the next changed request when
present. They establish neither future complete-run costs nor paid scores.

## Rejudging the prior builds

The historical check reproduces 253/468 correct goals, 39 complete
orders and 34 declines on the original 130 episodes, including two
overages, seven missed revisions and four unsupported stock orders.
Rejudging the [46 prior correction episodes](paid-eval-agent-v22-checkout-correction.md)
returns the expected rejection. It identifies 35 A and 25 B false
freshness blocks in two declines. B's earlier block before a full quote
stays separate. Eleven AE blocks map to the same alternative review.
The audit records 110 stock holds, including 23 attempts requiring
scope review after a replacement. The shopper's unnamed stock refusal
did not identify the affected line. The agent still requires evidence
before releasing a definite hold.

## Reproduction and limits

The [local evidence directory](../../../../local-runs/anthony-2026-12-16/v22-cart-evidence.yVQvHK/)
contains the earlier paid-source controls, the historical and correction
rejudgments, private test outputs and the intermediate comparison. Its
[final directory](../../../../local-runs/anthony-2026-12-16/v22-cart-evidence.yVQvHK/final/)
contains the final gate, controls, two replay logs, fixed-state results
and historical suite outputs. An offline manifest checked the committed
hash against the existing five-run, 46-episode checkout plan. The
previously settled ledger remains $46.077265020 of $55.

Run the recorded controls from the private repository root. Set
`CHECKOUT` to the prior checkout wave directory and `P2` to the original
v22 phase-two directory.

```bash
FORK=forks/fork_2
AGENT=$FORK/dist/agent.py
python3 -I -B "$FORK/checks/v22_mutation_quotes.py" "$AGENT"
python3 -I -B "$FORK/checks/v22_recorded_quotes.py" "$CHECKOUT/KE6-v22-corrected-s1" "$AGENT"
python3 -I -B "$FORK/checks/v22_review_correction.py" "$AGENT" "$P2" --checkout-results "$CHECKOUT"
python3 -I -B "$FORK/checks/v22_checkout_judge.py" -v
```

The v21 comparison still has four unmet expectations out of 42, in
C6, C11, C12 and P1. The repository-wide run stopped after 509 passes
at the previously recorded mixed-agent `SetCart` assertion. Separately,
31 of 32 shared replica tests passed. `test_variants_keep_the_verdicts`
expects the first checkout to succeed for `checkout_events`, whose
[contract](../../tests/r20_replica_world.py#L688) deliberately refuses it.
The dedicated [event](analysis/v21-instruments/i10/variant_check.py)
and [multi-line](analysis/v21-instruments/lines/variant_check_lines.py)
replica checks passed 14/14 and 18/18. These last tests exercise the
store. The agent's write-quote evidence covers A, B and the tested aliases.
The separate multi-line `price_first` response remains outside that
coverage, and conservative title matching may omit valid synonyms.
