# Reproducing the fork 2 v24 development build

[Build record](../../build-log-agent-v24-Codex.md) · [Plan](../../update-plan-agent-v23-followup-Codex-2026-12-16.md) · [Earlier review](../v23-review/review-Codex.md)

Run from `private/oro` using CPython 3.12.15. The checks use scripted services and existing local records. The version names below refer to source contents. The working copy remains mutable. The build command refreshes the working distribution.

## Source and deterministic checks

```bash
F=forks/fork_2
C=$F/checks
P=$F/analysis/v23-build
Q=$F/analysis/v23-review
H=$F/analysis/v24-build
V=$F/agent.py
B=$F/agent_v23.py
T=$(mktemp -d)
PIN=cb4b60fca53bc26ae2543d6bebd5edfa5d51a2fe82db4fe567af2eddc094b926
echo "$PIN  $V" | sha256sum -c -
git show 01d0b0cbc:forks/fork_2/agent.py | cmp - "$B"
git show c7031f49e:forks/fork_2/agent.py | cmp - "$F/agent_v22.py"
test "$(wc -c < "$V")" -lt 900000
python3 -IB forks/fork_1/build_fork.py --line fork_2 --json "$T/gate.json"
cmp "$V" "$F/dist/agent.py"
python3 -IB "$P/team.py" "$V" > "$T/team.txt"
python3 -IB "$H/size_check.py" "$V" > "$T/size.json"
python3 -IB "$Q/source_audit.py" "$V" > "$T/inventory.json"
python3 -IB "$H/verify.py" "$V" "$T/checks" > "$T/checks.json"
python3 -IB "$H/paired_resources.py" "$V" > "$T/paired.json"
python3 -IB "$H/binding_records.py" "$B" > "$T/binding-v23.jsonl"
python3 -IB "$H/binding_records.py" "$V" > "$T/binding-v24.jsonl"
python3 -IB "$H/revision.py" "$V" > "$T/revision.jsonl"
sed "s@base = fork/'agent.py'@base = fork/'agent_v23.py'@" "$Q/pages.py" > "$T/pages.py"
python3 -IB "$T/pages.py" "$V" > "$T/pages.jsonl"
```

The pagination adapter only changes the original control path. It keeps the v23 hash assertion and all 21 cases. The size check restores the removed local annotations in memory and compares all nested code objects, including constants, arguments, flags and exception tables. It excludes line coordinates. That equivalence covers the local annotations alone.

[The check summary](checks-Codex.json) separates 49 current invocations from five historical diagnostics. Inspect the printed counts as well as exit codes. A passing harness allows the recorded historical failures. The individual logs go to the requested scratch directory. The combined checks use the six previously opened seeds and the new source digest. The v23 holdout uses two earlier seeds and that digest. The independent [receipt checker](receipts.py) runs 26 inherited examples and 57 transaction cases, including all 16 canonical and displayed status probes. No original shared checker was edited.

## Archived states and strict replay

Set `P2` to the earlier v22 P2 archive, `CHECKOUT` to the corrected v22 checkout archive, and `PRIOR` to the original `second-holdout-runner.py`. The lead fixture also reads the local practice pack and the four recorded plans. These data are external to the build. Keep raw episode data in their original locations.

```bash
git show 5d2577ce5:forks/fork_2/agent.py > "$T/failed.py"
git show dd58245f9:forks/fork_2/agent.py > "$T/corrected.py"
python3 -IB "$C/v23_choice.py" "$V" --checkout-results "$CHECKOUT"
python3 -IB "$C/v23_review.py" "$V" --checkout-results "$CHECKOUT"
python3 -IB "$C/v22_spending_correction.py" "$V" --paid-evidence "$P2"
python3 -IB "$C/v22_review_correction.py" "$V" "$P2" --checkout-results "$CHECKOUT"
python3 -IB "$P/review_probes.py" "$B" "$V" "$CHECKOUT"
python3 -IB "$H/price_v24.py" "$V" "$CHECKOUT/AE-v22-corrected-s0"
python3 -IB "$P/bstate.py" "$V" "$CHECKOUT/KE6-v22-corrected-s1"
python3 -IB "$H/lead_choice.py" "$B"
python3 -IB "$H/lead_choice.py" "$V" --checkout "$CHECKOUT" --check
python3 -IB "$P/resources.py" "$V" "$PIN" "$PRIOR" > "$T/earlier.json"
python3 -IB "$P/replay.py" "$P2" "$CHECKOUT" "$T/failed.py" "$T/corrected.py" "$V" "$PIN" --workers 6 > "$T/replay.jsonl"
python3 -IB "$H/endings.py" "$P2" "$T/failed.py" "$V" "$T/replay.jsonl"
```

The inherited resource runner labels its second input `v23` even when given a later source. The direct [paired comparison](paired-resources-Codex.json) uses the frozen v23 and the working v24 with their correct labels. Repeat the paired command to measure wall-time variation. Each run uses one warmup, nine timed trials and three allocation measurements per arm and scenario. Prompt sizes count UTF-8 bytes from the scripted requests. Peak measurements use Python allocations and exclude process RSS.

The [replay](replay-Codex.jsonl) contains one manifest, 176 episode summaries and four aggregates. A change to a model request stops that replay. A native mismatch means that even the recorded agent failed to reproduce the episode under that clock. The ticket clock is supplementary. The [ending audit](endings-Codex.jsonl) requires native action parity and a complete request match before comparing local verdicts.

## Historical diagnostics

The commands below include known failures. Run them separately so that one failed assertion cannot suppress later checks. The two suite labels are local comparison names. The build ran independent groups of the same suite commands concurrently using the same inputs and timeouts.

```bash
python3 -IB "$P/legacy7.py" "$V" "$P2" "$T/legacy"
python3 -IB "$C/v22_cart_review_repair.py" "$V" --checkout-results "$CHECKOUT"
python3 -IB "$C/v22_recorded_quotes.py" "$CHECKOUT/KE6-v22-corrected-s1" "$V"
mkdir -p "$T/history"
bash "$F/analysis/v20-prep/suite_all.sh" v23 "$B" "$T/history"
bash "$F/analysis/v20-prep/suite_all.sh" build24 "$V" "$T/history"
python3 -IB "$F/analysis/v21-instruments/suite_report.py" "$T/history" v23 "$B" build24 "$V"
python3 -B -m pytest -q -p no:cacheprovider --tb=short tests/test_r20_replica_world.py tests/test_candidate_structure.py tests/test_x2_world_variants.py
python3 -B -m pytest -q -p no:cacheprovider --tb=short 'tests/test_mixed_candidate_parity.py::test_cart_recovery[agent.py-baseline-1-a]'
```

The shared tests used the existing local pytest 9.2.0 installation. Source comparisons depend on the public and team files available at runtime. New files can change those totals.
