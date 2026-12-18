"""Selection trials for v36. Optional external combined files must reproduce all selected panel observations."""
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import runpy
import sys

HERE=Path(__file__).resolve().parent
A=runpy.run_path(str(HERE/"choice-cause-Codex.py"))
C=A["C"]
S=runpy.run_path(str(HERE/"choice-shop-Codex.py"))
V=runpy.run_path(str(HERE/"choice-public-Codex.py"))
L=runpy.run_path(str(HERE/"choice-legacy-Codex.py"))
PIN=HERE/"choice-trial-Codex.json"

def digest(data):
    return sha256(json.dumps(data,sort_keys=True).encode()).hexdigest()

def observations(path):
    agent=A["F"]["load"](str(path))
    return dict(book=A["book"](agent),clock=S["rows"](agent),vase=V["rows"](agent))

def score(base,rows):
    assert base.keys()==rows.keys()
    metrics=A["B"]["report"](base,rows)
    graded=set(rows)-set(metrics["ambiguous"])
    metrics.update(models=sum(rows[k]["public"]["models"] for k in graded),
                   cost=round(sum(rows[k]["public"]["cost"] for k in graded),6),
                   more_models=[k for k in rows if k in graded and
                       rows[k]["public"]["models"]>base[k]["public"]["models"]],
                   observations=digest(rows))
    return metrics

def guard(metrics,base,rows):
    for group,r in metrics.items():
        assert not any(r[k] for k in ("losses","new_faults","protected","more","contact_changes","changed_ambiguous")),group
        assert set(r["more_models"])<=set(r["gains"]),group
        for key in r["more_models"]:
            assert group=="vase"
            assert base[group][key]["public"]["model"]+["refuse"]==rows[group][key]["public"]["model"]
    assert all(rows["clock"][k]==r for k,r in base["clock"].items() if k.startswith("boundary/"))
    assert not metrics["book"]["prohibited"] and not metrics["book"]["wrong_edits"]
    assert all(metrics[g]["gains"] for g in metrics)

def main(files):
    control=C["control"]()
    sources={"v35":control}
    if files:
        prior=json.loads(PIN.read_bytes())["arms"]["physical"]
        for file in files:
            assert file.stem not in sources
            sources[file.stem]=file.read_text()
    else:
        sources=C["variants"](control)
    reports,records={},{}
    def ref(row):
        key=digest(row)[:20]
        assert records.setdefault(key,row)==row
        return key
    with TemporaryDirectory() as work:
        for name,text in sources.items():
            raw=text.encode()
            assert len(raw)<900000
            path=Path(work)/(name+".py")
            path.write_bytes(raw)
            rows=observations(path)
            if name=="v35":
                assert rows["book"]==A["baseline"]()
                base=rows
            if name=="room":
                assert rows==base
            results={group:score(base[group],r) for group,r in rows.items()}
            arm=reports[name]=dict(bytes=len(raw),sha256=sha256(raw).hexdigest(),panels=results)
            if name=="physical" or files and name!="v35":
                guard(results,base,rows)
                arm["legacy"]=L["replay"](path)
                if files:
                    for group in results:
                        assert results[group]["observations"]==prior["panels"][group]["observations"],group
                    assert arm["legacy"]==prior["legacy"]
            if not files:
                for group,obs in rows.items():
                    results[group]["rows"]={k:ref(row) for k,row in obs.items() if
                         name=="v35" and group!="book" or row!=base[group][k]}
    if not files:
        assert all(reports[name]["panels"]["clock"]["changed_ambiguous"] for name in ("wide","any_label"))
        short,long=(set(reports[name]["panels"]["book"]["gains"]) for name in ("short","long"))
        assert not short&long and short|long==set(reports["physical"]["panels"]["book"]["gains"])
    return dict(inputs={} if files else dict(clock=S["cases"](),vase=V["cases"]()),arms=reports,records=records)

if __name__=="__main__":
    if not __debug__: raise SystemExit("Require assertions")
    print(json.dumps(main(list(map(Path,sys.argv[1:]))),indent=1))
