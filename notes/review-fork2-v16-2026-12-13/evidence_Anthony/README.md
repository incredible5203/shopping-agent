# Evidence for Anthony's fork_2 v16 review

Offline only; no paid call. Run from the repository root with `python3 -I -B`.

| File | What it is |
|---|---|
| `scripts/late_swap_signature.py` | Kept and reverted cart swaps in the 8 steps before the first finishing call, per agent, races 50-52 (same window and readers as the pre-registered E-3) |
| `scripts/failure_categories.py` | Race failure categories per agent, races 50-52, including `not_the_best_option` |
| `out/late_swap_signature.out`, `out/late_swap_signature_race52.out` | Their outputs (race 52 from the harvest's `raw2`) |
| `out/failure_categories.out` | Its output |
| `out/swap_counterfactual_runs42-75.out` | The builder's unchanged `forks/fork_2/analysis/v14-candidates/swap_counterfactual.py`, re-run over runs 42-75 |
| `out/suite-v15/`, `out/suite-v16/`, `out/suite_v15_v16_anthony.txt` | The builder's `full_suite.sh` re-run on `agent_v15.py` and `agent_v16.py`, and the line-by-line comparison (41 of 46 identical) |

The harvests are read from `/work/_tensor/oro/harvest/race5{0,1,2}-*/raw*` through
`forks/fork_2/analysis/tools/g1_race_measures.py`'s loader.
