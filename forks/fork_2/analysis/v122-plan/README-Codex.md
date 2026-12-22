# Reproduce the v121 review and v122 proposal

Run from the private repository with Python 3.12 and assertions enabled. [Decision record](decision-Codex.json) pins the input, source generator files, 45 reports, [case comparisons](effects-Codex.tsv), [experiment table](experiments-Codex.tsv) and [observation archive](observations-Codex.zip). The original seller ledgers and input decks remain local. The tests generate responses afresh from each scripted policy. The accounting fixture simulates inference usage. No network calls or live model responses are involved.

```bash
f=forks/fork_2
a=$f/analysis
k=$a/v122-plan
python3 -IB "$a/v121-build/verify-Codex.py" --source
python3 -IB "$k/evidence-Codex.py" --source
python3 -IB "$k/evidence-Codex.py" --read limit/resources
python3 -IB "$k/evidence-Codex.py" --read limit/cross --rows
```

`--read` prints the summary. Add `--rows` to inspect the compressed observations. In the condition, air, joint, omission and cross reports, overlay a trial's changed rows on `rows.base`. The entry and mixed summaries use differences. The full entry rows and traced calls are in `limit/resources`. The unmodified 3,880 controls are reconstructed by [mixed-Codex.py](mixed-Codex.py) from the earlier archives and checked against the exact v121 treatment digest. `limit/isolated` contains the matching per-store digests. In `limit/relations-combined`, `origin` gives each prior binding, target scopes and binding flags, `added` gives additional names, and `graph, flow, fields, index` describe the resulting program. Other mappings retain the crosswalk and the full report digest. Recreate the intermediate full graphs with [relations-Codex.py](relations-Codex.py).

## Regenerate disposable experiments

```bash
root=$(mktemp -d)
q=$root/next
mkdir -p "$root/out" "$root/scoped" "$root/limit"
python3 -IB "$k/trials-Codex.py" "$f/agent_v121.py" "$q"
python3 -IB "$k/bounded-Codex.py" "$q"
python3 -IB "$k/authority-Codex.py" "$q"

for stage in out scoped limit
do
    dest=$root/$stage
    case "$stage" in
      out) arms=(share restore guard joined read) ;;
      scoped) arms=(factor linked selected) ;;
      limit) arms=(term combined) ;;
    esac
    if test "$stage" = limit
    then
        python3 -IB "$k/authority-Codex.py" "$q" "$dest" term selected combined
    else
        python3 -IB "$k/panels-Codex.py" "$q" "$dest" challenge "${arms[@]}"
    fi
    for panel in air conditions transition joint omission
    do
        python3 -IB "$k/panels-Codex.py" "$q" "$dest" "$panel" "${arms[@]}" > "$dest/$panel.log"
    done
    python3 -IB "$k/merchants-Codex.py" "$q" "$dest" "${arms[@]}"
    python3 -IB "$k/relations-Codex.py" "$q" "$dest" "${arms[@]}"
done
python3 -IB "$k/cross-Codex.py" "$q" "$root/scoped" factor restore linked selected > "$root/scoped/cross.log"
python3 -IB "$k/cross-Codex.py" "$q" "$root/limit" term combined > "$root/limit/cross.log"
python3 -IB "$k/mixed-Codex.py" "$q" "$root/out" joined share
python3 -IB "$k/mixed-Codex.py" "$q" "$root/scoped" selected factor
python3 -IB "$k/mixed-Codex.py" "$q" "$root/limit" combined
for panel in entry merchant
do
    python3 -IB "$a/v121-plan/confirm-Codex.py" "$q" "$root/scoped" "$panel"
done
python3 -IB "$k/isolated-Codex.py" "$q" "$root/limit"
python3 -IB "$k/entry-Codex.py" "$q" "$root/limit" factor restore linked selected combined
python3 -IB "$k/retry-Codex.py" "$q" "$root/limit"
```

The commands use Bash arrays. The one-time evidence collection additionally used `evidence-Codex.py --capture "$root" --source`. That option replaces the study records and is unnecessary for normal verification.

| Stage | Programs and interpretation |
|---|---|
| `out` | `base` is frozen v121. `share` extracts five repeated computations. `restore` changes only the wish barrier. `guard` tests a broad product veto. `joined` combines the latter two on the shared source. `read` adds a detail lookup. The broad approaches are rejected. |
| `scoped` | `factor` also factors the default ending check and the original and filtered terms for search. `linked` introduces the narrower evidence and movement guard. `selected` adds literal recovery. |
| `limit` | `term` changes only the combined approval and payment reply. `combined` is the proposed complete source. `cut` in the retry test changes the suggestion policy to stop after two attempts. It is an adverse control. |

Additional inputs include 384 independent combinations of full or sparse detail, set or delta quantity, shared or distinct ending tools, direct or fallback exit, two properties, a match or conflict, a model wish or none and three buyer decisions. The new wording panel uses nine response types, three prices, two detail levels and two exit routes. The alternative-item panel independently scores forbidden edits and the final receipt. Read [the review](review-Codex.md) for what each panel can and cannot show.
