# Reproducing the v23 development build

The [build log](../../build-log-agent-v23-Codex.md) records the release
decision, version pins, unchanged expectations and exceptions. Run the
commands below from `private/oro`. Use the original local archives for
the archive-dependent checks. No command below contacts a model service.

## Source and controls

```bash
F=forks/fork_2
A=$F/analysis/v22-plan
P=$F/analysis/v23-build
C=$F/checks
V=$F/agent.py
B=$F/agent_v22.py
T=$(mktemp -d)
PIN=$(sha256sum "$V" | cut -d' ' -f1)
BASE=$(sha256sum "$B" | cut -d' ' -f1)
OPENED=74a8fecedcbd7609acb22c81a575237d0397cfc1f159d4582c28b6e3c494de1d
test "$PIN" = 3eb3572b7d6ec76730a0ffa916c86b396a4196a082ca17a59668622ec105dda9
test "$(wc -c < "$V")" -lt 900000
git show c7031f49e:forks/fork_2/agent.py | cmp - "$B"
python3 -IB forks/fork_1/build_fork.py --line fork_2 --json "$T/gate.json"
cmp "$V" "$F/dist/agent.py"
python3 -IB "$P/team.py" "$V" > "$T/team.txt"
python3 -IB "$P/components.py" "$V" > "$T/components.json"
python3 -IB "$A/followup-probes-Codex.py" "$B" > "$T/base.jsonl"
cmp "$T/base.jsonl" "$A/followup-probes-Codex.jsonl"
python3 -IB "$A/followup-probes-Codex.py" "$V" --v23-judge --check
python3 -IB "$A/audit_quote_preservation.py" "$B" "$V"
python3 -IB "$C/v23_receipts.py"
for s in choice consent review routes; do
    python3 -IB "$C/v23_$s.py" "$V"
done
for s in "$OPENED" "$PIN"; do
    python3 -IB "$C/v23_holdout.py" "$V" --seed "$s"
done
for s in basket checkout checkout_holdout refusal_store refresh_correction mutation_quotes cart_amount_repair cart_consent_repair cart_count_views cart_dispatch_repair; do
    python3 -IB "$C/v22_$s.py" "$V"
done
python3 -IB "$C/v22_checkout.py" "$V" --only C
python3 -IB "$C/v22_cart_judge_repair.py" -q
python3 -IB "$C/v22_checkout_judge.py" -q
for s in $(python3 -IB -c 'import json,sys; print(*[r["seed"] for r in json.load(open(sys.argv[1])) if r["regression"]])' "$P/seeds-Codex.json"); do
    python3 -IB "$C/v22_cart_combined_holdout.py" "$V" --seed-sha256 "$s" --extras --regression
done
python3 -IB "$C/v22_cart_combined_holdout.py" "$V" --seed-sha256 "$PIN" --extras
```

`components.py` partitions the diff between exactly two pinned source
files. It fails on an unknown change location. Each row lists changed
observations relative to the 57 baseline cases, including call sequences
where recorded. The judge remains the v23 checker for all component arms.
`team.py` uses the public corpus and team files available at runtime, so
a later checkout may have a different comparison set.

## Recorded states

Set `CHECKOUT` to the corrected v22 checkout archive, `P2` to the earlier
v22 P2 archive and `PRIOR` to the original `second-holdout-runner.py`.
The resource script verifies its hash and substitutes only the candidate
pin in a temporary copy. Its timings will vary. Historical agent sources
are exported from Git without modifying the checkout.

```bash
git show 5d2577ce5:forks/fork_2/agent.py > "$T/failed.py"
git show dd58245f9:forks/fork_2/agent.py > "$T/corrected.py"
python3 -IB "$C/v22_spending_correction.py" "$V" --paid-evidence "$P2"
python3 -IB "$C/v22_review_correction.py" "$V" "$P2" --checkout-results "$CHECKOUT"
python3 -IB "$C/v23_choice.py" "$V" --checkout-results "$CHECKOUT"
python3 -IB "$C/v23_review.py" "$V" --checkout-results "$CHECKOUT"
python3 -IB "$P/review_probes.py" "$B" "$V" "$CHECKOUT"
python3 -IB "$P/resources.py" "$V" "$PIN" "$PRIOR"
python3 -IB "$P/selection_trials.py" "$V" "$CHECKOUT"
python3 -IB "$P/bstate.py" "$V" "$CHECKOUT/KE6-v22-corrected-s1"
python3 -IB "$P/price_branch.py" "$V" "$CHECKOUT/AE-v22-corrected-s0"
python3 -IB "$P/replay.py" "$P2" "$CHECKOUT" "$T/failed.py" "$T/corrected.py" "$V" "$PIN" --workers 6 > "$T/replay.jsonl"
python3 -IB "$P/prior_stops.py" "$P2" "$CHECKOUT" "$T/failed.py" "$T/corrected.py" "$V"
```

The replay file has a source manifest, 176 episode rows and four summaries.
`scaled` is the original clock. `ticket` is the separate timing experiment.
A changed request has no recorded reply that can safely be reused.
`bstate.py` and `price_branch.py` assess prescribed store states, including
the effect of an unresolved choice. They cannot resolve a missing model reply.

## Historical comparisons

These commands intentionally expose failures described in the build log.
Keep the printed failures as well as the exit status. The suite report
uses `int7` for the retained v22 bytes and `release` for the v23 test arm.
Those are comparison labels only.

```bash
python3 -IB "$P/legacy7.py" "$V" "$P2" "$T/legacy"
python3 -IB "$C/v21_cases.py" "$V"
python3 -IB "$C/v22_cart_review_repair.py" "$V" --checkout-results "$CHECKOUT"
python3 -IB "$C/v22_recorded_quotes.py" "$CHECKOUT/KE6-v22-corrected-s1" "$V"
mkdir -p "$T/suite"
bash "$F/analysis/v20-prep/suite_all.sh" int7 "$B" "$T/suite"
bash "$F/analysis/v20-prep/suite_all.sh" release "$V" "$T/suite"
python3 -IB "$F/analysis/v21-instruments/suite_report.py" "$T/suite" int7 "$B" release "$V"
python3 -B -m pytest -q -p no:cacheprovider --tb=short tests/test_r20_replica_world.py tests/test_candidate_structure.py tests/test_x2_world_variants.py
python3 -B -m pytest -q -p no:cacheprovider --tb=short 'tests/test_mixed_candidate_parity.py::test_cart_recovery[agent.py-baseline-1-a]'
```
