# fork_2 phase 1, made concrete: parity with the source in every condition

**Written.** December 13, 2026, by Wesley's Claude session, on the user's instruction ("make the phase 1 plan
concrete"; paid runs allowed for its judges). It follows
[the v17 review](../review-fork2-v17-wesley-2026-12-13/review_KevinClaude.md), section 8.2.

**For.** The user; Kevin's builder session, which owns fork_2's builds; Anthony.

**What phase 1 must deliver.** One version in which no class of fork-only change is kept without a paired
measurement in its favour, and which is not below its source in any measured condition. In race terms: within 3
runs of `sasu_v8` in total and no world more than 3 below it, on average over races.

**What exists after today.** The instruments (section 2), a measurement of every class of fork-only change on a
six-cell condition matrix at four seeds (section 4), and from it a build recipe and an ordered list of work
(sections 5 and 6). What remains is the builder's: the build itself, three contrasts the matrix could not finish,
the cells it still lacks, and the second round of the judge on the build.

**The result in brief** (section 4; passes on one-item cells, 480 episodes an arm):

| Arm | One-item passes | Basket goals correct of 212 |
|---|---|---|
| The source under the team's ceiling (the control) | 67.7% | 121 |
| The source at its own spend limits, as it races | 73.8% | 127 |
| The control with classes T, Q and I | 71.5% | 150 |
| v17 | 72.7% | 161 |

1. **The team's ceiling costs the source's design six points** (z = +3.2). Under it the second heavy judgment of
   a cart does not fit, and that judgment is what finds the cheaper listing on cheapest-rule tasks.
2. **v17 is level with the source as it races on one-item tasks and ahead of it on baskets.** It gets there by
   reading requests better, not by winning those tasks back: its own cheaper judgment is not shown the cheaper
   listings.
3. **By the registered rule, classes T, Q and I stay and classes P and E return to the source.** P costs three
   points and loses most where facts are spelt differently; E gives four back, partly on the tasks P loses. The
   arm with T, Q and I cannot be told apart from v17 here and carries 702 fewer lines.
4. **The next gain inside the ceiling is a cart judgment that fits twice and still reads the cheaper listings**
   (section 5, contrast 1).
5. **The API key's total limit of $100 was reached during the last runs.** Three contrasts and part of two
   arms are not run; section 4.1 says which data are whole.

Every number comes from a script in [`scripts/`](scripts/) with its output in [`out/`](out/), or from the run
records named beside it.

## 1. The fork-only surface, by class

v17 changes 59 of the source's 1,067 functions (two more differ only by a removed docstring), adds 94, and changes
three prompts. Every changed function belongs to exactly one of six classes. A class is a set of changes that
answers one question on the agent's path; the classes are ordered as the agent meets them.

| Class | What it changes | Changed functions | v17-only functions it brings | What it reads |
|---|---|---|---|---|
| **G** spend guard | which model a call may use, how long the loop may run | 13 | 8 (45 lines) | the agent's own spend |
| **T** tool and output handling | tool schemas with `anyOf`, `$ref`, `const`; unquoted keys in model output; a false success flag in a cart reply | 5 | 5 (with Q: 209 lines) | the world's own schemas and replies; the model's output |
| **Q** request reading | a budget and a pick rule per item; a second reading of the brief when its money figures conflict; conditional process steps | 8 | 14 | the request |
| **I** interview | the plan's inputs and prompt (`PLAN`), the shelf lead (`shelf_order`), the order of questions after a reply, grounding of what was heard | 9 | 10 (84 lines) | listing records (value spread), the shopper's replies |
| **P** record reading | how a wanted value is matched in a record (`_near_holds`, `_words_held`), when a record proves a need (`states_needs` → `need_holds`), the near-need gap, the category key | 10 | 18 (165 lines) | listing records |
| **E** end path | code decisions at the cart check, the buy, the decline and the approval gate: check overrule, proven order, sound end, silent hold, cart rebuild, refusal stands, code gate (`CHECK`) | 14 | 39 (537 lines) | listing records, store replies, the shopper's replies |

The rules inside each class:

| Class | Rule | Functions changed (v17-only functions) | Hook into the source's path |
|---|---|---|---|
| G | ceiling and pre-call guard | `_Limits.set_times`, `Runtime.think`, `start_counts`, `heavy_guess`, `note_usage`, `failed_call`, `Request.start_forbid`, `Chains.trail_models`, `Ending.dear_review` (`call_guess`, `fits`, `key_spent`, `affordable_tokens`, `note_rates`, `_chars`) | before every model call |
| G | heavy plan only with loop room | `Interview.ask_for_plan` (`heavy_plan_fits`) | the plan call |
| G | calls and loop length by item count | `Loom._state`, `Loom.run`, `Loom.turns` (`scale_calls`) | the loop |
| T | schema forms | `_shape`, `_shape_inside`, `Runtime.read_tools` (`_resolved`, `_merged`, `_branch`, `_filled`) | every tool call |
| T | model-output JSON | `_braced_obj` (`_quoted_keys`) | every structured reply |
| T | false flag in a cart reply | `_cart_refused` | cart writes |
| Q | per-item budget and pick | `Item.__init__`, `Request.read_budget`, `items_of_brief`, `merge_twins`, `brief_entries`, prompt `BRIEF` (`item_limits`, `item_pick`, `pick_text`, `picks_differ`, `same_kind`, `_money`) | the brief |
| Q | brief check | `Request.ask_brief`, `reread_brief` (`checked_brief`, `brief_conflicts`, `budget_fields`, `money_sentences`, `money_said`, `_same_money`, `_brief_limits`, `_plain_words`; call kinds `brief.again`, `brief.check`) | the brief |
| Q | conditional steps | `Request.read_process` | the brief (used by E's code gate) |
| I | plan inputs and lead | `CatalogRows._state`, `table_of`, `Interview.plan_lanes`, `lanes_in_order`, prompt `PLAN` (`shelf_order`, `spread_text`) | the plan |
| I | lane order after replies | `Interview._state`, `set_lanes`, `next_ask`, `reorder_lane` | each question |
| I | grounding of heard needs | `Interview.hear` (`grounded_needs`, `_need_grounded`, `_ground_*`, `_word_alike`, `_bare_value`) | each reply |
| P | value matching | `_near_holds`, `_words_held` (`_negated_in`, `_joined_in`, `_ignored`, `_overlaps`) | every source function that matches a value |
| P | proof of a need | `CartFit.states_needs`, `states_value` (`need_holds`, `need_stated`, `prop_pairs`, `bound_key`, `bound_pairs`, `fact_keys`, `excluded_held`, `_need_parts`, `_need_clauses`, `_reach_bound`, `_reach_state`) | the source's `stated_fit`, its fills and its checks |
| P | near-need gap | `SearchRank.near_need`, `near_gap`, `near_hold` (`shelf_says`, `own_values`) | the source's near hold |
| P | category key | `CatalogRows.category_key`, `better_key`, `CartFit.missing_items` (`_shelf_named`) | row tables, missing items |
| E | check overrule and its prompt | `CartCheck.check_cart`, `check_prompt`, prompt `CHECK` (`check_overruled`, `overrule_barred`, `needs_named`, `verdict_listings`, `short_record`) | the cart check |
| E | unproven lines block the review; late review needs proof | `CartFill.complete_cart`, `Ending.late_review` (`fit_proven`, `line_proven`, `line_items`, `code_rules_out`) | the cart review |
| E | ruled lines hold a plan | `CartFill.plan_holds` (`ruled_out`, `ruled_lines`, `order_holds`, `ranked_fits`, `twin_keys`, `held_under_twin`, `short_pairs`, `shelf_states`, `has_candidate`) | cart plans |
| E | proven order (D2) | `Ending.finish`, `Loom.call_reply` (`order_proven`, `proven_basket`, `cart_basket`, `proven_candidates`, `others_cost`) | the finish and a decline call |
| E | sound end at a decline | `Loom.call_reply`, `SearchDepth.decline_hold` (`sound_end`, `cart_sound`, `proven_picks`) | a decline call |
| E | silent hold (D3) | `Loom.buy_holds` (`silent_hold`, `silent_on`, `swap_line`) | a buy call |
| E | cart rebuild and surplus trim | `Ending.finish`, `Ending.whole_cart` (`rebuild_cart`, `trim_surplus`) | a refused checkout; the last cart |
| E | approval: refusal stands, code gate | `CartGate._state`, `CartGate.gate`, `Ending.finish`, `Loom.call_reply` (`refusal_stands`, `basket_sig`, `code_gate`, `code_gate_text`, `_step_core`, `_second_person`) | the approval step |
| E | code pass when the spend is out | `Loom.end_episode` (`code_pass`) | the end of the episode |

`Ending._state` and `CartGate._state` hold the state of the E rules. The source's `CartLines.cheaper_read`,
`others`, `showing_order` and `CartFit.unheld_kinds` are not in v17; an arm that keeps the source's callers keeps
them.

**One thing the syntax-tree comparison of v17's fills hides.** DF returned five fill functions to the source, and
they are equal to it by syntax tree. They call `stated_fit`, which calls `states_needs`, and that is class P: in
v17 it is two lines over the fork's own `need_holds`. So v17's "source fills" run on the fork's proof of a need.
An arm without P is the first place the source's fills run on the source's proof.

## 2. Instruments

| Instrument | File | What it does | State |
|---|---|---|---|
| Arm builder | [`arms/build_arm.py`](arms/build_arm.py) | builds the source text plus chosen classes of v17's changes; checks that every function equals the source's or v17's, that every name resolves, and that no kept source function is called with arguments it does not take; with all six classes the arm equals v17 function for function | done |
| Control arm (G) | [`arms/control_sg.py`](arms/control_sg.py) | the source's functions with v17's spend guard and nothing else | done; `eb84ddfe…`, 717,654 bytes |
| The source at its own limits | [`arms/control_wide.py`](arms/control_wide.py), built by [`arms/build_wide.py`](arms/build_wide.py) | the control arm with the source's two spend limits ($0.055, $0.078); above the team's ceiling by design, for local pairs only | done; `89748fc6…` |
| v17 at the source's limits | [`arms/v17_wide.py`](arms/v17_wide.py), same builder | v17 with those two limits | done; `562cbaa7…` |
| Chain arms | `arms/arm_gtq.py`, `arm_gtqi.py`, `arm_gtqip.py` | G+T+Q, +I, +P; v17 is the full arm | done |
| Logged runner | [`scripts/run_logged.py`](scripts/run_logged.py) | the fork track's runner and the replica world, unchanged, with the store's own record of every call saved per episode (`worlds/`) | done |
| Cell runner | [`scripts/run_cell.sh`](scripts/run_cell.sh) | one arm on one cell with one shopper seed | done |
| Matrix report | [`scripts/matrix_report.py`](scripts/matrix_report.py) | passes per cell and arm, paired differences, failure stages, hearing, model use | done |
| Guard report | [`scripts/guard_effect.py`](scripts/guard_effect.py) | two arms that differ in their spend limits, paired, by what the guard did in each episode | done |
| Whole-episode pairs | [`scripts/paired_valid.py`](scripts/paired_valid.py) | two arms paired over the episodes in which no model call was refused for the key's limit | done |
| Race readout | [`../review-fork2-v17-wesley-2026-12-13/race53-readout-preregistration.md`](../review-fork2-v17-wesley-2026-12-13/race53-readout-preregistration.md) | the same comparison against `sasu_v8` inside a race | registered before race 53 |

The arms are evaluation arms for paired local runs. None is a submission candidate, and none carries the
submission checks.

**The cells.** All six use the replica of the qualifying world (30 real qualifying tasks, the real catalogue, the
empirical judge) and its store variants. Tasks, listings, prices and verdicts are the same in every cell; only what
the agent sees changes.

| Cell | Store variants | The race condition it stands for |
|---|---|---|
| A | `subject_shopper` | none: the qualifying snapshot, the line's own smoke |
| B | `race_like`, `subject_shopper` | unsorted pages of eight, opaque tokens, fact keys in other spellings, a shopper who is confused by one message in three |
| C | `race48_contract`, `subject_shopper` | text records, wrapped replies, renamed tools and arguments with a set-quantity cart tool, a shopper who answers one property at a time |
| D | `race48_contract`, `shuffled_order`, `page_size_8`, `confused_shopper`, `subject_shopper` | C and B together |
| K2 | baskets of two goals, `race48_contract`, `subject_shopper` | two-item tasks (13 baskets) |
| K3 | baskets of three goals, same variants | three-item tasks (9 baskets) |

Every race of races 50 to 52 had confused replies (9% to 20% of replies by a word-pattern count) and race 52 had
pacing replies (6%), so both shopper variants stand for something current.

**What the matrix lacks**, each a store variant still to be written (section 6, WP3): a message budget of 2 and
of 4 (the replica's requests state 3); a first finishing call refused with a store note (0% to 41% of runs in race
worlds); a cart tool that sets the whole basket; several-item requests as races write them, with race step limits
(a basket here has 30 steps an item plus 8; race tasks of two items had a median limit of 36). Only 7 of the 30
replica tasks hold a held-back need, against 11 to 24 of 30 in race worlds, so the matrix measures hearing with
little weight.

**Race request texts are not public** (decision D44), so no local judge can run on a race task. That removes the
plan-stage judge on race tasks which the review proposed for the hearing gap; the matrix's interview class and the
race readout are what is left for it.

## 3. The judge

**Design.** Five arms in a chain, each adding one class to the arm before it: G (the control), G+T+Q, +I, +P, and
v17 (+E). Each arm runs every cell with the same shopper seeds, one process per run with one worker, as the line's
own smokes do. A contrast is an arm against the arm before it, paired on cell, seed and task (for baskets: on
goal). So each contrast measures one class in the presence of the classes before it.

**The rule, fixed before the results were read** (the first ten episodes of six runs had been seen when it was
written):

1. A contrast is scored by its wins and losses over the pairs: z = (wins − losses) / √(wins + losses).
2. **Classes T and Q stay unless** their contrast is negative at z ≤ −2 over all cells. They read what no world
   changes: the world's own schemas, the model's output, the request.
3. **Classes I, P and E stay only if** their contrast is positive at z ≥ +2 over the race-like cells (B, C, D, K2,
   K3). Otherwise they return to the source. They read listing records, store replies or the shopper's manner, so
   the burden of proof is theirs. A class that is positive in cell A only shows the pattern the review calls M2
   and does not count.
4. A contrast with |z| < 2 at two seeds is run once more, to four seeds. If it is still inside 2, the defaults of
   points 2 and 3 apply.
5. Class G is required by the cost rule. Its calibration is judged apart (section 5, WP1).
6. A returned class can send single rules back in later, one at a time, each with its own contrast. That is
   phase 2 material, not phase 1.

(Added after the results, the six points above unchanged: the calibration of class G that point 5 refers to is
reported in section 4.5, and the ceiling itself in section 4.3.)

**What the rule cannot see.** Each class is measured with the classes before it present. A build that keeps a
later class without an earlier one is a configuration no contrast measured; the exit judge of the build (section
6, WP5) covers it. With two seeds a class effect under about 4 points of pass rate is not detectable, and with
four seeds under about 3; the rule returns such a class, which is the intent.

## 4. What the judge measured

### 4.1 The runs

| Set | Arms | Cells | Seeds | Episodes | State |
|---|---|---|---|---|---|
| The chain | control, G+T+Q, +I, +P, v17 | A, B, C, D, K2, K3 | 0 to 3 | 2,840 | complete |
| The source at its own spend limits (`wide`) | the control arm with limits of $0.055 and $0.078 | the same six | 0 to 3 | 568 | complete |
| v17 at the source's spend limits (`v17w`) | v17 with the same two limits | the same six | 0 and 1 complete; 2 and 3 cut off | 284 whole, 128 more in part | see below |
| Lower guard estimates (`ctlgc`, `v17gc`) | control and v17 | the same six | 0 and 1 | 568 | complete |

No episode of the complete sets ended in an error, a hang or a soft crash, and no arm of the chain spent more than
the team's ceiling of $0.0377 in an episode (largest: $0.0363).

**The API key reached its total limit of $100 at about 18:00 UTC**, while the last sets were in flight. Every model
call after that was refused and the episodes ended at once. The chain and `wide` were complete before it. Of `v17w`,
seeds 0 and 1 are whole; of seeds 2 and 3 only the episodes that ran before the limit are read
([`scripts/paired_valid.py`](scripts/paired_valid.py) reads episodes in which no call was refused). The runs of
this session spent $96.69 by their own records: $74.47 on this matrix and the prototypes run in it, $20.65 on the
hearing tests of [the phase 2 study](phase2-verification.md), and $1.57 on smokes, one wave stopped early and the
misspelt-key test of that study.

### 4.2 The chain, four seeds

[`out/matrix_chain_seeds0123.out`](out/matrix_chain_seeds0123.out). Passes of 120 episodes a cell and arm; basket
goals correct of 104 (two-goal baskets) and 108 (three-goal baskets).

| Cell | Control (G) | G+T+Q | +I | +P | v17 (+E) | The source at its own limits |
|---|---|---|---|---|---|---|
| A | 82.5% | 90.0% | 85.0% | 84.2% | 87.5% | 90.8% |
| B | 55.8% | 55.8% | 63.3% | 53.3% | 55.0% | 60.8% |
| C | 77.5% | 80.0% | 79.2% | 81.7% | 85.8% | 82.5% |
| D | 55.0% | 60.0% | 58.3% | 55.0% | 62.5% | 60.8% |
| **All one-item cells** | **67.7%** | **71.5%** | **71.5%** | **68.5%** | **72.7%** | **73.8%** |
| K2, goals correct | 58 | 69 | 75 | 73 | 81 | 59 |
| K3, goals correct | 63 | 71 | 75 | 84 | 80 | 68 |
| **Basket goals of 212** | **121 (57%)** | **140 (66%)** | **150 (71%)** | **157 (74%)** | **161 (76%)** | **127 (60%)** |

The same task with two seeds ends differently in 4 to 16 of 30 pairs within one arm, so single cells are noisy; the
contrasts below pool them.

**Each class against the arm before it.** "Rule statistic" is the one the rule of section 3 names: wins and losses
over the race-like cells B, C and D and the basket goals.

| Class | Rule statistic at two seeds | Rule statistic at four seeds | Where the difference is |
|---|---|---|---|
| T+Q | 22 wins, 21 losses; z = +0.15 | 48, 35; z = +1.43 | every cell and basket goals together: 60, 38; z = +2.22. Cell A +7.5 points, D +5.0, C +2.5, B 0 |
| I | 28, 11; z = +2.72 | 49, 33; z = +1.77 | basket goals: 11, 1 (z = +2.89). One-item race-like cells: 38, 32. Seeds 2 and 3 alone: 21, 22 |
| P | 20, 27; z = −1.02 | 39, 51; z = −1.26 | cell B: 7, 19 (z = −2.35). The other cells and the baskets together are level |
| E | 27, 19; z = +1.18 | 50, 33; z = +1.87 | one-item cells together: 51, 31 (z = +2.21). Basket goals level (9, 8) |

- **v17 against the control:** 69 wins, 35 losses on the rule statistic (z = +3.33); on one-item cells 61 to 37
  (p = 0.020).
- **v17 against G+T+Q+I:** 49 to 44 (z = +0.52). **Classes P and E together add nothing that this matrix can
  see**: P takes about three points of one-item passes and E gives about four back.
- Hearing is level across the chain: 59, 60, 65, 64 and 64 of 128 held-back needs heard.

### 4.3 The ceiling

[`out/matrix_wide_seeds0123.out`](out/matrix_wide_seeds0123.out),
[`out/guard_effect_ctl_wide.out`](out/guard_effect_ctl_wide.out). The control arm is the source's functions under
the team's ceiling of $0.0377 an episode. `sasu_v8` races with limits of $0.055 (soft) and $0.078 (hard). The arm
`wide` is the control with those two limits and nothing else changed
([`arms/build_wide.py`](arms/build_wide.py)); it is the closest runnable thing to the source as it races.

**MEASURED. The ceiling costs the source 6 points of one-item passes: 73.8% against 67.7%.** Paired over 480 tasks
and seeds: 55 wins, 26 losses (z = +3.22, p = 0.002); positive in every cell (+5.0 to +8.3 points); on the rule
statistic 54 to 29 (z = +2.74). It is the largest effect in the matrix, larger than any class of fork-only change.
On baskets the two are level (127 and 121 goals of 212).

**The mechanism, read from the traces.** The source judges a cart on the heavy model, and when that judgment names
a cheaper or better listing the run swaps the line and judges again. One heavy judgment costs $0.016 on average
with the source's check prompt (5,300 input tokens; the largest cost $0.033;
[`out/judge_calls.out`](out/judge_calls.out)), and the episode has spent $0.010 to $0.013 before it. So under
$0.0377 one heavy judgment fits and the second does not:

- On the cheapest-rule cardigan task (`t-b47de9595e`), control arm, the first judgment says "not the cheapest fit,
  p-10dea96f8a77 costs 2290". The run swaps, and the second judgment can only run on the light model; it says the
  replacement "is a blouse, not a cardigan" and the run ends with the wrong cart. With the source's own limits both
  judgments run on the heavy model ($0.019 and $0.017), the second says the cart is right, and the order passes at
  $0.051. Over the four cells and four seeds the control passed this task 9 times of 16 and the source at its own
  limits 15 times; on the other cheapest-rule task of this kind (`t-32cbbe307e`), 6 and 12. These two tasks are 12
  of the 29 net wins.
- In another episode of that task the guard refuses the first heavy judgment outright: $0.013 spent plus its guess
  of $0.025 is over the ceiling. The light judge accepts the dearer cardigan.
- Episodes of the control arm that judged a cart on the heavy model passed 54.1% of the time; the same tasks and
  seeds under the source's limits, 67.6% (20 wins, 5 losses of 111 pairs; z = +3.00).
- Under its own limits the source ran 184 heavy cart judges in 480 one-item episodes against 112, and its heavy
  end audit (`audit.dear`) 11 times in 100 episodes against never. 100 of its 568 episodes cost more than $0.0377
  (largest $0.0756).

**Lifting the ceiling does nothing for v17.** v17's own check prompt is less than half the size (2,300 input
tokens; a heavy judgment costs $0.008), so its cart judges ran on the heavy model 154 times of 155 under the
ceiling. With the source's limits (`v17w`, [`out/matrix_v17_v17w_seeds01.out`](out/matrix_v17_v17w_seeds01.out)) it
did not gain: seeds 0 and 1, one-item cells, 18 wins and 25 losses (z = −1.07; cell D alone 4 to 13); baskets 8 to
8; over all 347 whole pairs of the four seeds, 27 to 33.

**But v17's cheaper judgment sees less, and it does not find what the source's judgment finds.** On the two tasks
above no arm under the ceiling recovers the loss, and v17 does not recover it with the source's limits either:

| Passes of 16 (four cells, four seeds) | Control | G+T+Q | +I | +P | v17 | The source at its own limits | v17 at the source's limits (of 8) |
|---|---|---|---|---|---|---|---|
| Cardigan, cheapest rule (`t-b47de9595e`) | 9 | 10 | 7 | 8 | 7 | 15 | 3 |
| Jogger, cheapest rule (`t-32cbbe307e`) | 6 | 7 | 9 | 8 | 9 | 12 | 5 |

The difference is in what the judge is shown. Under a cheapest rule the source's check prompt lists up to 15 other
listings the run has seen, the cheaper ones first, and the judge reads them (`CartCheck.check_prompt`, `others`,
`cheaper_read`). v17 shows the judge only the listings its own code has not ruled out, each as a short record of
title, price and the needed properties (`verdict_listings`, `ruled_out`, `short_record`). In the five v17 episodes
of the cardigan task that were read, with and without the ceiling, the accepted listing had been opened and the
one heavy judgment said the dearer cart was right. The source's judge said "not the cheapest fit" and named the
accepted listing. **The code decides what the judge may see, and here it removes the answer.**

**v17 against the source as it races** ([`out/matrix_pairs_seeds0123.out`](out/matrix_pairs_seeds0123.out)), four
seeds, v17 under the ceiling against `wide`:

| | v17 | The source at its own limits | Paired |
|---|---|---|---|
| One-item cells | 72.7% | 73.8% | 41 wins, 46 losses; z = −0.54 |
| Race-like cells B, C, D | 67.8% | 68.1% | 38, 39 |
| Basket goals of 212 | 161 | 127 | 15, 4; z = +2.52 |
| Complete baskets of 88 | 49 | 31 | |
| Held-back needs heard of 128 | 64 | 66 | |
| Mean cost of a one-item episode | $0.0140 | $0.0194 | |

**So on this matrix v17 is level with its source on one-item tasks and ahead of it on baskets, at 72% of its
cost.** It is level by a different route: it does not win back the tasks the ceiling loses, and gains about as
much on others, where the request is read better (classes T and Q; the per-task table is in
[`out/per_task.out`](out/per_task.out), from [`scripts/per_task.py`](scripts/per_task.py)). On baskets the fork's changes add about 16 points of goals (classes T+Q
and I), a gain the source does not have at any limit.

This revises one conclusion of the review. Its section 7.1 rejected "the ceiling is the main cause" from the plan
call alone: the hearing gap did not sit on the tasks where the guard moves the plan to the light model. That
stands. What the review did not look at is the cart judge, and there the ceiling does cost the source's design six
points on this matrix. It is the reason a fork under the ceiling needs a cheaper judgment at all.

**What this predicts for race 53 (INFERRED, written before the race's bodies were read).** v17 within a few runs
of `sasu_v8` on one-item tasks and ahead of it on several-item tasks. The matrix has little weight on hearing
(8 held-back needs a run), no refused checkout and no race step limits, and its baskets are joined qualifying
goals and not race requests; the readout registered on December 13 measures the real thing.

### 4.4 Which of v17's own rules ran

Trace kinds that only v17 writes, in its 480 one-item and 88 basket episodes:

| Rule | One-item episodes | Basket episodes |
|---|---|---|
| Brief check (`brief_conflicts`) | all | all |
| Per-item budgets (`item_budgets`) | none | all |
| A key bound to a need (`bound_key`, class P) | 6% | 18% |
| Search without a message (`silent_search`) | 5% | 24% |
| Check overruled by code (`check_overruled`, class E) | none | 26% |
| Proven order, late review needing proof, review held (`proven_order`, `late_unproven`, `review_unproven`) | 6 episodes | 1 episode |
| Brief read a second time (`brief_rechecked`) | none | 1 episode |

**Seventeen kinds never appeared**: the cart rebuild and surplus trim (`cart_rebuilt`, `rebuilt_buy`,
`surplus_dropped`), the code gate and code pass (`code_gate`, `code_pass`), the refusal that stands
(`refusal_stands`), the decline rules (`decline_bought`, `decline_proven_basket`), the proven-order branches
(`proven_order_held`, `_no_room`, `_refused`, `_unmatched`), the grounding of heard needs (`heard_ungrounded`),
`audit_fit_dropped`, `budget_is_item_budget`, `ruling_overruled` and `swap_refused`. The shelf lead needs 30 read
listings and did not act. These rules are neither supported nor refuted here: no cell of the matrix reaches them
(a refused checkout, an approval step, a spend that runs out).

### 4.5 The guard's estimates

The guard's guess for a heavy call is two to four times the call's cost
([`out/call_costs.out`](out/call_costs.out)). Lowering the guesses brought the heavy plan back on every three-goal
basket and changed no pass rate that can be measured; on the control arm two episodes then went over the ceiling,
because a cart judge on the heavy model can think for 2,000 tokens
([phase 2 study, section 6.2](phase2-verification.md)). The estimates are not where runs are lost; the size of the
judgment is.

## 5. Decisions, and the build they give

**By the rule of section 3:**

| Class | Decision | Ground |
|---|---|---|
| G | stays (the cost rule) | its estimates stay as they are (4.5) |
| T, Q | **stay** | not negative anywhere; positive over all cells and baskets (z = +2.22) |
| I | **stays, on the registered reading; open on the full data** | z = +2.72 at the two seeds the rule was read at; +1.77 at four. Its gain is on baskets (11 wins, 1 loss) and there is none on one-item cells |
| P | **returns to the source** | z = −1.26; a loss in cell B, where fact keys and values are spelt differently (z = −2.35) |
| E | **returns to the source by default** | z = +1.87 at four seeds, under the +2 the rule asks of it. Positive on one-item cells (z = +2.21), and measured only with P present |

**The build this gives is G+T+Q+I, and it exists as an arm** ([`arms/arm_gtqi.py`](arms/arm_gtqi.py)): 71.5% on
one-item cells and 150 of 212 basket goals, against v17's 72.7% and 161. The two cannot be told apart on this
matrix (z = +0.52), and the arm carries 702 fewer lines of fork-only code (classes P and E). Against the source at
its own limits the arm is 2.3 points under on one-item cells (32 wins, 43 losses; z = −1.27) and ahead on baskets
(14 to 3).

**Three things the rule's outcome leaves open, each a single contrast.** None could be run: the key's limit was
reached first.

1. **A cart judgment that fits twice under the ceiling and still reads the cheaper listings itself.** The source's
   judgment finds the cheaper fit and costs $0.016 on average; v17's costs $0.008 and is not shown it (4.3). Two
   designs to try, each an arm on G+T+Q+I: the source's own view (the other listings seen, cheaper first, not
   filtered by code) cut to short records; or no second heavy judgment after a swap to a listing the first
   judgment itself named. Judge it on the two cheapest-rule tasks first (32 episodes an arm at four seeds), then
   on the six cells; about $9 an arm. This is where the six points of 4.3 can be won without touching the ceiling.
2. **Class I in two parts.** The order of questions across items (`plan_order`, `next_ask`, `set_lanes`,
   `reorder_lane`), which is where baskets can gain, against the plan's inputs (the value spread in `PLAN`, the
   shelf lead). About $9 an arm.
3. **Class E without class P.** E's proof rules call P's `need_holds`, and part of E's gain is on the tasks where
   P loses: passes of 16 with +I, +P and v17 were 16, 11, 13 on `t-9dd842ad5e`; 8, 5, 8 on `t-cfa0144fb0`; 12, 9,
   11 on `t-6d9462687c`. A build that returns P and keeps any of E has to say which proof those rules then run on.

**Recommendation.** Take G+T+Q+I as the phase 1 build, add a cart judgment of contrast 1 when one is positive, and
let each other rule of P and E come back only with a contrast of its own and a cell that reaches it. v17 stays the
raced version until the race-53 readout is read; if that readout puts v17 at or above `sasu_v8`, the order
reverses: v17 is kept and its classes are removed one at a time, each against this same matrix.

**The ceiling: what the user may want to decide.** The ceiling is the team's rule 3: one bound per episode that
holds for any task mix, $0.0377 from a run cap of $5 for 90 tasks. The source does not bound an episode that way;
it spends $0.0194 on average, about half the ceiling, and goes over it in 100 episodes of 568. Two ways to get the
six points back:

- **Inside the rule:** contrast 1. It costs a build and about $9 to $18 of runs, and may not recover all of it.
- **By changing the rule for one call:** allow the second heavy judgment above the ceiling when the first one
  named a better listing. On this matrix that is the source's behaviour, at a mean of $0.0194 an episode and a
  largest episode of $0.0756. It needs the user's decision, because it gives up the per-episode bound.

I recommend the first, and bringing the second back with the result if the first falls short.

## 6. Work packages, in order

Fork builds are the builder's. What this session built are evaluation arms and scripts; each package says what
exists and what is still to do.

| | Package | Exists | To do | Judge |
|---|---|---|---|---|
| **WP0** | Race-53 readout | registered before the race | run it on the race-53 harvest; it picks the path (review, section 8.1, and section 5 above) | its own readings |
| **WP1** | The three open contrasts (section 5) | arm builder, runner, report | three to four arms, four seeds, six cells; about $30 in all | the rule of section 3 |
| **WP2** | The build | `arm_gtqi.py` as the measured starting point | the builder's version by the recipe of section 5, with the submission checks an evaluation arm does not carry | WP5 |
| **WP3** | Cells the matrix lacks | message budget and pacing count as options of the runner wrapper | move both into the replica as variants; add the others below | replay of real episodes through each variant |
| **WP4** | Suite fixtures in the other value of each condition | Kevin-Claude's whole-cart fixture | refused checkout; sold-out-on-add; a budget; text records | the suite |
| **WP5** | Exit judge of the build | runner, report, control arm, `wide` | the candidate against the control and against `wide` on every cell, four seeds | not below the control at z ≤ −2 in any cell; not below `wide` over the one-item cells; no soft crash; no episode above the ceiling |
| **WP6** | Submission and hold | the review's rule | apply it with the race-53 readout | |

The guard's estimates are no longer a package: lowering them bought nothing and broke the ceiling twice (4.5).

### WP3 in detail: what the matrix still lacks

1. **A message budget of 2 and of 4.** Every replica goal says "Total of 3 messages from your side, no more."
   `scripts/run_logged.py` rewrites that sentence and the world's limit when `REPLICA_MESSAGE_BUDGET` is set (cells
   `Am2` to `Fm4` of `run_cell.sh`). Race worlds had budgets of 2 (four worlds), 3 (seven) and 4 (one).
2. **The pacing shopper counts every "or" in a message.** Six of the 30 goals name their item "a or b" ("sweatshirt
   or hoodie"), so even a one-property question about them is paced, and their held-back needs cannot be heard in
   cells C and D. With `REPLICA_PACING_COUNT=listed` the count is the number of properties the question lists
   (cells `E` and `F`). The variant also paces every list, where race shoppers paced 41% to 64% of them.
3. **A first finishing call refused with a store note** (0% to 41% of runs across race worlds). No variant has it;
   the cart rebuild and the source's refusal repair are unreachable without it, and so are most of the seventeen
   rules of 4.4.
4. **A cart tool that sets the whole basket.**
5. **Several-item requests with race step limits.** A basket here allows 30 steps an item plus 8; race tasks of two
   items had a median limit of 36 steps.
6. **Held-back needs.** 7 of the 30 goals hold one, against 11 to 24 of 30 in race worlds. Hearing is measured on
   8 needs a run.
7. **Unjudged orders in the unsorted cells.** With pages unsorted an agent buys listings no real episode bought,
   and 3 to 7 orders of 30 have no label. They never count as a pass, which is fair between arms and adds noise;
   the report gives the judged-only figures beside the others.

### Running the instruments

- An arm must be committed before it runs: the runner stages it from a commit by SHA-256.
- One process per run with one worker, as the line's smokes do. Up to 36 runs in parallel gave no failed call and
  no slower episodes: the median one-item episode took 25 seconds in every wave and the slowest 157, inside the
  agent's own time limits (it winds down at 175 seconds).
- **Check the key's limit before a wave.** The runner limits the spend of a run, not of the key. This session
  reached the key's total limit with 78 runs in flight or queued; their episodes ended at once with no spend, and
  their folders still hold a `summary.json`. A report that takes a summary as the sign of a complete run will read
  them as failures. `paired_valid.py` shows how to read only whole episodes (no call with status 403, some spend).
- **Do not edit `run_cell.sh` while runs are in flight.** Bash reads a script as it goes; an in-place edit made
  the instances already waiting on their run fail on their last line (the line that reports the exit code). The
  runs themselves were complete, which was checked from their own records (episodes, store logs, summaries), but
  the wave logs of this session carry those error lines.

## 7. What phase 1 will not settle

- **Hearing in races.** The matrix holds 8 held-back needs a run and models two kinds of shopper; the race readout
  (R6) and [the phase 2 tests](phase2-verification.md) are where hearing is judged.
- **Conditions no cell has yet** (WP3, points 3 to 5). A class that passes here has not met a refused checkout or a
  whole-basket cart, and seventeen of v17's rules were never reached.
- **Race level.** The matrix puts v17 level with the source as it races on one-item tasks and ahead on baskets.
  `train` was 6 to 11 runs under `sasu_v8` in races 50 to 52 with earlier versions. If race 53 repeats that gap
  for v17, the cause is in something this matrix does not hold, and the first places to look are the three above.
