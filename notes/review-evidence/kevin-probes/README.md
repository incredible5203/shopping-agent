# Kevin review probes

These are the offline probe scripts behind Kevin's reviews
(`miners/*/REVIEW_Kevin_six_candidates_r11.md`). They show behaviour **at the
reviewed commit**, defects included. They are not regression specifications.

**What they do and don't do:**

- They drive the generated agents through a stubbed `src.agent.proxy_client`,
  scripted model outputs and synthetic worlds.
- The worlds use the public TF5/TF6 tool schemas and recorded observation
  shapes from
  `public/oro/trajectory-viewer/tests/fixtures/oro-episodes/`. Search returns
  only `{action, results, returned}`, with no `complete` or `total`, unless a
  script says it adds them as a control.
- No network calls, real inference, practice runs or submissions.
- Every script prints to stdout only. None writes a file.

## Running them

- You need Python 3.12 and `requests` (`pip install -r requirements-dev.txt`).
  The recorded runs used `PYTHONPATH=/tmp/oro-private-test-deps`.
- Scripts use absolute paths for this workspace:
  `/work/_tensor/oro/private/oro` and `/work/_tensor/oro/public/oro`.
- Run each script from any directory. Its sibling helpers (`harness.py`,
  `base.py`, `common.py`, `worlds.py`, `model.py`, `stub/`) are imported from
  the script's own folder.

```bash
cd /work/_tensor/oro/private/oro
PYTHONPATH=/tmp/oro-private-test-deps python3 notes/review-evidence/kevin-probes/r11-7a65782/M0/p05_r10_nominal_variants.py
```

One key probe per slot was rerun from these repository copies before the
reviews were written. Each reproduced its saved output:
S0 `s3_facts_objective`, S1 `exp1_tf6_real_search_shape`,
M0 `p05_r10_nominal_variants`, M1 `exp9_money`, X0 `exp_crash` and
X1 `s6_price_event`.

In `X1/`, the scripts' `sys.path` line was changed from the original
scratch-directory path to the script's own directory. Nothing else was edited.

## Layout

| Folder | Reviewed file | Saved outputs |
|---|---|---|
| `r11-7a65782/S0/` | `miners/01_single_precision/agent.py` (`verification_fsm.v14`) | `s1`–`s8` `.out`; `harness.py` |
| `r11-7a65782/S1/` | `miners/01_single_precision/agent_v1.py` (`obligation_graph.v12`) | `exp1`–`exp15` `*_output.txt` |
| `r11-7a65782/M0/` | `miners/02_multi_optimizer/agent.py` (`constraint_table.v14`) | `p01`–`p14` `.out`; `base.py` |
| `r11-7a65782/M1/` | `miners/02_multi_optimizer/agent_v1.py` (`basket_frontier.v12`) | `out_exp1`–`out_exp12` `.txt`; `harness.py`, `stub/`, `tf6_contract.py` |
| `r11-7a65782/X0/` | `miners/03_mixed_adaptive/agent.py` (`orchestrator.v14`) | `results.txt` (all X0 probes combined); `common.py`, `stub/` |
| `r11-7a65782/X1/` | `miners/03_mixed_adaptive/agent_v1.py` (`transaction_workflow.v12`) | `s1`–`s11` `.out`; `worlds.py`, `model.py`, `common.py` |

Reviewed delivery: `7a65782` (sources `4ad7cb3`, primary build `04dc3f3`).

## Round 12: `r12-4ff492d/`

These probes back `miners/*/REVIEW_Kevin_six_candidates_r12.md`. The reviewed
delivery is `4ff492d`: sources `03a58df` plus `492f637`, primary build `78db435`.

- **`rerun/`**
  - Every round-11 script was run unchanged against the `4ff492d` files: 96 scripts, outputs in `rerun/<slot>/*.new.out` and `.new.err`.
  - `rerun_all.py` reproduces the run and `compare.py` lists which outputs changed.
  - The rerun scripts point at the round-11 folder. Two need their own folder as working directory: `M0/p05b_trace.py` and `X1/s4b_cpu.py`.
  - Some round-11 shoppers answer "Yes." to everything. Read each changed output against its actual dialogue; the reviews do this.
- **`review-single/`, `review-multi/`, `review-mixed/`:** the new probes for each family.
  - Scripts sit next to their `.out`. In `review-single`, scripts are under `probes/` and outputs one level up.
  - Run each script from its own folder.
- **`restore_old_agents.sh`**
  - Some probes compare the current files with earlier ones: v14/v12 at `7a65782`, and the intermediate X1 source at `03a58df`.
  - Those copies are not committed, because Git holds their exact bytes.
  - Run `sh restore_old_agents.sh` first to recreate them at the paths the scripts expect.

Before the review was written, the restored copies were checked byte for byte against the files the probes used. These six probes were rerun from the repository copies, and each reproduced its saved output:

- `review-single/probes/p_public_tf6.py`
- `review-multi/own/e2_message_desc_e2e.py`
- `review-multi/own/w1_withdrawal_length.py`
- `review-multi/fork_a/c4_lower_e2e.py`
- `review-mixed/both/money_around.py`
- `review-mixed/x1new/f_fresh2.py`
