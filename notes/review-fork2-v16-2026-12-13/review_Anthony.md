# fork_2 v16 review, and the v15 / v16 submission choice (Anthony)

December 13, 2026, written on the user's instruction (translated): "Only fork_2 is being updated and submitted,
and it is now at v16. Review v16, compare it with v15, and judge which one should be the submission candidate."

| | v15 | v16 |
|---|---|---|
| File | [`agent_v15.py`](../../forks/fork_2/agent_v15.py) | [`agent_v16.py`](../../forks/fork_2/agent_v16.py) |
| SHA-256 | `55c7c4ab8246c1f17c9c629f19bdb9969ce939ed4231e76e106c2935ee3f186f` | `18a691d7875e8d86597a021179e1ff900fa6db2fb910e02e9480e05b82d4f888` |
| Bytes | 786,938 | 785,488 |
| Change | v14 + G1 (the shopper-message budget returned to the source) | v15 + D1-out (`pick_swap`'s executed checkout-time swap returned to the source) |
| Reviews | Wesley's and Kevin's Claude sessions ([assessment](../review-fork2-v15-2026-12-13/assessment-kevin.md)) | this review |
| Race-53 judge | pre-registered ([race 53](../../forks/fork_2/analysis/race53/preregistration-race53.md)) | needs a dated addendum with E-1 to E-3 predictions |

**Method.** No paid call was made. The sources were read as text, and the review ran the builder's offline suite
and its own counts on the repository's recordings and the public race harvests. The scripts and outputs are in
[evidence_Anthony/](evidence_Anthony/).

## Verdict

- **Both versions are fit to race.** The only difference is D1-out, a clean removal of fork-only code. The
  expected race difference between them is small, within one race's noise.
- **Recommended submission candidate: v16.** It meets the build log's stop condition, and it removes a mechanism
  with three demonstrated failure shapes (sections 2-3):
  - the endgame swap-and-revert;
  - a wrong-kind swap proposal;
  - steps wasted on swaps the model reverts.

  D1 has no D1-specific race gain that the public data can show. Its replica cost is concentrated on two
  qualifying tasks, which the qualifying margin covers.
- **Two conditions.**
  1. The race-53 pre-registration gets its dated v16 addendum before the submission, as the v16 plan requires.
     Section 6 proposes the predictions.
  2. The submission happens by about 14:00 UTC (the v15 assessment's safe point; race 53's qualifying closes at
     19:00 UTC).
- **The fallback is v15,** if either condition fails. v15 has two reviews and a complete judge, and choosing it
  costs nothing but the endgame exposure section 3 describes.
- **The confidence is moderate, not high.** One race-level count points the other way (section 3.3), even though
  it cannot be attributed to D1.

## 1. D1-out's scope: verified

**The text diff** (`diff agent_v15.py agent_v16.py`, 26 changed lines) touches exactly three places:
- the `self.pick_swaps` state in `Ending._state`;
- `Ending.pick_swap` with its `@_soft('')` decorator;
- the checkout path in `Loom.buy_holds`, which now calls `self.silent_hold()` where it called
  `self.pick_swap() or self.silent_hold()`.

**The AST comparison.**
- Every class method's decorators and body were compared.
- **Removed:** `Ending.pick_swap` only.
- **Changed:** `Ending._state` and `Loom.buy_holds` only.
- **The decorators are intact.** The build log's near-miss (the orphaned decorator landing on `silent_on`) did not
  happen.
- No `pick_swap` or `pick_swaps` reference remains in the agent.
- `proven_candidates`, `others_cost` and `swap_line` stay, and are still used by `silent_hold` and `proven_basket`.

**The offline suite, re-run here** (`full_suite.sh` on both frozen files; [suite_v15_v16_anthony.txt](evidence_Anthony/out/suite_v15_v16_anthony.txt)).
- **41 of 46 checks give identical output** on v15 and v16, reproducing the build log's comparison.
- **The five that differ are exactly the `pick_swap` checks the build log lists:**
  - `pick_code` (no code pick any more);
  - `review_v4_cases`, 63/63 → 61/62;
  - `review_v5_cases`, 14/14 → 12/14;
  - `no_wrong_decline`, 2/3 → 1/3 (the predicted `t-a9bf915ffc` cost);
  - `d123_replay`, which counts D1 as retired in v16.
- **Checks that fail or error do so identically on both builds:** `review_v9_cases`, `step_wordings`, `twin_pair`,
  `lead_allocation` and others. They are not D1-related.

**The cross-replay** ([cross_replay.out](../../forks/fork_2/analysis/v16-build/out/cross_replay.out)) agrees with the
recordings:
- the four divergent episodes are exactly the four with a recorded `pick_swap` move;
- each divergence starts at that event.

## 2. What D1 does in the local record (updated through run75)

[`swap_counterfactual.py`](../../forks/fork_2/analysis/v14-candidates/swap_counterfactual.py), unchanged, re-run over
every recorded run, runs 42-75
([out](evidence_Anthony/out/swap_counterfactual_runs42-75.out)). The v15 review's count stopped at run67.

| `pick_swap` move | Count |
|---|---|
| Rescue: not correct without the swap, correct with it | 9 |
| Same label | 2 |
| Harm by label | 0 |
| Unjudged (`t-a9bf915ffc`, unlabelled order) | 5 |
| Swapped-in listing not in the final order (reverted), the part still correct | 20 |
| The same, the part ended `not_the_best_option` | 4 |
| No order after the swap (run69, basket 2) | 1 |

**The rescues are two tasks, repeated.** All 9 are `t-b47de9595e` or `t-32cbbe307e`, measured again in each run.
- `t-b47de9595e` depends on the model without D1. v16's run74 bought the dearer cardigan (the predicted cost),
  while v16's run75 basket bought the right one with no swap.
- `t-32cbbe307e` was correct without a swap in run74.

**D3 stays.** `silent_search` (D3, kept in v16) has 7 rescues, all on `t-a9bf915ffc`, and it still rescued that
task in v16's run75 basket.

**A recurring wasted swap.** In the basket containing `t-56b3551396`, `pick_swap` swapped `p-a7cb907965b6` for
`p-4a7c90241773` in 14 basket runs since v4. The model reverted every one, and the basket ended incomplete each
time ([pickswap_revert.out](../review-fork2-v15-2026-12-13/evidence_v15/remaining/out/pickswap_revert.out) and the
rows above). In v16's run75 that basket took 30 steps, against v15's 38 in run73, with the same outcome.

## 3. What D1 does in races (races 50-52, public harvests)

### 3.1 The endgame and the wrong-kind proposal

In race 52 (v13), the endgame measures were 4/3/4 runs for the fork against `sasu_v8`'s 0/0/1
([dry run](../../forks/fork_2/analysis/race53/dry-run/g1_race52.out)):
- E-1, runs with no final order;
- E-2, first finishing calls refused with 0 steps left;
- E-3, A → B → A carts before the first finishing call.

`t-2a1f5b1683` carries D1's signature in both runs
([endgame_detail.out](../review-fork2-v15-2026-12-13/evidence_v15/remaining/out/endgame_detail.out)), and the trace
shows a second defect beyond the step cost.
- **The swapped-in listing was the wrong kind.** It was `p-0bc26d081d24`, a tabletop "Mid-Century 2-Toned
  Stoneware Planter", on a "hanging planter" request. D1's strict proof is by requirement keys and does not test
  the kind of item.
- **The model's revert was the right move.** It then cost the order: the first checkout fell on step 50 of 50, the
  store answered with a note, and no step was left.

### 3.2 No D1-specific rescue signature

[late_swap_signature.py](evidence_Anthony/scripts/late_swap_signature.py) counts the cart changes in the 8 steps
before the first finishing call. It uses the same window and readers as the pre-registered E-3. Outputs:
[races 50-51](evidence_Anthony/out/late_swap_signature.out) and
[race 52](evidence_Anthony/out/late_swap_signature_race52.out).

| Race (`train` version) | D1 | `train` kept late swaps (passed) | `sasu_v8` kept late swaps (passed) | `train` reverted (passed) | `sasu_v8` reverted (passed) |
|---|---|---|---|---|---|
| 50 (v0) | absent | 24 (9) | 19 (8) | 3 (1) | 1 (0) |
| 51 (v8) | present | 16 (4) | 17 (7) | 1 (0) | 0 (0) |
| 52 (v13) | present | 22 (8) | 20 (11) | 4 (0) | 1 (0) |

If D1's checkout swaps rescued orders in races, the fork would show more kept late swaps than `sasu_v8`, or more
passes among them, in races 51 and 52. It shows neither:
- the kept-swap counts are level with `sasu_v8` and with race 50, where the fork had no D1;
- the pass rate of those runs is lower than `sasu_v8`'s (25% against 41%, and 36% against 55%).

The reverted shape occurs in D1 races and fails every time.

**Caveat.** Race bodies cannot show whether code or the model made a cart write, and the request text is null, so
the cheapest-pick rule is unreadable. This is a signature count.

### 3.3 One count that points the other way

[failure_categories.py](evidence_Anthony/scripts/failure_categories.py)
([out](evidence_Anthony/out/failure_categories.out)) counts `not_the_best_option` failures, `train` against
`sasu_v8`:

| Race | D1 | `train` | `sasu_v8` | Difference |
|---|---|---|---|---|
| 50 | absent | 12 | 13 | −1 |
| 51 | present | 5 | 9 | −4 |
| 52 | present | 11 | 13 | −2 |

With D1 present the fork had slightly fewer not-best failures than in race 50. That is consistent with a small D1
gain, but it cannot be attributed to D1:
- v8 and v13 differ from v0 in more pick logic, D2, D3 and the proven-first fill among them;
- all of that logic stays in v16;
- the counts are small (a Poisson SD of about 3).

The D1-specific signature in section 3.2 shows no gain. Even so, this count is the main reason the confidence in
the verdict is moderate.

**Race 52's `did_not_finish`.**
- The fork had 4, against `sasu_v8`'s 0.
- Two are D1's signature (`t-2a1f5b1683`).
- Two are the emptied-cart commit (`E49`, `t-427b025a79` and `t-88b1a1a9da`), which traces to no fork code and
  stays in v16.

## 4. The trade, judged

**Qualifying.**
- **The replica cost is about 1-2 of 30 per pass,** on `t-b47de9595e` and sometimes `t-32cbbe307e`.
- **Measured:** v16's run74 scored 26/30. Its two losses are traced: `t-b47de9595e`, the predicted cost, and
  `t-20fcb00ff0`, dialogue variance.
- **The margin covers it:** 26-29 of 30 against the 17 needed.

**Race.**
- **D1's gain:** none D1-specific in public data (3.2); one confounded count (3.3).
- **D1's harm:**
  - the endgame swap-and-revert, about 0-1 run per race, concentrated in stores that refuse the first finishing call;
  - the wrong-kind proposal;
  - wasted steps on reverted swaps.
- **The expected effect of D1-out** is between −2 and +2 runs per race, centred near zero to slightly positive.

**The smoke.**
- Replica: 26/30 against 26/30 + 1 unjudged.
- Baskets: 19/24 against 18/24 + 1 unjudged.
- Equal within run-to-run variance. Basket 6's change is a jam goal going from unjudged to correct, not a D1-out
  effect.

**The decision rests on design and risk.**
- D1 acts on the model's finishing call with a proof that ignores the kind of item, keeping only `tail()` steps.
- In most of its recorded moves the model rejected the swap: 24 of 41 swapped-in listings were not in the final
  order (59%; the v15 review counted 15 of 27 reverts in runs 53-73).
- v16 hands the cheapest-pick choice back to the source's ledger and the model, as `sasu_v8` does.

**The build log's question 2, the narrower change.** "Keep the swap only when it leaves the steps a refused finish
needs." It is a reasonable v17 candidate, but:
- it is not built, smoked or reviewed, and cannot be ready for race 53;
- it does not address the wrong-kind proposal, which needs a kind test in `proven_candidates` or a model check of
  the swapped-in listing.

Queue it after race 53, judged on E-1 to E-3 and the not-best count.

## 5. What v16 still carries (residual risks)

- **D3, `silent_hold`, is also an executed checkout-time swap.**
  - Its guard (`left() < tail() + value_room`, with `value_room` 12) keeps at least 12 steps beyond `tail()`. A
    revert cannot push the first finishing call to the last step through D3 alone.
  - It uses the same `proven_candidates`, so a wrong-kind swap stays possible when a requirement is silent.
  - No race signature has been attributed to it. It keeps its 7 replica rescues.
- **D2,** `proven_basket` and `order_proven`, is unchanged.
- **Source-shared defects are unchanged:**
  - the bundled-question settle (`t-20fcb00ff0` in run74);
  - the literal statement hold (`t-3254025544`);
  - the emptied-cart commit (`E49`).
- **One review.** The change is a removal, verified at the AST level, so a single review is proportionate. A second
  review is welcome if time allows, but the decision should not wait for it.

## 6. The race-53 addendum for v16 (proposed predictions)

The v16 plan requires a dated addendum before a v16 submission. Proposed content:

| Measure | Prediction for v16 | Basis |
|---|---|---|
| LS, G1-2, G1-3, G1-4 | unchanged from the v15 predictions | D1-out touches no question path. It acts only at the finishing call, after the interview |
| E-3 (A → B → A before the first finishing call) | at most `sasu_v8` + 1 | D1 was the fork-only source of executed checkout swaps with `tail()` steps kept. D3 keeps 12 extra steps |
| E-2 (first finishing call with a store note and 0 steps left) | at most `sasu_v8` + 1 | The swap-and-revert shape is removed. The source's own end-of-search timing stays |
| E-1 (no final order) | at most `sasu_v8` + 2 | The emptied-cart commit (`E49`) shape is shared with the source and stays |
| D1-out's cost (report) | `not_the_best_option` against `sasu_v8`, beside races 50-52 (−1, −4, −2) | A difference above +2 would indicate D1 had a race gain that this review could not see |

## 7. Answers to the build log's questions

1. **Is the scope clean?** Yes (section 1). Nothing else was removed. The three helpers stay and are used.
2. **Is the trade right?** Yes, on balance (sections 2-4). The narrower change is a v17 candidate, after race 53.
3. **What should E-1 to E-3 show?** See section 6.
