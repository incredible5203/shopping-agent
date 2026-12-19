"""Only a recorded event plus a current conditional disclosure can expand this predicate."""
from pathlib import Path
from itertools import product
from copy import deepcopy
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import sys,json,runpy
P=Path("forks/fork_2/analysis/v61-plan")
G=runpy.run_path(str(P/"boundaries-Codex.py"))
H=G["G"]["I"]["H"]
ASK,COND=G["ASK"],G["COND"]
STOCK=dict(COND,step="If the stock changed tell me the order total before paying.")
MODES=dict(G["MODES"],stock=[STOCK,ASK],stock_last=[ASK,STOCK],
           approval_only=[G["NOTICE"],dict(ASK,conditional=True,step="If the price changed get my approval.")])
REPLIES=G["REPLIES"]
EVENTS=["off","price","stock","checkout_price","checkout_stock"]
COUNTS=G["COUNTS"]+((3,2),(0,2))


def work(job):
    root,arm=job
    path=root/"arms"/(arm+".py")
    assert sha256(path.read_bytes()).hexdigest()==json.loads((root/"sources.json").read_bytes())["trials"][arm]["sha256"]
    ep=object.__new__(G["G"]["I"]["F"]["load"](str(path))[0].Loom)
    ep.cart_mark=lambda:"one"
    ep.cart_total=lambda:(551,"US CENTS")
    ep.money_reading=lambda *a:(551,"US CENTS")
    ep.convert_money=lambda v,*a:v
    ep.cancelled_order=""
    ep.numbered=lambda:[]
    ep.refused_at=-1
    rows={}
    for mode,(mark,told),(used,allowed),protection,event in product(MODES,G["G"]["MARKS"],COUNTS,("none","hold","price"),EVENTS):
        ep.process=deepcopy(MODES[mode])
        ep.notes=[event+" changed"] if event in ("price","stock") else []
        ep.order_events={(event.split("_")[1],1):2} if event.startswith("checkout_") else {}
        ep.total_told=told
        ep.msg_used,ep.msg_limit=used,allowed
        ep.mandate="hold" if protection=="hold" else ""
        ep.pay_term=(551,False) if protection=="price" else None
        rows[f"{mode}/{mark}/{used}-{allowed}/{protection}/{event}"]=[bool(ep.reply_holds(t)) for t in REPLIES]
    return arm,rows


def wanted(k):
    mode,mark,contacts,protection,event=k.split("/")
    used,allowed=map(int,contacts.split("-"))
    kind={"conditional":"price","backward":"price","stock":"stock","stock_last":"stock"}.get(mode)
    return (kind and event in (kind,"checkout_"+kind) and protection=="none"
            and mark=="current" and 2<=used<=allowed)


def main(root):
    data={}
    with ProcessPoolExecutor(3) as pool:
        for arm,rows in pool.map(work,[(root,k) for k in ("u61","a","m","am","broad")]):
            if arm=="u61":base=rows
            delta={k:v for k,v in rows.items() if v!=base[k]}
            changes={k:[i for i,x in enumerate(v) if x!=base[k][i]] for k,v in delta.items()}
            expected={k:[0,1,2,8] for k in rows if wanted(k)} if arm not in ("u61","m") else {}
            if arm=="broad":
                assert all(changes.get(k)==v for k,v in expected.items()) and len(changes)>len(expected)
            else:assert changes==expected,(arm,list(set(changes)^set(expected))[:4])
            assert all(rows[k][i] for k,x in changes.items() for i in x)
            data[arm]=dict(cases=len(rows)*len(REPLIES),changed=sum(map(len,changes.values())),
                           changes=changes,digest=H(rows))
            print(arm,data[arm]["cases"],data[arm]["changed"],file=sys.stderr,flush=True)
    return data


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1])),sort_keys=True))
