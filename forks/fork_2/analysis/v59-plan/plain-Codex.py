"""Test whether removing optional attributes leaves a contact available after approval."""
from pathlib import Path
from itertools import product
from hashlib import sha256
import sys,json,runpy
E=runpy.run_path(str(Path(__file__).with_name("outdoor-Codex.py")))
E["play"].__globals__["STOCK"] = tuple((*line[:-1],{}) for line in E["STOCK"])


def main(root):
    data={}
    for arm in ("u58","gf"):
        file=root/"arms"/(arm+".py")
        assert sha256(file.read_bytes()).hexdigest()==json.loads((root/"sources.json").read_bytes())["trials"][arm]["sha256"]
        pair=E["F"]["load"](str(file))
        rows={f"{label}/lines{n}/pay/delta0/fee{fee}/slots{slots}":E["play"](pair,n,"pay",0,fee,label,slots,True)
              for slots,label,n,fee in product((1,2,3),("veto","approve","never","quoted"),(1,3),(0,117))}
        if arm=="u58":baseline=rows
        stats=E["compare"](rows,baseline)
        if arm=="u58":stats["changes"]=rows
        data[arm]=stats
        print(arm,stats["by"]["total"],file=sys.stderr,flush=True)
    return data


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1])),sort_keys=True))
