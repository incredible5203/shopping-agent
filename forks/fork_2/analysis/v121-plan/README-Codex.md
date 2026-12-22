# Reproducing the v120 review and the v121 decision

[Review](review-Codex.md) · [Plan](../../update-plan-agent-v121-Codex-2026-12-22.md) · [Decision and hashes](decision-Codex.json) · [Experiments](experiments-Codex.tsv) · [Mixed failures](failures-Codex.tsv) · [Reply sequence](reply-sequence-Codex.tsv) · [Material interactions](materials-Codex.tsv) · [Remaining price and permission cases](remaining-Codex.tsv)

Run from the private repository root under Python 3.12 with assertions enabled. All programs use local fixtures. The versioned v120 file is the only miner input for the changes. The older v110 reference is used only by historical scorers.

```bash
f=forks/fork_2
a=$f/analysis
p=$a/v120-plan
k=$a/v121-plan
python3 -IB "$a/v120-build/verify-Codex.py" --source
python3 -IB "$k/evidence-Codex.py" --source
python3 -IB "$k/evidence-Codex.py" --read bounded/omission
python3 -IB "$k/evidence-Codex.py" --read bounded/trace --rows
```

The verifier checks the [observation archive](observations-Codex.zip), compressed rows, source identity, case-level comparisons, tables and script hashes. `--source` also reconstructs the decision stage in temporary storage. `--all-sources` rebuilds every stage. A report key is the stage and name without the suffix. `--rows` returns its decompressed records. The mixed-visit reference is `scope/base-visits.rows` overlaid with `scope/selected-visits.rows` from the [prior archive](../v120-plan/observations-Codex.zip). Each new `visits-ARM` contains differences from that frozen reference. For `joint`, `omission`, `conditions` and `air` overlay each arm on the base in that report. Other price panels store complete rows. Use the paired comparison in `history()` for historical records whose original comparator predates v120.

| Stage | Generator | Interpretation |
|---|---|---|
| `first` | `trials-Codex.py` | Unchanged, extraction only, unconditional clearance, six single changes, recording plus release and their combination |
| `second` | `revised-Codex.py` | Isolate one-reply lifetime and positive resumption counter |
| `broad` | `decision-Codex.py` | Distinguish explicit grant and default continuation of a stop. See `broad/rejections` for failed immutable seller gates |
| `kept` | `selected-Codex.py` | Earlier interaction candidate. Rejected after the material experiment. `kept/entry-flow` observes the **base** arm only |
| `stamp` | `cart-Codex.py` | Rejected strict post-grant cart timestamp |
| `guarded` | `protected-Codex.py` | Restrict renewal by extracted requirements. Rejected on an incomplete brief |
| **`bounded`** | **`bounded-Codex.py`** | Final planning reference. Only `bounded/meta → selected` identifies the chosen program |

`selected` is local to each stage. The first six stages preserve diagnostic results, including unsuccessful trials. The complete decision panel is run on the last stage. `bounded/map` provides the revised dependency graph and origins. `bounded/trace` contains method observations and changed local values, recorded before each executed line or on return. `bounded/expiry` includes controlled reads of the cancellation gate with restored state before continuing. `bounded/dispatch` contains the independent 1,288 boundaries and 64 operation checks. `bounded/entry` and `bounded/accounting` record differences against earlier frozen entry and billing records. A successful old comparison can have an empty difference map.

## Replay the decision stage

```bash
root=$(mktemp -d)
q=$root/bounded
out=$root/audit
mkdir -p "$out"
python3 -IB "$k/bounded-Codex.py" "$q"
python3 -IB "$p/history-Codex.py" "$q" "$out" prepare
python3 -IB "$k/replay-Codex.py" "$q" "$out" visits selected --reverse
python3 -IB "$k/controls-Codex.py" "$q" "$out" base previous selected
python3 -IB "$k/extra-Codex.py" "$q" "$out" base previous selected
python3 -IB "$k/joint-Codex.py" "$q" "$out" previous selected lookup
python3 -IB "$k/omission-Codex.py" "$q" "$out" previous selected
python3 -IB "$k/expiry-Codex.py" "$q" "$out" --plain
python3 -IB "$k/map-Codex.py" "$q" "$out" selected
python3 -IB "$k/trace-Codex.py" "$q" "$out"
python3 -IB "$p/trials-Codex.py" "$q" "$out" revisions selected
python3 -IB "$p/controls-Codex.py" "$q" "$out" accounting
python3 -IB "$p/dispatch-Codex.py" "$q" "$out" witness
for mode in entry merchant timing negation holdout conditions price isolated
do
    python3 -IB "$k/confirm-Codex.py" "$q" "$out" "$mode"
done
for mode in increases approval constraints products screen dialogue full
do
    python3 -IB "$p/history-Codex.py" "$q" "$out" "$mode"
done
```

For earlier stages use their own generator with a fresh directory, a fresh output directory and the arm names listed in the archived reports. Run `controls-Codex.py` before the material, omission and expiry variants. `lookup` instruments the single-line fixture during the trial. It is absent from the source program. `--plain` removes the explicit material clause only for the expiry experiment. The late material and omission sets were used in selection. They are regression controls for the next build. Reserve fresh independent cases for that build.
