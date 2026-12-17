# Reproducing the v28 residual review

[Main review](../../review-agent-v28-residual-Codex-2026-12-17.md) · [Protocol](protocol-Codex.md) · [Original scope](scope-notes-Codex.md) · [Reply state](reply-notes-Codex.md) · [Conditional amounts](price-notes-Codex.md)

The audit uses the recorded data and a frozen v27 file. It also checks the live working and distribution files when `--working` is set. Run from `private/oro` with CPython 3.12 and assertions enabled. Omit `--working` after the working version advances. A successful audit means the evidence is consistent, including the recorded failures.

```bash
set -eu
R=forks/fork_2/analysis/v28-residual
P=forks/fork_2/analysis/v28-plan
T=$(mktemp -d)
A="$T/arms"
python3 -IB "$R/audit-Codex.py" --working
```

## Reconstruct the disposable trials

`source` reads the committed integrated source and distribution. The first 16 entries cover all subsets of original scope, conditional price, delivered reply and the broad gate shortcut. `approval` adds eight entries for the narrower gate. `refine` builds all seven nonempty subsets of intake, term retention and revocable grant changes on `sprh`. Each manifest includes the digest, size, remaining room and changed methods relative to that stage. Copies belong in a fresh temporary directory. These files are local experiments.

```bash
for k in source approval refine; do
  python3 -IB "$R/$k-Codex.py" "$A" > "$T/$k.json"
  cmp "$T/$k.json" "$R/$k-Codex.json"
done
python3 -IB "$R/audit-Codex.py" --working "$A"
```

## Local stores and fresh sequences

The [scope](scope-protocol-Codex.md), [price](price-protocol-Codex.md) and [reply](reply-protocol-Codex.md) protocols describe the independent alternatives. The [edit study](scope-edits-Codex.py) tests existing and empty baskets with direct and automatic completion. [Gate observations](gate-study-Codex.py) include a forced read that must survive a compound duty. [Sequence inputs](sequence-Codex.py) combine two initial contexts, three thresholds, ten conversations, two basket sizes and two endings. The [state intervention](sequence-state-Codex.py) uses the known meaning of each fixture. The separate [parser trial](refine-Codex.py) sees only the inputs available to the agent. [Approval boundary](approval-boundary-Codex.py) tests a remaining failure with two deliberately different state interventions.

```bash
for k in scope-study scope-edits reply-state price-check; do
  python3 -IB "$R/$k-Codex.py" "$A/base.py" > "$T/$k.json"
done
python3 -IB "$R/reply-check-Codex.py" "$A/base.py" chosen,pengra,b,x,p,n,g,r,e > "$T/reply-check.json"
for k in gate-study endpoint sequence sequence-state approval-boundary; do
  python3 -IB "$R/$k-Codex.py" "$A" > "$T/$k.json"
done
for k in scope-study scope-edits reply-state price-check reply-check gate-study endpoint sequence sequence-state approval-boundary; do
  cmp "$T/$k.json" "$R/$k-Codex.json"
done
```

## Offline checks using private local archives

The following commands require the previously recorded fixtures. They read archived responses and local simulated stores. They never call a paid model or a submission endpoint. The 74-record profile uses the v27 recordings. Its decision keys are shortened hashes of the existing review key. The profiler measures returns of matching method bodies and does not re-invoke them. Empty pools count observed calls. An absent profile entry alone is insufficient to exclude every decorated or indirect route.

```bash
D24=../../local-runs/fork2-v24-2026-12-17/paid
D25=../../local-runs/fork2-v25-2026-12-17/paid
D26=../../local-runs/fork2-v26-2026-12-17/paid
D27=../../local-runs/fork2-v27-2026-12-17/paid
python3 -IB "$R/history-Codex.py" "$A/base.py" "$D27" > "$T/history.json"
python3 -IB "$R/basket-Codex.py" "$A" "$D27" > "$T/basket.json"
python3 -IB "$R/cross-Codex.py" "$A" "$D26" 5 > "$T/full.json"
python3 -IB "$R/cross-Codex.py" "$A" "$D26" 5 strict > "$T/strict.json"
python3 -IB "$R/refine-check-Codex.py" "$A" "$D26" 5 > "$T/refine-check.json"
for k in sprg sprh itv; do
  case "$k" in
    sprg) prefix=; names=base,spg,sprg ;;
    sprh) prefix=final-; names=base,spr,sprh ;;
    itv) prefix=refined-; names=base,itv ;;
  esac
  python3 -IB "$P/gates-Codex.py" "$A/$k.py" "$T/check-$k" "$D24" > "$T/${prefix}gates.json"
  python3 -IB "$P/replay-Codex.py" "$A" "$names" 5 "$D27" "$D26" "$D25" "$D24" > "$T/${prefix}replay.json"
  if test "$k" != sprg; then
    python3 -IB "$R/paired-Codex.py" "$A/$k.py" "$T/pair-$k" "$D25" > "$T/${prefix}paired.json"
  fi
done
for k in history basket full strict refine-check gates final-gates refined-gates replay final-replay refined-replay paired refined-paired; do
  cmp "$T/$k.json" "$R/$k-Codex.json"
done
```

The comparison at each stage checks source hashes. `full` and `strict` compare every row to integrated v28. `refine-check` compares the seven later trials to `sprh` and repeats its endpoint comparison directly against v28. `changes` retains identifiers and flags. `inspect` records changes requiring explanation. Examine the original records before interpreting a cost or action count, since the older fixtures expose different fields. In particular, zero for an unavailable field in an aggregate is not an estimate of actual spend. Preserve every negative control and compare each family independently. Several families overlap.

The [replay runner](../v28-plan/replay-Codex.py) stops at divergence. A complete matching path inherits the recorded verdict. Prefixes remain ungraded beyond the first difference. The [paired runner](paired-Codex.py) supplies candidate identity and the integrated reference to existing comparisons. Its seed set depends on the source digest. Compare within each pair. The static team corpus may grow, and asynchronous request ordering can affect a replay. Investigate any mismatched report before accepting a rerun.
