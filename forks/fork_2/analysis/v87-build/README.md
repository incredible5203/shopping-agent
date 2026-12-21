# Verification of fork_2 v87

21 December 2026 in Berlin · [Decision](../../update-plan-agent-v87-Codex-2026-12-21.md) · [Build record](../../build-log-agent-v87-Codex.md) · [Evidence](validation-Codex.json) · [Independent results](pressroom-results-Codex.md)

## What was checked

[Source reconstruction](implement-Codex.py) hashes 82 inputs at revision `a2c9b3a95`, reproduces the selected trial and restores the entire v86 file by location. This complements the [annotation experiment](../v87-plan/annotations-Codex.json). Internal annotation strings change. The public signature, evaluated types and all implementation instructions of the mechanical control remain equivalent. The 899,822-byte rejected trial used raw past words as proof and is excluded.

[Focused replay](focus-Codex.sh) repeats 1,410 edit visits per control, the interruption comparison, all four payment sets and the orchard and spelling comparison. Per-visit records match the reviewed [edit](../v87-plan/selected-Codex.json), [interruption](../v87-plan/interruption-Codex.json), [payment](../v87-plan/revised-payment-Codex.json) and [shop](../v87-plan/revised-stores-Codex.json) results. The [museum protocol](pressroom-protocol-Codex.md) fixes a new catalog and buyer independently of the changes. The [compressed evidence](pressroom-Codex.json.xz) retains every paired observation, including local proposals that never reached the shop.

The 51 outcome groups preserve the prior action records, including 27 traced decisions, 138 mixed, 74 stress and 14 minimal cases. [Verification](verify-Codex.py) binds the historical comparator to the corrected source. It checks all 13 reports against the previously validated v86 run and aligns the 470 recorded source locations against the text of both programs. Only the two known line insertions affect source numbering. The [49 current checks and five legacy results](../v87-plan/selected-gates-Codex.json) match, including the [individual observations](../v87-plan/legacy-Codex.json). The common installed [report](development-Codex.json) matches the scratch build after accounting for its destination. The scratch report and [team results](team-Codex.txt) match the inventory in the decision.

## Reproduction

Run from the root containing `forks/` with CPython 3.12.15. The first three commands read the committed records. A complete repeat at this revision requires the same local archives, peer inventory and working source. It invokes the common builder for the installed source. It recreates the distribution without touching the numbered archive.

```sh
H=forks/fork_2/analysis/v87-build
python3 -IB "$H/implement-Codex.py"
python3 -IB "$H/pressroom-Codex.py" --archive
python3 -IB "$H/verify-Codex.py" --frozen
bash "$H/replay-Codex.sh"
```

The first historical replay completed v29, v27, v26 and v25 before a native v24 assertion in [replay](../v26-build/replay-Codex.py#L143) stopped the job. The assertion precedes the comparison with the candidate. Keep the failed log and rerun the entire five-version command against the same manifest, recordings and cache. [Retry reconciliation](retry-Codex.py) accepts only a successful complete replay and the three finished companion reports. No transcript is continued beyond its first mismatch. A normal successful run does not need this step. A separate native check then reproduced all five v24 groups. The reason for the first mismatch is unconfirmed. The first aggregate job also ended with signal 15 after logging the 26 shop comparisons and before writing the store report. The entire store job was rerun separately with the same harness and inputs.

```sh
d="$w/retained-verified/history"
# Only if the stores report was interrupted and has no completion entry
bash forks/fork_2/analysis/v74-plan/retain-Codex.sh "$w/retained-verified" verified stores
python3 -IB -X pycache_prefix="$d/cache" forks/fork_2/analysis/v36-plan/checks-Codex.py replay "$d/arms" "$d/comparison.json" verified 4 "${ARCHIVES:-../../local-runs}"/fork2-v{29,27,26,25,24}-2026-12-17/paid > "$w/repeat-replay.json" 2> "$w/repeat-replay.err" && echo 'Completed replay' > "$w/repeat.log"
python3 -IB "$H/retry-Codex.py" "$w"
```

The [write-once archive step](freeze-Codex.py) verifies the committed build, previous maximum version, common builder report and exact bytes again. Reproduction excludes installation and freezing. No live evaluation or submission is part of these checks.
