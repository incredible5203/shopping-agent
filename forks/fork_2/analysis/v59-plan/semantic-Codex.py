"""Recognize either actual approval question, and give the buyer the current basket."""
from pathlib import Path
from itertools import product
from hashlib import sha256
import sys,json,runpy
E=runpy.run_path(str(Path(__file__).with_name("outdoor-Codex.py")))


def main(root):
    out={}
    for arm in ("u58","vd"):
        p=root/"arms"/(arm+".py")
        assert sha256(p.read_bytes()).hexdigest()==json.loads((root/"sources.json").read_bytes())["trials"][arm]["sha256"]
        pair=E["F"]["load"](str(p))
        jobs=list(product(("veto","approve","hold","quoted","never","ambiguous"),("pay","check out"),(0,117),(1,3)))
        rows={f"{label}/lines{n}/{verb}/delta0/fee{fee}":E["play"](pair,n,verb,0,fee,label,2,True)
              for label,verb,fee,n in (jobs if arm=="u58" else jobs[::-1])}
        if arm=="u58":base=rows
        rec=E["compare"](rows,base)
        if arm=="u58":rec["changes"]=rows
        print(arm,rec["by"]["total"],file=sys.stderr,flush=True)
        out[arm]=rec
    return out


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1])),sort_keys=True))
