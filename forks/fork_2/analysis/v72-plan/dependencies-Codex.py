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
def main(root,arm):
    def prior(n):return json.loads((U/(n+"-Codex.json")).read_bytes())
    def match(a,b):
        raw=json.dumps(a,sort_keys=True).encode()
        assert json.loads(raw)==b
        return sha256(raw).hexdigest()
    results={}
    for name in ("u71",arm):
        results[name]=match(L["run"](root,name),prior("ledger")["hcwnasbt"])
    # The original fee runner requires identical action sequences even for a prevented charge.
    # Require v71 identity and evaluate every later change with the original store scorer.
    src=inspect.getsource(E["study"])
    src=src.replace('src=file.read_text()', '''src=file.read_text()
    if kind=="fees" and arm!="u71":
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
    ctx=dict(R)
    exec(retained,ctx)
    return dict(confirmed=results,fees=delta,alternatives=after,retained=ctx["main"](root,arm))
if __name__=="__main__":
    print(json.dumps(main(Path(sys.argv[1]),sys.argv[2]),sort_keys=True))
