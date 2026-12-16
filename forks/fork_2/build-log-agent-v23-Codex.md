# Fork 2 v23 development build

December 16, 2026 · [Plan](update-plan-agent-v22-followup-Codex-2026-12-16.md) · [Baseline findings](analysis/v22-plan/remaining-issues-Codex.md) · [Build gate](analysis/v23-build/build-gate-Codex.json)

**Decision.** Keep [v22](agent_v22.py) as the retained update candidate.
Use v23 for further evaluation. The build passed the static checks. It is
still a development build because historical behavior has changed and the
available recordings cannot settle the effect on completed purchases.
No paid evaluation, registration or submission was performed.

| Version | Location | UTF-8 bytes | SHA-256 |
|---|---|---:|---|
| v22, U23 | [Frozen candidate](agent_v22.json) from `c7031f49e` | 881,727 | `d5d5f377e488e7ac6f6e35faee6253cbdd857dd743772a43fe99af989ba560f9` |
| v23, U24 | [Working source](agent.py) and [distribution](dist/agent.py) | 899,995 | `3eb3572b7d6ec76730a0ffa916c86b396a4196a082ca17a59668622ec105dda9` |

The [v22 gate](dist/gate-v22.json) checks the exact pre-edit bytes.
The new build adds 18,268 bytes. The strict limit permits only **four
more bytes**. Recover space before extending it. The two v23 files are
byte-identical. The builder found no identity, security or explanatory
text faults. The [additional static comparison](analysis/v23-build/team-Codex.txt)
covered 352 public files and 42 team comparisons. In each team row the
last two counts measure shared functions and paragraphs after excluding
public material. Both counts were zero throughout.

## What changed

- **Cart writes.** Reject explicit negative transaction statuses and
  recognized nested failures even when a response echoes the requested
  cart. Stop dependent actions after a failed write. Check product and
  ordered quantity aliases against one another. Keep a proposed subset
  from silently becoming a complete order. The [independent checker](analysis/v23-build/receipts.py)
  also verifies canonical and displayed evidence against the previous
  checkout audit. The original shared judge remains unchanged.
- **Approval.** Distinguish an order question from a preference question.
  Check displayed amounts, event-specific duties, deferred and withdrawn
  permission and excluded products. A later positive reply can resolve a
  temporary hold when the verified cart and price still match. An old yes
  cannot authorize a different product at the same price.
- **Product evidence.** Reconcile visible contradictions, quantities and
  eligible rivals on first review, reused review and forced checkout.
  Recompute alternatives after stock, price or eligibility changes.
  Replacement attempts are checked against the budget, individual limits
  and earlier refusals. Equivalent pack fields can corroborate a single
  unit when the container field also supports a permitted form.
- **Required choices.** Reserve the contact and ending actions, ask a
  grounded question before a dependent write, reuse an applicable reply
  and reject a stale pick. A named exclusion with explicit delegation
  removes that listing from purchase and repair. An outstanding choice
  holds checkout. Delivery failure, unresolved replies and exhausted
  contact budgets have separate controls. Choice does not grant consent
  to buy.

The [component comparison](analysis/v23-build/components-Codex.json) starts
from frozen v22. Every arm retained the 26 previously correct agent cases.
The independent judge is counted separately.

| Active changes | Agent cases meeting their expected outcome out of 57 |
|---|---:|
| v22 | 26 |
| Write only / consent only / review only / choice only | 38 / 40 / 30 / 27 |
| Write and consent | 52 |
| Write, consent and review | 56 |
| Final without write / without consent / without review / without choice | 45 / 43 / 53 / 56 |
| All four | 57 |

The first integrated holdout exposed two cases where a customer who
paused after the total could no longer approve. The corrected build
retains a completed notice and permits a fresh approval. A historical
62-cent order exposed another overstrict check. The same pack size
appeared under two equivalent keys. Reconciling those values with the
container restored the full 15-action recording. A test adapter that
supplies replies directly also exposed an uninitialized delivery flag.
Initializing it at episode start restored the 27 of 32 noiseless
disclosures and removed all adapter errors in `race_shopper`.

## Offline verification

The groups overlap. A passing row describes only the exercised cases.

| Check | Result |
|---|---|
| [Follow-up outcomes](analysis/v23-build/focused-Codex.jsonl) | 57/57 agent and 9/9 judge. The 31 agent and four judge differences are resolved on these inputs. |
| [Additional receipt cases](checks/v23_receipts.py) | 26/26, including conflicting second lines, alias agreement, reordered fields, metadata and unrelated identifiers |
| [Choice](checks/v23_choice.py), [consent](checks/v23_consent.py), [review](checks/v23_review.py) | 28/28, 21/21 and 80/80, including the two archived checks in choice and review |
| Earlier cart checks | 261/261 across basket, checkout, holdout, refusal, refresh, mutation, spending and review correction, including the archived review |
| Earlier specialized checks | 64/64 amounts, 48/48 consent, 9/9 count views, 10/10 isolated approvals and both judge suites at 23/23 and 7/7 |
| [Payment probes](analysis/v23-build/quotes-Codex.jsonl) and [review probes](analysis/v23-build/review-Codex.jsonl) | 16/16 and 11/11. All eleven review results match v22. |
| Six checkout paths | 300/300 existing and [408/408 additional](checks/v23_routes.py) across separate and shared tools, one or two steps, and 17 scenarios |
| [Registered combinations](analysis/v23-build/holdout-design-Codex.md) | [First opened seed](analysis/v23-build/opened-Codex.jsonl) 36/36 and [final hash seed](analysis/v23-build/final-Codex.jsonl) 36/36. The case designs overlap. |
| Earlier controls | [All six recorded v22 seeds and the final v23 seed](analysis/v23-build/seeds-Codex.json) passed all 23 timeline and six changed-cart cases each. [Prior independent cases and wording](analysis/v23-build/resources-Codex.json) passed 8/8 each. |

The old `v22_cart_review_repair.py` stops at its first assertion that
expects a checkout of an already known brown item when blue is mandatory.
The original file remains intact. The v23 review test retains the other
controls and moves the two color changes after a legitimate first attempt.
Separate cases require zero purchases when the contradiction is visible
before the first attempt. The original suite cannot be reported as green.

## Recorded purchases and replay boundaries

[Strict replay](analysis/v23-build/replay-Codex.jsonl) checks that the original
source can reproduce its own run first. It stops before supplying any
response to an altered request. The supplemental clock uses independently
matched model completion times. Its rows reuse the same episodes.

| Archive and clock | Episodes | Equal | Changed request | Original failed to replay | Previously complete orders reproduced | Correct declines reproduced |
|---|---:|---:|---:|---:|---:|---:|
| Recent, original | 46 | 18 | 20 | 8 | 12/18 | 1/2 |
| Recent, supplemental | 46 | 22 | 24 | 0 | 13/18 | 1/2 |
| Earlier, original | 130 | 11 | 109 | 10 | 0/39 | 2/4 |
| Earlier, supplemental | 130 | 14 | 116 | 0 | 1/39 | 2/4 |

The original clock reproduced **12 of 18** earlier complete orders in
the recent set, down from [13 on v22](analysis/v22-plan/v22-replay-Codex.jsonl).
Five stopped when the model request changed and one original run failed
its own replay. The 71-cent order now shows the shelf before choosing.
The new question changes the request at call seven. The other four stops
follow price refusals. The supplemental clock restores the 8,259 and
7,630 baskets in their respective cohorts. No verified run reached a
different final outcome with all model requests matched. Unobserved
suffixes remain unknown.

Three formerly equal recent traces stopped at different requests. In
addition to the 71-cent order, the jar selection procedure changed on a
correct decline, and review changed before a 52-cent glasses purchase
that had been graded incorrect. The earlier cohort adds two stops on
the jar case. The [episode record](analysis/v23-build/replay-Codex.jsonl)
keeps each prior completion, correct decline, first different action
and request number separate. Do not combine the two overlapping cohorts.

The [44 original unresolved completions](analysis/v23-build/prior-stops-Codex.json)
were checked again against the original request boundaries. Four still
omit an unverified price and two reproduce under the supplemental clock.
Of the other 38, 36 reached the payment section of the review. In 33 of
those only the payment section changed. Three also changed other text.
Two stopped earlier, at request eight instead of 15 and 18 respectively.
They cannot be assigned to the later payment section on this build.

**Price refusals.** The [fixed-state checks](analysis/v23-build/price-branch-Codex.jsonl)
reproduced 4,028 at step 14, 662 at 18, 114 at 13 and 982 on a different
product at step 38 of 38. A missing refresh, a price above the limit, and
a refused substitution each stopped checkout on all four examples.
These 16 controls prescribe state transitions after the changed request.

**Six-line carts.** The original `v22_recorded_quotes.py` dispatches
the two A orders at 7,644 and 7,242. It reports a hold at B step 59 and
stops on the later B reconstruction. The [separate probe](analysis/v23-build/bstate-Codex.jsonl)
verifies all four original amounts, including 2,365 and 2,361. Neither
B history established the required choice. Both attempts were held.
Starting from the original 24-action prefix, the local customer asked for
a single unit. The historical product lacked that proof. With the other
five items and read schedule prescribed, the replacement branch refreshed
at step 57 and bought six lines for 2,428 at step 58. That branch supports
the checkout decision only. Full basket selection remains unverified.

## Optional changes and cost

[Sixteen selection trials](analysis/v23-build/selection-Codex.jsonl) crossed
single-field questions, ranking and detail diversity on two recorded
prefixes. Single-field wording removed one pacing reply in each prefix.
Ranking revealed one extra property in A and none in B. Diversifying
details increased A's eligible matches from 10 to 12 at fixed read count.
B remained at nine, and a same-title control lost a valid match. These
trials end before cart mutation. They cannot establish better complete
orders. All three optional changes remain outside the working agent.

All nine [resource comparisons](analysis/v23-build/resources-Codex.json)
preserved the expected terminal state, messages, reviews, store calls,
model calls and UTF-8 prompt bytes. The unchanged order used four store
calls, two scripted model calls and 8,557 prompt bytes on both versions.
Median paired elapsed time increased by 0.191 ms on this host. Timing
depends on concurrent load. No live model or paid budget was used.

## Remaining limits

- The [50-check comparison](analysis/v23-build/history-Codex.txt) found 35 equal
  outputs, 12 different and three retired. No active script crashed or
  lost a counted assertion. Five counts rose. `finish_rule` went from 4/6
  to 6/6, `no_wrong_decline` from 1/3 to 2/3, `purchase_validation` from
  4/7 to 5/7, `reading` from 8/9 to 9/9 and `review_v10_cases` from 14/25
  to 15/25. The retired checks still reference `step_ask`, `SHOW_STEP`
  and `twin_pair`. The report lists all remaining printed failures.
- **A measurable regression remains in question coverage.** The active
  `lead_allocation` arm held at 24/32 on practice inputs. On qualifying
  inputs it fell from 23.38/32 to 22/32 over 40 seeds. The entire drop is
  on the cola case that now consumes a required shelf-choice turn
  (3.38/4 to 2/4). The other arms still rely on removed methods and the
  overall script prints FAILED on both sources. The separate `race_shopper`
  check passed on both. Its calibrated race 49 estimate moved from 12.8
  to 12.5 of 32 and race 50 stayed at 15.4. These are local disclosure
  measurements. The effect on live orders is unknown.
- The [original 221 checks](analysis/v23-build/legacy-Codex.json) passed
  220. The old refresh expectation asks for another cart read after a
  verified replacement. The 1,500 rejection and 1,600 order still occur.
- The v21 comparison remains at 38/42. C6, C11 and C12 expect a purchase
  without an affirmative reply under the relevant approval conditions.
  P1 includes an above-limit purchase expectation.
- Two historical procedure cases still fail. A requested brand is absent
  from the listing, and a reply referring to the first option is not bound
  to a verified value. v22 bought without completing those procedures.
  v23 stops. Unknown wording and ungrounded choices remain a source of
  incomplete orders.
- The private shared checks passed 98/99. The known `checkout_events`
  first refusal fails `test_variants_keep_the_verdicts`. A separate rerun
  also reproduced the mixed baseline `test_cart_recovery[agent.py-baseline-1-a]`
  failure. The full 29,997-test repository suite was not completed.
  No shared test or grader was changed.

See the [verification commands](analysis/v23-build/README.md) for reproduction.
Keep v22 available for rollback. Further evaluation must establish actual
outcomes after changed requests before promoting v23.
