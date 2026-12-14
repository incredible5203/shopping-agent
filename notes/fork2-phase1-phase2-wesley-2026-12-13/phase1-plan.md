# fork_2 phase 1, made concrete: parity with the source in every condition

**Written.** December 13, 2026, by Wesley's Claude session, on the user's instruction ("make the phase 1 plan
concrete"; paid runs allowed for its judges). It follows
[the v17 review](../review-fork2-v17-wesley-2026-12-13/review_KevinClaude.md), section 8.2.

**For.** The user; Kevin's builder session, which owns fork_2's builds; Anthony.

**What phase 1 must deliver.** One version in which no class of fork-only change is kept without a paired
measurement in its favour, and which is not below its source in any measured condition. In race terms: within 3
runs of `sasu_v8` in total and no world more than 3 below it, on average over races.

**What exists after today.** The instruments (section 2), a measurement of every class of fork-only change on a
six-cell condition matrix at four seeds (section 4), the three contrasts that measurement left open (section 4.6),
and from them a build recipe and an ordered list of work (sections 5 and 6). What remains is the builder's: the
build itself, the cells the matrix still lacks, and the judge on the build.

**The result in brief** (section 4; passes on one-item cells, 480 episodes an arm; 88 baskets with 212 goals):

| Arm | One-item passes | Basket goals correct | Baskets complete |
|---|---|---|---|
| The source under the team's ceiling (the control) | 67.7% | 121 | 28 |
| The source at its own spend limits, as it races | 73.8% | 127 | 31 |
| v17 | 72.7% | 161 | 49 |
| The build the rule gives: v17 with seven functions of class P returned to the source | 72.5% | 159 | 44 |
| That build with the cart judgment in its fourth design (section 4.6.1) | 74.4% | 163 | 50 |
| That build with the cart judgment in its fifth design and the planner rule (section 4.6.4) | 77.7% | 158 | 47 |
| **v17 with those two changes and class P left as it is (section 4.6.4; the composition the v18 briefing recommends)** | **75.2%** | **163** | **49** |

1. **The team's ceiling costs the source's design six points on one-item tasks** (z = +3.2). Under it the second
   heavy judgment of a cart does not fit, and that judgment is what settles the cheaper listing on cheapest-rule
   tasks.
2. **v17 is level with the source as it races on one-item tasks and ahead of it on baskets.** It does not win the
   ceiling's tasks back: its own cheaper judgment is shown the cheaper listing as a short record without the
   store's category, and takes it for another kind of product (corrected on December 14; see point 7).
   **The lead on baskets is not an advantage a race would show** (found on December 14, point 9).
3. **A cart judgment that fits under the ceiling, is told each listing's category, and is not undone by a light
   review wins them back**: 30 passes of 32 on the two tasks concerned in the fourth design, against v17's 16
   and the source's 27 at its own limits, with no episode above the ceiling. It took five designs; the fifth keeps
   the fork's own list of cheaper listings and passes 80 of 96 episodes on three such tasks, where the fourth
   passes 74 and the arm without it 62 (section 4.6.1).
4. **By the registered rule, classes T, Q, I and E stay and class P returns, except the three functions E cannot
   run without.** The other seven functions of P make no measurable difference. Class I's gain on baskets comes
   from the plan's inputs.
5. **A correction.** The first version of this plan (committed at 18:19 UTC on December 13) had class E
   returning and G+T+Q+I as the build. That rested on an error in how my report paired basket goals; section 4.2
   describes it. With the pairs corrected, E passes the rule.
6. **The API key's total limit of $100 was reached during the first session's last runs.** The user raised it to
   $250, and everything left open was then run. Recorded spend: $96.69 in the first session, $86.89 in the
   second, and $88.19 on December 14 (a second run of two arms of the phase 2 study, the repair of the plan
   prompt's wording with the final form of the planner rule, the compositions of the build for the v18
   briefing, and the ceiling of point 8); section 4.1 says which runs are whole.
7. **A second correction, and a revision (December 14, made while writing [the v18 briefing](v18-briefing.md)).**
   - *The correction.* This plan said that v17's code keeps the accepted cheaper listing out of the judge's view,
     and that the fourth design shows only listings whose record states every required property. Neither is so.
     The recorded prompts show the listing in every check of v17; what was missing was its category (section
     4.3). The fourth design's filter passes over listings that are silent on a property (section 4.6.1). One of
     the fork's own offline cases caught the second fault. The fifth design follows from both.
   - *The revision.* The build was measured in two compositions (section 4.6.4): with seven functions of class P
     returned, as the rule decides, and with class P as v17 has it. The matrix does not separate them. What
     returns with the seven is not neutral for class E, and it reaches the decline path, which the matrix does not
     reach and where race 53 was lost. **For v18 the seven are left as they are** (section 5).
8. **The ceiling, raised on the user's decision of December 14** ([the v18 briefing](v18-briefing.md), section
   2.3). The user allowed a ceiling up to what the validator's evaluation permits: $0.0489 an episode by the
   rule's own formula, in place of $0.0377. Measured on the build's reference: moving every gate there gains
   nothing over 612 pairs (60 goals to 53) and costs 19% more, because the plan of a three- or four-item task goes
   to the heavy model and takes the whole difference. Raising the line for the light model only leaves 97% of the
   matrix's episodes untouched and, on long baskets, meets 49 goals of 78 against 27 where money had ended the
   reference's loop. Race 53 shows that end on tasks of three items and more: 27 of v17's 52 declines there came
   with under 70% of the step limit used, 2 of its source's 37 (counts corrected on December 14 from the
   builder's assessment: the cart reader had not read one world's cart writes).
9. **What the basket cells measure, found on December 14**
   ([the root cause of the v18 review's finding F2](../review-fork2-v18-wesley-2026-12-14/f2-root-cause.md)). The
   basket replica joins one-item requests, each with its own amount. The source's reading has one budget for the
   order; scoped as a total on such a request it meets 51% of the basket goals, scoped as "each" 75%. The fork
   reads a limit for each item and meets 78%. So the 34 goals between v17 and the source at its own limits on
   baskets are the reading of joined requests, a property of our replica. The prediction this plan made for race
   53 ("ahead on several-item tasks", section 4.3) rested on that lead. The basket cells compare arms that share
   one reading prompt; they do not compare the fork with its source.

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
| Parts of class I | `arms/arm_gtq_ia.py`, `_ib.py`, `_ic.py` (the arm builder with `--add`) | G+T+Q with one rule of class I each: the question order after replies, the plan's inputs, the grounding of heard needs | done |
| Class E with the least of class P | [`arms/arm_gtqie_pmin.py`](arms/arm_gtqie_pmin.py) | G+T+Q+I+E and the three value-matching functions of P that E's helpers call; P's other seven functions as in the source | done; `ec3e19e8…` |
| Cart-judgment prototypes | [`arms/build_j.py`](arms/build_j.py): `arm_gtqi_j1.py`, `_j2.py`, `_j12.py`, `_j123.py`, `arm_gtqie_pmin_j123.py` | section 4.6 | done |
| Logged runner | [`scripts/run_logged.py`](scripts/run_logged.py) | the fork track's runner and the replica world, unchanged, with the store's own record of every call saved per episode (`worlds/`) | done |
| Cell runner | [`scripts/run_cell.sh`](scripts/run_cell.sh) | one arm on one cell with one shopper seed | done |
| Matrix report | [`scripts/matrix_report.py`](scripts/matrix_report.py) | passes per cell and arm, paired differences, failure stages, hearing, model use | done |
| Guard report | [`scripts/guard_effect.py`](scripts/guard_effect.py) | two arms that differ in their spend limits, paired, by what the guard did in each episode | done |
| Whole-episode pairs | [`scripts/paired_valid.py`](scripts/paired_valid.py) | two arms paired over the episodes in which no model call was refused for the key's limit | done |
| Cart-judgment reports | [`scripts/j_report.py`](scripts/j_report.py), [`scripts/review_follow.py`](scripts/review_follow.py), [`scripts/judge_calls.py`](scripts/judge_calls.py) | passes, judge calls and what the rule did on the tasks named; what a run did after a review named the accepted listing; the size and cost of each kind of call | done |
| Key headroom | [`scripts/key_headroom.py`](scripts/key_headroom.py) | what the paid-run key has used and may still use, before a wave | done |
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

After the key's limit was raised (second session, December 13, 21:25 UTC to December 14, 00:06 UTC), in
`e2/` (the matrix) and `j/` (single tasks):

| Set | Arms | Cells | Seeds | Episodes | State |
|---|---|---|---|---|---|
| Parts of class I | G+T+Q with one rule of class I each (three arms) | K2, K3 | 0 to 3 | 264 baskets | complete |
| Class E with the least of class P | `epm` | the six | 0 to 3 | 568 | complete |
| The cart judgment on the source's check | `j123` | the six | 0 to 3 | 568 | complete |
| The cart judgment on class E's check | first, second and fourth design (`ej`, `ej2`, `ej4`) | the six | 0 to 3 | 1,704 | complete |
| Triage of the cart judgment | G+T+Q+I and four prototypes on two tasks; class E's arm and three designs on three tasks | A, B, C, D | 0 to 7 | 704 | complete |
| The planner rule and the spelling rule of the phase 2 study | on the control and on v17 | A, B, C, D | 0 to 3 | 1,440, and 294 on the misspelt-key condition | complete |

No episode of the complete sets ended in an error, a hang or a soft crash, and no arm under the team's ceiling
spent more than $0.0377 in an episode, except the two episodes of the arm with lowered guard estimates (4.5).
The largest episode of any other arm cost $0.0370.

**The API key reached its total limit of $100 at about 18:00 UTC**, while the last sets were in flight. Every model
call after that was refused and the episodes ended at once. The chain and `wide` were complete before it. Of `v17w`,
seeds 0 and 1 are whole; of seeds 2 and 3 only the episodes that ran before the limit are read
([`scripts/paired_valid.py`](scripts/paired_valid.py) reads episodes in which no call was refused). The runs of
this session spent $96.69 by their own records: $74.47 on this matrix and the prototypes run in it, $20.65 on the
hearing tests of [the phase 2 study](phase2-verification.md), and $1.57 on smokes, one wave stopped early and the
misspelt-key test of that study. The second session spent $86.89: $66.58 on the matrix, $16.16 on the triages and
$4.16 on the misspelt-key test. Before every wave of the second session the key's headroom was read
([`scripts/key_headroom.py`](scripts/key_headroom.py)); $62.98 was left on the key when it ended. A further wave
on December 14 (a second run of two arms of the phase 2 study, $9.14) was cut off half way by a third bound: the
account's credit, which every key of the account draws on, was used up ($290 of $290). The key's headroom had been
read and the account's had not; the script now reads both. That run was done again whole on a new key ($13.94).

On December 14, until 03:40 UTC, for section 6.6 of the phase 2 study (the wording fault of the plan prompt
repaired, and the final form of the planner and spelling rules), in `e5/` to `e7/`, `t5/` to `t7/` and `s1/`:

| Set | Arms | Cells | Seeds | Episodes | State |
|---|---|---|---|---|---|
| The repaired wording of the plan prompt | `k5a`; a second wording, `k5b`, at one seed | A, B, C, D | 0 to 3 | 600, and 98 on the misspelt-key condition | complete |
| The final form of the planner and spelling rules | `k6` | A, B, C, D | 0 to 3 | 480, and 98 on the misspelt-key condition | complete |
| The same on v17 | `v17k6`; v17 itself on the misspelt-key condition | A, B, C, D | 0 | 120, and 196 on the misspelt-key condition | complete |
| The spelling field on the keys of race catalogues | the plan prompt of `k6` | | | 360 single plan calls | complete |

These cost $23.84; every model call was answered and no episode was above the ceiling.

On December 14, 04:30 to 05:30 UTC, for [the v18 briefing](v18-briefing.md), in `e8/`, `e9/`, `e11/` and `j/`
(`e10/` holds links to every arm of section 4.6.4 for the reports):

| Set | Arm | Cells | Seeds | Episodes | State |
|---|---|---|---|---|---|
| The rule's build, the fourth design of the cart judgment, the planner rule | `arm_v18_ref_j4.py` | the six | 0 to 3 | 568 | complete |
| Triage of the fifth design | `arm_gtqie_pmin_j5.py` on three tasks | A, B, C, D | 0 to 7 | 96 | complete |
| The rule's build, the fifth design, the planner rule | `arm_v18_ref.py` | the six | 0 to 3 | 568 | complete |
| v17, the fifth design, the planner rule | `v17_j5k6.py` | the six | 0 to 3 | 568 | complete |

These cost $26.34; every model call was answered and no episode was above the ceiling (largest $0.0348).

On December 14, 06:25 to 07:10 UTC, for the ceiling ([the v18 briefing](v18-briefing.md), section 2.3), in `e12/`
and `e14/` (`e13/` and `e15/` hold links for the reports; `b1/` the replays):

| Set | Arm | Cells | Seeds | Episodes | State |
|---|---|---|---|---|---|
| The reference with `CAP_SHARE = 1.0` | `v17_j5k6_cap10.py` | the six, K4, K5 | 0 to 3 | 612 | complete |
| The reference on longer baskets | `v17_j5k6.py` | K4, K5; K6 | 0 to 7; 0 to 3 | 104 | complete |
| The ceiling for the light model only | `v17_j5k6_capl.py` | K3; K4, K5; K6 | 0 to 3; 0 to 7; 0 to 3 | 140 | complete |
| One recorded first reading of a request, sent again | the light model, the request as recorded | one basket of K4 | | 40 calls | complete |

These cost $14.93 ($11.18, $3.69 and $0.06); every model call was answered; no episode was above its arm's
ceiling (largest $0.0461 at $0.0489) and none of the reference's above $0.0377 (largest $0.0363). `run_cell.sh`
now takes K5 and K6. Recorded spend of the whole work: $271.77.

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
| T+Q | 31 wins, 23 losses; z = +1.09 | 68, 40; z = +2.69 | every cell and basket goals together: 80, 43; z = +3.34. Basket goals 31, 12. Cell A +7.5 points, D +5.0, C +2.5, B 0 |
| I | 31, 13; z = +2.71 | 55, 39; z = +1.65 | basket goals: 17, 7 (z = +2.04). One-item race-like cells: 38, 32. Seeds 2 and 3 alone: 24, 26 |
| P | 23, 30; z = −0.96 | 50, 56; z = −0.58 | cell B: 7, 19 (z = −2.35). Basket goals 21, 14. The other one-item cells are level |
| E | 33, 21; z = +1.63 | 58, 38; z = +2.04 | one-item cells together: 51, 31 (z = +2.21). Basket goals 17, 13 |

- **v17 against the control:** 98 wins, 40 losses on the rule statistic (z = +4.94); on one-item cells 61 to 37
  (p = 0.020).
- **v17 against G+T+Q+I:** 60 to 46 (z = +1.36): one point of one-item passes (P takes about three, E gives about
  four back) and 11 basket goals (19 to 8; z = +2.12).
- Hearing is level across the chain: 59, 60, 65, 64 and 64 of 128 held-back needs heard.

**Corrected on December 13 at 22:30 UTC.** The first version of this table, and every basket pair in the first
version of this document, left out the goals of baskets that an arm had declined or left without an order: such a
basket has no verdict for its parts, and the report paired only goals with a verdict in both arms. A declined
basket's goals are failures of the arm that declined, so the pairs were biased towards the arm that declined
more (the control and the source at its own limits declined 13 baskets of 88 each, v17 two). The totals of goals
correct were right throughout. With every goal of every basket paired, the rule statistics changed as follows:
T+Q from +1.43 to +2.69, I from +1.77 to +1.65, P from −1.26 to −0.58, **E from +1.87 to +2.04, which crosses the
rule's bar**. [`scripts/matrix_report.py`](scripts/matrix_report.py) now pairs every goal, and every output in
[`out/`](out/) was made again with it.

### 4.3 The ceiling

[`out/matrix_wide_seeds0123.out`](out/matrix_wide_seeds0123.out),
[`out/guard_effect_ctl_wide.out`](out/guard_effect_ctl_wide.out). The control arm is the source's functions under
the team's ceiling of $0.0377 an episode. `sasu_v8` races with limits of $0.055 (soft) and $0.078 (hard). The arm
`wide` is the control with those two limits and nothing else changed
([`arms/build_wide.py`](arms/build_wide.py)); it is the closest runnable thing to the source as it races.

**MEASURED. The ceiling costs the source 6 points of one-item passes: 73.8% against 67.7%.** Paired over 480 tasks
and seeds: 55 wins, 26 losses (z = +3.22, p = 0.002); positive in every cell (+5.0 to +8.3 points); on the rule
statistic 69 to 44 (z = +2.35). On one-item cells it is the largest effect in the matrix. On baskets the two are
level (127 and 121 goals of 212; 28 wins, 22 losses).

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
did not gain: seeds 0 and 1, one-item cells, 18 wins and 25 losses (z = −1.07; cell D alone 4 to 13); baskets 10 to
8; over all 347 whole pairs of the four seeds, 27 to 33.

**But v17's cheaper judgment is told less about each listing, and it does not find what the source's judgment
finds.** On the two tasks above no arm under the ceiling recovers the loss, and v17 does not recover it with the
source's limits either:

| Passes of 16 (four cells, four seeds) | Control | G+T+Q | +I | +P | v17 | The source at its own limits | v17 at the source's limits (of 8) |
|---|---|---|---|---|---|---|---|
| Cardigan, cheapest rule (`t-b47de9595e`) | 9 | 10 | 7 | 8 | 7 | 15 | 3 |
| Jogger, cheapest rule (`t-32cbbe307e`) | 6 | 7 | 9 | 8 | 9 | 12 | 5 |

The difference is in what the judge is shown of each listing. Under a cheapest rule the source's check prompt
lists up to 15 other listings the run has seen, the cheaper ones first, each as its full record
(`CartCheck.check_prompt`, `others`, `cheaper_read`). v17 lists the cheaper listings its own code has not ruled
out, each as a short record of title, price and the needed properties (`verdict_listings`, `ruled_out`,
`short_record`).

**Corrected on December 14.** The first version of this section said that v17's code keeps the accepted listing
out of the judge's view. The recorded check prompts do not bear that out
([`out/check_views.out`](out/check_views.out), from [`scripts/check_views.py`](scripts/check_views.py)). On the
two tasks, four cells and four seeds:

| Arm | Checks that list other listings | The accepted listing is among them | Its record carries the store's category | The reply names it as better |
|---|---|---|---|---|
| v17 | 16 | 16 | 0 | 0 |
| The rule's build (section 5) | 16 | 16 | 0 | 1 |
| The source at its own limits | 43 | 13 | 13 | 13 |
| The second and fourth designs of 4.6.1 | 43 | 35 | 35 | 33 |

v17 showed the judge the accepted listing every time. Its short record read "Textured Sheer Lined Flutter Sleeve
Blouse | price 2290 | colour: light brown", and the judge answered that the dearer cardigan was right. With one
more field in the record, "aisle_name: Women's Sweaters and Cardigans", the same judge answers "a cheaper listing
fits the request … it is in the Women's Sweaters and Cardigans aisle". The source's full records carry that field.
**The code decides what the judge is told about a listing, and here it left out the fact that decides the
listing's kind: the store's category.**

**v17 against the source as it races** ([`out/matrix_pairs_seeds0123.out`](out/matrix_pairs_seeds0123.out)), four
seeds, v17 under the ceiling against `wide`:

| | v17 | The source at its own limits | Paired |
|---|---|---|---|
| One-item cells | 72.7% | 73.8% | 41 wins, 46 losses; z = −0.54 |
| Race-like cells B, C, D | 67.8% | 68.1% | 38, 39 |
| Basket goals of 212 | 161 | 127 | 43, 9; z = +4.71 |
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

### 4.6 The three open contrasts, measured

The first version of this plan left three contrasts open because the key's limit had been reached. The user raised
the limit, and all three were run between 21:25 UTC on December 13 and 00:06 UTC on December 14, in new folders
(`/work/_tensor/oro/local-runs/wesley-2026-12-13/e2/` and `j/`; the complete runs of the first session are linked
into `e2/` so that one report reads both). [`out/arm_table.out`](out/arm_table.out) has one line per arm.

#### 4.6.1 A cart judgment under the ceiling

[`arms/build_j.py`](arms/build_j.py), on the arm G+T+Q+I, which carries the source's cart check. Three rules:

- **j1.** The judge is shown 8 other listings instead of 15, in the source's own order (the cheaper read listings
  of the cart's item first, then the others, cheapest first), each record as the source renders it. The judge
  still reads the listings itself; the call is smaller, so the guard admits it more often.
- **j2.** A cart of one line that is the first listing the last review named as better is not reviewed again, as
  long as no requirement has changed since. The judge named that listing after reading its record; the second
  reading is the call that does not fit.
- **j3.** A cart that the heavy review found not right, naming a better listing, is refused once more when it comes
  back unchanged; after that it goes through as in the source.

**Triage on the two cheapest-rule tasks of section 4.3** ([`out/j_triage.out`](out/j_triage.out)): four cells,
eight seeds, 64 episodes an arm, paired on cell, seed and task.

| Arm | Passed of 64 | Against G+T+Q+I | Heavy judgments | Episodes with a refused heavy judgment | Carts kept without a second review |
|---|---|---|---|---|---|
| G+T+Q+I | 32 | | 33 | 37 | |
| j1 | 39 | 18 wins, 11 losses; z = +1.30 | 57 | 6 | |
| j2 | 43 | 21, 10; z = +1.98 | 39 | 25 | 18 |
| j1 and j2 | 45 | 23, 10; z = +2.26 | 49 | 13 | 21 |
| j1, j2 for heavy reviews only, and j3 (`j123`) | 46 | 22, 8; z = +2.56 | 48 | 13 | 16 |

**What a run does after a heavy review names the accepted listing** ([`out/review_follow.out`](out/review_follow.out))
shows why each rule is needed:

| Arm | Such reviews | The loop then took the listing | Episodes that passed |
|---|---|---|---|
| Control (the source under the ceiling) | 10 | 8 | **1** |
| The source at its own limits | 13 | 11 | **10** |
| j1 alone | 24 | 15 | 6 |
| j1 and j2 | 23 | 16 | 16 |
| `j123` | 20 | 13 | 16 |
| v17 | 0 in 32 episodes | | |

Under the ceiling the heavy review names the right listing, the run takes it, and the second review on the light
model turns it round: one pass in ten. j1 makes the heavy review run more often and changes nothing after it; j2
is what keeps the result. In a few episodes the loop, which is the light model, sends the rejected cart again with
its own reading ("its type says blouse, so it is not a cardigan"), and the source lets it through; j3 is for those.

**On the whole matrix** ([`out/matrix_j123.out`](out/matrix_j123.out)): `j123`, six cells, four seeds, 568 episodes.

| | G+T+Q+I | with `j123` | Paired |
|---|---|---|---|
| One-item cells | 71.5% | **74.4%** | 46 wins, 32 losses; z = +1.59 |
| Cells A / B / C / D | 85.0 / 63.3 / 79.2 / 58.3 | 88.3 / 65.0 / 79.2 / 65.0 | |
| The cardigan task, passes of 16 | 7 | **15** | the source at its own limits: 15 |
| The jogger task, passes of 16 | 9 | **12** | the source at its own limits: 12 |
| "Not the best option" endings, per 30 episodes | 1.2 | 0.7 | |
| Basket goals of 212 | 150 | 148 | 13, 15 |
| Cart judgments on the heavy model / the light one | 96 / 74 | 121 / 42 | |
| Largest episode cost | $0.0363 | $0.0353 | none above the ceiling |

- **On the two tasks the ceiling loses, the prototype reaches the source's own-limits result, 27 of 32, inside the
  ceiling.** Carts kept without a second review: 21 in 568 episodes; reviews that stood once: 8.
- On the whole matrix it is 2.9 points above G+T+Q+I on one-item cells, which alone is short of two standard
  errors, and level on baskets. Against the source at its own limits: 39 wins, 36 losses on one-item cells, and 35
  to 14 on basket goals.

**The same idea inside class E's own check took five designs.** v17's check is not the source's: it is smaller,
and its code chooses which other listings the judge is shown and what of each. The rules were put into the arm of
4.6.3 (class E with the least of class P), which is the build the rule gives (section 5).
[`out/matrix_ej.out`](out/matrix_ej.out), [`out/matrix_ej2.out`](out/matrix_ej2.out),
[`out/matrix_ej4.out`](out/matrix_ej4.out), [`out/j_triage_e.out`](out/j_triage_e.out), and for the fifth design
[`out/j_triage_e5.out`](out/j_triage_e5.out) and [`out/check_views.out`](out/check_views.out).

| Design | What the judge is shown beside the cart | After a review | Tested on |
|---|---|---|---|
| First (`ej123`) | the source's eight full records | j2 and j3 | the matrix |
| Second (`ej2`) | v17's short records with the store's category label added; every read listing of the item that costs less than the cart line, not only those v17's code has not ruled out | j2 and j3 | the matrix and three tasks |
| Third (`ej3`) | as the second | no j2; a second review on the heavy model when its own guess fits; j3 | three tasks |
| Fourth (`ej4`) | as the second, less the listings whose record states a required property with another value (the first version of this table said "only listings whose record states every property the requirements name"; the filter does not do that, see below) | j2 and j3 | three tasks and the matrix |
| **Fifth (`ej5`, December 14)** | the list as v17 builds it, with the fork's rulings and its rule on silence in force; each short record with the store's category label added | j2 and j3 | three tasks; the matrix inside the compositions of 4.6.4 |

On three cheapest-rule tasks (the two of section 4.3 and a third, `t-a9bf915ffc`, which asks for sleeves "not
short"), four cells and eight seeds, 96 episodes an arm:

| Arm | Passed of 96 | Jogger | Cardigan | Sleeves "not short" | Against the arm without the rules |
|---|---|---|---|---|---|
| Class E with the least of P | 62 | 16 of 32 | 19 | 27 | |
| Second design | 71 | 25 | 30 | **16** | 26 wins, 17 losses; z = +1.37 |
| Third design | 64 | 23 | 22 | 19 | 19, 17 |
| Fourth design | 74 | 24 | 29 | 21 | 22, 10; z = +2.12 |
| **Fifth design** | **80** | 23 | 31 | **26** | 24, 6; z = +3.29 |

On the six cells of the matrix, four seeds:

| Arm | One-item cells | The two tasks of 4.3, passes of 32 | Basket goals of 212 | Baskets complete of 88 | Heavy judgments the guard refused (one-item) |
|---|---|---|---|---|---|
| Class E with the least of P | 72.5% | 15 | 159 | 44 | 5 |
| First design | 69.4% | 22 | 163 | 50 | 95 |
| Second design | 73.3% | 29 | 158 | 48 | 10 |
| **Fourth design** | **74.4%** | **30** | **163** | **50** | 6 |
| v17 | 72.7% | 16 | 161 | 49 | 2 |
| The source at its own limits | 73.8% | 27 | 127 | 31 | 45 |

- **The first design lost three points of one-item passes.** The full records made the judgment dear again; the
  guard refused it 95 times in 480 episodes, where it refuses v17's own check 5 times.
- **The second design showed the other side of taking the code out of the judge's view.** It won the two tasks and
  lost the third: the judge named as better a listing that states no sleeve length ("it does not state a short
  sleeve, so it also fits"), the run took it, and no second review looked again. When that same listing is the
  cart, the same judge rejects it. **The judge reads a cart strictly and an alternative loosely.**
- **The third design did not get its second heavy review**: the admission by the call's own guess never fired in
  96 episodes, so its second reviews stayed on the light model and the cardigan fell back to 22 of 32.
- **The fourth design put one of the code's filters back, and not the one its description named.** It was written
  as "a cheaper listing is shown only when its record states every required property". The function it uses
  (`unstated_need`) passes over a record that does not carry the property at all, and over a requirement that is
  a negation such as "not short"; it names a need only when the record carries the property with another value.
  So the fourth design still showed the judge listings that are silent on a required property. The fork's own
  case for this (`forks/fork_2/checks/picks.py`, "not short" on a shelf that states sleeve length) fails on it.
  It kept the gains on the two tasks (53 of 64 against 35) and lost less on the third than the second design (21
  of 32 against 16; the arm without the rules has 27).
- **The fifth design came from reading what the judge had been shown** (section 4.3, corrected). The second design
  had changed two things at once: which listings are listed, and what a short record says. The gain belongs to
  the second change. v17's list already held the accepted listing in every check of the two tasks; what the judge
  lacked was the listing's category. So the fifth design leaves v17's list alone (`verdict_listings` untouched),
  adds the category label to the short record, and keeps the two review rules.
  - On the three tasks it passes 80 of 96 (the fourth design 74, the arm without the rules 62): 31 and 23 of 32 on
    the two tasks, and 26 of 32 on the third, where the arm without the rules has 27. Paired against that arm: 24
    wins, 6 losses, z = +3.29.
  - The judge named the accepted listing as better in every check that listed it on the cardigan task (16 of 16)
    and on the jogger task (11 of 11).
  - No episode above the ceiling (largest $0.0308); 42 carts kept without a second review.
  - On v17 with this design and the planner rule, 37 of the fork's 38 offline checks that take only an agent file
    give the same output as on v17; the other, `picks.py`, passes 8 of 8 on both and differs in the record it
    prints ([`out/fork_checks_v17_j5k6.out`](out/fork_checks_v17_j5k6.out)).
- **On the matrix the fourth design is the best arm measured on both kinds of task**: 74.4% on one-item cells and
  163 basket goals. Against the arm without it: 52 wins, 43 losses on one-item cells (38 to 18 among the episodes
  judged in both arms, z = +2.67) and 16 to 12 on basket goals. Against v17: 51 to 43 and 12 to 10. Against the
  source at its own limits: level on one-item cells (45 to 42) and 40 to 4 on basket goals. No episode above the
  ceiling (largest $0.0321); mean cost of a one-item episode $0.0141, as v17's.
- Two tasks in thirty move the whole matrix by under two points, so the matrix alone does not separate the fourth
  design from v17 (z = +0.9). What carries the claim is the mechanism on the tasks it is for: 30 passes of 32 where
  v17 has 16 and the source at its own limits 27.

#### 4.6.2 Class I in three parts

[`out/matrix_i_parts.out`](out/matrix_i_parts.out). Each rule of class I alone on G+T+Q, on the basket cells, where
the whole class gains; four seeds, 88 baskets and 212 goals an arm, paired on goal. One-item cells were not run for
the parts.

| Arm | Basket goals correct | Against G+T+Q |
|---|---|---|
| G+T+Q | 140 | |
| + the question order after replies (`Interview._state`, `set_lanes`, `next_ask`, `reorder_lane`) | 141 | 13 wins, 12 losses |
| + **the plan's inputs** (`CatalogRows._state`, `table_of`, `Interview.plan_lanes`, `lanes_in_order`, the `PLAN` prompt, the shelf lead) | **152** | 22, 10; z = +2.12 |
| + the grounding of heard needs (`Interview.hear`) | 144 | 9, 5; z = +1.07 |
| + all of class I | 150 | 17, 7; z = +2.04 |

**Class I's gain on baskets is in the plan's inputs**: what the planner is told about how a key's values spread
over the listings read, and the order it is asked to rank by. That part alone does as well as the whole class.
The question order after replies adds nothing here.

#### 4.6.3 Class E without class P

**It cannot be built.** Five of E's helpers (`bound_key`, `held_under_twin`, `need_stated`, `ruled_out`,
`shelf_says`) call `_near_holds` and `SearchRank.near_need` with arguments that only class P's versions take, and
P's `_near_holds` calls P's `_words_held`. The arm builder refuses the mix. So E runs on P's value matching by
construction.

**What can be built is E with those three functions and the source's version of P's other seven**
(`CatalogRows.category_key`, `better_key`, `SearchRank.near_gap`, `near_hold`, `CartFit.missing_items`,
`states_needs`, `states_value`): [`arms/arm_gtqie_pmin.py`](arms/arm_gtqie_pmin.py), measured on the six cells at
four seeds ([`out/matrix_e_arm.out`](out/matrix_e_arm.out)).

| | G+T+Q+I | G+T+Q+I+E with the least of P | v17 |
|---|---|---|---|
| One-item cells | 71.5% | 72.5% | 72.7% |
| Cell B (fact keys and values in other spellings) | 63.3% | 55.8% | 55.0% |
| Basket goals of 212 | 150 | 159 | 161 |
| Baskets complete of 88 | 44 | 44 | 49 |

- **P's other seven functions make no measurable difference**: v17 against this arm is 40 wins to 39 on one-item
  cells and 16 to 14 on basket goals. They can return to the source.
- **E with P's value matching, against G+T+Q+I**: 44 to 39 on one-item cells and 18 to 9 on basket goals; rule
  statistic 56 to 46 (z = +0.99). The gain is on baskets and in cells A and C; **cell B loses 9 (11 wins, 20
  losses), as it did when the whole of P was added (7 to 19)**. The loss where facts are spelt differently
  belongs to those three functions, not to the seven that were returned.

#### 4.6.4 The build in two compositions (December 14)

[`out/matrix_v18ref.out`](out/matrix_v18ref.out), [`out/unproven_lines.out`](out/unproven_lines.out),
[`out/fork_checks_v18ref.out`](out/fork_checks_v18ref.out),
[`out/fork_checks_v17_j5k6.out`](out/fork_checks_v17_j5k6.out). Each composition ran the six cells at four seeds,
568 episodes.

| Composition | Arm | One-item cells | Basket goals of 212 | Baskets complete of 88 | Needs heard of 128 | Largest episode |
|---|---|---|---|---|---|---|
| The rule's build, the fourth design, the planner rule | `arm_v18_ref_j4.py` | 73.5% | 166 | 53 | 77 | $0.0318 |
| **The rule's build, the fifth design, the planner rule** | `arm_v18_ref.py` | **77.7%** | 158 | 47 | 76 | $0.0332 |
| **v17, the fifth design, the planner rule** (class P as v17 has it) | `v17_j5k6.py` | **75.2%** | 163 | 49 | 69 | $0.0348 |
| v17 | | 72.7% | 161 | 49 | 64 | $0.0345 |
| The source at its own limits | | 73.8% | 127 | 31 | 66 | $0.0756 |

| Paired on cell, seed and task or goal | One-item cells | Basket goals | Every cell and basket goals |
|---|---|---|---|
| The rule's build with both changes, against v17 | 54 wins, 30 losses; z = +2.62 | 13, 16 | 67, 46; z = +1.98 |
| v17 with both changes, against v17 | 48, 36; z = +1.31 | 13, 11 | 61, 47; z = +1.35 |
| The first against the second | 38, 26; z = +1.50 | 7, 12 (three-goal baskets: 1, 9) | 45, 38; z = +0.77 |
| v17 with both changes, against the source at its own limits | 39, 32 | 44, 8; z = +4.99 | 83, 40; z = +3.88 |

- **Both compositions with the fifth design are above v17 on one-item cells and level with it on baskets**, with
  no episode above the ceiling. The gain over v17 is in cells A and B (the rule's build: +5 and +17 passes of 120;
  v17 with both changes: +6 and +9); cells C and D are level.
- **The two compositions differ only in seven functions of class P, and the matrix does not separate them.** With
  the seven returned: 12 more one-item passes of 480 (8 of them in cell B), 5 fewer basket goals of 212. By the
  measure of the phase 2 study (its section 6.5), neither is a finding.
- **What returns with the seven is not neutral for class E, which the rule keeps.**
  - `CartFit.states_needs` is one of the seven, and the fork's cart check reads it: a cart line that no record
    proves gets a list of the item's other listings for the judge. With the source's proof that list is in 25% to
    31% of the one-item checks; with the fork's, in 15% (four arms against two).
  - One basket goal follows it. The jam goal (`t-dea5de2a48`) passes 7 times of 16 in the two arms with the seven
    returned and the fork's list of listings, and 15 of 16 in the two arms with class P as v17 has it.
  - Eight cases of three of the fork's offline checks change: the category field chosen with one shelf and one
    brand in view (`evidence.py`); three proofs of "X, not Y" and excluded lists (`evidence.py`); three capability
    ranges (`reading.py`); one older hold on a "single" line (`finish_rule.py`). With class P as v17 has it, no
    case changes.
- **The first composition is superseded.** With the fourth design the same build stands at 73.5% and 166 goals;
  against it the fifth design wins 44 one-item pairs and loses 24 (z = +2.43), and loses 14 basket goals to 6.

## 5. Decisions, and the build they give

**By the rule of section 3, on the corrected pairs of 4.2:**

| Class | Decision | Ground |
|---|---|---|
| G | stays (the cost rule) | its estimates stay as they are (4.5) |
| T, Q | **stay** | z = +2.69; positive on one-item cells and on baskets |
| I | **stays** | z = +2.71 at the two seeds the rule was read at; +1.65 at four. The gain is on baskets and comes from the plan's inputs (4.6.2) |
| P | **returns to the source, except three functions** | z = −0.58. `_near_holds`, `_words_held` and `SearchRank.near_need` stay because class E does not build without them; the other seven make no measurable difference (4.6.3) |
| E | **stays** | z = +2.04 at four seeds; it was inside 2 at two seeds, so four seeds decide |

**The build the rule gives exists as an arm, and it is v17 in all but seven functions**:
[`arms/arm_gtqie_pmin.py`](arms/arm_gtqie_pmin.py), 72.5% on one-item cells and 159 basket goals against v17's 72.7%
and 161 (40 wins to 39; 14 to 16).

**The first version of this plan said otherwise**: that E returns and the build is G+T+Q+I. That came from the
pairing error described in 4.2 and is withdrawn.

**Revised on December 14: for v18 the seven functions of class P stay as v17 has them.** The rule's decision on
class P is not withdrawn; it is not carried out in this build, for three reasons measured in section 4.6.4.

1. **The matrix does not separate the two compositions**: 45 wins to 38 over every cell and basket goal for the
   seven returned (z = +0.77), with the one-item cells on one side and the baskets on the other.
2. **The rule kept three functions of class P because class E does not build without them. Class E also reads
   the proof of a need, which is among the seven.** With the source's proof the cart check lists alternatives for
   an unproven line nearly twice as often, one basket goal falls from 15 passes of 16 to 7, and eight of the
   fork's own offline cases change. Class E earned its place (z = +2.04) with the whole of class P present; on
   the rule's build its contrast was +0.99 (4.6.3).
3. **The seven feed the decline path** (the source's fills run on `states_needs`), which no cell of the matrix
   reaches (4.4) and where v17 lost race 53: 66 declines against the source's 48
   ([`out/race53_check.out`](out/race53_check.out)). The fork's proof proves more than the source's in the
   cases its own checks hold; what the source's proof does to the fills at a decline in race worlds is not
   measured. The instrument that reaches it is the builder's decline replay on race bodies
   (`forks/fork_2/analysis/v17-build/decline_replay.py`).

So the return of the seven becomes a change of its own, to be judged on the decline replay and then on the
matrix, and v18 carries the two changes that have a traced mechanism and a measurement on v17 itself.

**What the three contrasts add to the rule's build:**

1. **The cart judgment, in its fifth design** (4.6.1, 4.6.4): v17's list of cheaper listings as it is; each short
   record with the store's category label; no second review of a one-line cart that the heavy review named; the
   heavy review stands once. On three cheapest-rule tasks it passes 80 episodes of 96 against 62 without it
   (z = +3.29). In the build ([`arms/v17_j5k6.py`](arms/v17_j5k6.py), with the planner rule): **75.2% on one-item
   cells against v17's 72.7%, 163 basket goals against 161, no episode above the ceiling.** The fourth design
   ([`arms/arm_gtqie_pmin_j4.py`](arms/arm_gtqie_pmin_j4.py): 74.4%, 163 goals) is superseded.
2. **Class I: the plan's inputs are what earns its place.** The question order after replies and the grounding of
   heard needs gained 1 and 4 basket goals of 212 and were not run on one-item cells. They stay by the class
   decision, and they are the first candidates if a later judge wants a smaller surface.
3. **Class P: the return of seven functions waits for its own judge** (the revision above). The loss in the cell
   with respelt facts stays with the three value-matching functions that E needs (11 wins to 20 there). That is
   the next thing to look at in this class: code reading in a place where spelling varies.

**What a build has to do differently from the prototype.**

- Read which model gave a review from the call itself. The prototype reads it from the call's cost (at least
  $0.004), which holds for these two models and prompts and is not a rule.
- "No second review of a named cart" is measured for one-line carts only. Applying it to baskets line by line
  is a change of its own and has not been run; the prototype's basket figures come from the judge's view alone.
- The judge's loose reading of alternatives no longer shows with the fifth design: on the "sleeves not short"
  task it passes 26 of 32 against 27 without the rules, because the fork's own list keeps listings that are
  silent on a required property away from the judge.

**Recommendation (as revised on December 14).** The build is v17 with two changes: the cart judgment in its
fifth design, and the planner rule of [the phase 2 study](phase2-verification.md) in its final form (its sections
6.3, 6.4 and 6.6: the planner picks among the keys it has read, lists a misspelt key with its name put right in a
field of its own, and replies with nothing but the JSON). Six functions and one prompt change, and one helper is
added ([`arms/v17_j5k6.py`](arms/v17_j5k6.py)). [The v18 briefing](v18-briefing.md) is written for its builder.

**Race 53 has been read** ([`out/race53_check.out`](out/race53_check.out); the readout itself is in
[the study of XING v2](../xing-v2-vs-fork2-wesley-2026-12-14/analysis.md), section 3.2). v17 passed 25 runs of
180, its source 34. The prediction this plan made from the matrix (section 4.3: within a few runs of the source on
one-item tasks, ahead on several-item tasks) was wrong by about nine runs. The readings registered before the
race make the bundled build the next submission as soon as it passes its judge; none of its changes answers the
66 declines against 48, and the matrix does not reach them.

**The ceiling needs no decision for the tasks of this matrix.** The first version of this plan raised it with the
user. The prototypes win the ceiling's tasks back without leaving it: no episode of any of them cost more than
$0.0370. Race 53 raises it from another side, which this matrix cannot show: on long tasks the line stops with
steps unused ([the study of XING v2](../xing-v2-vs-fork2-wesley-2026-12-14/analysis.md), section 6.3). Here a
light-model call was refused by the guard in 2 of 568 episodes of v17.

**The user decided it on December 14**: a ceiling up to what the validator's evaluation permits. With the rule
"one ceiling an episode that holds for any task mix" kept, that is $0.0489. [The v18 briefing](v18-briefing.md),
section 2.3, measures two forms and gives the one to build: the line rises for the light model, and every heavy
call keeps $0.0377. The one constant alone is not the form: it sends the plan of a three- or four-item task to
the heavy model, which costs $0.010 more than the light plan and earns nothing on 60 baskets (143 goals against
147). The wording of AGENTS.md is the builder's to revise.

## 6. Work packages, in order

Fork builds are the builder's. What this session built are evaluation arms and scripts; each package says what
exists and what is still to do.

| | Package | Exists | To do | Judge |
|---|---|---|---|---|
| **WP0** | Race-53 readout | registered before the race | run it on the race-53 harvest (review, section 8.1) | its own readings |
| **WP1** | The build | the rule's build and the cart judgment as arms (`arm_gtqie_pmin.py`, `arm_gtqie_pmin_j4.py`); the build as one arm ([`arms/v17_j5k6.py`](arms/v17_j5k6.py): v17, the cart judgment in its fifth design, the planner rule in its final form), measured on the six cells; the same with seven functions of class P returned (`arm_v18_ref.py`) | the builder's version ([the v18 briefing](v18-briefing.md)), with the submission checks an evaluation arm does not carry | WP5 |
| **WP2** | The return of seven functions of class P, and P's value matching where facts are respelt | both compositions measured (4.6.4); the fork's decline replay on race bodies not run | the decline replay on both compositions; a root cause for the loss in cell B before any change | the decline replay; cell B |
| **WP3** | Cells the matrix lacks | message budget and pacing count as options of the runner wrapper; a misspelt-key condition (`scripts/run_typos.py`) | move them into the replica as variants; add the others below | replay of real episodes through each variant |
| **WP4** | Suite fixtures in the other value of each condition | Kevin-Claude's whole-cart fixture | refused checkout; sold-out-on-add; a budget; text records | the suite |
| **WP5** | Exit judge of the build | runner, reports, control arm, `wide`, every arm of this plan | the candidate against v17, the control and `wide` on every cell, four seeds | not below v17 or the control at z ≤ −2 in any cell; not below `wide` over the one-item cells; no soft crash; no episode above the ceiling |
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
8. **A verdict that asks for every held-back need.** In races 49 to 52 no run passed on a task with two or more
   held-back properties unless it heard them all: 0 of 1,842 runs that heard some or none, 1,418 of them process
   misses ([phase 2 study](phase2-verification.md), section 3.7). The replica's verdict goes by the order placed:
   on its one task with two needs, episodes that heard one of the two passed 54 times of 94. Each arm's local
   figure holds three or four such passes in 480 episodes, and an arm that hears the second need more often is
   under-credited. One task of 30 has two needs here, against 13 of 90 one-item tasks with a held-back property
   in the races.

### Running the instruments

- An arm must be committed before it runs: the runner stages it from a commit by SHA-256.
- One process per run with one worker, as the line's smokes do. Up to 36 runs in parallel gave no failed call and
  no slower episodes: the median one-item episode took 25 seconds in every wave and the slowest 157, inside the
  agent's own time limits (it winds down at 175 seconds).
- **Check the key's limit before a wave.** The runner limits the spend of a run, not of the key. The first
  session reached the key's total limit with 116 runs in flight or queued; their episodes ended at once with no
  spend, and their folders still hold a `summary.json`. A report that takes a summary as the sign of a complete
  run will read them as failures. `key_headroom.py` reads what is left on the key and on the account before a
  wave (the account's credit ended a wave on December 14 with $54 still left on the key; a request is refused for
  lack of credit before the balance is zero, because requests in flight reserve what they may cost), and
  `paired_valid.py` shows how to read only whole episodes (no call with status 402 or 403, some spend).
- **Pair every unit, also the ones without a verdict.** The first version of the matrix report paired basket goals
  only where both arms had a verdict for the goal, and a declined basket has none (4.2). The arm that declines
  more looked better for it.
- **Do not edit `run_cell.sh` while runs are in flight.** Bash reads a script as it goes; an in-place edit made
  the instances already waiting on their run fail on their last line (the line that reports the exit code). The
  runs themselves were complete, which was checked from their own records (episodes, store logs, summaries), but
  the wave logs of this session carry those error lines.

## 7. What phase 1 will not settle

- **Hearing in races.** The matrix holds 8 held-back needs a run and models two kinds of shopper; the race readout
  (R6) and [the phase 2 tests](phase2-verification.md) are where hearing is judged.
- **Conditions no cell has yet** (WP3, points 3 to 5). A class that passes here has not met a refused checkout or a
  whole-basket cart, and seventeen of v17's rules were never reached.
- **Several-item tasks as races write them.** Several-item tasks are 54% to 70% of a race's tasks (races 49 to
  52). On this matrix every arm of the fork is ahead of the source on baskets (38 to 50 baskets complete of 88
  against 31). A basket here is two or three qualifying goals joined, with 30 steps an item; a race task of two
  items had a median of 36 steps. `train` was 6 to 11 runs under `sasu_v8` in races 50 to 52 with earlier versions,
  so the size of the fork's edge on baskets here should not be read as its size in a race.
- **Small effects.** Chance alone gives a standard deviation of 9 passes for the difference of two arms over the
  480 one-item episodes, and it has been seen at work: two arms of [the phase 2 study](phase2-verification.md)
  (its section 6.5) differed by −16 in one run and by +17 in a second run of the same cells, seeds and tasks. A
  difference under about 18 passes (3.7 points) in a single run is not a finding. The cart judgment moves two tasks
  of thirty; its case rests on those tasks, not on the matrix total.
