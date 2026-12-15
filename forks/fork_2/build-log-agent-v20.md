# fork_2 `agent_v20.py`: build log

Kept by Anthony's builder session. **The plan** is [update-plan-agent-v20-2026-12-15.md](update-plan-agent-v20-2026-12-15.md),
approved by the user, with its free preparation and P1 in [analysis/v20-prep/](analysis/v20-prep/README.md).

**Status (December 15, after the reviews): v20 is not to be submitted.** Kevin's Codex review (`14ee5f0a4`) found
offline witnesses of a partial order, an order above a known total cap, an order after a recorded refusal and two lost
proven orders. All of them reproduce. See the builder's [assessment](../../notes/review-fork2-v20-wesley-2026-12-15/assessment-anthony.md). The corrections it proposed were approved by
the user (translated: "I approve the record corrections") and are marked "corrected after the reviews" below.

**The instructions** (December 15, translated):
- "I approve the revised plan. F is introduced if it passes its trial. Paid runs are allowed."
- "This session takes the v20 build as well, and carries it out."
- **Recorded in AGENTS.md** ("Roles") in `2446c6271`.

**The starting point.** v19's bytes (`agent_v19.py`, `23d81f9c…`, 789,004 bytes). `agent.py` and `dist/agent.py`
were v19's, no v20 path existed, and nothing of fork_2 was uncommitted.

**What v20 changes, and why** (plan sections 1-2; the root causes are stated there):

| | Root cause | Change |
|---|---|---|
| **A** | The code's own checkout (`end_episode` → `finish`) ordered the cart it held. The buy path's code checks live in `buy_holds`, which answers only the model's checkout call | the code checkout runs the buy path's quantity repair, then a fault test (sold out, a ruled-out value, price and budget), and with a fault left tries the proven basket first; it never declines |
| **B** | `proven_basket` took held candidates first and gave up when that basket broke the budget | a second try with the cheapest proven candidate of each item; the fork-only `rebuild_cart` (unproven fills after a refused checkout, never run in the record) is removed, so a refused checkout now reaches the proven basket |
| **C** | `gate` read "no call" as "nothing left to do", even when the same verdict listed steps not done | after its one nudge, such a verdict goes to `code_gate`, the code's own approval question |
| **D** | `check_cart` inferred the verdict's producer from `model_rows`; an empty object from the heavy judge kept the light verdict and gave it heavy rights | `judged_check` returns the verdict with its producer; the row filter goes |
| **F** | the guard priced every loop call at the highest prompt rate seen, about four times its cost, so a basket starved with a fifth of its line unspent | the light model's loop call is estimated from the episode's own usage, at most v19's estimate; passed its pre-registered trial in P1 |

**Corrected after the reviews (A and B).**
- **A deviates from the approved plan, and this log did not say so.** The plan (section 2, A, step 2) names
  `line_faults(False)`, the buy path's test. The build wrote `Ending.end_faults`, which keeps only its sold-out,
  forbidden-value and price tests and drops the missing, duplicate, quantity, label and ownership tests. It caused no
  regression (Codex's three wrong carts are bought by v19 too), but A covers less than was approved.
- **A can make an ending worse by ordering.** `finish` decides to buy before `end_repaired`, so a failed replacement
  can leave a partial cart that is then ordered, and the quantity repair can raise a line above a known total cap
  (Codex P1, `14ee5f0a4`).
- **B's ground for removing `rebuild_cart` was incomplete.** "Never run in the record" says nothing about races: its
  race reach is at most 10 of 720 runs, and the source shows the same pattern in 8 (Wesley V6, `2a3d8c432`). And the
  proven basket does not recover everything the rebuild did: v20 declines two fully proven orders that v19 made
  (Codex P1).

**Not in v20** (plan section 4):
- E failed its trial;
- G waits for its own trials on the repaired cells;
- H (`process_requirement_missed`) needs an analysis first.

## The judge's scripts, committed before the build (`eb1da900b`)

- [`cross_replay_v20.py`](analysis/v20-build/cross_replay_v20.py): v19's smoke on v20's bytes.
- [`run_replays.sh`](analysis/v20-build/run_replays.sh) and [`judge_replays.py`](analysis/v20-build/judge_replays.py):
  the race replays and their bars.
- The fixtures and the suite runner were committed with the preparation: `checks/end_path_cases.py` and
  `analysis/v20-prep/suite_all.sh`.

## The build

**The method.** Four scripts apply the changes in the plan's order, each to the previous stage's bytes.
[`stage.py`](analysis/v20-build/stage.py) holds their shared steps:
- each checks its input's SHA-256;
- each edits only inside the units it names;
- each compares its output with its input by syntax tree, and the units changed, added and removed must be the ones
  the script declares;
- each writes its stage's record ([`out/stages.txt`](analysis/v20-build/out/stages.txt)). The stage files are in
  `/work/_tensor/oro/local-runs/anthony-2026-12-15/v20-stages/`.

| Stage | Script | Units changed / added / removed | Bytes, SHA-256 |
|---|---|---|---|
| A + B | [`make_ab.py`](analysis/v20-build/make_ab.py) | `Ending.finish`, `Ending.proven_basket` / `Ending.end_repaired`, `Ending.end_faults` / `Ending.rebuild_cart` | 788,851, `fa881ee2…` |
| C | [`make_c.py`](analysis/v20-build/make_c.py) | `CartGate.gate` | 789,197, `6628adf8…` |
| D | [`make_d.py`](analysis/v20-build/make_d.py) | `Runtime.start_counts`, `Runtime.ask`, `Runtime.ask_models`, `CartCheck.judged_check`, `CartCheck.check_cart` | 789,300, `3e619985…` |
| F | [`make_f.py`](analysis/v20-build/make_f.py) | `Runtime.start_counts`, `Runtime.note_usage`, `Runtime.call_guess` | **790,448, `5bd97c54a80a862161c51296d7e0b44e52c813ed8b14dcf699e03772a1986b37`** |

**Against v19 the result:**
- changes 10 units, adds 2 and removes 1;
- changes no prompt, constant, model or top-level statement;
- is 790,448 bytes, under the 900,000-byte limit.

**Three corrections made during the build,** each found by the build's own checks before any record was committed:

1. **D's first form returned a pair** from `judged_check`. Two checks stand in for that function with one that
   returns the verdict alone (`check_overrule`, `overrule_strict`). They fell from 5/5 and 20/20 to 0/0 with
   `ValueError`.
   - **The cause:** the changed return, not the agent's logic.
   - **The fix:** `judged_check` keeps its return and leaves the producer in a state, `judged_by`, which `check_cart`
     clears before the call.
   - **The result:** both checks give v19's output again.
2. **A's first form called `fix_counts` with nothing to fix,** which writes an empty `count_fix` trace entry. It now
   calls it only when `count_fixes` finds a line to mend. Behaviour is the same; the trace is v19's.
3. **F's trace key named the version.** The trial arm's `loop_guess` entry named v19's estimate `'v19'`. The gate's
   team-identity check rejected it ("string 'v19' matches 'version_tag'"), because a version tag may not appear in
   the submitted source. The trial arm had never been gated. The key is now `full`; nothing else differs from the
   trial arm, and `Runtime.note_usage` is identical to it node for node.

**The fixtures on the result:**
- `checks/end_path_cases.py`: **12 of 12** (v19 7 of 12).
  - The short cart orders two units.
  - The dearer held cardigan gives way to the cheaper one and the hoodie.
  - The approval is asked before the checkout in both cart states.
  - An empty heavy verdict gets no heavy rights.
- `starved_loop`, `review_unread` and `selfcheck_v19`: 6 of 6, 8 of 8 and 11 of 11, as v19.
- F's fixture: as the trial arm.

**The cross-replay of v19's smoke** ([out](analysis/v20-build/out/cross_replay.out), on the final bytes):
- v19 replays all 36 episodes of run80 and run81 exactly;
- **all 36 are equal under v20.** No decision in those recordings changes.

## The offline gates (on the final bytes `5bd97c54…`)

| Gate | Result |
|---|---|
| Build gate ([`dist/gate-v20.json`](dist/gate-v20.json)) | **ok: true.** 790,448 bytes; no security fault, identity finding, explanatory text or team identity; 56 accepted collisions (`free`, `single`); 369 compared at the build (370 in the report as the freeze run rewrote it; corrected after the reviews); against `sasu_v8` structural Jaccard 0.806657, prompt 0.892027, 982 identical functions; worst unpublished 0.077178 / 0.360532 |
| Binding check 2 ([out](analysis/v20-build/out/team_overlap_public.out)) | **PASS.** fork_3's `agent_v0.py`, `dist/agent.py` and its v4 build share 85 functions and 82 paragraphs, none outside public agents |
| Originality against the source ([out](analysis/v20-build/out/source_similarity.out)) | **161 substantive reachable changes (v19 157), none unreached**; 2 unreachable functions, the source's 2 |
| The whole suite, 50 outputs, against v19 ([out](analysis/v20-build/out/suite_v19_v20.txt)) | **47 identical; 3 differ, all end-path decisions** (listed below). The stages A+B, C and D give the same three differences ([`suite_v19_v20ab.txt`](analysis/v20-build/out/suite_v19_v20ab.txt), `…_v20c`, `…_v20d`) |

| Check that differs | v19 → v20 | What changed |
|---|---|---|
| `end_path_cases` | 7 of 12 → **12 of 12** | the plan's fixtures (A, B, C, D) |
| `purchase_validation` | 1 of 7 → 2 of 7 | "2 units held where 1 is asked: mended to 1 and bought" now passes: A's quantity repair |
| `finish` | 10 of 13 → 9 of 13 | "last checkout refused over budget: a cheaper fitting basket exists" now ends declined. The basket v19 bought came from `rebuild_cart`, and its hoodie does not state the asked colour, so it is an unproven listing. The case tests the fork-only unproven rebuild that B removes. It **changes role**, as the three P-A cases of `finish` did under v17's DF. The source declines here too |

## The race replays (plan section 3, items 5 and 6): one bar fails, traced

**Corrected after the reviews: race 53 was judged on a damaged pipeline.** `searches.py` and `needs.py` never learn
tool roles, so race 53's `search53.pkl` is 5 bytes and the race has no search-inferred requirement (Wesley V3); and
race 53's `checkoutNow` answers `is_accepted`, which is not among the engine's success keys (Codex). Wesley's replay
with roles and carts corrected from outside also finds no differing ending on race 53. Races 49-52 are untouched.

[`run_replays.sh`](analysis/v20-build/run_replays.sh), [`judge_replays.py`](analysis/v20-build/judge_replays.py)
([out](analysis/v20-build/out/judge_replays.out)).
- **The decline path** equals v19's in every race.
- **The end path** keeps every harm count and every decline count as v19's.
- **No order turned into a decline**, in any race, mode or step count.
- **But races 51 and 52 each lose one rescue,** in both modes and at both step counts (51: 160 → 159; 52: 127 →
  126). **So the bar "net at least v19's in every race" fails as worded.**

**The trace** ([`stock_flips.py`](analysis/v20-build/stock_flips.py),
[`trace_end_runs.py`](analysis/v20-build/trace_end_runs.py); [out](analysis/v20-build/out/replay_bar_trace.out)):

| Race, run | The held line | What the run's own observations showed | v20 (A) | Why the replay counts a lost rescue |
|---|---|---|---|---|
| 51, `t-ab6b4f744f` Heron 0 | `p-62f8634cad73` | its record's `in_stock` turned from true to false during the run | `end_faults`: "is sold out" → the proven basket (`p-fbc271792c37`) | v19 orders the sold-out line. The replay's store has no stock (it holds prices only), so the order "succeeds", and the line is accepted because other runs bought it before it ran out |
| 52, `t-c5cf522d5b` ghost-v2 0 | `p-1c9372cf7be6` | its record's `orderable` turned from true to false during the run | the same → `p-9061a9e426cb` | the same |

**The reading.**
- **A did what it is for:** it did not order a line the run had seen go out of stock or become unorderable.
- **What v19 does there.** In a race, the store would refuse v19's checkout of that line or fail the order.
- **What the bar met.** A limit of the instrument: the replay's store does not model stock, so v19's order of an
  out-of-stock line counts as a rescue.
- **Every other ending that differs is neutral.** Those are 11 runs in race 51: nine on `t-ce5a839272`, one on
  `t-0b7b9d5f91` and one on `t-7607b7ee0e`. An unaccepted line becomes another unaccepted line. The one traced
  (`t-ce5a839272` train 1) shows the same `in_stock` flip.

**This is a stop.** The bar is not changed and not read differently here.
- **The proposal for the user:** a v19 ending that orders a line which the run's own observations showed out of stock
  or unorderable is counted as neither a rescue nor a harm, because the replay's store cannot tell.
- **Under it,** both races' nets equal v19's, and every replay bar passes.
- **Until the user decides,** v20 is built and not frozen, and P2 waits.

### The correction: approved, applied, and found incomplete

**The user's decision** (translated): "I approve the replay correction; go on to P2."

**The approved rule, applied as worded** ([`judge_replays_corrected.py`](analysis/v20-build/judge_replays_corrected.py)
`--rule approved`, [out](analysis/v20-build/out/judge_replays_corrected_approved.out)): **races 50 and 51 still fail
by one.**
- Among the runs whose ending differs, two of v19's endings are **harms** that also order a line the run had seen go
  out of stock:
  - race 50, `t-49b5b0880c` paper 0;
  - race 51, `t-0b7b9d5f91` `sasu_v8` 1.
- The rule drops them as "neither", which raises v19's net while v20's real harm on the same run stays.
- **This session's proposal checked only the lost rescues, so its "every replay bar passes" was wrong.**

**A refined rule, for the user's decision** (`--rule refined`,
[out](analysis/v20-build/out/judge_replays_corrected_refined.out)).
- **The rule.** An order of a line that the run saw go out of stock or become unorderable fails at the store. So it
  cannot rescue a failing run, but it still harms a passing run, because that run would no longer pass.
- **Under it,** every end-path net bar passes in races 49-53, in both modes and at both step counts.
- **Unchanged by either rule:** the other replay bars (no order turned into a decline, declines not above v19's, the
  decline path).

**The freeze waits for that decision.** P2 runs meanwhile, as instructed. It measures the bytes, not this
instrument.

## P2: the paid runs on v20's bytes

**The word.** "I approve the replay correction; go on to P2."

**The key and the account.**
- **The key** is the one the user registered.
- **The headroom before the runs** (08:10 UTC): $150.82 left on the account.
- **Another user of the key.** Its use had risen by about $7.56 more than P1 accounts for. Another session appears
  to use the same key.

**The runs.** 14 runs, from build `346764665`, artifact `5bd97c54…`, 08:10-08:30 UTC. Every run exited 0.
**The cost was $1.6543**, and the ledger D-F2-1 now stands at $32.1650 of $43. The cell runs are in
`/work/_tensor/oro/local-runs/anthony-2026-12-15/p2/`.

| Run | What | Cost | Result |
|---|---|---|---|
| run82-f2v20-subject-replica | the 30 replica tasks (`replica_eval.py … --limit-usd 0.60 --workers 1 --per-episode-calls 120 --store-variants subject_shopper`) | $0.3751 | **28/30** (v19 27/30) |
| run83-f2v20-basket4-subject | six four-goal baskets (`fork_eval.py … --limit-usd 0.22 … --replica-basket 4 --replica-variants subject_shopper`) | $0.0868 | **18/24 goals** (v19 18/24), 2/6 whole |
| `K6`, `KL6`, `KP6` × seeds 0-3 | `run_cell_v20.sh`, limit $0.30 a run | $1.1924 | below |

**The bars** ([`run_lines.py`](analysis/v20-prep/run_lines.py) with bar 8 as Wesley corrected it;
[out](analysis/v20-build/p2/run_lines.out)): **all eight pass.**
- 84 episodes and 1,401 calls, all answered; no episode above $0.0489.
- Six episodes starved, each with one refusal and one `starved` entry.

**F on v20's bytes** ([`f_bars.py`](analysis/v20-prep/f-trial/f_bars.py), [out](analysis/v20-build/p2/f_bars.out);
[`f_mechanism.py`](analysis/v20-prep/f-trial/f_mechanism.py), [out](analysis/v20-build/p2/f_mechanism.out)):
- **Corrected after the reviews:** 410 light loop calls over P2's three cells were made at F's estimate, and **1 cost
  more than it** (`KL6-v20-s0`, the first loop call after a history cut: estimate $0.00614, bill $0.00726). The figure
  first written here, "200 calls, none above", came from `f_bars.py`, which reads `K6` and `KP6` only. **The plan's
  paid bar for F (every loop call at or under its estimate) does not hold in v20's own runs.**
- F let through 25 loop calls that v19 would have refused, in 11 episodes.
- Starved episodes on `K6` + `KP6`: 3, against v19's 7.

**The smoke against v19's (run80, run81)** ([out](analysis/v20-build/p2/smoke_compare.out)):
- **Gained:** `t-3254025544`, `t-e622afe641`, and basket 1's `t-108fbf1075`.
- **Lost:** `t-6d9462687c` and basket 6's `t-b47de9595e`, both traced
  ([`smoke_losses.py`](analysis/v20-build/p2/smoke_losses.py), [out](analysis/v20-build/p2/smoke_losses.out)).
  - No v20 change acted in either episode: no A, B or C event, no `starved` entry, and no loop call F let through.
  - Both part from v19 at the light model's first reading of the request (`brief`, `item_budgets`).
  - **This is variance.**

**The cells against v19's and the source's baselines** (reported, not judged;
[out](analysis/v20-build/p2/cells_summary.out)):

| Cell | v20: goals / whole / declined | v19 | `ctl` (the source) |
|---|---|---|---|
| `K6` | 51 of 96 / 0 / 3 | 54 / 1 / 2 | (not run) |
| `KL6` (lists answered) | **72** of 96 / **2** / **0** | 61 / 0 / 2 | 49 / 0 / 3 |
| `KP6` (a pair refused half the time) | 66 of 96 / 1 / 0 | 66 / 1 / 0 | 50 / 0 / 3 |

**The reading.** Two runs of the same bytes on sixteen baskets differ by about five goals, so these are not a
measured gain. The direction is the one the end-path changes aim at: on `KL6`, two baskets are whole against none,
and no basket is declined, against two.

### The refined rule: approved

**The user's decision** (translated, after asking for this session's recommendation): "I approve the refined rule.
Freeze v20."
- **The rule, recorded as a departure decided after the data.** In the race replays, an order of a line that the
  run's own observations showed out of stock or unorderable fails at the store. It cannot rescue a failing run, and
  it still harms a passing run.
- **The traced runs** are in [out/replay_bar_trace.out](analysis/v20-build/out/replay_bar_trace.out).
- **The reading under it** ([out](analysis/v20-build/out/judge_replays_corrected_refined.out)): every end-path net
  bar passes in races 49-53, in both modes and at both step counts. The other replay bars passed as registered.
- **For the reviews:** check this departure in particular. A stricter form is possible: the replay's store could
  refuse such orders itself, and the endings could be judged again.

## Frozen

The bytes are frozen as `agent_v20.py` ([record](agent_v20.json); [out](analysis/v20-build/out/freeze.out), exit 0):
- **Label:** "U21 (v20: v19 with the v20 plan's A+B, C, D and F: the code checkout runs the buy path's checks and
  reconsiders a held line that breaks a feasible budget; an approval verdict 'not done' with no call goes to the
  code's own question; the cart verdict carries its producer; the light loop call estimated from the episode's
  usage)".
- **Build commit:** `924f5e095`, as the record gives it (HEAD at the freeze). The source bytes are unchanged since
  `346764665`, the build P2 measured.
- **Size:** 790,448 bytes.
- **SHA-256:** `5bd97c54a80a862161c51296d7e0b44e52c813ed8b14dcf699e03772a1986b37`. `agent_v20.py`, `agent.py` and
  `dist/agent.py` are equal.
- **Gate report:** `dist/gate-v20.json`, rewritten by the freeze run, which passed again (`ok: true`, every list
  empty, 370 compared).

**Not reviewed.** The reviews should check above all:
1. the refined replay rule, a departure decided after the data;
2. D's form (`judged_by` beside an unchanged `judged_check`);
3. A's choice never to decline;
4. `finish`'s unproven-rebuild case, which changes role.

**Submission.** It is not part of this build. v18 is the submitted version. The decision is Kevin's as the fork's
author, and the user's. **After the reviews: v20 is not to be submitted** (see the status at the top).

### Correction to P2's hearing figures (December 15, after freezing)

- **The fork_3 session found** that the repaired cells' `heard` count missed reveals drawn from the recorded replies
  (F1 of its [request](../../notes/fork-diagnostics-2026-12-15/replica-i3-fix-request-fork2-v20.md)).
- **The replica is fixed;** the frozen agent is not touched.
- **P2's `KL6` and `KP6` worlds, replayed through the fixed replica**
  ([out](analysis/v20-prep/i3/hearing_recount_p2.out)):
  - v20's `KL6`: 6 points asked, **6 heard** (saved: 1);
  - `KP6`: 1 asked, 0 heard (as saved).
- **Unchanged:** goals, whole baskets and every part's category, so P2's results above stand.
- **Not affected:** [cells_summary.out](analysis/v20-build/p2/cells_summary.out) keeps the saved figures. The table
  above quotes no hearing figure.
