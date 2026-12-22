# v112 experiments and evidence

[Decision](../../update-plan-agent-v112-Codex-2026-12-22.md) · [Failure analysis](review-Codex.md) · [Coverage by visit](coverage-Codex.tsv) · [Pinned inputs and results](decision-Codex.json)

Use Python 3.12 from the private repository. The checks below only read the numbered archives and local evidence. No live buyer, seller, model or grader is involved.

```bash
a=forks/fork_2/analysis
k=$a/v112-plan
python3 -IB "$a/v111-build/verify-Codex.py"
python3 -IB "$k/decision-Codex.py"
```

The [frozen inventory](../v111-build/README.md) is the baseline. [Binding changes](bindings-Codex.json.xz) encode unchanged regions by source offsets, with complete changed and new per-scope use lists, removed names and differences in computed accesses. Only the rejected unconditional revision arms remove `_n` at the two cache readers. The [opening interventions](permission-Codex.json.xz) include both compiled versions of every affected scope. [Selected graph](graph-Codex.json.xz) resolves 38 classes and 2,142 compiled scopes. The change to 19,187 bindings comprises two module strings, their 14 scope-local references, two dimension identifiers and a global access to `_facts`. No old binding is removed in the selected variant.

The 86 changed entries include column shifts from formatting. The two strings have immutable module lifetime. `p` and `q` are local dimension labels used only after both matches succeed. Their zero value denotes data. `x` and `y` are scaled nonnegative integers. `old` aliases the current row dictionary. Comparing after the full snapshot changes would alias away the difference. `word_cache` and `unit_cache` are per episode and temporarily share only the immutable invalid marker. Rebuilds assign distinct set and dictionary values. [Cache histories](evidence-Codex.json.xz) include repeats, same-ID changes, a new effective block, empty information, a type change and an irrelevant update. A missing attribute in a partial response does not imply a deletion. An in-place mutation outside `absorb` remains untested.

## Repeat the trials

Use a fresh scratch directory and a separate output directory. Reports under this folder are committed evidence. The following commands leave them untouched.

```bash
set -eu
a=forks/fork_2/analysis
k=$a/v112-plan
root=$(mktemp -d)
out=$root/report
mkdir "$out"
python3 -IB "$k/trials-Codex.py" "$root/final"
python3 -IB "$k/trials-Codex.py" "$root/next"
for probe in entry evidence cost bindings dispatch authority prefilled
do
    python3 -IB "$k/$probe-Codex.py" "$root/final" "$out"
done
python3 -IB "$k/causes-Codex.py" "$out"
for arm in selected-only selected-pause selected-read
do
    python3 -IB "$k/replay-Codex.py" "$root/final/permission" screen - "$arm"
done
```

The entry harness installs the same deterministic adviser policy on each arm afresh. It makes new action choices from the actual visit state. The [full archive](entry-Codex.json.xz) includes requests to the seller, model stages, active requirements, cart and checkout holds, and receipts. Its `wrong_edit` field denotes unsuitable goods. Separate buyer vetoes are judged by the actual calls in [empty](authority-Codex.json) and [prefilled](prefilled-Codex.json) baskets. [Instrumented payment histories](causes-Codex.json.xz) preserve nested call ordering and before and after values. The [cost experiment](cost-Codex.json) uses five alternating runs at each catalog size. CPU timings vary. Compare operation counts and correctness.

### Retained workloads

Complete regeneration also needs the prior private local response fixtures and the peer corpus. Compatibility adapts the serializer name for the exact scratch digest. The public source corpus is used only for static comparisons. A newer peer corpus can change the team count and comparison list.

```bash
for arm in paired selected
do
    if test "$arm" = paired
    then q=$root/next
    else q=$root/final
    fi
    for panel in revisions approval constraints products contracts full screen
    do
        python3 -IB "$k/replay-Codex.py" "$q" "$panel" - "$arm"
    done
    python3 -IB "$a/v59-build/team-Codex.py" "$q/arms/$arm.py" "$root/public" > "$q/team.txt"
    python3 -IB "$k/replay-Codex.py" "$q" compat ../../local-runs/fork2-v24-2026-12-17/paid "$arm"
    python3 -IB "$a/v71-plan/peer-Codex.py" "$root/features" "$q/arms/$arm.py" > "$q/builder.json"
done
```

[History](history-Codex.json) records the verified compressed result digests for comparison with the scratch outputs, full contract evidence, builder, team and compatibility reports. The initial product replay for the selective invalidation candidate still named the unconditional arm. The digest check rejected that output. The corrected harness evaluated the actual selected source and all comparisons were repeated. Passing a scratch path to `decision-Codex.py` is the evidence-capture mode and writes into its own analysis directory. Use it only in a separate study checkout.
