"""Check whether an unused contact can route a refusal back to search."""
from itertools import product
from pathlib import Path
from hashlib import sha256
import runpy,sys,json
E=runpy.run_path(str(Path(__file__).with_name("outdoor-Codex.py")))


def main(root):
    reports={}
    keys=list(product(("veto","approve","never","quoted","hold","ambiguous"),(1,3),("check out","pay"),(0,117)))
    for arm in ("u58","gf"):
        file=root/"arms"/(arm+".py")
        assert sha256(file.read_bytes()).hexdigest()==json.loads((root/"sources.json").read_bytes())["trials"][arm]["sha256"]
        pair=E["F"]["load"](str(file))
        rows={f"{label}/lines{n}/{verb}/delta0/fee{fee}":E["play"](pair,n,verb,0,fee,label,3,True)
              for label,n,verb,fee in (keys if arm=="u58" else reversed(keys))}
        if arm=="u58":baseline=rows
        rec=E["compare"](rows,baseline)
        if arm=="u58":rec["changes"]=rows
        reports[arm]=rec
        print(arm,rec["by"]["total"],file=sys.stderr,flush=True)
    return reports


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1])),sort_keys=True))
