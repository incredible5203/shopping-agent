# fork_2 v21 phase I: the instrument repairs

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
| I1-I6, I13 | The race replay: roles learned once, every checkout reply classified, carts from arguments, a per-world validation gate, no silent fallback, a store that refuses | | | to do |
| I7 | The judge states that the replay cannot see budget, quantity or consent | the v21 judge (plan section 4) | | recorded in the plan |
| I10 | The replica's opt-in `checkout_events`, after R3 | shared files; the protocol of plan section 2 | | to do |

## Corrections to the plan found in phase I

- **I11's root cause.** The plan says "cell names are hard-coded" in `f_bars.py`. They are not: the script reads the
  folders it is given. The v20 build gave it K6 and KP6, the cells with a v19 pair for the effect bars E1 and E2, so
  the safety bar F1 took the effect bars' scope. The repair is the same (F1 alone, over the whole phase). The plan's
  row is corrected with a note.
