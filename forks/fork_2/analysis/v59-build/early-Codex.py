"""Intervene on the optional interview only. Keep real approval, cart, payment and ending methods."""
from itertools import product
from pathlib import Path
from hashlib import sha256
import sys,json,runpy
A=Path("forks/fork_2/analysis")
E=runpy.run_path(str(A/"v59-plan/outdoor-Codex.py"))


def run(path,reverse=False):
    pair=E["F"]["load"](str(path))
    cls=pair[0].Loom
    def omit(self):
        self.asked=True
        return ""
    cls.interview=omit
    cases=list(product(("veto","polite","never","approve","quoted","hold","seller","failed"),("pay","check out"),(1,3),(0,117)))
    rows={}
    for label,verb,n,fee in (reversed(cases) if reverse else cases):
        row=E["play"](pair,n,verb,0,fee,label,2,True)
        rows[f"{label}/{verb}/lines{n}/fee{fee}"]=row
    return rows


def main(paths):
    out={}
    for path in paths:
        arm=path.stem
        rows=run(path)
        if len(out)==0:base=rows
        rec=E["compare"](rows,base)
        if len(out)==0:rec["changes"]=rows
        rec["sha256"]=sha256(path.read_bytes()).hexdigest()
        out[arm]=rec
        print(arm,rec["by"]["total"],file=sys.stderr,flush=True)
    return out


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(list(map(Path,sys.argv[1:]))),sort_keys=True))
