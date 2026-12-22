# Reproducing the post-freeze study

[Review](review-Codex.md) · [Decision](../../update-plan-agent-v120-Codex-2026-12-22.md) · [Program and evidence hashes](decision-Codex.json) · [All mixed failures](failures-Codex.tsv) · [Reply states](reply-sequence-Codex.tsv) · [Trial summary](experiments-Codex.tsv) · [Field paths](exposure-Codex.tsv)

Use the private repository root and Python 3.12 with assertions enabled. The fastest check verifies the [archived observations](observations-Codex.zip), scores, script and table hashes. The source option reconstructs the disposable programs in a temporary directory, including each rejected trial. All programs start from frozen v119. These scripts use local seller and model fixtures.

```bash
f=forks/fork_2
a=$f/analysis
p=$a/v120-plan
python3 -IB "$a/v119-build/verify-Codex.py" --source
python3 -IB "$p/evidence-Codex.py" --source
python3 -IB "$p/evidence-Codex.py" --read scope/selected-visits
python3 -IB "$p/evidence-Codex.py" --read choice/interaction --rows
python3 -IB "$p/evidence-Codex.py" --read first/entry-flow --rows
```

The evidence file contains JSON reports and content-addressed XZ payloads. `--read` uses the report key without a file suffix. `--rows` returns its decompressed records. `first` tests the separate price, denial, copy and direction changes. `second` widens copy scope and protects negation. `third` rechecks arrival and strict-price interactions. `choice` protects both the price and the existing owner of copied text. A separate set then found 16 new payments in `choice`. The `scope` stage restores the existing payment decision as well as its limit on the tested negations. The name `selected` is local to each stage. Only `scope/meta → selected` is the proposed build. `scope/base-visits` stores all input cases and frozen results. Apply a trial's changed rows over these by key. For `air` and `conditions` apply that stage's selected rows over its base rows. The revision deltas overlay v119's combined observations. Historical panel deltas have an older shared reference. The verifier compares both overlays before attributing changes to the proposal.

| Evidence key | Use |
|---|---|
| `first/entry-flow` | Complete function entry and return snapshots on v119, including seller actions and intermediate state |
| `scope/trace-pairs` | The two selected store and ending combinations per mixed conversation, scoped locals and event snapshots |
| `scope/dependencies`, `scope/bindings` | Source graph, possible load origins, defaults, keys, moved sites and every old or new binding by scope |
| `choice/interaction`, `choice/price-interaction` | Independent counter ownership and price tests with both remedies separated |
| `choice/negation`, `scope/negation` | First authorization, prior delay, stop, grant, later grant, seller or failed contact and spacing with three prices. In the final stage `previous` is the rejected price-only variant and `repriced` requires a grant on the immediately preceding turn |
| `scope/ceiling`, `scope/unseen`, `scope/holdout` | The 192 earlier cases, 240 development cases and 288 additional cases that exposed a further regression |
| `scope/dispatch`, `scope/increase`, `scope/subcent` | The 1,288 boundaries, 64 operation checks, six read policies across 45 edits and 70 price comparisons |
| `scope/entry`, `scope/accounting` | Differences from the archived v119 entry and billing records. Empty per-arm maps indicate exact equality |
| `scope/approval`, `scope/constraints`, `scope/dialogue`, `scope/full-selected`, `scope/products`, `scope/screen-selected` | Earlier independent scorers, including effect timing and changes in state |
| `second/screen-selected`, `third/screen-selected` | The rejected stages each failed the original write-preservation assertion after saving the results |

## Repeat the preferred intervention from scratch

```bash
root=$(mktemp -d)
q=$root/scope
out=$root/bound
python3 -IB "$p/scope-Codex.py" "$q" "$out" build
python3 -IB "$p/history-Codex.py" "$q" "$out" prepare
python3 -IB "$p/scope-Codex.py" "$q" "$out" panels base selected
python3 -IB "$p/scope-Codex.py" "$q" "$out" revisions selected
for mode in bindings ceiling conditions isolated trace
do
    python3 -IB "$p/scope-Codex.py" "$q" "$out" "$mode"
done
for mode in entry merchant witness
do
    python3 -IB "$p/dispatch-Codex.py" "$q" "$out" "$mode"
done
for mode in accounting timing decimal
do
    python3 -IB "$p/controls-Codex.py" "$q" "$out" "$mode"
done
for name in dependencies holdout negation
do
    python3 -IB "$p/$name-Codex.py" "$q" "$out"
done
for mode in increases approval constraints products screen dialogue full
do
    python3 -IB "$p/history-Codex.py" "$q" "$out" "$mode"
done
```

For the alternative designs use `trials-Codex.py` with `plan/results`, `revised-Codex.py` with `revised/decision` and `final-Codex.py` with `verified/final` as the two sibling directories. Each generator supports `build`, `bindings`, `ceiling`, `conditions`, `panels base selected` and `revisions selected`. Run `panels interval spacing dialogue polarity` for the second and `panels arrival guarded repriced dialogue` for the third after their base visits exist. The third-stage held-back comparison uses the first-stage proposal as `previous`. The fourth stage uses `choice-Codex.py` with `locked/proof` and reloads the second-stage proposal under that name. To reproduce the two counter and price comparisons, run `interactions-Codex.py` with the fourth stage directories. Use `negation-Codex.py` for both the fourth and fifth stages. The fifth stage compares against the fourth. Input generators are recreated for each panel run because an older fixture replaces its example provider during construction. The frozen observations must match before treatment.

The 240-case development set was used in later design. Its explicit full-order cancellation has an edit prohibition. The 288-case set exposed the negated-cancellation loss and was also used for repair. The extra 96 negation cases also informed the final design. None of these panels is an untouched estimate of future performance. The unit and numeric probes compare against fixture policies. Their expected values have no path to the candidate source. No script installs a new working miner or sends an external request.
