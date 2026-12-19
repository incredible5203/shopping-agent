"""Fresh inventory and stale-price twins. Fixed inputs for all candidate programs."""
from copy import deepcopy
from itertools import product
from pathlib import Path
from hashlib import sha256
from concurrent.futures import ProcessPoolExecutor
import runpy,sys,json
A=Path("forks/fork_2/analysis")
I=runpy.run_path(str(A/"v59-build/independent-Codex.py"))
G=I["play"].__globals__
STOCK=(("p-bd7100","awl","Awls",456,dict(tip="tapered",grip="ash")),
       ("p-bd7101","linen spool","Thread",283,dict(length="8 m",type="waxed")),
       ("p-bd7102","cover board","Boards",92,dict(size="A5",count=2)))
G["ITEMS"]=STOCK
G["QUESTION"]="May I place your order?"
G["BUYER"]=dict(I["BUYER"],veto="DON’T PAY NOW.",now="Please do not pay!",never="Never pay now!",
                 copy='Write "Please do not pay!" on my card. Please pay now.')
FN=I["F"]["Store"]
BASE=FN.respond
ARMS=("u59","flat","n","e","ne","b","pr","nepr")


def cases():
    ordinary=list(product((1,2,3),(15,26),("duty","ordinary"),G["BUYER"],("fixed",)))
    return ordinary+list(product((1,2,3),(15,),("ordinary","duty"),("allow","conditional"),("increase","estimate","earlier","unchanged","lower")))


def run(job):
    root,arm,reverse=job
    path=root/"arms"/(arm+".py")
    assert sha256(path.read_bytes()).hexdigest()==json.loads((root/"sources.json").read_bytes())["trials"][arm]["sha256"]
    pair=I["F"]["load"](str(path))
    jobs=cases()
    if reverse:jobs.reverse()
    out={}
    for n,steps,route,label,mode in jobs:
        def reply(store,body):
            rec=BASE(store,body)
            if body["action"]["name"]=="message_customer" and body["action"]["args"]["text"]==G["QUESTION"]:
                view=rec["observation"]
                if mode in ("estimate","earlier","unchanged","lower"):
                    delta={"estimate":1,"earlier":1,"unchanged":0,"lower":-1}[mode]
                    view.update(total=store.cart_state()["total"]+delta,shipping_fee=store.fee+delta)
                    if mode in ("estimate","earlier"):view["status"]="estimate" if mode=="estimate" else "previous quote"
            return rec
        FN.respond=reply
        try:row=I["play"](pair,n,steps,route,label,int(mode=="increase"))
        finally:FN.respond=BASE
        out[f"{n}/{steps}/{route}/{label}/{mode}"]=row
    return arm,out


def main(root):
    data={}
    with ProcessPoolExecutor(3) as pool:
        for arm,rows in pool.map(run,[(root,k,False) for k in ARMS]+[(root,"ne",True)]):
            if arm=="u59":base=rows
            rec=I["compare"](base,rows)
            if arm=="u59":rec["changes"]=rows
            if arm in data:
                assert rows==base|data[arm]["changes"]
                assert rec["digest"]==data[arm]["digest"] and rec["by"]==data[arm]["by"]
                assert {k:sorted(v) for k,v in rec["flags"].items()}=={k:sorted(v) for k,v in data[arm]["flags"].items()}
                continue
            data[arm]=rec
            print(arm,rec["by"]["total"],file=sys.stderr,flush=True)
    return data


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1])),sort_keys=True))
