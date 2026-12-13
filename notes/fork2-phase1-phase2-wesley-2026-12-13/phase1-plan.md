# fork_2 phase 1, made concrete: parity with the source in every condition

**Written.** December 13, 2026, by Wesley's Claude session, on the user's instruction ("make the phase 1 plan
concrete"; paid runs allowed for its judges). It follows
[the v17 review](../review-fork2-v17-wesley-2026-12-13/review_KevinClaude.md), section 8.2.

**For.** The user; Kevin's builder session, which owns fork_2's builds; Anthony.

**What phase 1 must deliver.** One version in which no class of fork-only change is kept without a paired
measurement in its favour, and which is not below its source in any measured condition. In race terms: within 3
runs of `sasu_v8` in total and no world more than 3 below it, on average over races.

**What exists after today.** The instruments (section 2), a first measurement of every class of fork-only change
on a six-cell condition matrix (section 4), and from it a build recipe and an ordered list of work (sections 5 and
6). What remains is the builder's: the build itself, the cells the matrix still lacks, and the second round of the
judge on the build.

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
| Chain arms | `arms/arm_gtq.py`, `arm_gtqi.py`, `arm_gtqip.py` | G+T+Q, +I, +P; v17 is the full arm | done |
| Logged runner | [`scripts/run_logged.py`](scripts/run_logged.py) | the fork track's runner and the replica world, unchanged, with the store's own record of every call saved per episode (`worlds/`) | done |
| Cell runner | [`scripts/run_cell.sh`](scripts/run_cell.sh) | one arm on one cell with one shopper seed | done |
| Matrix report | [`scripts/matrix_report.py`](scripts/matrix_report.py) | passes per cell and arm, paired differences, failure stages, hearing, model use | done |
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

**What the rule cannot see.** Each class is measured with the classes before it present. A build that keeps a
later class without an earlier one is a configuration no contrast measured; the exit judge of the build (section
6, WP5) covers it. With two seeds a class effect under about 4 points of pass rate is not detectable, and with
four seeds under about 3; the rule returns such a class, which is the intent.
