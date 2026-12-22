# Reproduce the v126 review

22 December 2026 in Berlin · [Decision](../../update-plan-agent-v127-Codex-2026-12-22.md) · [Analysis](review-Codex.md) · [Evidence manifest](decision-Codex.json) · [Observations](observations-Codex.zip)

Use isolated Python 3.12 with assertions enabled in the private repository. No paid calls, credentials, store access or submission commands are used. The historic seller and model transports are local fixtures. The agent bytes for every intervention are generated only in scratch. The verification command checks frozen files at their commit, the build validation, previous data, every new case digest, the decision and the reconstructed programs.

```bash
f=forks/fork_2
a=$f/analysis
d=$a/v126-build
n=$a/v126-plan
y=$a/v127-plan
p=$a/v122-plan
x=$f/agent_v126.py
python3 -IB "$d/verify-Codex.py" --source
python3 -IB "$d/index-Codex.py" "$x" --check
python3 -IB "$y/evidence-Codex.py" --source
```

## Re-run all interventions

Use the [build instructions](../v126-build/README-Codex.md) to reproduce the 58 historic comparisons. For this review the first runs used the checked distribution. Candidate generation, quantity, observed entry paths, stock controls and unit decisions were also checked against the numbered bytes. The following replay starts directly at that file. Keep the directory until all checks finish.

```bash
set -eu
t=$(mktemp -d)
u=$t/future
o=$t/results
q=$t/stock
s=$t/seen
i=$t/intent
r=$t/intent-results
mkdir -p "$o" "$s" "$r"
python3 -IB "$y/trials-Codex.py" "$x" "$u"
python3 -IB "$y/stock-Codex.py" "$x" "$q"
python3 -IB "$y/intent-Codex.py" "$x" "$i" "$r"
python3 -IB "$y/measure-Codex.py" "$u" "$o"
python3 -IB "$y/contexts-Codex.py" "$u" "$o"
python3 -IB "$y/watch-Codex.py" "$u" "$o"
python3 -IB "$y/cost-Codex.py" "$u" "$o"
python3 -IB "$y/rates-Codex.py" "$u" "$o"
python3 -IB "$y/inspect-Codex.py" "$u" "$o"
python3 -IB "$a/v125-plan/money-Codex.py" "$u" "$o" combined proof
python3 -IB "$y/challenge-Codex.py" "$q" "$s"
python3 -IB "$y/provenance-Codex.py" "$u" "$o" "$s"
python3 -IB "$y/quantity-Codex.py" "$i" "$r"
python3 -IB "$y/aliases-Codex.py" "$i" "$r"
python3 -IB "$y/holdout-Codex.py" "$i" "$r"
python3 -IB "$y/isolated-Codex.py" "$i" "$r"
python3 -IB "$y/isolated-Codex.py" "$i" "$r" entry orders more edge transfer tariffs validation
python3 -IB "$y/relations-Codex.py" "$u" "$o" drop parse scalar typed combined proof
python3 -IB "$y/relations-Codex.py" "$q" "$s" stock unique both
python3 -IB "$y/relations-Codex.py" "$i" "$r" count multi joined suffix clause
python3 -IB "$p/mixed-Codex.py" "$u" "$o" base combined proof
python3 -IB "$p/mixed-Codex.py" "$q" "$s" both
python3 -IB "$p/mixed-Codex.py" "$i" "$r" count joined suffix clause
python3 -IB "$n/direction-Codex.py" "$u" "$o" combined proof
python3 -IB "$n/direction-Codex.py" "$q" "$s" stock unique both
python3 -IB "$n/direction-Codex.py" "$i" "$r" count joined suffix clause
python3 -IB "$p/cross-Codex.py" "$u" "$o" combined proof
python3 -IB "$p/cross-Codex.py" "$q" "$s" stock unique both
python3 -IB "$p/cross-Codex.py" "$i" "$r" count joined suffix clause
for panel in air conditions
do
  python3 -IB "$p/panels-Codex.py" "$u" "$o" "$panel" combined proof
  python3 -IB "$p/panels-Codex.py" "$q" "$s" "$panel" both
  python3 -IB "$p/panels-Codex.py" "$i" "$r" "$panel" count joined suffix clause
done
```

Compare every report and raw digest against the committed archive. Use `python3 -IB "$y/evidence-Codex.py" "$t" --capture --source` only in a disposable checkout to rebuild the evidence bundle. All scripts require the corresponding earlier review files.

```bash
python3 -IB - "$y" "$t" <<'PY'
from pathlib import Path
import runpy,sys,zipfile,json
k,t=map(Path,sys.argv[1:])
v=runpy.run_path(str(k/'evidence-Codex.py'))
with zipfile.ZipFile(v['archive'])as z:
    for group,(folder,out,names)in v['groups'].items():
        meta=json.loads(z.read(group+'/meta.json'))
        assert meta==json.loads((t/folder/'meta.json').read_bytes())
        for n in names+['relations-'+a for a in meta if a!='base']:
            p=t/out/(n+'-Codex.json')
            c=json.loads(p.read_bytes())
            assert c==json.loads(z.read(group+'/'+n+'.json')),n
            assert v['sha'](p.with_suffix('.json.xz').read_bytes())==c['archive'],n
PY
```

## Reading individual cases

[Experiments](experiments-Codex.tsv) lists complete and overlapping slices. A dash means the runner does not expose a metric. The older crossed studies use a counter of cases with increased use. The quantity and tariff studies give absolute totals. [Effects](effects-Codex.tsv) lists individual changed records in the intent, quantity, stock and duplicate-tool trials. [Residuals](residuals-Codex.tsv) contains failing frozen cases in the named earlier panels. Its source column points into the [prior observations](../v126-plan/observations-Codex.zip), joining `rows.base` with `rows.combined` by case. These are overlapping panels, not a population rate.

For any report in the new archive, use `v['rows'](z,'intent/quantity')` inside the Python block above. Full observations are stored once under `rows/<archive SHA-256>.xz`. The 14 `relations-*` reports contain the graph, field facts, flow and mapping of every prior binding including deletions, additions and nested names. The directly readable [field joins](dependencies-Codex.tsv) and [binding joins](bindings-Codex.tsv.xz) compare the numbered control with the count and procedure trial only. [The frozen inventory](../v126-build/README-Codex.md) documents the source variables and instrumentation limits. Dynamic mapping keys and actual values remain limited to the recorded interfaces and visits.
