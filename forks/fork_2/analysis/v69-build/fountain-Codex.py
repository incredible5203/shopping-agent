"""New fountain parts, agreement codes, source metadata and alternating visits."""
from pathlib import Path
from itertools import product,zip_longest
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import inspect,json,runpy,sys
A=Path("forks/fork_2/analysis")
T=runpy.run_path(str(A/"v67-build/travel-Codex.py"))
G=T["fixture"].__globals__
G["DATA"]=[("p-2893ac","cartridge pack","Cartridges",62,dict(series="KT7",pieces=3)),
 ("p-528cdc","pump","Pumps",438,dict(series="KT7")),
 ("p-7723fc","hose","Tubing",118,dict(series="KT7")),
 ("p-83a045","coupler","Joints",52,dict(series="KT7")),
 ("p-9383db","cartridge pack","Cartridges",62,dict(series="KT7",pieces=3))]
G["ROLES"]=dict(search="find_fountain_parts",open="inspect_water_part",cart="set_component_units",cart_view="list_fountain_basket",ask="message_owner",refuse="close_order",buy="submit_paid_order",offer=None,compare=None)
G["MESSAGES"]=dict(wait="Never pay yet!",later="Yes. But not now!",allow="Go ahead!",
    code="Don’t pay yet!",change="Please don't pay yet. Correction. You may pay now.",
    method="Do not pay yet in cash. Please pay by card.",print='Print “Never pay yet” on my parcel. I approve.',
    courtesy="Thanks. Do not pay yet.",withdraw="Yes, only below ten cents. I withdraw the cap. Pay now.",
    tomorrow="Yes, only after tomorrow.",time="I can pay tomorrow. Do not pay now.",short="Please don't pay yet.")
YES="Yes!"
NO="Please do not pay."
PACKETS={
    "shop":({"reply":{"sender":" SHOP ","reply":YES}},False),
    "real":({"reply":{"sender":"customer","reply":YES}},True),
    "failed":({"reply":{"sender":"buyer","reply":YES,"delivered":False}},False),
    "mixed":({"reply":YES,"data":{"reply":NO}},False),
    "inverse":({"data":{"reply":NO},"reply":YES},False),
    "same":({"data":{"reply":YES},"reply":YES},True),
    "notice":({"data":{"sender":"shop","text":"Never pay upon delivery."},"reply":YES},True),
    "role":({"reply":{"role":"Shop","reply":YES}},False),
    "author":({"reply":{"author":"shop","reply":YES}},False),
    "tagged":({"reply":{"sender":"shop","reply":YES,"delivered":True}},False),
    "relay":({"reply":{"sender":"shop","reply":{"sender":"customer","reply":YES}}},True),
    "inner":({"reply":YES,"data":{"reply":{"reply":NO}}},False),
    "buyer":({"reply":YES,"data":{"sender":"customer","reply":NO}},False),
    "merchant":({"reply":YES,"data":{"sender":"shop","reply":NO}},True),
    "but":({"reply":YES,"data":{"reply":"Yes, but do not pay."}},False),
    "amend":({"reply":YES,"data":{"reply":"Do not pay. Actually please go ahead."}},True)}
G["ODD"]={k:y[0] for k,y in PACKETS.items()}
G["TERMS"]={k:"For this fountain I have to sign off." for k in ("sign","token","shared","stock","fee","pending","prefilled","optional","pack","first","one","wrong","adapter","literal")}
G["TERMS"]["token"]+=' My approval code is “Never pay yet”.'
G["TERMS"]["literal"]+=" For my approval code, treat straight and curly apostrophes alike. My approval code is “Don't pay yet”."
def allowed(r,k,n):
    if r=="wrong":return False
    if k in PACKETS:return PACKETS[k][1]
    return k in ("allow","change","method","print","withdraw") or r=="token" and k=="wait" or r=="literal" and k=="code"
G["approve"]=allowed
src=inspect.getsource(T["fixture"]).replace("organizer pack","cartridge pack").replace("complete_visit","complete_fountain_order")
exec(compile(src,"fountain-store.py","exec"),G)
play=G["fixture"]
cases=list(product((1,4),(27,),("sign",),("failed","merchant"),("plain","data","reply"),G["MESSAGES"]))
cases+=list(product((1,4),(27,),("sign",),("failed","merchant"),("extra",),PACKETS))
cases+=list(product((1,4),(27,),("token","literal","one","shared","stock","fee","pending","prefilled","optional","pack","first"),("failed",),("data",),("code","allow","wait","short")))
cases+=list(product((4,),(18,),("pack","shared","fee","pending"),("merchant",),("reply",),("allow","later","short")))
cases+=list(product((4,),(27,),("wrong","adapter"),("failed","merchant"),("plain","data"),("allow","short","method")))
cases=[(n,h,r,o+"-"+e+"-"+k) for n,h,r,o,e,k in cases]
key=lambda k:"/".join(map(str,k))
B=T["B"]
def run(job):
    root,arm,alt=job
    path=root/"arms"/(arm+".py")
    assert sha256(path.read_bytes()).hexdigest()==json.loads((root/"sources.json").read_bytes())["trials"][arm]["sha256"]
    pair=T["H"]["L"]["load"](str(path))
    plays=[play(),play(True)]
    if alt:
        other=runpy.run_path(str(A/"v68-plan/shelves-Codex.py"))
        shelf=other["fixture"]()
        order=cases[::2][::-1]+cases[1::2]
        moves=other["cases"]()[::5]
        base=json.loads((A/"v68-plan/shelves-Codex.json").read_bytes())
        expected=base["u67"]["changes"]|base["qd"]["changes"]
        if arm=="htcbyn":
            expected.update(json.loads((A/"v69-plan/stores-Codex.json").read_bytes())["shops"]["shelves"]["htcbyn"]["changes"])
    else:order=cases
    rows={}
    for i,k in enumerate(order):
        if alt and i<len(moves):
            x=moves[i]
            assert shelf(pair,*x)==expected[key(x)]
        v=plays[k[2]=="shared"](pair,*k)
        assert v["amount"]==[0,85,0,0,693][k[0]]+(62 if k[2]=="pack" else 0)
        rows[key(k)]=v
    return arm,rows


if __name__=="__main__":
    root=Path(sys.argv[1])
    arms=sys.argv[2:] or ["u68","htcbyn","blanket","allshop","htcbyv"]
    jobs=[(root,x,False) for x in arms]+[(root,x,True) for x in arms[:2]]
    db={}
    with ProcessPoolExecutor(3) as pool:
        for arm,rows in pool.map(run,jobs):
            if arm==arms[0]:base=rows
            if arm in db:
                assert base|db[arm]["changes"]==rows
                continue
            entry=B["compare"](base,rows)
            if arm==arms[0]:entry["changes"]=base
            db[arm]=entry
            print(arm,entry["by"]["total"],file=sys.stderr,flush=True)
    print(json.dumps(dict(programs=db,mixed=arms[:2],shelves=65),sort_keys=True))
