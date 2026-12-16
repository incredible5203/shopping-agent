# Offline regression checks for fork_3 v8

Run from `private/oro` after the source passes the separate size and originality checks. Use the exact reviewed candidate path and SHA-256. A checkout-only fixture pass does not replace these regressions.

```bash
D=forks/fork_3/analysis/v8-build
python3 -I -B "$D/regression.py" "$CANDIDATE" "$SHA256" --jobs 6
```

Use `--only replay` or `--only suite` to run the two parts independently. The suite includes the receipt comparison. `--only fixtures` omits that slow comparison for iteration. Use `--parity --only replay` for a factoring build. Parity requires identical behavior, including the known failed order. A parity result cannot authorize the correction.

Each invocation writes to a new directory under `local-runs/anthony-2026-12-16/f3v8/regression/<SHA256>/`. The process prints its output path before running. Exit 0 means the selected scope completed and its assertions passed. Exit 1 requires review. Exit 2 or a traceback indicates an incomplete check. Require `complete: true`, the intended digest, matching scope and an empty issue list in `result.json`. Check both reports if running the two parts separately.

## Recordings

`inputs.json` pins the checker dependencies and 34 cell digests. Each cell digest covers the sorted relative names and SHA-256 values of the summary, episodes, model calls, worlds and events, computed by `cell_hash` in `regression_inputs.py`. Each staged source must match the corresponding frozen agent and build. The playback worker checks the exact task population, recorded model calls and responses, store actions, canonical observations, orders, declines and verdict categories. It first reproduces the recording with its original agent. The candidate runs in a new local replica with the recorded shopper seed and elapsed times.

A changed or extra model request stops the comparison before a response can be reused. `replay.json` shows totals, the known KL3 case, all changed cases and their common store prefix lengths. A stopped comparison is unscored. Review any change beyond the KL3 case. Native coverage is 634 recordings and 8,207 model requests, with 153 recordings each for v4, v5 and v6, and 175 for v7 B. Each per-cell file keeps the episode IDs and counters.

## Historical fixtures

The runner materializes B's archived programs in a fresh local mirror from commit `99f901c77`. It loads v3 from `9b48e488a`, checks each frozen control and writes the candidate to the mirror's working-agent path. The probe copies replace B's candidate digest with the new one. Historical probe labels such as v6 and v7 refer to the current candidate in their original positions. The archived reports are used only to compare previously observed outcomes in the receipt, retry, approval and exclusion controls. Current results come from running the candidate.

`suite.json` records assertions and every program's status and output digest. The raw per-program files are under `mirror/forks/fork_3/analysis/v7-build/out`. The receipt worker partitions complete input episodes among local processes, runs B's checker unchanged and combines their counts. `receipt_race_check.out` is JSON with the candidate SHA-256, corpus digest, per-tool counts, all 40 uncertain additions and any mismatches. The historical positive-evidence rule accepts some ID mentions. The independent checkout matrix separately verifies ordered edits and purchases against a store ledger.

The v4 A2 exception permits only the known removal expectation. Both duplicate and unrelated-line cases run in addition to the 73 B cases. The new checkout and refusal controls, D20 review, protected interface coverage, real-output protocol validation, budget approval and release decision are separate.

