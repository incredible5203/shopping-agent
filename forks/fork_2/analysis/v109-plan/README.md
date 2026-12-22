# Reproduce the fork_2 v108 investigation and v109 selection

22 December 2026 in Berlin · [Freeze](../../freeze-agent-v108-Codex-2026-12-22.md) · [Design](design-Codex.md) · [Findings](review-Codex.md) · [Decision](../../update-plan-agent-v109-Codex-2026-12-22.md)

Use isolated Python 3.12.15 with assertions enabled in `private/oro`. The replay uses no wallet, live inference service or purchase endpoint. The tests simulate seller actions, buyer replies and model suggestions. The compatibility check reads existing local responses. Its independent comparison stops reuse when a request changes.

## Check preserved results

```bash
set -eu
a=forks/fork_2/analysis
d=$a/v109-plan
bash "$a/v108-build/replay-Codex.sh" --check
python3 -IB "$d/decision-Codex.py"
for n in index profile routes
do
    python3 -IB "$d/$n-Codex.py" --check
done
for n in transition timing repeat branches causes fees backlog quantity products expanded gates
do
    python3 -IB "$d/$n-Codex.py"
done
python3 -IB "$d/expanded-Codex.py" --wide
python3 -IB "$d/gates-Codex.py" --complete
python3 -IB "$d/gates-Codex.py" --scale
for n in pilot comparison confirm final scale
do
    python3 -IB "$d/dialogue-Codex.py" "$n"
done
for n in first-price bound prices verified combined scaled
do
    python3 -IB "$d/price-Codex.py" "$n"
done
for n in context strict actors final-actors final-scope scale-actors scale-scope
do
    python3 -IB "$d/context-Codex.py" "$n"
done
```

The decision check regenerates the proposed bytes in memory, checks named syntax boundaries and matches each evidence file to its digest. Supply `--installed` only while both working files are still v108. The individual checks above also recompute summaries from compressed observations. To look up a field or follow local flow, use

```bash
python3 -IB "$d/index-Codex.py" Loom.pay_term
python3 -IB "$d/index-Codex.py" --flow phrase
```

## Repeat the experiments

Use a disposable checkout of this decision with the original local fixtures. Capture commands write review files under this directory. File order, Python version and the linked-product item insertion order matter. The installed control was checked against the numbered bytes before the final choice. The primary profile can also be generated from the numbered file.

```bash
set -eu
a=forks/fork_2/analysis
d=$a/v109-plan
u=$(mktemp -d)
mkdir -p "$u/repeat"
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
python3 -IB "$d/dialogue-Codex.py" pilot "$u" base108 compact wait prefer waive pause restart fee defer resume basket paired both suite
python3 -IB "$d/dialogue-Codex.py" comparison "$u" base108 basket both suite
python3 -IB "$d/dialogue-Codex.py" confirm "$u" base108 buyer ready
python3 -IB "$d/price-Codex.py" first-price "$u" base108 compact limit final money joint linked
python3 -IB "$d/price-Codex.py" bound "$u" base108 direct both together
python3 -IB "$d/price-Codex.py" prices "$u" base108 both suite
python3 -IB "$d/price-Codex.py" verified "$u" base108 release subject buyer ready
python3 -IB "$d/context-Codex.py" context "$u" base108 suite
python3 -IB "$d/context-Codex.py" strict "$u" base108 speaker single buyer ready
python3 -IB "$d/context-Codex.py" actors "$u" base108 suite ready
for n in fees branches causes quantity
do
    python3 -IB "$d/$n-Codex.py" "$u"
done
python3 -IB "$d/products-Codex.py" "$u"
python3 -IB "$d/expanded-Codex.py" "$u"
python3 -IB "$d/expanded-Codex.py" "$u" --wide
python3 -IB "$d/dialogue-Codex.py" final "$u" base108 complete
python3 -IB "$d/dialogue-Codex.py" scale "$u" base108 scale
python3 -IB "$d/price-Codex.py" combined "$u" base108 complete
python3 -IB "$d/price-Codex.py" scaled "$u" base108 scale
for t in actors scope
do
    python3 -IB "$d/context-Codex.py" "final-$t" "$u" base108 complete
    python3 -IB "$d/context-Codex.py" "scale-$t" "$u" base108 scale
done
for arm in suite ready complete scale
do
    python3 -IB "$d/full-Codex.py" "$u" "$arm"
    python3 -IB "$d/screen-Codex.py" "$u" "$arm"
done
for n in retained legacy sellers
do
    python3 -IB "$d/retention-Codex.py" "$u" "$n" --suite --capture
    python3 -IB "$d/retention-Codex.py" "$u" "$n" --capture
done
for n in retained sellers
do
    python3 -IB "$d/retention-Codex.py" "$u" "$n" --complete --capture
    python3 -IB "$d/retention-Codex.py" "$u" "$n" --scale --capture
done
for arm in ready complete scale
do
    python3 -IB "$a/v59-build/team-Codex.py" "$u/arms/$arm.py" "$u/public" > "$u/team.txt"
    python3 -IB "$a/v71-plan/peer-Codex.py" "$u/features" "$u/arms/$arm.py" > "$u/build.json"
    python3 -IB "$d/compat-Codex.py" "$u" ../../local-runs/fork2-v24-2026-12-17/paid "--$arm"
    python3 -IB "$d/gates-Codex.py" "$u" "--$arm"
done
python3 -IB "$d/decision-Codex.py"
```

The independent runs used peer feature directories built from the locally available reference sources. The public and team comparison inventories changed during the investigation. The recorded checks identify the reference counts for each trial. A later checkout may add peers and produce different comparison records. Run fresh cache builds with the same checkout. A new measurement of field reads may differ at the owner cache. Compare initial values, access sites, recorded transitions and results before drawing conclusions. The decision digest binds the archived run. The scripts do not install a trial, allocate a version or authorize a live test.
