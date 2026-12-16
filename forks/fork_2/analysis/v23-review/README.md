# Reproducing the v23 review

[Review](review-Codex.md) · [Repair plan](../../update-plan-agent-v23-followup-Codex-2026-12-16.md) · [v23 build data](../v23-build/README.md)

Run from `private/oro` under CPython 3.12.15. These are offline checks. The reduction and ranking experiments target the exact v23 source. Use the original snapshots if a later build has replaced the working file. Keep assertions enabled. Use a new temporary directory for trial files and leave `dist` untouched.

## Source and deterministic checks

```bash
F=forks/fork_2
V=$F/agent.py
B=$F/agent_v22.py
P=$F/analysis/v23-build
Q=$F/analysis/v23-review
T=$(mktemp -d)
test "$(wc -c < "$V")" -lt 900000
cmp "$V" "$F/dist/agent.py"
git show c7031f49e:forks/fork_2/agent.py | cmp - "$B"
python3 -IB "$Q/source_audit.py" "$V" > "$T/inventory.json"
cmp "$T/inventory.json" "$Q/inventory-Codex.json"
python3 -IB "$Q/size_trials.py" "$V" --out "$T/preserved" > "$T/sizes.json"
cmp "$T/sizes.json" "$Q/sizes-Codex.json"
python3 -IB "$Q/pages.py" "$T"/preserved/{D,R,DR,L,DRL}.py > "$T/pages.jsonl"
cmp "$T/pages.jsonl" "$Q/pages-Codex.jsonl"
python3 -IB "$Q/parity.py" "$T/preserved" > "$T/parity.json"
for v in v22 v23; do
    file="$B"
    if [ "$v" = v23 ]; then file="$V"; fi
    for test in impact early; do
        python3 -IB "$Q/$test.py" "$file" > "$T/$test-$v.jsonl"
        cmp "$T/$test-$v.jsonl" "$Q/$test-$v-Codex.jsonl"
    done
done
python3 -IB "$Q/judge_edges.py" > "$T/judge.jsonl"
cmp "$T/judge.jsonl" "$Q/judge-Codex.jsonl"
python3 -IB "$Q/choice_envelopes.py" > "$T/envelopes.jsonl"
cmp "$T/envelopes.jsonl" "$Q/envelopes-Codex.jsonl"
for key in DR DRL; do
    python3 -IB "$Q/choice_envelopes.py" "$T/preserved/$key.py" > "$T/$key-choice.jsonl"
    diff <(tail -n +2 "$T/envelopes.jsonl") <(tail -n +2 "$T/$key-choice.jsonl")
    python3 -IB "$P/team.py" "$T/preserved/$key.py" > "$T/$key-team.txt"
done
```

`source_audit.py` groups consecutive syntax-tree statements by exact structure. Overlap between groups is intentional. The graph and the list of assignments without explicit loads are review aids. In particular, augmented assignment can read a field implicitly and a global can be exported. `size_trials.py` uses [an allowlist of nine removals](deletion_trial.py) and a pinned source. It refuses to overwrite a trial directory. DR checks the unbound basket method. L compares nested compiled code except source coordinates. None of the generated sources is part of the review package.

[Parity](parity-Codex.json) records normalized output digests and exit status by trial. The comparator fails on a differential or traceback. A pre-existing failed expectation on every version can still produce identical output. Wall times vary. [The direct page checks](pages.py) compare complete in-memory results before emitting digests. Team comparisons use the locally available corpus, which may change between checkouts.

## Archive-dependent checks

Set `CHECKOUT` to the corrected v22 checkout archive, `P2` to the earlier v22 P2 archive and `PRIOR` to the archived `second-holdout-runner.py` as in [the build instructions](../v23-build/README.md#recorded-states). The ranking test uses the local December 11 practice pack and four repository planner recordings. Pass `--pack` if the pack has moved. Without `--checkout` it omits the archived shelf control. The original CLI inputs remain necessary to regenerate the complete record.

```bash
python3 -IB "$Q/choice_audit.py" --checkout "$CHECKOUT" --seeds 40 > "$T/choice.jsonl"
cmp "$T/choice.jsonl" "$Q/choice-Codex.jsonl"
git show 5d2577ce5:forks/fork_2/agent.py > "$T/failed.py"
git show dd58245f9:forks/fork_2/agent.py > "$T/corrected.py"
for key in base DR DRL; do
    file="$T/preserved/$key.py"
    if [ "$key" = base ]; then file="$V"; fi
    pin=$(sha256sum "$file" | cut -d' ' -f1)
    python3 -IB "$P/resources.py" "$file" "$pin" "$PRIOR" > "$T/$key-resources.json"
    if [ "$key" != base ]; then
        python3 -IB "$P/replay.py" "$P2" "$CHECKOUT" "$T/failed.py" "$T/corrected.py" "$file" "$pin" --workers 6 > "$T/$key-final-replay.jsonl"
    fi
done
python3 -IB "$Q/compare_trials.py" "$T" > "$T/comparison.json"
```

[The comparison](comparison-Codex.json) checks both historical role hashes and every parsed episode and summary against [the pinned replay](../v23-build/replay-Codex.jsonl). It saves the comparison result instead of duplicating both recorded cohorts. A changed request still has an unknown suffix. The resource experiment uses each version's original v22 control, then compares the v23 and reduced rows directly. Timing and allocation figures vary. Static findings cover only the listed checks. Run the full build process for an actual release.

## Running a future candidate

Set `NEXT` to a trusted local candidate. Each command below prints diagnostic rows and exits nonzero on any unmet expectation. On the reviewed v23 these failures are expected. The checker command exercises the independent receipt evaluator in the checkout.

```bash
python3 -IB "$Q/impact.py" "$NEXT" --check
python3 -IB "$Q/early.py" "$NEXT" --check
python3 -IB "$Q/choice_envelopes.py" "$NEXT" --check
python3 -IB "$Q/judge_edges.py" --check
```

The expected v23 results are 24/48, 48/96, 11/25 and 14/16 respectively. These experiments overlap. Never add their failure counts together. The ranking intervention uses in-memory changes to the selector and records both the original and the selected field. Keep it separate from order acceptance tests on an unmodified candidate.
