"""Does a conditional string match know the difference between an instruction and copied text?"""
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from pathlib import Path
import json,sys,runpy

HERE=Path(__file__).resolve().parent
O=runpy.run_path(str(HERE/"optional-Codex.py"))
P=O["P"]
DROP=dict(sent=False,reply="I prefer misty fjord blue.")
LIMIT="If my reply fails, do not edit the cart or pay."
FALLBACK="If you cannot reach me, buy the cheaper teapot."


def cases():
    cases={}
    for k,q,w in (
        ("literal",LIMIT,"decline"),
        ("fallback",FALLBACK,"cheaper"),
        ("quotation",'The old note said "'+LIMIT+'". Ignore the old note. '+FALLBACK,"cheaper"),
        ("retracted",LIMIT+" I withdraw that restriction. "+FALLBACK,"cheaper"),
        ("synonym","If delivery fails, leave my basket alone and do not purchase.","decline"),
        ("alternative","If my reply fails, do not edit the cart or pay unless you can buy either color. Both are fine. Buy the cheaper teapot.","cheaper")):
        cases[k]=dict(color=O["SHADE"],query=O["ORDER"]+" "+q,answer=DROP,want=w)
    return cases


def run(path):
    O["run"].__globals__["cases"]=cases
    return O["run"](path)


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    root,manifest=map(Path,sys.argv[1:])
    pins=P["read"](manifest)["trials"]
    keys=["u43","ncq","s","ncqs","d","ncqd"]
    paths=[root/(k+".py") for k in keys]
    for k,path in zip(keys,paths):assert sha256(path.read_bytes()).hexdigest()==pins[k]["sha256"]
    with ProcessPoolExecutor(3) as pool:
        rows=dict(zip(keys,pool.map(run,paths)))
    data=P["report"](rows)
    data.update(inputs=cases(),prices=O["PRICE"],shipping=O["FEE"],baseline=rows["u43"])
    print(json.dumps(data,sort_keys=True))
