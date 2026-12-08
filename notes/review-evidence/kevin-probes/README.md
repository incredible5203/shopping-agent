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

## Round 13: `r13-11fa34d/`

These probes back `miners/*/REVIEW_Kevin_six_candidates_r13.md`. The reviewed
delivery is `11fa34d`: sources `0d380e1` plus `4ce084f`, final build `11fa34d`.

- **`rerun/`**
  - Every round-11 and round-12 script was run unchanged on `11fa34d`: 199 scripts, each from its own folder, with `r12-4ff492d/restore_old_agents.sh` applied.
  - Outputs are in `rerun/r11/<slot>/` and `rerun/r12/<folder>/`, and `rerun_all.py` reproduces the run.
  - The round-11 scripts still use always-"Yes." shoppers. The reviews rule on actual dialogues.
- **`review-single/`, `review-multi/`, `review-mixed/`:** the new probes.
  - Single scripts are in `review-single/probes/`, with outputs one level up.
  - Mixed scripts and outputs are in `review-mixed/probes/`.
  - Multi scripts sit next to their `.out`.
  - Run each script from its own folder. `review-mixed/probes/t_tf6_red2.py` takes `x0` or `x1` as its argument.
- **`restore_old_agents.sh`** recreates the seven earlier copies some probes compare against: v15/v13 from `4ff492d`, and M0 v14 from `7a65782`.

Before the reviews were written, the restored copies were checked byte for byte. These probes were rerun from the repository copies, and each reproduced its saved output:

- single: `t_money_cause`, `t_tf6_trigger`;
- multi: `m1_money_fresh`, `d1_dimension_compile`, `tf6_trigger`;
- mixed: `t_n3_dbg`, `t_tf6_red2 x0`, `t_dupmoney_x0`.

## Round 14: `r14-5963aa9/`

These probes back `miners/*/REVIEW_Kevin_six_candidates_r14.md`. The reviewed
delivery is `5963aa9`: sources `c50641a`, primary build `9a35eed`.

- **`rerun/`**
  - Every round-11, 12 and 13 script was run unchanged on `5963aa9`: 261 runs, each from its own folder, with both earlier `restore_old_agents.sh` scripts applied.
  - Outputs are in `rerun/r11|r12|r13/…`, and `rerun_all.py` reproduces the run.
  - Labels inside round-13 outputs such as "v16" name the `miners/` file path, which now holds the new code.
- **`review-single/`** (scripts in `probes/`), **`review-multi/`** and **`review-mixed/`** (scripts next to their outputs): the new probes. Run each from its own folder. Some take arguments; the saved outputs used these:
  - `review-multi/p2_basket_total.py`, `p6b_noapproval.py`, `p7_preposed_fresh.py`: `--old`, to include the earlier copies.
  - `review-mixed/t0_price.py`: `new v16`.
  - `review-mixed/t_trig.py`: run once per pair and concatenate (`x0:new`, `x0:v16`, `x1:new`, `x1:v14`). In one process the X0 and X1 helpers import different modules both named `common`.
- **`restore_old_agents.sh`** recreates the eight earlier copies used for comparison: the `11fa34d` files for every slot, plus the single `4ff492d` files.

Before the reviews were written, the restored copies were checked byte for byte. These eight probes were rerun from the repository copies with the arguments above, and each reproduced its saved output:

- single: `r14_wording`, `r14_multiunit`;
- multi: `p2_basket_total`, `p6b_noapproval`, `p7_preposed_fresh`;
- mixed: `t_trig`, `t0_price`, `t0_n1_oneline`.

**Version pins.** `r14-5963aa9/review-single/probes/r14lib.py` asserts the reviewed identities (v17/v15), so those probes refuse to run on later files. Round 15 ran them from a copy with only that assertion removed: `r15-62b7640/rerun/r14single_patched/`. New probes should not pin versions; record identities in the output instead.

## Round 15: `r15-62b7640/`

These probes back `miners/*/REVIEW_Kevin_six_candidates_r15.md`. The reviewed
delivery is `62b7640`: sources `95a2ea1`, `0b91711` and `26ce0e2`, final build `dd7e8c9`.

- **`rerun/`**
  - Every round-11 to round-14 script was run unchanged on `62b7640`: 317 runs, with all three earlier `restore_old_agents.sh` applied. The round-14 single scripts were run from `rerun/r14single_patched/`.
  - `rerun_all.py` reproduces the run.
- **`review-single/`** (scripts in `probes/`), **`review-multi/`** (`own/`, `money/`, `tf6/`, `liveness/`) and **`review-mixed/`**: the new probes. Run each from its own folder.
  - `review-multi/own/q1_preposed_fresh.py` takes `--old`.
  - `review-mixed/p_trig.py` and `p_conflict.py` take one `engine:version` pair per run. The saved `p_conflict.out` concatenates `x0:v18`, `x0:v17`, `x1:v16` and `x1:v15`.
- **`restore_old_agents.sh`** recreates the earlier copies: `5963aa9` for every slot, plus multi `11fa34d` under `old16/`.
- **Not committed:**
  - 19 stderr files whose every line is agent telemetry (`{"oro_telemetry": …}`), about 16 MB;
  - a one-line diagnostic patch of M1 used once in `review-multi/liveness/` to isolate the TF6 regression. It disabled the `source_order_loss` guard at `alternate.py:1965`; the adjudication there describes it.

Before the reviews were written, the restored copies were checked byte for byte. These probes were rerun from the repository copies, and each reproduced its saved output:

- single: `r15_multiunit_regr`, `r15_quote_fee`;
- multi: `tf6/guard_simple`, `own/q1_preposed_fresh --old` (identical apart from a trailing `rc=0` line the original wrapper appended);
- mixed: `p_trig x0:v18`, `p_conflict` (four pairs).

## Round 16: `r16-497a90f0/`

These probes back `miners/*/REVIEW_Kevin_six_candidates_r16.md` and
`notes/submissions/primary-v19-4520891/REVIEW_Kevin_zero_scores.md`.

- **`rerun/`**
  - Every round-11 to round-15 script was run unchanged on `497a90f0`: 376 runs, plus 13 argument runs for the round-15 mixed probes.
  - The round-14 single drivers ran from `r15-62b7640/rerun/r14single_patched/`. The round-15 single drivers ran from `rerun/r15single_patched/`, where only `lib15.py`'s v18/v16 assertion is removed and its old copies are restored by the script below.
  - The round-15 mixed probes take arguments: `s0_sweeps v18`, `s1_sweeps v16`, `p0_events_search v18`, `p_bool|p_appr <X0|X1> new`, `p_money|p_refuse new`, and `p_another|p_trig2|p_trig|p_conflict <x0:v18|x1:v16>`.
- **`review-single/`, `review-multi/`, `review-mixed/`:** the new family probes.
  - Each has a `live/` (or `live*.out`) part. It uses a world built from the released qualifying traces: randomised tool names, `listings_set`/`further`/`token_token` paging, unitless prices, and the real 30 goal texts. The add, checkout and decline tools and all tool descriptions are invented, and each script says so.
- **`forensics/`:** the zero-score analysis of the submitted v19 bytes (`4520891`).
  - `scripts/harness.py` is the live-shaped world.
  - `out/` holds aggregates over the raw platform records.
  - `single/`, `multi/` and `mixed/` hold the per-agent probes. `single/money_gate.py` writes a JSON file; pass an output path outside the repository as its second argument.
- **`restore_old_agents.sh`** recreates all 19 earlier and submitted copies listed in `old_copies_map.json`, including the submitted bytes under `forensics/submitted/`.
- **Not committed:** 21 stderr files that contain only agent telemetry.

The restored copies were checked byte for byte. These probes were rerun from the repository copies, and each reproduced its saved output:

- `review-multi/live/p1_dining`;
- `review-mixed/fresh/f_conflict_read x0:new`;
- `forensics/single/money_gate` (identical apart from its recorded artifact path).

## Round 17: `r17-e8bb2e5b/`

These probes back `miners/*/REVIEW_Kevin_six_candidates_r17.md`. The reviewed
delivery is `e8bb2e5b` (S0 v21, S1 v19, M0/X0 v20, M1/X1 v18).

- **`rerun/`**
  - Every round-11 to round-15 script was run unchanged on `e8bb2e5b`: 380 runs, all exiting 0, with all earlier restore scripts applied. `rerun_all.py` lists every argument used.
  - The round-16 probes were rerun by each family reviewer, under `review-*/`.
- **`review-single/`, `review-multi/`, `review-mixed/`:** the new probes, including live-shape grids over all 30 real goals.
  - The runs use our round-16 live harness and the team's live-world harness (commit `62f7f17c`).
  - Mixed `fresh17/f_nopref17.py` takes `<x0|x1> <question budget|None>`, plus optional `--old` / `--submitted`.
- **`restore_old_agents.sh`** recreates the 7 earlier copies listed in `old_copies_map.json`.
- **Not committed:**
  - 20 telemetry-only stderr files;
  - `review-mixed/old/x0_noscoped.py`, a one-line diagnostic patch of X0 (`return False` at the start of `scoped_indifference`, agent.py:4474). It was used once to show causally that the new indifference path produces the webcam wrong order.

These probes were rerun from the repository copies, and each reproduced its saved output: `review-multi/gates/g_vocab_live`, `review-mixed/fresh17/f_nopref17 x0 2` and `review-single/gates/claim_case`.

## Round 18: `r18-bbd0acdb/`

These probes back `miners/*/REVIEW_Kevin_six_candidates_r18.md`. The reviewed
frozen R17 set is delivery `bbd0acdb4`: S0 v24, S1 v21, M0 v21, M1 v22, X0 v21, X1 v20. M0 is byte-identical to the live-zero hot2 upload.

- **`rerun/`**
  - Every round-11 to round-15 script was run unchanged: 380 runs.
  - The one nonzero exit, r12 `p_envelope2`, is a harness incompatibility on an old comparison copy. Run alone, it exits 0 with identical output.
- **`review-*/replay/`**
  - Replays of the recorded real model responses from `notes/submissions/r17-m0-hot2-2026-12-07/real-inference-repro/run1–run3`.
  - The `calls.jsonl` copies are not committed, because they duplicate those originals; `restore_old_agents.sh` copies them back.
- **`review-*/` mutation corpora**
  - The corpora are built from the real response bodies, with benign and adversarial variants run end to end on `tests/r16_live_worlds.py`.
- **`patches/`**
  - These are the small unified diffs, 9 to 78 lines each, behind the reviewers' remediation simulations (`review-single/patched/*`, `review-mixed/mut/x0_contains_widened.py`).
  - The full patched agent copies are not committed. `restore_old_agents.sh` rebuilds them from their Git base plus the diff.
- **`restore_old_agents.sh`** recreates 18 exact earlier copies, the 9 patched copies and the recorded-response copies.
- **`review-single/safe_run.out`**
  - It was regenerated from the restored final `S0_SAFE` patch.
  - The reviewer's saved output predated their last patch edit; it is kept as `safe_run.pre_final.out`.
  - `safe_run.py` writes `safe_run.json` in its working directory.
- **Not committed:** 21 telemetry-only stderr files.

These probes were rerun from the repository copies, and each reproduced its saved output: `review-multi/tools/t10_more`, `review-mixed/mut/extra` and `review-single/safe_run` (the last after the regeneration described above).
