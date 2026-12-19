"""Observe why a negative finding disappears. Do not edit the review or settlement result."""
from pathlib import Path
from itertools import product
import sys,json,runpy

A=Path("forks/fork_2/analysis")
V=runpy.run_path(str(A/"v51-race58/shops-Codex.py"))
F=V["F"]
ID="p-e10aa1f"


def one(pair,mode,path,review):
    need="weave: twill"
    value={"compatible":"twill","upper":"NOT twill"}.get(mode,"not twill")
    card=F["LIB"]["listing"](ID,"Belts",201,dict(weave=value))
    store=V["Shop"]([card])
    ep=F["episode"](*pair,store,[("belt","Belts",2,[need])],budget=500)
    ep.request="Buy two belts. They must use a twill weave."
    log=[]
    def record(event):
        ev=ep.review_requirement(ID,1,need,{ID:2},True)
        log.append(dict(at=event,latest=ep.observed_attrs.get(ID),merged=ep.row(ID).get("attributes"),
                        full=bool(ep.detail(ID)),evidence=ev["state"],updated=ep.review_updates.get(ID),revision=ep.rows_rev))
    def vote():
        ep.judges=lambda *x:[pair[0].LIGHT]
        ep.judged_check=lambda *args:dict(ok=True)
        ep.check_cart()
    record("detail")
    args=dict(item_id=ID,quantity=2)
    if path=="local":V["write"](ep,ID,2)
    else:ep.carry_out([],0,ep.role("cart"),args,"write","",False,None,False,set())
    record("cart")
    if review=="early":vote()
    if path in ("again","correct","view","unchanged"):
        if path=="correct":store.listings[ID]=dict(card,attributes={"weave":"twill"},variant="v2")
        if path!="unchanged":
            ep.absorb(store.listings[ID])
            record("detail_again")
        if path in ("view","unchanged"):
            ep.carry_out([],0,ep.role("cart_view"),{},"read","",False,None,False,set())
            record("read")
    if review=="late":vote()
    result=V["end"](ep,store,mode=="compatible" or path=="correct")
    return dict(result,observations=log)


def main(root):
    out={}
    for arm in ("u56","kp","n","kpn","m","kpmn","h"):
        pair=F["load"](str(root/"arms"/(arm+".py")))
        rows={f"{m}/{p}/{v}":one(pair,m,p,v) for m,p,v in product(("negative","upper","compatible"),
               ("local","action","again","correct","view","unchanged"),("early","late","none"))}
        if arm=="u56":base=rows
        out[arm]={k:v for k,v in rows.items() if arm=="u56" or v!=base[k]}
    return out


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1])),sort_keys=True))
