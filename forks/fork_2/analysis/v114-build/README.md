# Local evidence for train v114

[Build review](../../build-log-agent-v114-Codex.md) · [Approved experiments](../v114-plan/README-Codex.md) · [Validation](validation-Codex.json)

Use Python 3.12 from the private repository root. Verification is read-only and needs no external inference.

```bash
f=forks/fork_2
b=$f/analysis/v114-build
python3 -IB "$b/verify-Codex.py"
python3 -IB "$b/profile-Codex.py" "$f/agent_v114.py" --check
python3 -IB "$b/index-Codex.py" "$f/agent_v114.py" --check
```

[Implementation](implement-Codex.py) applies and reverses the five [patches](patch-Codex.json). The independently regenerated [trial family](../v114-plan/trials-Codex.py) reproduces the selected bytes and the [bindings](../v114-plan/bindings-Codex.json.xz) for all arms. The [builder](build-Codex.py) uses the common fork writer and limits how many decoded peer records stay resident. The [freeze wrapper](freeze-Codex.py) requires a committed build and refuses a second freeze.

The full [graph](graph-Codex.json.xz), [flow](flow-Codex.json.xz), [variables](variables-Codex.tsv.xz), [conditional reads](conditional-Codex.tsv), [fields](state-Codex.tsv) and [callers](functions-Codex.tsv) cover the installed program. [The runtime profile](trace-Codex.json) observes 313 of 324 Loom fields. An optional read can observe a missing field. The independent [focused cases](../v114-plan/README-Codex.md) exercise the waiver writes and the initial cart observation. The other ten fields listed there remain outside the broad dynamic coverage.

## Explaining the trace disagreement

Exactly three read counts changed relative to the plan, all in [owner_of](../../agent_v114.py#L3660). The `adopted`, `items` and `owners_seen` reads went from 108,588 each to 107,386. All other sites including writes, initial fields, selected transitions and visit order agree. [Seeded instrumentation](owners-Codex.py) ran the same 1,222 visits with three different Python hash seeds. [Per-visit counts](owners-Codex.json.xz) locate the only caller with different totals at [adopt_labels](../../agent_v114.py#L7713). It builds a set of seller labels, precomputes unowned labels and uses `any` to stop at the first qualifying owner. The iteration order affects the number of repeated lookups. Across seeds 0, 1 and 11 that generator made 6,999, 6,504 and 7,516 lookups. Every recorded visit outcome remained equal. This observation does not establish that different unseen inventories, stale ownership caches or adoption decisions are safe. The installed trace and both raw counters are retained.

The comparison requires fixed seeds only for the diagnostic below. Python isolated mode ignores `PYTHONHASHSEED`. The diagnostic uses `-sP` with the repository's own trusted code and no new packages.

```bash
out=$(mktemp -d)
for seed in 0 1 11
do
    PYTHONHASHSEED="$seed" python3 -BsP "$b/owners-Codex.py" "$out"
done
```

The original run used `--compare` to capture the three archives before the build commit. For a full rebuild use a disposable checkout at the pinned plan, the [retained protocol](../v114-plan/README-Codex.md), a scratch build directory and its sibling `out`. Keep the regenerated controls and bindings in `out`. Run the installed profile and index and repeat them on the distribution. The original build used `verify-Codex.py "$q" --capture` to compare all fresh observations against the pinned decision. Never regenerate over a frozen archive. [Revision](combined-Codex.json.xz), [approval](approval-Codex.json.xz), [combined restrictions](constraints-Codex.json.xz) and [historical digests](history-Codex.json) retain the original successes and failures.
