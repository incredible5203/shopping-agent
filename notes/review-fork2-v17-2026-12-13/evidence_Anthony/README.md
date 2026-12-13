# Evidence for Anthony's fork_2 v17 review

Offline only; no paid call. Run from the repository root with `python3 -I -B`.

| File | What it is |
|---|---|
| `scripts/decline_baselines.py` | Per agent, races 50-52: declines (passed and failed), `no_final_order` runs, the decline-fill signature (empty → filled → empty cart in the 3 steps before a refusal-role finishing call), and purchases on decline-correct tasks. It uses the race-53 judge's loader and `derive_finish` |
| `scripts/sold_out_paths.py` | A fixture: a sold-out-on-add reply on `cart_basket` (D2) and `run_cart` (source-identical), v16 and v17 |
| `out/decline_baselines.out` | Its output on races 50, 51 (`raw`) and 52 (`raw2`) |
| `out/sold_out_paths.out` | Its output |
| `out/ast_scope_v16_v17.out` | The AST comparison of every module-level function and class method, v16 against v17 |
| `out/decline_replay51_rows.out` | Every harm and rescue row of the race-51 decline replay, v16 and v17, grouped by task and outcome |
| `out/suite-v16/`, `out/suite-v17/`, `out/suite-v1{6,7}.log` | The builder's `full_suite.sh` re-run on `agent_v16.py` and `agent_v17.py` (44 of 46 identical) |

**The race-51 replay.**
- **Its inputs** were rebuilt outside the repository with `forks/fork_2/analysis/e2-judge/replay/run_pipeline.sh 51
  /work/_tensor/oro/harvest/race51-2026-12-12/raw WORK`.
- **The replay** is `forks/fork_2/analysis/v17-build/decline_replay.py 51 v16|v17 v16=… v17=…`, run in that
  directory.
- **The result.** Its summaries equal the builder's committed `decline_replay51_v1{6,7}.out`.
- **What is committed.** Only the grouped rows, because the pickles are large.

**The harvests** are read from `/work/_tensor/oro/harvest/race5{0,1,2}-*/raw*`.
