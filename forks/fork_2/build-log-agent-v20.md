# fork_2 `agent_v20.py`: build log

Kept by Anthony's builder session. **The plan** is [update-plan-agent-v20-2026-12-15.md](update-plan-agent-v20-2026-12-15.md),
approved by the user, with its free preparation and P1 in [analysis/v20-prep/](analysis/v20-prep/README.md).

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
| Build gate ([`dist/gate-v20.json`](dist/gate-v20.json)) | **ok: true.** 790,448 bytes; no security fault, identity finding, explanatory text or team identity; 56 accepted collisions (`free`, `single`); 369 compared; against `sasu_v8` structural Jaccard 0.806657, prompt 0.892027, 982 identical functions; worst unpublished 0.077178 / 0.360532 |
| Binding check 2 ([out](analysis/v20-build/out/team_overlap_public.out)) | **PASS.** fork_3's `agent_v0.py`, `dist/agent.py` and its v4 build share 85 functions and 82 paragraphs, none outside public agents |
| Originality against the source ([out](analysis/v20-build/out/source_similarity.out)) | **161 substantive reachable changes (v19 157), none unreached**; 2 unreachable functions, the source's 2 |
| The whole suite, 50 outputs, against v19 ([out](analysis/v20-build/out/suite_v19_v20.txt)) | **47 identical; 3 differ, all end-path decisions** (listed below). The stages A+B, C and D give the same three differences ([`suite_v19_v20ab.txt`](analysis/v20-build/out/suite_v19_v20ab.txt), `…_v20c`, `…_v20d`) |

| Check that differs | v19 → v20 | What changed |
|---|---|---|
| `end_path_cases` | 7 of 12 → **12 of 12** | the plan's fixtures (A, B, C, D) |
| `purchase_validation` | 1 of 7 → 2 of 7 | "2 units held where 1 is asked: mended to 1 and bought" now passes: A's quantity repair |
| `finish` | 10 of 13 → 9 of 13 | "last checkout refused over budget: a cheaper fitting basket exists" now ends declined. The basket v19 bought came from `rebuild_cart`, and its hoodie does not state the asked colour, so it is an unproven listing. The case tests the fork-only unproven rebuild that B removes. It **changes role**, as the three P-A cases of `finish` did under v17's DF. The source declines here too |

## The race replays (plan section 3, items 5 and 6): one bar fails, traced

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
