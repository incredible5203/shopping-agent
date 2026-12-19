"""Hold the request fixed and exercise the shorter three-line scheduling branch."""
from pathlib import Path
from itertools import product
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json,sys,runpy
Y=runpy.run_path(str(Path(__file__).with_name("hardware-Codex.py")))


def cases():
    return list(product((3,),(14,),Y["MODES"],("allow","stop","veto")))


def work(job):
    root,arm,interleave=job
    path=root/"arms"/(arm+".py")
    assert sha256(path.read_bytes()).hexdigest()==json.loads((root/"sources.json").read_bytes())["trials"][arm]["sha256"]
    p=Y["L"]["load"](str(path))
    jobs=cases()
    if interleave:
        jobs=[q for i,k in enumerate(reversed(jobs)) for q in (k,(1,22,"basic",("allow","veto")[i%2]))]
    rows={}
    for k in jobs:
        row=Y["play"](p,*k)
        if k[0]==1:
            if k in rows:assert rows[k]==row
            rows[k]=row
        else:rows["/".join(map(str,k))]=row
    return arm,{k:v for k,v in rows.items() if isinstance(k,str)}


def main(root):
    data={}
    with ProcessPoolExecutor(3) as pool:
        for arm,rows in pool.map(work,[(root,"u61",False),(root,"am",False),(root,"am",True)]):
            if arm=="u61":base=rows
            if arm in data:
                assert rows==base|data[arm]["changes"]
                continue
            r=Y["B"]["compare"](base,rows)
            if arm=="u61":r["changes"]=rows
            data[arm]=r
            print(arm,r["by"]["total"],file=sys.stderr,flush=True)
    return data


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1])),sort_keys=True))
