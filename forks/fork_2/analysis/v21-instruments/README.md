# fork_2 v21 phase I: the instrument repairs

**Status: phases I, R and X are done** (December 15). Every repair has its check, and every check passes. Open: the
fork_3 session's check of I10 before any paid run uses it, and the user's decision on C2 (R2, below).

Anthony's builder session, under the approved [v21 plan](../../update-plan-agent-v21-2026-12-15.md) (sections 1.5
and 2). **The instruction** (translated): "I approve the plan. Leave the notice and carry out phase I." The notice to
the fork_3 session: [instrument-notice-fork2-v21.md](../../../../notes/fork-diagnostics-2026-12-15/instrument-notice-fork2-v21.md)
(`edafc44c7`).

**Rules kept here** (plan section 0):
- **New files only.** `analysis/e2-judge/replay/engine51.py` and its stages, `analysis/v20-prep/` and
  `checks/end_path_cases.py` are not edited, because earlier records and reviews import them.
- **Each repair has its own check,** and its output is in [out/](out/).
- No paid call. No version file is touched.

## Status

| | Repair | Files | Check | Result |
|---|---|---|---|---|
| **I8** | Bar 8 read on actions: estimate entries (`loop_guess`) are dropped when a trace is read | [run_lines.py](run_lines.py), [bar8_injection.py](bar8_injection.py) | self-test 8 of 8 (6 old cases, 2 with `loop_guess`); Codex's injection repeated on P2's six starved episodes ([out](out/bar8_injection.out)); P2's twelve cell runs read by both scripts ([out](out/run_lines_p2.out)) | **done.** Injected re-sends caught: v20-prep 1 of 6, v21 **6 of 6** (Codex's figures). The recorded traces pass both. The P2 output is identical to v20-prep's |
| **I9** | A fixture store that can refuse: cart writes (by line, by the n-th write, adds only), a checkout ceiling, checkout events (stock, budget, price, drop), shopper replies and failed deliveries, a scripted model; every call, the message count and the key trace entries recorded | [fixture_store.py](fixture_store.py) | `--self-test` ([out](out/fixture_store_selftest.out)): the store's rules without an agent; and Codex's twelve end-path cases rebuilt on this store, on v19 and v20, against Codex's recorded output | **done.** Store rules **10 of 10**; equal to Codex's outcome, purchase and calls in **24 of 24** |
| **I11** | F's safety bar alone, over every run folder of a phase (`--phase DIR`), per run, per cell and in total, with the smallest estimate/cost ratio | [f_safety.py](f_safety.py) | self-test 3 of 3; all of P2 (the 12 cell runs, run82 and run83) ([out](out/f_safety_p2.out)) | **done.** **410 calls, 1 above** (`KL6-v20-s0`), smallest ratio **0.85**: the figures of both reviews. FAIL on v20, as it should |
| **I12** | The suite compared with crashes, retired checks and unmet expectations shown apart; a registry of the known state | [suite_report.py](suite_report.py), [suite_registry.json](suite_registry.json) | v19 against v20 on the build's outputs ([out](out/suite_report_v19_v20.out)) | **done.** 50 checks: 44 equal, 3 different, **3 retired** (`review_v9_cases`, `twin_pair`, `step_wordings`: their targets left in v12 and v15); 4 not carried since v12; unmet expectations not in the registry: none; to explain: `finish` 10 → 9 (v20's recorded role change) |
| **I1-I5, I13** | The race replay's inputs: roles, checkout keys and carts learned once per race and validated per world against the race's own cart views, with no tool named ([replay/roles_v21.py](replay/roles_v21.py), [replay/learn_race.py](replay/learn_race.py)); the pipeline's stages run with those roles ([replay/pipeline_v21.py](replay/pipeline_v21.py)); the search text argument learned ([replay/searches_v21.py](replay/searches_v21.py)); needs without a silent fallback ([replay/needs_v21.py](replay/needs_v21.py)); one table of checks ([replay/instrument_check.py](replay/instrument_check.py)) | see the files | `learn_race.py` on races 49-54 ([out](replay/out/)): C1 placed runs found, C2 no unknown last checkout, C3 every world scored, C4 (49-52) table roles and final carts equal to the engine's, C5 (53, 54) roles and final carts equal to Wesley's independent rebuild; `pipeline_v21.py`: C6 searches read in every world, C7 no task unlocated, C8 | **C1-C5 pass on all six races.** Race 53: placed runs found 1,816 → **2,678 of 2,678** (`is_accepted` learned); race 54: Wesley's eight roles found without naming them, final carts equal to his in **1,531 of 1,531**; races 49-52: no table role changed, final carts equal to the engine's in every run. Race 53's search file 5 bytes → 1.76 MB, search-inferred needs 0 → 319. **C6-C8 pass on all six races**; [instrument_check.py](replay/instrument_check.py) over all six: **PASS** ([out](replay/out/instrument_check.out)) |
| **I6** | The replay's store refuses a checkout holding a line the run saw unavailable, by the inferred stock field; runs in unscored worlds or unlocated tasks are `excluded`; the refined rule retires ([replay/replay_v21.py](replay/replay_v21.py)); the bars without any rule after the data ([replay/judge_v21.py](replay/judge_v21.py)) | see the files | v19 and v20 replayed on races 49-54 ([replay/run_all.sh](replay/run_all.sh), [out](replay/out/replays/)) | **done.** Every replay bar passes on races 49-54 ([out](replay/out/judge_v19_v20.out)); **no ending differs** between v19 and v20 in any race, mode or step count, and no excluded run. The v20 build's two traced runs (races 51, 52): the old store let v19 order the line that went out of stock; the refusing store refuses it, and v19 recovers to the line v20 orders ([out](replay/out/i6_traced.out)). [i6_direct.py](replay/i6_direct.py) shows it on race 51's run with each arm's own file, with and without refusals ([out](replay/out/i6_direct.out)). So the convergence is the refusal's doing, not one file run twice |
| **I7** | The judge states that the replay cannot see budget, quantity or consent | the v21 plan, section 4 | | recorded in the plan |
| **I10** | The replica's opt-in variant `checkout_events`, from R3 ([r3_checkout_events.py](r3_checkout_events.py), [out](out/r3_checkout_events.out)), under the protocol of plan section 2: [second notice](../../../../notes/fork-diagnostics-2026-12-15/instrument-notice-fork2-v21-second.md) | `tests/r20_replica_world.py`, `forks/fork_1/replica_basket.py` (90 lines added, none changed) | [i10/](i10/): default digests, the fork_3 session's 306 recorded episodes and fork_2's 240, the variant's self-test | **done** (`d67d2dab0`): digests identical; 306 of 306 and 240 of 240 identical; self-test 14 of 14. **Checked by the fork_3 session** ([reply](../../../../notes/fork-diagnostics-2026-12-15/instrument-notice-fork2-v21-second-reply-fork3.md), `c17a329f7`): may be used in paid runs; its own 306 of 306 at HEAD, the self-test 14 of 14 and R3's output reproduced. **Three limits to state wherever it is used:** (1) every first checkout is refused, so pass counts are not race levels; (2) a "drop" leaves the verdict unchanged, so an agent that rightly ignores the dropped requirement can be judged `request_not_met` (read those goals as uncertain); (3) a sold-out or dearer line still reads as before in searches and details |

| **Variants for fork_3** | `unit_counts` and `several_lines`, on the fork_3 session's [request](../../../../notes/fork-diagnostics-2026-12-15/replica-request-several-lines-fork3.md) after this session's [review](../../../../notes/fork-diagnostics-2026-12-15/replica-request-several-lines-reply-fork2.md) and the user's approval (budget option (a)); [notice](../../../../notes/fork-diagnostics-2026-12-15/replica-several-lines-notice-fork2.md) | `tests/r20_replica_world.py`, `forks/fork_1/replica_basket.py` (125 lines added, 1 changed with no effect without the variant) | [lines/](lines/): default digests, fork_3's 459 recorded episodes and fork_2's 426, the I3 and I10 checks, the variants' self-test | **done:** digests identical; 459 of 459 and 426 of 426 identical; 7 of 7, 14 of 14; self-test 18 of 18. **No paid run uses them before the fork_3 session's check** |

**R3, measured within phase I** (it decides I10): in races 51-54 a run is refused at most once, always at its first
checkout, in 8.5% to 15.6% of the runs that check out (1.2% to 29.7% by world). Grounds of 2,160 messages: stock 47%,
budget 22%, drop 16%, price 15%. After a refusal most runs check out again, about two thirds of them with another cart.
A second checkout with the same cart was accepted in races 51-54 (race 51: 96 runs).

**v19 against v20 on the repaired replay** (nets, at the least end steps; 20 steps left gives the same except the decline
path):

| Race | End path, cart items | End path, task items | Decline path | Endings that differ |
|---|---|---|---|---|
| 49 | +79 / +79 | +65 / +65 | +8 / +8 | 0 |
| 50 | +103 / +103 | +97 / +97 | +0 / +0 | 0 |
| 51 | +126 / +126 | +107 / +107 | +14 / +14 | 0 |
| 52 | +126 / +126 | +93 / +93 | +10 / +10 | 0 |
| 53 | +235 / +235 | +206 / +206 | +37 / +37 | 0 |
| 54 | +167 / +167 | +134 / +134 | +10 / +10 | 0 |

- **Against Wesley's corrected replay** (v20 review, V4): race 54 equals his v20 arm (15 / 182 / +167; task items
  4 / 138 / +134; decline +10). His one differing ending (v19 ordering a line the run saw go) is refused here, so v19
  now equals v20. Race 53 is higher than his (+208, +193): the `is_accepted` orders (Codex) and the learned search
  argument add accepted lines and requirements that his correction did not have.
- **What it means for v20:** A and B change no replayed ending once the store refuses what the race's store would
  refuse. The replay still cannot see budget, quantity or consent (I7). So Codex's witnesses stand, and their bar is
  the fixtures (I9) and the replica's checkout events (I10).

## Corrections to the plan found in phase I

- **A fourteenth instrument fault, found by C6:** `searches.py` reads search text from argument names on a closed list,
  so race 53's `free_q` and `QInput` and race 54's `needle` were not read. Same root cause as I2. Repaired in
  `replay/searches_v21.py` (the original's names first, so races 49-52 read as before).
- **The bar for a world's reading** is 95% of 20 or more views. It was set on races 49-54: every world the reviews
  found right meets 97.1% to 100%, and the race-54 world they found wrong meets 12.4% at best.
- **engine51's table names are never relabelled** (they were built by hand for races 49-52 and checked by
  `v17-build/validate_roles.py`); a world whose cart tools are all table names keeps the engine's reading.
- **I11's root cause.** The plan says "cell names are hard-coded" in `f_bars.py`. They are not: the script reads the
  folders it is given. The v20 build gave it K6 and KP6, the cells with a v19 pair for the effect bars E1 and E2, so
  the safety bar F1 took the effect bars' scope. The repair is the same (F1 alone, over the whole phase). The plan's
  row is corrected with a note.

## Phase R: the root-cause analyses (December 15)

**The instruction** (translated): "Carry out phase R and phase X." Free; read-only on the race bodies (races 49-54,
the v21 work folders) and the qualifying data. R3 ran within phase I (above).

| | Question | Output | Finding | Decision for the build |
|---|---|---|---|---|
| **R1** | What does a per-item budget ("1200 each") mean? | [r1_each_budget.py](r1_each_budget.py), [out](out/r1_each_budget.out) | **No race text holds one.** The public bodies of races 49-54 carry no request (`query` is null in all of them). The qualifying data's 4,453 requests hold no figure with "each", "per unit" or "apiece". The 301 race messages that pair a figure with "each" are the agents' own price lines ("2 x … at 445 each") | **B1 stays a consistency repair:** one budget predicate everywhere. "Each" is read in plain English (the unit price), because no race evidence speaks for the other reading |
| **R2** | How do race shoppers answer an approval question? | [r2_approval_replies.py](r2_approval_replies.py), [out](out/r2_approval_replies.out), [replies](out/r2_replies.txt) | **Race shoppers do not say yes.** 185 approval questions in races 49-54 get acknowledgements ("good to know, cheers"), no-preference replies ("No bother which") or confused replies. The draft positive reader would have blocked **38 of the 56 orders that followed a reply and passed**. Its four distinct "yes" replies are acknowledgements ("Aye, I see it"). No race reply matches v20's `HOLD_REPLY`: no shopper refused at the approval step | **The positive reader fails the plan's own bar** (every reply in a passing run that bought must read as consent). Proposed instead, `veto2`: v20's veto kept, with its gaps closed (a JSON-wrapped reply unwrapped; a negated approval holds; a condition with a figure is tested against the total; a failed delivery is no reply). It holds **0 of the 56** and reads every Codex case as he intended. **This changes C2's approved direction: the user's decision** (plan section 7) |
| **R4** | Does a passing order let one listing serve two items? | [r456_baskets_stock.py](r456_baskets_stock.py), [out](out/r456_baskets_stock.out) | **Never.** Every passing order on a task of 2+ located sections holds as many listings as items (1,739 orders). The 45 race-52 orders with fewer are one task whose second section comes from one stray order (`t-1a54fe0530`: all 45 orders hold one line) | **B3: one listing serves one item.** The sharing exception has no race case; it stays as the plan wrote it (only when the request allows it and no distinct proven basket exists) |
| **R5** | Does v20's stock reading mark a line on a non-stock flip? | same | **No.** The replay's state has no stock key, so v20 reads every true-to-false flip: the worst case. Even so, in all 21,060 runs every line it holds unavailable is also unavailable by the stock field (66-373 runs a race hold such a line; 0 differ) | **S1 is not repaired** (plan: "repair only if it occurs") |
| **R6** | Are cart writes refused in races? | same | **Practically never** (about 0.1%). **Corrected after the v21 reviews:** of 54,259 cart writes in races 49-54, **53 carried a one-field failure signal, in 46 runs**; this count read three refusal shapes only and found 11 (`invalid_arguments`). The others include stock (`GONE`), caps (`BEYOND_CAP`, `LIMIT`), unknown ids (`MISSING_ITEM`, `NO_SUCH_ID`) and opaque codes (`E77`, `E12`, `E65`); v21's own predicate recognises 20 of the 53 (Codex's inventory). The first text said "11 were refused, all `invalid_arguments`; none for stock" | **A1's add-before-drop stays** (it costs nothing and closes the fixture's partial order), but a refused write is a fixture case, not a race case. Refused *checkouts* are the race case (R3, 10% of runs) |

**An observation for the replay (not repaired):** needs.py's sections are the union of the sections of every passing
order's lines, so one stray order can add a section (R4's race-52 task). Both arms see the same inputs.

## Phase X: the v21 fixtures, registered before the build

[checks/v21_cases.py](../../checks/v21_cases.py): 39 cases, each with v21's expected final order, message count or
trace. They run on the I9 store. Groups:
- **A1-A12:** the code's own checkout (Codex's finish cases);
- **B1-B2:** distinct items;
- **S1-S3:** the fault test's shape;
- **C1-C12:** approval, with C2 as R2 proposes;
- **D1-D3:** verdicts (D2 and D3 belong to the optional D′);
- **F1-F2:** the estimate after a rewrite;
- **E1-E4:** checkout events in the races' shape;
- **P1:** the v20 plan's twelve end-path cases.

**Baselines** ([v19](x/v21_cases_v19.out), [v20](x/v21_cases_v20.out)): **v19 14 of 39, v20 15 of 39.**

| Case | v19 | v20 | | Case | v19 | v20 |
|---|---|---|---|---|---|---|
| A1 | ok | ok | | C1 | BAD | ok |
| A2 | BAD | ok | | C2 | BAD | ok |
| A3 partial order | ok | **BAD** | | C3-C5, C7 weak consent | BAD | BAD |
| A4 "each" pair | ok | **BAD** | | C6 | BAD | ok |
| A5 | ok | ok | | C8 | BAD | ok |
| A6 store limit | ok | **BAD** | | C9 refusal lost | BAD | BAD |
| A7 refused raise | BAD | BAD | | C10 duplicate question | ok | **BAD** |
| A8, A9 reserve | BAD | BAD | | C11 | ok | ok |
| A10 | BAD | ok | | C12 gate model lost | BAD | BAD |
| A11 | ok | ok | | D1 | BAD | ok |
| A12 over the cap | ok | **BAD** | | D2, D3 (optional) | BAD | BAD |
| B1 | ok | ok | | F1 | BAD | ok |
| B2 distinct | ok | **BAD** | | F2 rewrite | ok | **BAD** |
| S1-S3 shape | BAD | BAD | | E1 sold out, then the same line bought again | BAD | BAD |
| | | | | E2 new limit | ok | **BAD** |
| | | | | E3 price above the cap, bought | BAD | BAD |
| | | | | E4 | ok | ok |
| | | | | P1 | BAD | ok |

**New race-shaped failures, seen by E1-E3 for the first time:**
- **E1:** after a stock refusal both versions check out the same sold-out line again. The race's store accepts a second
  checkout (R3), so in a race this order is graded wrong.
- **E3:** both versions buy a line whose price rose above the cap.
- **E2:** v20 cannot recover under a lower limit; v19 does, through the `rebuild_cart` that v20 removed.

**The bar for the build:** all 39 pass (37 if D′ is not built).
