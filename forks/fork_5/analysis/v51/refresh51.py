"""Verify concurrent peer distribution replacements without changing the full gate report.

Only replacements of a distribution whose previous digest is still independently
present in a numbered peer qualify. The new and old pairs must be strictly below
the top twelve and both recorded maxima. Otherwise use the full builder again.
"""
from pathlib import Path
import sys
import json
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0,str(Path(__file__).resolve().parent))
import build51 as b

def pair(mine,theirs):
    a,fa,pa=mine
    z,fz,pz=theirs
    return dict(structural_jaccard=round(len(a&z)/len(a|z),6),prompt_jaccard=round(len(pa&pz)/len(pa|pz),6),
                identical_functions=sum(len(fa[k])*len(fz[k]) for k in set(fa)&set(fz)))


def check(summary,live=False,remeasure=False):
    base=b.read("full-gate-inputs.json")
    report=b.read("gates.json")
    assert report["ok"] and base[report["artifact"]]==b.SHA and len(base)==report["compared"]+1
    assert summary["report"]==b.sha((b.HERE/"gates.json").read_bytes())
    assert summary["inputs"]==b.sha((b.HERE/"full-gate-inputs.json").read_bytes())
    assert len(summary["updates"])>=1 and len(report["similarity"])==12
    worst=report["similarity_worst_unpublished"]
    assert max(worst.values())<=b.gate.b.SIMILARITY_CEILING
    expected=base.copy()
    if remeasure:
        mine=b.gate.measure(b.source("dist/agent.py").encode())
    for path,entry in summary["updates"].items():
        name=Path(path)
        assert name.parts[0]=="forks" and name.parts[1] in b.gate.b.LINES and name.parts[1]!="fork_5"
        assert name.parts[2:]==("dist","agent.py")
        old=Path(entry["retained"])
        assert old.parent==name.parent.parent and old.stem.startswith("agent_v") and old.stem[7:].isdigit()
        assert base[path]==entry["before"]==base[str(old)]!=entry["after"]
        assert b.sha((b.ROOT/old).read_bytes())==entry["before"]
        for key in ("before","after"):
            rec=entry[key+"_pair"]
            assert 0<=rec["structural_jaccard"]<report["similarity"][-1]["structural_jaccard"]
            assert all(0<=rec[k]<v for k,v in worst.items())
            if remeasure:
                raw=(b.ROOT/(old if key=="before" else name)).read_bytes()
                assert b.sha(raw)==entry[key] and pair(mine,b.gate.measure(raw))==rec
        if live:
            assert b.sha((b.ROOT/name).read_bytes())==entry["after"]
        expected[path]=entry["after"]
    return expected


def update():
    b.gate.b.use_line("fork_5")
    basefile=b.HERE/"full-gate-inputs.json"
    if not basefile.exists():
        basefile.write_bytes((b.HERE/"gate-inputs.json").read_bytes())
    base=b.read(basefile)
    live={str(f.relative_to(b.ROOT)):b.sha(f.read_bytes()) for f in b.gate.inputs()}
    changes={k for k in base if base[k]!=live[k]}
    assert changes
    refs={k:next(p for p in base if p!=k and p.startswith(str(Path(k).parent.parent)+"/agent_v")
                 and base[k]==base[p]==live[p]) for k in changes}
    paths={k for k in changes}|set(refs.values())|{"forks/fork_5/dist/agent.py"}
    with ProcessPoolExecutor(4) as pool:
        blobs={k:(b.ROOT/k).read_bytes() for k in sorted(paths)}
        assert all(b.sha(v)==live[k] for k,v in blobs.items())
        data=dict(zip(blobs,pool.map(b.gate.measure,blobs.values())))
    mine=data["forks/fork_5/dist/agent.py"]
    updates={k:dict(before=base[k],after=live[k],retained=refs[k],
                    before_pair=pair(mine,data[refs[k]]),after_pair=pair(mine,data[k])) for k in changes}
    record=dict(report=b.sha((b.HERE/"gates.json").read_bytes()),inputs=b.sha(basefile.read_bytes()),updates=updates)
    result=check(record,live=True)
    assert all(live[k]==v for k,v in result.items())
    print(record,flush=True)
    b.write("refresh.json",record)
    b.write("gate-inputs.json",result)


if __name__=="__main__":
    assert __debug__ and Path.cwd()==b.ROOT
    if "--record" in sys.argv:
        update()
    else:
        assert check(b.read("refresh.json"),True,True)==b.read("gate-inputs.json")
        print("Reproduced both sides of each unchanged-report comparison")
