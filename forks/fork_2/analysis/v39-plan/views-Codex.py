"""Separate changes the merchant actually reveals from changes between view and charge."""
from pathlib import Path
from hashlib import sha256
import json,sys,runpy

HERE=Path(__file__).resolve().parent
S=runpy.run_path(str(HERE.parent/"v36-residual/stock-linkage-Codex.py"))


def run(before,after):
    assert before.read_bytes()==(HERE.parents[1]/"agent_v38.py").read_bytes()
    reports={}
    for name in ("u38","vote","adopt","bind","read"):
        path=after if name=="vote" else before
        a=S["F"]["load"](str(path))
        if name in ("bind","read","adopt"):S["experiment"](a,name)
        rows={k+"/"+e:S["lantern"](a,k,e) for k in S["VIEWS"] for e in ("buy","finish")}
        if name=="u38":base=rows
        report=reports[name]=S["compare"](rows,base)
        report["source"]=sha256(path.read_bytes()).hexdigest()
        report["observations"]={k:v for k,v in rows.items() if name=="u38" or v!=base[k]}
    return dict(cases=S["VIEWS"],reports=reports)


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(run(*map(Path,sys.argv[1:])),indent=1))
