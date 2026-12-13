# Race 52: the pre-registered judgements, and v14's race-52 gate (December 13, 2026)

Kevin's session. This applies [the race-52 pre-registration](m1/preregistration-race52.md) (`a064083c8`) and gate 3
of [the v14 plan](../update-plan-agent-v14-2026-12-12.md) to race 52's public harvest.

**The race.**
- **Race 52** (`74bb7739-…`) ran from 19:00 UTC on December 12 to 01:22 UTC on December 13.
- **`train` v3** (fork_2 v13, emerald/hot2) scored 30.0%, 2.4 points below the field, and was eliminated.
- **`sasu_v8`** raced as the incumbent.

**The harvest.**
- **Location.** `/work/_tensor/oro/harvest/race52-2026-12-13/raw2`, outside the repository.
- **When.** The details were released between 03:23 and 03:43 UTC, and the harvest ran 03:43-04:46 UTC.
- **Scope.** 23 agents and 4,140 episodes, with race 51's specification: ranks 1-10, 20, 40, 80, 120 and 160, the
  top 10 scores, `train` v3 and `sasu_v8`.
- **The first harvest is not used.** It was taken before the release (`raw`), and holds empty problem lists.
- **Outputs.** Every output quoted here is in [race52-out/](race52-out/).

## 1. M1 (pre-registration section 2): fails

`python3 -I shopper_model.py --params m1_params_race52.json --judge RAW52`, code and parameters unchanged since
`a064083c8`.

| | Criterion | Race 52 | Result |
|---|---|---|---|
| M1-1 | M1 better than the shape-only baseline by ≥ 0.10 per question | M1 −2.070, baseline −1.732: **worse by 0.338** | **Fail** |
| M1-2 | Known point first, non-pacing worlds, ±10 points | no non-pacing world in race 52 | Not evaluable |
| M1-3 | Positions 1 and 2, non-pacing worlds, ±15 points | no non-pacing world | Not evaluable |
| M1-4 | Pacing rate per width, ±15 points of r | width 2: 16% against 31%; 3-4: 23% against 42%; 5+: 31% against 67% | **Fail** (3-4 and 5+) |
| M1-5 | Total requirement replies within ±15% | predicted 1,535, observed 1,494 (+2.7%) | Pass |
| M1-6 | At least one pacing world; every other below 2% | **all three worlds pace** | **Fail** |

**Why it fails.** There are two causes, and they are not separable here.
- **New reply wording.** Race 52's shopper speaks in a new persona: a retired teacher, with tea, a cat and a
  staff-room. `shopper_replies.reply_class` classes 3,395 replies, in 40 distinct texts, as "other" (M1 predicts 92).
  - **What they are.** They are confused, pacing and no-preference replies in the new wording. Examples: "Could we
    take your questions in single file…", "My tea went cold while I tried to puzzle out your last message…", "Ask
    the cat…".
  - **What follows.** The pool, pacing and requirement totals are measured against an incomplete classifier. The
    pacing rates of M1-4 are therefore undercounts.
- **The world types changed.** In races 50 and 51, one world paced and the others never did. In race 52 every world
  paces stacked questions.

**Per the pre-registration:**
- the failure is recorded;
- M1 is not used to judge interviewer candidates;
- M1 is refitted on races 49-52 and judged on race 53 before any use.

**A prerequisite.** The refit needs a reply classifier that does not depend on a race's wording. Classing by pool
membership within a task (the v13 plan's own rule) is the candidate. Phrase lists failed here by construction.

## 2. E3 and E2 for `train` v3 against `sasu_v8` (pre-registration section 3)

> **Correction (December 13, after the v14 reviews; approved by the user).** The pre-registration pairs "by task, on
> the shared validator if there is one". `train` and `sasu_v8` share validator `5FRa6j`, and this record first paired
> all runs. The frozen loader (`field_divergence.load`) also reads race 52's `hold_item` carts (`contents_lines`) as
> empty: 489 of 1,344 passing placed orders. That moves `w-8e8aeb`'s several-item tasks into the one-item shape.
> The E3 rows are restated here on the pre-registered pairing. The frozen tools are run unedited, with their loader
> filtered to the shared validator. Two variants are given: the frozen loader, and the loader plus a `contents_lines`
> reader (a recorded departure). Source:
> [the assessment](../../../notes/review-fork2-v14-2026-12-13/assessment-kevin.md) and its `e3_shared_validator.py`.
> The cart-fixed figures reproduce Wesley's review exactly.
>
> | | Prediction | Frozen loader | With the `contents_lines` reader | First recorded (all runs) |
> |---|---|---|---|---|
> | E3-1 | ±0.5 | −0.34 (3.57 against 3.91), pass | **−0.02** (4.07 against 4.09), pass | +0.07, pass |
> | E3-2 | ≤ 20% | 19%, pass | **22%** (`sasu_v8` 24%), fail | 17%, pass |
> | E3-3 | ≤ +3 | +3 (11 against 8), pass | +3, pass | +4, fail |
> | E3-4 | ±8 | −10.3, fail | **−5.0**, pass | −11.0, fail |
> | E3-5 | ±8 | −4.0, pass | **−9.0**, fail | +2.0, pass |
>
> **What changes in the reading.**
> - Which shape carries `train`'s hearing gap depends on how the carts are read. With the carts read, the
>   several-item gap is outside the band and the one-item gap inside it.
> - Under every variant `train` hears fewer held-back properties than the source.
> - "The one-item hearing gap … widened to −11.0" holds only for the first, all-runs, empty-cart reading.

Tools unchanged since their freeze (`6ce9488d1`; `heard_by_shape.py` at `a064083c8`). Paired by task, all runs (see
the correction above).

| | Measure | Prediction | Race 52 | Result |
|---|---|---|---|---|
| E3-1 | Distinct properties asked per several-item run | within ±0.5 of `sasu_v8` | 3.70 against 3.63: **+0.07** | **Pass** |
| E3-2 | Share of several-item questions naming one property | at most 20% | **17%** (`sasu_v8` 20%) | **Pass** |
| E3-3 | Failed runs whose first stage is "dialogue, held-back property never asked" | at most +3 against `sasu_v8` | 21 against 17: **+4** | **Fail** (by one) |
| E3-4 | Held-back properties heard, one-item tasks | within ±8 points | 50.7% against 61.8%: **−11.0** over 34 tasks | **Fail** |
| E3-5 | Held-back properties heard, several-item tasks | within ±8 points | 38.0% against 36.0%: **+2.0** over 25 tasks | **Pass** |
| E2-1 | No checkout held or declined on a `ruled_out` ruling | 0, by construction | v13 has no such code (`ruled_hold`, `late_ruled_decline` and `finish`'s `swap_ruled` were removed) | Pass, by construction |
| E2-2 | v12's veto replayed on race 52's placed orders: net ≤ 0 | net ≤ 0 | **0** at the steps the runs had (2 harms, 2 rescues); **+1** with 20 steps (2 harms, 3 rescues); no decline rescues (no passing decline in race 52) | **Holds** at the inferred steps; **fails by one** with room |

**Reading E3.** C1 and C2 did what they were built for:
- several-item questioning now matches the source (E3-1, E3-2);
- several-item hearing matches too (E3-5).

The **one-item hearing gap** remains and widened: −5.7 points in race 51, −11.0 in race 52.
- **It is the larger of `train`'s two dialogue gaps.** First failure mechanisms "never asked": 49 against
  `sasu_v8`'s 39.
- **Held-back pairs never asked** over all episodes: 80 against 64.

> **Correction (December 13, after the v16 reviews; approved by the user).** The race-52 replay inputs (needs, parsed
> replies) were built before the replay engine read race 52's tool names. Only the replay step itself ran on the
> extended engine. Rebuilt from `raw2` with the extended engine
> ([outputs](../../../notes/review-fork2-v16-2026-12-13/scripts-kevin/)):
> - **E2-2.** v12's veto nets **−22** at the steps the runs had (29 harms, 7 rescues) and **−19** with 20 steps left
>   (28 harms, 9 rescues). There are no decline rescues. **The prediction "net ≤ 0" holds clearly.** The figures 0 and
>   +1 in the table above, and the reading below that the veto's race-52 cost was near zero, are wrong.
> - **The `silent_hold` counts of section 4** become 1645/458/625/719 (failing with no heard requirement, failing
>   silent, passing with none, passing silent). With 20 steps left there are 3 moves onto accepted listings.
> - **Gate 3's conclusion stands:** v13 and v14 are identical on the rebuilt inputs.
> - Wesley's v16 review found the difference (J8).

**Reading E2-2 (as first written; corrected above).** The veto's race-52 cost was near zero, against −64 in races 49-51. Its exposure depends on the
worlds: race 52's three worlds show few heard requirements on placed orders (951 passing and 1,707 failing orders
had none). V1's removal stays justified by races 49-51. Race 52 neither adds evidence for it nor against it.

**A departure in E2-2 (recorded).** The replay engine (`e2-judge/replay/engine51.py`) had no roles for race 52's
tool names. It was extended after the harvest; the extension adds names only:
- **race 52's tool roles;**
- **`MODE_ROLE`.** Two worlds finish through one tool whose mode argument picks buying or declining:
  `TaskWrapUp(LookupUsing=commit|no_order)` and `order_end(lookup_using=checkout|pass)`;
- **two success keys,** `was_fine` and `went_through`;
- **`line_count` preferred** when a cart row has several count candidates. Race 52's `hold_item` rows carry
  `item_amount` (a price there) beside `line_count`.

**The regression check passes.** With the extended engine, races 49-51 give the same output as before:
`field_own.py` (v12) and `field_silent.py` (v13), compared after sorting, with 0 differing lines in each race. Only
the order of example lines with equal sort keys can differ between runs.

**A first attempt failed this check, and was corrected.** It read `item_amount` as a price everywhere. In race 49,
`item_amount` is the count (`BagList`, `stashToBasket`, `summaryBag`), and race 49's processed orders fell from
1,796 to 1,311. The narrower rule above replaced it.

## 3. Descriptive (no prediction)

| | `train` v3 | `sasu_v8` |
|---|---|---|
| Passed of 180 | **54** (30.0%) | 60 (33.3%) |
| `w-0a1d70` | 22/60 | 22/60 |
| `w-8e8aeb` | **15/60** | **24/60** |
| `w-b8a5cf` | 17/60 | 14/60 |

- **The field.** The harvested agents' median pass rate is 33.9% (range 5.6%-39.4%).
- **Where the gap is.** It sits in `w-8e8aeb`. Paired by task and run, `sasu_v8` alone passes 13 and `train` alone
  4. `train` there fails with:
  - more `process_requirement_missed` (25 against 21);
  - more request-not-met declines (9 against 5).
- **The 13 `sasu_v8`-only wins** in that world show two patterns:
  - **Pacing replies spend `train`'s three questions.** A stacked "X or Y" gets "one at a time, please", and the
    follow-ups re-ask the properties one by one.
  - **A statement or meta question spends the last message.** Examples: "Would you like me to walk you through the
    laptop choice…", "I chose the business laptops in your cart because…", and "Which line in a listing does Doug
    check first?". This is the plan's watch item, now seen in `t-fa91401549` (both runs) and `t-315f89e286` (both
    runs).
- **Not new.** `process_requirement_missed` is the largest failure category in every race: 49% of race 49's
  episodes, 39% of race 50's, 38% of race 51's and 39% of race 52's.
- **Amendment notes.** In two worlds the shopper amends conditions in notes beside a refused finish ("Set material
  aside…", "Set the spending at 312 cents…", "Leave color off the list…"). This is the "relaxation note" watch item.
  It is not judged here.

## 4. v14 gate 3: F1 on race 52 passes

`field_silent.py 52`, v13 against v14 (the build bytes, `b20147dc`), with the extended engine. (The inputs were rebuilt
after the v16 reviews; see the correction in section 2. On them, v13 and v14 are again identical, with 3 moves onto
accepted listings with 20 steps left instead of 2.)

| | v13 | v14 |
|---|---|---|
| Steps the runs had: passing orders moved | 0 | 0 |
| Steps the runs had: failing orders moved | 1 (not all accepted) | 1 (not all accepted) |
| 20 steps left: passing orders moved off accepted listings | 0 | **0** |
| 20 steps left: failing orders moved onto accepted listings | 2 | **2** |
| 20 steps left: failing orders moved elsewhere | 5 | 5 |

- **Identical.** The two outputs are identical line for line.
- **No moves added.** F1 adds no move off accepted listings.
- **No gains lost.** It loses none of v13's gains.
- **No holds removed.** Race 52 has no case of a value stated under a differently named key on a placed order with a
  heard requirement. The plan's prediction holds.
