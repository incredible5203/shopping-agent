# Reproduce the frozen v122 review and v123 trials

Use Python 3.12 with assertions enabled in the private repository. [Decision](../../update-plan-agent-v123-Codex-2026-12-22.md) · [Review](review-Codex.md) · [Manifest](decision-Codex.json) · [Experiments](experiments-Codex.tsv) · [Effects](effects-Codex.tsv) · [Observations](observations-Codex.zip)

## Check the evidence without running the seller simulation

```bash
f=forks/fork_2
a=$f/analysis
p=$a/v122-plan
k=$a/v123-plan
python3 -IB "$a/v122-build/verify-Codex.py" --source
python3 -IB "$k/evidence-Codex.py" --source
```

The second check reads the numbered source at the freeze commit, validates the build evidence, regenerates every trial program in a temporary directory, verifies the archive, checks the selected and adverse results, and reconstructs both tables and the manifest. No live service or inference key is used. It checks stored observations. Run the separate commands below to repeat the actual simulations.

## Read the records

The archive has 127 report cards with content-addressed compressed observations, trial manifests and a local comparison log. Report paths are `group/panel.json` and the matching compressed rows are `rows/<archive>.xz`. The same arm name in another program group can denote a different trial. Use `groups` in the decision manifest. `choice` and `last` are the selected reference, `checked` and `retest` its predecessor. `out`, `scoped` and `separate` study reply semantics. `order` and `corrected` study routing. `probes` and `proved` cover seller state, cart edits and renewal. The rejected first routing run used a trial label that could trigger a fixture hook. It is omitted. `corrected/orders` sends the same neutral runner label on every arm.

```bash
python3 -IB - "$k" <<'PY'
from pathlib import Path
import runpy,sys,zipfile
e=runpy.run_path(str(Path(sys.argv[1])/'evidence-Codex.py'))
with zipfile.ZipFile(e['archive']) as z:
    case='limited/scheduled/pump/delta/True'
    d=e['raw'](z,'choice/entry')
    print(d['inputs'][case])
    for arm in ('base','combined'):
        v=d['rows'][arm][case]
        print(arm,v['messages'],v['errors'],v['end'],v['charge'],len(v['prompts']))
        print([i for i in v['events'] if i[0] in ('read','answer')])
        print([x for x in d['paths'][arm+'/'+case] if x[0]=='apply_instruction' and x[1]=='return'])
PY
```

`experiments` has 369 summary rows. `effects` contains 6,369 case comparisons, including remaining failures, internal changes and adverse counterexamples. A missing row on a sparse material arm inherits the control. `gain` counts a formerly failing case made correct. `lost` counts a formerly correct case made incorrect. `new_errors` also detects a new error on a previously failing case. An edit and a payment can overlap. Merchant `wrong` counts wrongful dispatches. A blocked valid action is a separate error. Price-panel `permission` combines missing approval and exceeding a limit. The direct stub records proposed requests. Only accounted runs measure simulated spend. A dash denotes an unavailable metric. Cases and panels overlap.

The entry seller charges 503 cents for one 471-cent line plus 32 cents in fees. Its scripted customer replies “No preference.” to an unrelated question. See [episodes](../v119-architecture/episodes-Codex.py) for the approval-question detector and receipt rules, and [resources](../v119-build/resources-Codex.py) for the reactive accounting transport. A changed proposal is evaluated afresh. Model answers are scripted, and prompt hashes identify the first changed request. The direct and accounted proposers differ. The high tariff can stop the agent before a problematic decision.

The complete candidate scope graph, flow, index, bindings and field facts are in `choice/relations-combined`. For each intermediate program the archive retains the full old-name mapping, new names, line correspondence, graph metrics and original payload digest. Regenerate its full graph with [relations](relations-Codex.py). The map keys distinguish scope, starting line and repeated nested scopes. See [the v122 inventory](../v122-build/README-Codex.md) for all control definitions, dynamic evidence and historical references.

## Regenerate trial sources and repeat the selected panels

```bash
root=$(mktemp -d)
python3 -IB - "$k" "$root" <<'PY'
from pathlib import Path
import runpy,sys
e=runpy.run_path(str(Path(sys.argv[1])/'evidence-Codex.py'))
root=Path(sys.argv[2])
e['prepare'](root)
for group in e['folders']:
    (root/group).mkdir()
PY
q=$root/pick
out=$root/choice
for name in wording holdout unseen challenge ceiling fresh negation extra
do
    python3 -IB "$k/replies-Codex.py" "$q" "$out" "$name" share combined
done
python3 -IB "$k/unseen-Codex.py" "$q" "$root/last" share combined
python3 -IB "$k/entry-Codex.py" "$q" "$out"
python3 -IB "$k/order-Codex.py" "$q" "$out" combined
python3 -IB "$k/validation-Codex.py" "$q" "$out" combined
python3 -IB "$k/tariffs-Codex.py" "$q" "$out" share combined
for name in entry timing expiry
do
    python3 -IB "$k/controls-Codex.py" "$q" "$out" "$name"
done
for name in air conditions transition joint omission
do
    python3 -IB "$p/panels-Codex.py" "$q" "$out" "$name" share combined > "$out/$name.log"
done
python3 -IB "$p/cross-Codex.py" "$q" "$out" share combined > "$out/cross.log"
python3 -IB "$p/merchants-Codex.py" "$q" "$out" share combined
python3 -IB "$p/retry-Codex.py" "$q" "$out"
python3 -IB "$p/mixed-Codex.py" "$q" "$out" combined share
python3 -IB "$k/isolated-Codex.py" "$q" "$out"
python3 -IB "$k/relations-Codex.py" "$q" "$out" combined share
python3 -IB "$a/v59-build/team-Codex.py" "$q/arms/combined.py" "$root/features" > "$out/team.txt"
```

The original v122 isolation check required every state to equal the old program. It flagged the retained price terms. The [updated check](isolated-Codex.py) accepts only a missing-to-original ceiling change in 64 cases and requires every other value, action, contact, effort and result to match. It then imports each of eleven stores separately and requires exact equality with the new mixed run. The report counts 252 such snapshots. The timing and later panels separately contain eight and 32 changed observations with the same correct outcomes.

## Reproduce the most important adverse controls

```bash
for name in fresh wording holdout challenge ceiling negation unseen extra
do
    python3 -IB "$k/replies-Codex.py" "$root/next" "$root/out" "$name" share sticky term suspend combined
    python3 -IB "$k/replies-Codex.py" "$root/next" "$root/scoped" "$name" economy release defer careful
done
python3 -IB "$k/unseen-Codex.py" "$root/next" "$root/separate" combined release careful
python3 -IB "$k/unseen-Codex.py" "$root/proposed" "$root/retest" share combined
python3 -IB "$k/order-Codex.py" "$root/ordered" "$root/corrected" reserve veto cap pair combined
python3 -IB "$k/validation-Codex.py" "$root/ordered" "$root/order" combined
r=$root/alternatives
python3 -IB "$k/diagnostics-Codex.py" "$root/proposed" "$r" "$root/probes"
python3 -IB "$k/proof-Codex.py" "$r"
python3 -IB "$p/mixed-Codex.py" "$r" "$root/probes" flush renew empty
python3 -IB "$p/merchants-Codex.py" "$r" "$root/probes" blind empty
python3 -IB "$p/cross-Codex.py" "$r" "$root/probes" blind empty
for name in joint omission
do
    python3 -IB "$p/panels-Codex.py" "$r" "$root/probes" "$name" renew empty
    python3 -IB "$p/panels-Codex.py" "$r" "$root/proved" "$name" proved
done
for name in challenge extra
do
    python3 -IB "$k/replies-Codex.py" "$r" "$root/probes" "$name" renew
    python3 -IB "$k/replies-Codex.py" "$r" "$root/proved" "$name" proved
done
python3 -IB "$p/panels-Codex.py" "$r" "$root/proved" transition proved
python3 -IB "$k/relations-Codex.py" "$root/next" "$root/out" share sticky term suspend combined
python3 -IB "$k/relations-Codex.py" "$root/next" "$root/scoped" release defer economy careful
python3 -IB "$k/relations-Codex.py" "$root/ordered" "$root/corrected" reserve veto cap pair combined
python3 -IB "$k/relations-Codex.py" "$r" "$root/probes" blind renew empty flush proved
```

For the predecessor use `q=$root/proposed` and `out=$root/checked` in the selected replay, writing the independent phrases to `retest` and omitting the new orders, tariff and validation panels. For `ordered` the original supplementary controls used `combined` alone on air, conditions, transition, joint, omission, wording, holdout, challenge, fresh, mixed, relations and accounted resources. Use the original [strict isolated comparison](../v122-plan/isolated-Codex.py) there. The proposal and all test variants live only in scratch space. The evidence collector's `--capture` option rewrites the repository archive and is reserved for a new full study.
