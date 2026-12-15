# Review of fork_2 v20 (built by Anthony's builder session)

**Reviewer.** Wesley's Claude session, December 15, 2026 (finished 09:48 UTC).
**Reviewed.** `forks/fork_2/agent_v20.py`, 790,448 bytes, SHA-256
`5bd97c54a80a862161c51296d7e0b44e52c813ed8b14dcf699e03772a1986b37`, frozen in commit `951324c9d`, with its
[plan](../../forks/fork_2/update-plan-agent-v20-2026-12-15.md) and
[build log](../../forks/fork_2/build-log-agent-v20.md).

**How to read this.** Every statement is marked **MEASURED** (I ran it or read it in a record, and the output is in
this folder) or **INFERRED** (a conclusion from measured facts). I made no paid call. I changed nothing under
`forks/`, in `AGENTS.md` or in another session's folder. A second review of this build exists
(`notes/review-fork2-v20-codex-2026-12-15/`); I did not read it before writing this one.

> **Corrections, December 15** (added during the v21 review; the text below is left as written). The builder's
> [assessment](assessment-anthony.md) and Kevin's Codex review found four points where this review was wrong or went
> too far; the v21 review, section 5, confirms them:
> 1. **V4, race 53:** my corrected replay missed race 53's success key `is_accepted` and its search argument names, so
>    its levels are wrong. The repaired instrument gives v20 +235 / +206 / +37. "No ending differs" holds.
> 2. **Section 3, A and C:** "A cannot make an ending worse than v19's by declining" and "C can only add a question"
>    were inferences from the code. Codex's witnesses show A ordering a partial basket and a quantity over the cap,
>    and C's path ordering after a refusal it recorded.
> 3. **V4's "A and B are neutral on six races"** holds only for what the replay can see: no budget, quantity or
>    consent.
> 4. **Section 6, "safe to submit once V1 is repaired",** did not stand: V1 was the smallest of v20's faults.

## 0. The verdict in brief

**The build is what its log says.** Bytes, changed units, gates, fixtures and the paid bars all reproduce
(section 2). The code of the five changes does what the plan describes (section 3).

**Six findings** (section 4). V1 and V3 are faults; the others are readings of the evidence:

| | Finding | Weight |
|---|---|---|
| **V1** | **F's estimate fails after a history cut.** In v20's own paid runs one loop call was let in at F's estimate of $0.0061 and cost $0.0073. The log's sentence "none cost more than it" covers two of the three cells | a fault of F's guarantee; small in money; one condition repairs it |
| **V2** | **F shows no gain.** v20 does not repeat the trial's effect on the trial's own cells (117 goals against v19's 120). Race 54 says that money is not what ends our early declines | no case for F from the record; no harm either |
| **V3** | **The replay instrument misreads races 53 and 54.** Its pipeline never learns tool roles, and three worlds have a cart tool it cannot read. Race 53 was judged on inputs without opening requirements and with stale carts | the build's race-53 judgement was made on a damaged instrument |
| **V4** | **With the instrument corrected, the build's race result stands, and holds on race 54**, a race the refined rule was not fitted on: one ending of 4,140 differs, of the kind the rule names | A and B are neutral on six races: no gain, no harm |
| **V5** | **A and C never acted in a paid episode** (0 events in 84). D leaves no trace by its nature | they rest on fixtures and code reading alone |
| **V6** | **The removed `rebuild_cart`** can have mattered in at most 10 of `train`'s 720 race runs, and the source, which never had it, shows the same pattern in 8 | the removal is sound; its effect is not measurable |

**For the decision** (section 6). v20 is safe to submit once V1 is repaired, and nothing measured says it will
score above v18. Its worth is that four end-path defects are closed. What moves the score has to come from
elsewhere.

## 1. What I did

| Step | With what |
|---|---|
| Bytes and units | SHA-256 of the three copies; my own syntax-tree comparison with v19; the whole diff read (12 hunks, 45 lines out, 72 in) |
| Gates | the gate report and version record read; my `team_overlap.py` against fork_3's three current files; the builder's public-set and originality outputs read |
| Fixtures and checks | the builder's four fixture scripts and the fork's 38 offline checks, run on copies of v19 and v20 outside the repository |
| Paid records | my `run_lines.py` (bar 8 corrected) on the builder's 40 P1 and 14 P2 run folders; every trace event of P2 counted |
| F | v20's own `call_guess` and `note_usage` replayed on 41,630 recorded loop calls of the light model ([`f_replay.py`](scripts/f_replay.py)) |
| Race replays | the builder's outputs for races 49 to 53 read; his replay scripts run unchanged on race 54 in my own work folder; then races 53 and 54 once more with tool roles and carts corrected from outside ([`replay_fixed.py`](scripts/replay_fixed.py)) |
| The refined rule | its premise tested on every checkout call of races 51, 52 and 54 ([`stock_orders.py`](scripts/stock_orders.py)) |
| Race 54 readout | the readout registered for v18 ([record](../review-fork2-v18-wesley-2026-12-14/race54-readout.md)) |

**Not done.** The four build scripts were not run again, because they write into the build's folders; the stage
record's last hash is the frozen file's. The builder's public-set overlap run (ten minutes) was read, not repeated.

## 2. The build: confirmed

| Check | Result (MEASURED) |
|---|---|
| Bytes | `agent_v20.py`, `agent.py` and `dist/agent.py` are one file: `5bd97c54…`, 790,448 bytes |
| Against v19, by syntax tree | 10 units changed, 2 added (`Ending.end_faults`, `Ending.end_repaired`), 1 removed (`Ending.rebuild_cart`); no top-level or class-level statement differs. These are the units the log names |
| Static reading | no comment, no docstring, no identity-shaped string; `agent_main` present ([out](out/static_checks.out)) |
| Gate report | `ok: true`; against `sasu_v8` 0.806657 / 0.892027 / 982 identical functions; worst unpublished 0.077178 / 0.360532; 370 compared (the log's table says 369, the count at the build; the gate ran once more at the freeze) |
| Binding check 2 | none of the 12 new or changed functions is in fork_3's `agent_v0.py`, `agent_v4.py` or `dist/agent.py`; the 85 shared functions and 67 long paragraphs are all in the public source ([out](out/team_overlap_fork3.out)) |
| Originality | 161 substantive reachable changes, none unreached (the builder's output, read) |
| The plan's fixtures | `end_path_cases` v19 7 of 12, **v20 12 of 12**; `starved_loop` 6 of 6, `review_unread` 8 of 8, `selfcheck_v19` 11 of 11 on both ([out](out/fixtures_v19_v20.out)) |
| The fork's checks, 38 run on both | 36 give the same output. `finish` 10 → 9 of 13 and `purchase_validation` 1 → 2 of 7 differ, as the log says ([out](out/fork_checks_38_v19_v20.out)) |
| P1, 40 runs | my reading equals the builder's three outputs line for line (bar 4 apart, which I did not ask for): $0.7503 + $1.6213 + $1.7337 ([out](out/run_lines_p1.out)) |
| P2, 14 runs | equals the builder's: 84 episodes, 1,401 calls, all answered, $1.6543, dearest episode **$0.0464**, six starved episodes, each with one refusal and one `starved` entry ([out](out/run_lines_p2.out)) |
| Ledger | $26.4053 + $4.1054 + $1.6543 = $32.1650 of $43 |
| Instrument change I3 | the defaults of the replica world and the basket are unchanged: the new variants are opt-in, and the one rewritten line is equivalent without them |
| Records | README row, `agent_v20.json` and the AGENTS.md row agree with the file |

**The two lost smoke goals** (`t-6d9462687c`, `t-b47de9595e`) part from v19 at the light model's first reading of the
request, and no v20 event is in either episode. I agree with the log: variance (MEASURED from its trace output and
from my own event count).

## 3. The changes, read one by one

**A. The code's own checkout runs the buy path's code checks** (`Ending.finish`, `end_repaired`, `end_faults`).
- **What the code does.** For a whole, held cart: the buy path's quantity repair; then three faults (a line sold
  out, a line stating a value the shopper rules out, a price cap or the budget broken). With a fault it tries the
  proven basket first. If that builds nothing it orders as v19 does.
- **It never declines.** A held line over its price cap with no fitting alternative is still bought (the fixture
  shows it). That is the plan's choice, and it keeps v19's outcome in every case A cannot repair, so A cannot make
  an ending worse than v19's by declining (INFERRED from the code; the race replays show no order turned into a
  decline in six races, MEASURED).
- **Without a category key `end_faults` returns nothing,** so on a world whose listings give none A is v19.
- **"Sold out" is the agent's own reading of stock.** Section 4, V4 tests what that reading is worth.

**B. A held line that breaks the budget is reconsidered** (`Ending.proven_basket`).
- Two passes: held candidates first; if that basket is incomplete or over budget, the cheapest proven candidate of
  each item. The held preference stays for every basket that fits.
- `rebuild_cart` is removed (V6).

**C. At the approval step "not done" with no call is not a pass** (`CartGate.gate`).
- After the one nudge, a verdict that still lists unproven steps and gives no call goes to the code's own approval
  question. It asks only while a message and steps remain and honours forbidden messages and hold replies.
- It is conservative: it can only add a question where v19 checked out without one.

**D. The cart verdict carries its producer** (`ask`, `ask_models`, `judged_check`, `check_cart`).
- I walked the judge's sequences: the pre-check not passed with the heavy reply unread gives the light model's
  rights; an empty heavy reply gives the light model's rights; a read heavy reply gives the heavy rights; a cached
  reply gives none. Only `check_cart` calls `judged_check`, and it clears the state before the call.
- Passing the producer through a state is acceptable here: one thread, one caller, cleared before use.
- The log's first correction is right: returning a pair broke two checks that stand in for the function.

**F. The light loop call estimated from the episode's own usage** (`call_guess`, `note_usage`).
- For a light loop call after an earlier one: twice the cache-aware estimate (the last loop call's prompt cost,
  the grown part at the highest prompt rate seen, the highest completion seen), times 1.25, and never more than
  v19's estimate.
- **Its strength:** the prices come from the episode's own usage records. Where the cache does not work at all,
  the last call's prompt cost is the full price, the new estimate is above v19's, and v19's is used. F cannot be
  fooled by a provider that never caches (INFERRED from the code).
- **Its hole:** it assumes that what the last loop call sent is still in the cache. V1.

## 4. Findings

### V1. F's estimate fails after a history cut

**MEASURED, in v20's own paid runs.** Run `KL6-v20-s0`, the basket that starts `t-3254025544+t-3553587b35`:

| Moment | What happened |
|---|---|
| 163.0 s | the loop's prompt passes the 90,000-token cap; `history_cut` rewrites older tool replies (the guess falls from 90,073 to 57,418 tokens) |
| the next loop call | let in at **F's estimate $0.00614** (v19's estimate: $0.00860) |
| its bill | **$0.00726**: 58,406 prompt tokens, of them 3,786 read from the cache and 53,795 written |
| after it | spend went from $0.03898 to $0.0462; the episode ended at $0.04643, under the line |

The call cost **18% more than its estimate.** Of the 410 loop calls of P2 made at F's estimate, it is the only one
([out](out/f_replay_p2.out)).

**The cause.** F prices the prompt as read from the cache. `shorten_older` rewrites messages in the middle of the
conversation, so the provider's cache is void from the first rewritten message on, and nearly the whole prompt is
written again at the write price. The estimate's "grown part" is zero when the conversation shrank.

**The design assumption that does not hold:** "what the last loop call sent is in the cache for this one". It fails
whenever the agent itself rewrites earlier messages.

**F makes its own failure reachable.** No history cut is in any earlier record I replayed: in 6,356 episodes of
v17, v18, v19 and the source the largest loop prompt was 85,229 tokens, because the guard refused the loop before
the cap. F lets the loop run on, and the first cut appears in v20's first 84 episodes (MEASURED).

**What it costs.**
- Here nothing: the episode ended under the line.
- Had the same call been let in with $0.0416 to $0.0427 spent, the episode would have ended above $0.0489, by up
  to $0.0011 (INFERRED from the two figures).
- **The bound.** A cut leaves about 57,000 tokens, and writing them costs about $0.0072, plus the completion.
  F's estimate is never under 2.5 times the last call's prompt cost, about $0.003 for a prompt at the cap. So the
  line can be passed by about $0.0045 at most. The line keeps $0.0067 an episode under the validator's allowance,
  so this cannot by itself reach it (INFERRED from the prices; not measured).
- The AGENTS.md clause ("by no more than that call's own estimate") was not broken here.

**What is wrong in the record.**
- The build log says of P2: "200 light loop calls were made at F's estimate; none cost more than it." Its script,
  `f_bars.py`, reads `K6` and `KP6`. The call is in `KL6`. Over P2's 14 runs the count is **410 calls, 1 above**.
- The plan's paid bar for F, "every loop call's cost at or under its estimate", held in the trial (my replay: 0 of
  1,138 in P1) and does not hold in v20's own runs.

**Outside a history cut F holds** (MEASURED with v20's own code on recorded calls):

| Record | Loop calls with the new estimate | Costing more | Smallest estimate / cost |
|---|---|---|---|
| P2 (v20) | 410 | **1** | 0.85 (the call above); 1.32 without it |
| P1 and v19's six-goal runs | 1,138 | 0 | 2.01 |
| v18's exit judge and my basket runs | 5,397 | 0 | 1.00 |
| my matrix runs of December 13 and 14 | 13,317 | 0 | 1.01 |

- The margin is nil at the tightest: the second loop call of some one-item episodes costs exactly its estimate.
  Those calls cost $0.0005 and stand far from the line.
- Near the line (prompts of 60,000 tokens and more) the estimate is 2.5 times the cost or more (2.49 at the least).
- The builder's own figure (0 of 8,609) agrees.

**The repair** is one condition: after a history cut the next loop call takes v19's estimate. On the recorded call
v19's estimate was $0.00860 against a bill of $0.00726, and the guard would still have let it in. v19's estimate
prices every prompt character at the highest rate seen, which is what a rewritten prompt costs (MEASURED on the one
case; INFERRED in general). It needs a fixture with a cut and the safety bar read over every cell. It is a change
to the agent, so it is the author's and the user's to decide.

### V2. F shows no gain

**Local runs** ([out](out/cells_cost.out); goals from the builder's `cells_summary.out`):

| Cell | Arm | Goals met of 96 | Whole baskets | Starved episodes | Cost an episode | Dearest episode |
|---|---|---|---|---|---|---|
| `K6` | v19 | 54 | 1 | 4 | $0.0245 | $0.0396 |
| | v19 + F (trial) | 58 | 1 | 1 | $0.0232 | $0.0440 |
| | v20 | 51 | 0 | 1 | $0.0235 | $0.0446 |
| `KP6` | v19 | 66 | 1 | 3 | $0.0235 | $0.0402 |
| | v19 + F (trial) | 70 | 1 | 1 | $0.0237 | $0.0441 |
| | v20 | 66 | 1 | 2 | $0.0246 | $0.0445 |
| `KL6` | v19 | 61 | 0 | 3 | $0.0236 | $0.0407 |
| | v20 | 72 | 2 | 3 | $0.0264 | $0.0464 |

- **F does what it was built to do to the guard:** starved episodes fall from 7 to 2 (trial) and 3 (v20) on the
  trial's cells (MEASURED).
- **The trial's effect is not repeated.** On `K6` + `KP6` the trial arm met 128 goals against v19's 120. v20, which
  carries the same F, met **117**, with one whole basket against two (MEASURED).
- **v20's gain is on `KL6`** (72 against 61), the one cell where the number of starved episodes did not change
  (3 and 3). It cannot be put down to F's mechanism (INFERRED).
- Over the three cells v20 met 189 goals of 288 against 181. The arms of one cell differ by up to 11 goals here,
  in both directions, so this is inside the noise of four seeds (INFERRED).
- **The cost:** 4% more an episode over the three cells, and the dearest episodes move from $0.040 to $0.044
  through $0.046, 5% under the line.
- The trial's effect bar E2 passed by 6 loop calls over 7 baskets (111 against 105; on v20, 113 against 105).

**The race** ([the readout](../review-fork2-v18-wesley-2026-12-14/race54-readout.md), section 5 here). v18 gave
the loop $0.0112 more than v17 had. The share of early declines on tasks of three items and more did not move:
23% in race 53, 24% in race 54. By the reading registered before the race, money is not what ends those runs, and
"the next step is then not more money". F is more room for the loop again. On the tasks where `train` stopped
early the whole harvested field passed 23 runs of 874 (MEASURED; the conclusion for F is INFERRED).

**So:** F is not shown to help and not shown to hurt. Without V1 it would be a harmless change with a cost of 4%.

### V3. The replay instrument misreads races 53 and 54

The end-path and decline-path replays know a call only by its role (search, open, cart, cart view, buy, refuse,
ask). The engine holds a table of tool names for races 49 to 52 and learns later names from the shape of calls.

**Two faults** ([`role_survey.py`](scripts/role_survey.py), [out](out/role_survey.out); MEASURED):

1. **The pipeline never learns roles.** `searches.py` and `needs.py` call `calls_of` without `learn_roles`, so for
   a race whose names are not in the table they see almost no role.
   - `search53.pkl` in the builder's folder is 5 bytes. Races 49 to 52 have 0.5 to 1.4 MB.
   - **Search-inferred opening requirements:** 318, 274, 228 and 81 in races 49 to 52, **0 in race 53.**
   - No accepted order is found either, so every section any agent saw counts as an item of the task.
2. **A cart tool that answers with a bare success flag gets no role.** The learner needs an id and a count in the
   reply. Three worlds have such a tool:

   | Race, world | Cart tool | What the engine then does | Final carts read wrong |
   |---|---|---|---|
   | 53, `w-0ce5e4072945` | `hold_to_cart` | knows a cart only from the last cart view | 129 of 849 accepted runs |
   | 54, `w-583a30c71cc5` | `itemAdd` | the same | 182 of 745 |
   | 54, `w-08976aa5bd58` | `set_to_cart` | takes the search tool for the cart view, the compare and page tools for cart edits; a "cart" is a page of search results with prices as quantities | 786 of 786 |

   The last column compares the engine's own cart reader with the carts rebuilt in `replay_roles.py`, at the final
   accepted checkout ([out](out/replay_roles_validate.out)).

**The design assumptions that do not hold:** "every tool name is in the table" (the pipeline) and "a cart tool's
reply names the line it changed" (the learner). Both were true through race 52.

**What it means for the build.**
- **Races 49 to 52 are untouched:** every tool there is read from the table (MEASURED).
- **Race 53 was judged on a damaged instrument:** no opening requirements, 15% of one world's final carts stale,
  the task-items mode fed with sections that are not items. Both arms saw the same damage, and the result was
  "no ending differs".
- **Race 54 cannot be judged with the instrument as built.** Run unchanged, it reports 42 differing endings, 11
  new harms and 19 new rescues ([out](out/judge_race54.out)). **None of the 42 is real:** with the carts read
  correctly one ending differs (V4), and it is not among them. The runs counted as "passed with a sold-out line"
  had removed that line after the store refused it and bought another (I read two of them call by call).

**My own readout script has the same kind of fault** and gave wrong task sizes in one world of race 54. It is
corrected and recorded in the readout.

**The correction, from outside the build's files** ([`replay_roles.py`](scripts/replay_roles.py)): the roles of
eight names, and carts rebuilt from the three tools' arguments. The meaning of the arguments was measured, not
assumed: rebuilt from the edits alone, the carts equal **every** recorded cart view (1,011 of 1,011, 1,358 of
1,358 and 1,075 of 1,075; [out](out/replay_roles_validate.out)). [`replay_fixed.py`](scripts/replay_fixed.py) runs
the builder's unchanged scripts with that correction in memory and learns the roles before any pipeline stage.

**This is the builder's instrument to repair.** Until then no replay of a race from 53 on should judge a change.

### V4. With the instrument corrected, the race result stands, and holds out of sample

The registered bars of the plan (section 3 there), v19 against v20, on the corrected inputs
([race 53](out/judge_race53_fixed.out), [race 54](out/judge_race54_fixed.out); MEASURED):

| Race | Path | v19: harms / rescues / net | v20 | Endings that differ | Registered net bar | Refined rule |
|---|---|---|---|---|---|---|
| 53 | end, cart items | 14 / 222 / +208 | the same | 0 | pass | +208 / +208 |
| 53 | end, task items | 0 / 193 / +193 | the same | 0 | pass | +193 / +193 |
| 53 | decline | 4 / 41 / +37 | the same | | pass | |
| **54** | end, cart items | 15 / 183 / +168 | 15 / 182 / **+167** | **1** | fails by one | +167 / +167 |
| **54** | end, task items | 4 / 139 / +135 | 4 / 138 / **+134** | **1** | fails by one | +134 / +134 |
| **54** | decline | 11 / 21 / +10 | the same | | pass | |

- No order turned into a decline, and the declines are equal, in both races.
- **Race 53:** the levels move with the corrected inputs (the builder's were +194, +119 and +12), and the
  comparison does not: no ending differs.
- **Race 54 is the test the refined rule had not seen.** The rule was fixed on December 15 after the replays of
  races 49 to 53. Race 54's one differing ending is of exactly the kind it names: run `t-17704423d7`, `peanut`,
  second run. The run had seen `p-0d349eb5bc2d` sold out. v19 orders it, and the replay's store, which holds
  prices only, lets it through as a rescue. v20 writes `end_faults: p-0d349eb5bc2d is sold out` and orders a
  proven line instead.

**Over six races** (the builder's 49 to 52, mine corrected 53 and 54): A and B change three counted endings, one
each in races 51, 52 and 54, all three an order of a line the run had seen go out of stock; and eleven neutral
ones in race 51. **A and B are neutral on the record: no gain is shown and no harm.**

**The rule's premise, tested** (MEASURED): the rule says such an order fails at the store.
- In races 51, 52 and 54 I read every checkout call of every harvested agent: 3,432, 3,996 and 2,921 calls.
  **None was made with a line in the cart that the run had seen unavailable** ([out](out/stock_attempts_51_52.out),
  [race 54](out/stock_attempts_54_fixed.out)). So no order of that kind ever passed, and none was ever tried.
- The race's store announces a stock-out by refusing the checkout ("that pick is gone", "none left", "the last of
  those has been bought"). Refused checkout calls: 329, 541 and 229 in races 51 to 53
  ([out](out/refused_checkouts.out)) and 359 in race 54. Stock-outs are the commonest ground in races 51 and 52
  and one of three in race 54; in race 53 the grounds are a changed budget or a raised price.
- **So the premise is not contradicted anywhere and cannot be confirmed on an actual order** (INFERRED: a store that
  has just refused a line for stock refuses it again). I agree with the refined rule, with that limit stated.

**What the replays cannot say.** Their store never refuses a checkout. In a race v19 would be refused and would then
run `rebuild_cart`; v20 goes to the proven basket. Which of the two picks better after a stock-out is not measured
by anything in the record.

### V5. A and C never acted in a paid episode

In P2's 84 episodes (MEASURED, every trace entry counted):

| Change | Its trace entries | Count |
|---|---|---|
| A | `end_counts_fixed`, `end_faults` | **0** |
| B | `proven_order` | 1 |
| C | `gate_code_asks` | **0** |
| D | none by its nature | |
| F | `loop_guess` | 415, in 75 episodes |

78 episodes ended by the model's own checkout or decline, 5 by the code's checkout, 1 by the code's decline. The
code checkout is rare locally, and none of the five carts had a fault A reads. So A, C and D rest on the fixtures
(12 of 12) and on the code reading of section 3. That is thin, and it is what the plan could get: the local store
never sells out and never raises a price.

### V6. The removed `rebuild_cart`

**What changed.** After a refused code checkout v19 rebuilt the cart from ranked fits, unproven listings allowed, and
checked out again. v20 goes to the proven basket, or declines. The `finish` check's case shows it: v19 bought a
basket whose hoodie does not state the asked colour, v20 declines. The source declines there too.

**The log's ground** is that the function never ran in a local run. The local store never refuses a checkout, so
that says nothing about races. The race bodies carry no trace, but they bound the reach
([`after_refusal.py`](scripts/after_refusal.py), [out](out/after_refusal.out), races 53 and 54 with the roles of V3
corrected; MEASURED):

| In races 51 to 54, of 720 runs each | `train` (had the function) | `sasu_v8` (never had it) |
|---|---|---|
| runs with a refused checkout | 70 | 64 |
| a refused checkout followed by cart edits only, then a checkout (what the function's run would look like) | **10**; accepted 6 | **8**; accepted 6 |
| runs whose last checkout was refused | 6, none passed | 2, none passed |

The pattern is as common in the source, which has no such function. So the model's own repair explains it, and
the function's reach in a race was at most 1.4% of runs and probably much less (INFERRED). I agree with the
removal: it takes out the last place where an unproven listing could be bought by code.

**Refused checkouts themselves are common** (10% of `train`'s race runs), and neither the local store nor the
replays model them. That is a gap in the instruments, not a fault of v20.

### Small points in the records

- The gate table of the log says 369 compared; the report says 370 (the count at the freeze).
- `f_bars.py` reads two cells whatever folders exist. Read over all of P2 it would have found V1.
- The log calls the two lost race rescues "traced". They are, and correctly; the trace is the refined rule's own
  ground and V4 confirms it.

## 5. Race 54, read as registered for v18

The full record is [race54-readout.md](../review-fork2-v18-wesley-2026-12-14/race54-readout.md)
([out](out/race_readout_53_54.out)). In short (MEASURED, on the 23 harvested agents):

| Measure | Race 53 (v17) | Race 54 (v18) |
|---|---|---|
| Passes of 180 | 25; `sasu_v8` 34 | **36**; `sasu_v8` 34; the best five 41 to 42 |
| D1. Runs the validator ended | none | **none**; XING 49, Turnstone44 44, KING1 39, peanut 39 for budget |
| D2. Early declines on tasks of three items and more | 27 of 116 (23%); `sasu_v8` 2% | **29 of 122 (24%)**; `sasu_v8` 7% |
| D4. Passes on those tasks | 7; `sasu_v8` 12 | 12; `sasu_v8` 10 |

- **D1 is clean:** the line at $0.0489 ended no run of ours at the validator.
- **D2 did not move.** The inference behind the raised line is dropped, as registered.
- By world `train` passed 10, 8 and 18 runs of 60. The middle figure (the world whose store sells out and whose
  cart tool answers with a flag) is under the field's 18%, by a margin inside the noise of 60 runs.

## 6. For the decision

**What v20 is worth, from the record.**
- **Closed defects:** four end-path defects that Kevin's analysis found, shown closed on fixtures.
- **Score:** nothing measured says v20 will score above v18. A and B are neutral on six races. C and D have no
  trace. F has no gain to show, locally or by the race's reading.
- **Risk:** small. No order becomes a decline. V1 is bounded near $0.0015 over the line, under the validator's cap.

**My recommendation.**
1. **Repair V1 before any build that carries F is submitted:** one condition, a fixture with a history cut, and
   the safety bar read over every cell. The stage file without F (`3e619985…`, 789,300 bytes: A, B, C and D) exists
   in the build's record; it was not gated and not run paid, so it is no shortcut.
2. **Submit v20 only for what it is:** v18 with defects closed. A submission has to pass qualifying again, and the
   record offers no score to win by it. That is the user's and the author's call.
3. **Repair the replay instrument (V3) before the next plan leans on a race from 53 on.** The correction in this
   folder shows one way; the instrument is the builder's.
4. **The next gain is not in the loop's money.** Race 54 says so twice: D2 did not move, and the tasks where we
   stop early are passed by 2.6% of the field's runs. What ends those runs (time, or our own decline rules) is not
   yet known and is the registered next probe.

## 7. Limits of this review

- **No paid run.** Everything about v20's behaviour with models comes from the builder's 54 run folders.
- **The replays judge the end path with no model and with a store that never refuses.** They show that A and B do
  not change endings; they cannot show what A and B are worth after a refused checkout.
- **Race 54 is a part of its field** (23 agents). The corrected roles and carts are mine, validated against the cart
  views; the builder has not seen them.
- **My replay of F's estimate** matches the trace's own `loop_guess` entries in every episode that has them (97 of
  104 exactly, the rest equal in the figures shown). For v19's estimate it shows 24 calls in 33,000 that cost
  slightly more than estimated (ratios 0.88 to 0.99); they may come from the order in which I replay calls, so I
  state them as a limit and not as a finding.
- **Variance.** Four seeds a cell. Differences of ten goals in 96 are not findings.
- **The removed function's reach** is bounded from the outside of a run; no race body can show the function itself.

## 8. Scripts and outputs

All in this folder; nothing is written by any of them outside it and my work folders under
`/work/_tensor/oro/local-runs/wesley-2026-12-13/`.

| Script | What it does | Outputs |
|---|---|---|
| [`f_replay.py`](scripts/f_replay.py) | v20's own estimate on recorded loop calls | `out/f_replay_*.out` |
| [`role_survey.py`](scripts/role_survey.py) | the role the engine gives each tool, per world | `out/role_survey.out` |
| [`replay_roles.py`](scripts/replay_roles.py) | roles and carts for races 53 and 54; `--validate` | `out/replay_roles_validate.out` |
| [`replay_fixed.py`](scripts/replay_fixed.py) | runs the builder's pipeline and replays, unchanged, with that correction | `out/replay53fixed/`, `out/replay54fixed/` |
| [`judge_race.py`](scripts/judge_race.py) | the registered bars and both rules on one race, each differing run traced | `out/judge_race54.out` (instrument as built), `out/judge_race5?_fixed.out` |
| [`stock_orders.py`](scripts/stock_orders.py) | orders and checkout calls with a line seen unavailable | `out/stock_*.out` |
| [`refused_checkouts.py`](scripts/refused_checkouts.py), [`after_refusal.py`](scripts/after_refusal.py) | refused checkouts in race bodies and what followed | `out/refused_checkouts.out`, `out/after_refusal.out` |
| [`race_readout.py`](scripts/race_readout.py) | D1 to D5 with carts read correctly | `out/race_readout_53_54.out` |

Also: `out/run_lines_p1.out`, `out/run_lines_p2.out`, `out/run_lines_v19k6.out` (my `run_lines.py` of the v19
review), `out/cells_cost.out`, `out/fixtures_v19_v20.out`, `out/fork_checks_38_v19_v20.out`,
`out/static_checks.out`, `out/team_overlap_fork3.out`, `out/replay54/` (the builder's replays on race 54 with the
instrument as built), `out/race54_by_size.out` (my first, wrong readout, kept as run).
