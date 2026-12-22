# Reproduce the fork_2 v109 investigation

22 December 2026 in Berlin · [Frozen control](../../freeze-agent-v109-Codex-2026-12-22.md) · [Study design](design-Codex.md) · [Findings](review-Codex.md) · [v110 decision](../../update-plan-agent-v110-Codex-2026-12-22.md)

Use isolated Python 3.12.15 with assertions enabled in `private/oro`. No live service or wallet is needed. The compatibility runner reads prior response records locally and stops using a recorded path when the request differs.

## Verify the archived results

```bash
set -eu
a=forks/fork_2/analysis
d=$a/v110-plan
bash "$a/v109-build/replay-Codex.sh" --check
python3 -IB "$d/decision-Codex.py"
for n in index profile routes
do
    python3 -IB "$d/$n-Codex.py" --check
done
for n in transition timing backlog repeat branches duty price-check cross causes effort gates
do
    python3 -IB "$d/$n-Codex.py"
done
```

[The decision](decision-Codex.json) pins the input, trial bytes, individual losses, control observations and comparison files. Use the [field table](state-Codex.tsv), [function index](functions-Codex.tsv), compressed [variables](variables-Codex.tsv.xz) and [conditional loads](conditional-Codex.tsv) for source navigation. The [first incorrect call](timing-Codex.tsv) and [product history](causes-Codex.tsv) can be inspected without running a model.

## Recreate measurements in a disposable checkout

Preserve the file order and fixture construction used by [the product runner](revisions-Codex.py). A JSON object sorted for hashing may enumerate a linked product before the main line if reused as live input. The [timing runner](effort-Codex.py) rebuilds the original insertion order and verifies each full observation. The steps below regenerate evidence files, so run them in a separate checkout with the same peer inventory and local response archives. The variable `u` names a fresh temporary directory.

```bash
set -eu
a=forks/fork_2/analysis
d=$a/v110-plan
u=$(mktemp -d)
mkdir "$u/repeat"
python3 -IB "$d/trials-Codex.py" "$u"
python3 -IB "$d/profile-Codex.py"
python3 -IB "$d/profile-Codex.py" --repeat "$u/repeat"
python3 -IB "$d/repeat-Codex.py" "$u/repeat" --capture
for n in index ledger first routes
do
    python3 -IB "$d/$n-Codex.py"
done
for n in transition timing backlog
do
    python3 -IB "$d/$n-Codex.py" --capture
done
python3 -IB "$d/revisions-Codex.py" initial "$u" base109
python3 -IB "$d/revisions-Codex.py" pilot "$u" base109 compact merged broad reserve language actor eta cancel immediate empty paired bundle unpriced
python3 -IB "$d/revisions-Codex.py" combined "$u" base109 compact merged language actor eta cancel immediate paired bundle
python3 -IB "$d/cross-Codex.py" "$u" base109 bundle
python3 -IB "$d/products-Codex.py" "$u" --capture
for n in causes effort duty price-check
do
    python3 -IB "$d/$n-Codex.py" "$u"
done
for n in branches full screen contracts
do
    python3 -IB "$d/$n-Codex.py" "$u" bundle
done
python3 -IB "$a/v59-build/team-Codex.py" "$u/arms/bundle.py" "$u/public" > "$u/team.txt"
python3 -IB "$a/v71-plan/peer-Codex.py" "$u/features" "$u/arms/bundle.py" > "$u/build.json"
python3 -IB "$d/compat-Codex.py" "$u" ../../local-runs/fork2-v24-2026-12-17/paid
python3 -IB "$d/gates-Codex.py" "$u" --capture
python3 -IB "$d/decision-Codex.py" --capture
```

Compare the deterministic results against the original decision. CPU durations vary across machines. The owner cache can change three read counts with no change in initial state, transitions or actions. Both measurements are retained. The candidate builder checks the local reference inventory and the team runner checks individual entries. Later checkouts may contain additional references. A successful replay creates no numbered release.
