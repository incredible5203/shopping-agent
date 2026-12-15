# P1 of the v20 plan: the repaired cells' baselines and F's trial (paid)

December 15, 2026, 04:58-05:47 UTC, Anthony's builder session. **The user's word:** "Paid runs are allowed."
Pre-registered in [../f-trial/README.md](../f-trial/README.md) (`64547798a`, the `BUILD` of every run).

**The key and the account.**
- **The key** is the one the user registered (`/home/anthony/.oro-openrouter-key`).
- **The account before the runs** (04:57 UTC): $162.49 of credit left, $1,000.51 used of $1,163.00. That is the
  account behind the team's hotkeys, used on the user's decision after race 54.

**The runs.** 40 runs, 8 at a time, with [`../run_cell_v20.sh`](../run_cell_v20.sh). Every run exited 0. The total cost
was **$4.1054**, and the ledger D-F2-1 now stands at $30.5107 of $43. The run folders are in
`/work/_tensor/oro/local-runs/anthony-2026-12-15/p1/`.

| Part | Arm | Cells × seeds | Cost | Bars ([`../run_lines.py`](../run_lines.py)) |
|---|---|---|---|---|
| Baselines | v19 (`23d81f9c…`) | `KL4`, `KL6`, `KP4`, `KP6` × 0-3 | $1.6213 | all pass; 80 episodes, 1,421 calls, all answered ([out](run_lines_v19_baselines.out)) |
| Baselines | `ctl` (the source under the team's ceiling, `eb84ddfe…`) | the same | $1.7337 | 1-7 pass; 8 listed (`--no-state`) ([out](run_lines_ctl_baselines.out)) |
| F's trial | v19f (`8268973d…`) | `K6`, `KP6` × 0-3 | $0.7503 | all pass ([out](run_lines_v19f.out)); F's own bars in [../f-trial/README.md](../f-trial/README.md): **pass** |

**The variants took effect.** The saved world of each repaired cell lists them, and its shopper's replies are of the
repaired kinds: `not_followed` in every cell, and `pacing` only in `KPn`.

**The baselines** ([`baselines_summary.py`](baselines_summary.py), [out](baselines_summary.out)). These figures are
reported, not judged. They are the reference for v20's runs (P2) and for G's trials.

| Cell | v19: goals met / whole / declined | `ctl`: goals met / whole / declined | Points of the goals: asked, heard (v19; `ctl`) |
|---|---|---|---|
| `KL4` (lists answered, 4 goals) | 65 of 96 / 9 / 2 | 66 of 96 / 9 / 3 | 5, 2 of 28; 8, 5 of 24 |
| `KL6` | 61 of 96 / 0 / 2 | 49 of 96 / 0 / 3 | 6, 0 of 28; 2, 1 of 24 |
| `KP4` (a pair refused half the time) | 68 of 96 / 5 / 0 | 57 of 96 / 4 / 3 | 3, 1 of 28; 8, 1 of 28 |
| `KP6` | 66 of 96 / 1 / 0 | 50 of 96 / 0 / 3 | 2, 0 of 28; 5, 0 of 28 |

**What they show at once.**
- **Points are rarely asked by either arm** (2 to 8 of 24 to 28), and almost never heard.
  - Most messages name nothing a goal holds, so they draw "did not follow".
  - This is G's subject, now measurable without the old cells' pacing bias.
- **v19 leads the source on three of the four cells, by 11 to 16 goals,** and is level on `KL4`. Wesley's F2 found
  the old cells' joined budgets behind part of the fork's lead. That part is now repaired (`tied_budgets`), and the
  lead remains.
