"""Rebase only the expected behavioral deltas in the earlier fee study. Retain all order oracles."""
import json,sys,runpy,inspect
from pathlib import Path
from functools import lru_cache
from hashlib import sha256
if hasattr(runpy,"_get_code_from_file"):runpy._get_code_from_file=lru_cache(None)(runpy._get_code_from_file)
A=Path("forks/fork_2/analysis")
U=A/"v71-plan"
E=runpy.run_path(str(U/"events-Codex.py"))
L=runpy.run_path(str(U/"ledger-Codex.py"))
R=runpy.run_path(str(A/"v69-plan/retained-Codex.py"))
def continuity(root,arm):
    # The archived fixture asserts exact v61 states even for its known unauthorized edits.
    # Preserve that assertion on v72 and compare targeted changes with the original customer oracle.
    old=runpy.run_path(str(A/"v68-plan/earlier-Codex.py"))
    expected=json.loads((A/"v68-plan/previous-Codex.json").read_bytes())["continuity"]
    changes={}
    def compare(mode,rows,reference):
        assert rows.keys()==reference.keys()
        diff={k:[reference[k],r] for k,r in rows.items() if reference[k]!=r}
        assert set(diff)==(set() if mode=="sticky" else {f"print/{n}/{route}" for n in (1,3) for route in ("direct","finish")})
        for before,after in diff.values():
            assert "unauthorized edit" in before["errors"] and not after["errors"]
            x,y=before["public"],after["public"]
            assert not y["writes"] and not y["receipt"] and not y["paid"] and not y["attempts"] and not y["cart"]
            assert y["calls"]==x["calls"][:2]+["end_without_buying"] and y["steps"]<x["steps"]
            assert (x["messages"],x["cost"],x["models"])==(y["messages"],y["cost"],y["models"])
        changes[mode]=diff
    src=inspect.getsource(old["continuity"])
    assert src.count("assert rows==before|fixed")==1
    ctx=dict(old,compare=compare)
    exec(src.replace("assert rows==before|fixed","compare(mode,rows,before|fixed)"),ctx)
    def normalize(row,name):
        assert row["contacts"]["sha256"]==sha256((root/"arms"/(name+".py")).read_bytes()).hexdigest()
        row["contacts"]["sha256"]=expected["contacts"]["sha256"]
        return json.loads(json.dumps(row))
    assert normalize(old["continuity"](root,"u72"),"u72")==expected
    result=normalize(ctx["continuity"](root,arm),arm)
    assert all(result[k]==expected[k] for k in ("contacts","early","cart","sticky"))
    combined=changes.copy()
    assert normalize(ctx["continuity"](root,"c"),"c")==result and combined==changes
    return dict(observed=combined,result=result)
def main(root,arm):
    def prior(n):return json.loads((U/(n+"-Codex.json")).read_bytes())
    def match(a,b):
        raw=json.dumps(a,sort_keys=True).encode()
        assert json.loads(raw)==b
        return sha256(raw).hexdigest()
    results={}
    for name in ("u72",arm):
        results[name]=match(L["run"](root,name),prior("ledger")["hcwnasbt"])
    # The original fee runner requires identical action sequences even for a prevented charge.
    # Require v72 ledger identity and evaluate every later change with the original store scorer.
    src=inspect.getsource(E["study"])
    src=src.replace('src=file.read_text()', '''src=file.read_text()
    if kind=="fees" and arm!="u72":
        assert src.count("if mode==\\"control\\":assert row==previous[k]")==1
        src=src.replace("if mode==\\"control\\":assert row==previous[k]","if mode==\\"control\\":assert k in previous")''')
    src=src.replace('    return report','    return report,base,ctx["B"]')
    ctx=dict(E)
    exec(src,ctx)
    base=json.loads((A/"v65-plan/fees-Codex.json").read_bytes())["control"]["changes"]
    after,rows,B=ctx["study"](root,arm,"fees")
    assert set(base)==set(rows)
    delta=B["compare"](base,rows)
    assert not any(delta["by"]["total"].get(k) for k in ("loss","new","protected","extra","false_reason","contacts"))
    results["events"]=match(E["study"](root,arm,"events"),prior("events")["events"])
    retained=inspect.getsource(R["main"])
    assert retained.count('for name in ("fees","events"):')==1
    retained=retained.replace('for name in ("fees","events"):','for name in ("events",):')
    retained=retained.replace('for name in ctx["SHOPS"]:', 'for name in ctx["SHOPS"]:\n        if name=="continuity":continue')
    ctx=dict(R)
    exec(retained,ctx)
    return dict(confirmed=results,fees=delta,alternatives=after,retained=ctx["main"](root,arm),continuity=continuity(root,arm))
if __name__=="__main__":
    print(json.dumps(main(Path(sys.argv[1]),sys.argv[2]),sort_keys=True))
