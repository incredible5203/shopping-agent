# fork_2 v20 preparation: instruments first, then E, F and G judged before the plan

December 15, 2026, Anthony's builder session. The user asked (translated): "Shouldn't the instruments be updated
before v20 starts? Shouldn't E, F and G be analysed or trial-judged first, to see whether they can go in
together?" Then the instruction: "Start with the free items, and revise the v20 plan." This folder holds the free
items. **No paid call was made.**

## Instruments

| | What | Where | State |
|---|---|---|---|
| I1 | **One suite runner** for every offline check: the 46 of `full_suite.sh`, v19's `starved_loop` and `review_unread`, the v19 builder's `selfcheck_v19`, and the new `end_path_cases` | [`suite_all.sh`](suite_all.sh) | **Done.** On v19 it writes 50 outputs (`/work/_tensor/oro/local-runs/anthony-2026-12-15/suite-all/`). They are the base a v20 build is compared with by `suite_compare.sh` |
| I1 | **Codex's probe as a check,** with the v20 plan's outcomes, judged from both cart states | [`../../checks/end_path_cases.py`](../../checks/end_path_cases.py) | **Done.** v19 passes 7 of 12: A's quantity, B's joint budget, C's approval (both cart states) and D's empty verdict show as BAD. v18 passes 6 |
| I2 | **The race replays for any arm** (`finish_replay.py`, `decline_replay.py` of the v17 build take `NAME=PATH`); inputs for races 49-53 rebuilt with `run_pipeline.sh` | `/work/_tensor/oro/local-runs/anthony-2026-12-15/replay49` … `replay53` | **Done.** Race 53, which the engine had never read, is checked by [`roles_check.py`](roles_check.py) ([out](out/roles_race53.out)): every role the replay needs is learned, and 3,565 of 3,565 finishing calls read. Race 54 waits for a harvest |
| I3 | **The repaired basket cells** (Wesley's v18 review, F2 and F4), as opt-in variants of the replica: `list_names`, `pacing_half`, `no_pacing`, `not_followed`, `tied_budgets`, `ask_rule` | `tests/r20_replica_world.py`, `forks/fork_1/replica_basket.py`; cells `KLn` and `KPn` in [`run_cell_v20.sh`](run_cell_v20.sh) | **Done, offline.** [`i3/variants_check.py`](i3/variants_check.py) passes 6 of 6. [`i3/default_digest.py`](i3/default_digest.py) gives the same nine digests before and after the change, so every existing cell, check and run behaves as it did. **The baselines on the new cells are paid,** and not run |
| I4 | **Wesley's corrected bar 8** (his v19 review, R1), copied unchanged (`ca07f245…`) | [`run_lines.py`](run_lines.py) | **Done** |

**The shared replica.** fork_3 (Kevin's session) uses the same files. The variants are opt-in, and the digests show
the defaults unchanged.

**I3 corrected (December 15), on the fork_3 session's check** ([request](../../../../notes/fork-diagnostics-2026-12-15/replica-i3-fix-request-fork2-v20.md),
[reply](../../../../notes/fork-diagnostics-2026-12-15/replica-i3-fix-reply-fork2-v20.md)):
- **F1, confirmed:** `ask_rule`'s `heard` missed reveals of kind `recorded`.
  - **The fix:** a reply that is one of the point's reveal texts counts as heard.
  - **P1 recomputed:** heard 28 of 42 asked points, not 10. Goals, whole baskets and categories are unchanged.
- **F3, adopted:** `not_followed` uses the same strict reveal-text test instead of `_is_reveal`, which also accepts a
  reply that merely names the field. In P1 and P2 no reply's kind changes.
- **F2, decided:** `not_followed` stays at 100%. Its description now calls it an upper bound of the race's 89%.
  Drawing at 0.89 would change the cells and need P1's and P2's baselines paid again.
- **Checks after the fix:**
  - the nine default digests are unchanged;
  - the fork_3 session's 306 default-cell episodes replay identically;
  - `variants_check.py` passes 7 of 7, with a new case for a recorded reveal.

## E, F and G

| | Question | What was done (free) | Result |
|---|---|---|---|
| **E** | Does a positive contradiction at the code checkout help on races, now that only V1c's form counts and the replacement is a proven basket? | A trial arm and its bars, pre-registered before any replay ([e-trial/README.md](e-trial/README.md), `80cdf1c90`); the end-path replay in both modes and the decline-path replay on races 49-53 | **Fails.** Race 50: harms 25 → 45 (an accepted listing misread by `ruled_out`); races 49, 51-53: +1 to +3 rescues; end path over five races +622 against v19's +630 |
| **F** | How far off is the guard's estimate of the loop's call, and would a cache-aware estimate keep the guarantee? | [`f-analysis/loop_estimate.py`](f-analysis/loop_estimate.py) on 94 run folders: 1,568 episodes and 8,609 judged loop calls ([out](f-analysis/loop_estimate.out)) | The guard's estimate is 4.1 times the call's cost at the median, 7.7 at p90. A cache-aware estimate is 1.34 at the median, but 22% of calls cost more than it. **Twice the cache-aware estimate covers 8,609 of 8,609 recorded calls,** and at the four starved moments it lets at least one or two more loop calls through. Whether to use it is the user's decision; whether those calls complete baskets is a paid trial |
| **G** | Can question allocation on baskets be judged? | [g-analysis.md](g-analysis.md) | **Not on the current K cells,** which favour single questions by construction. It can be judged on the repaired cells `KLn` and `KPn`, after their baselines (paid) |
