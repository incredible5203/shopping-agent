"""One method call per labelled state. Include active events and unrelated outstanding work."""
from pathlib import Path
from itertools import product
from copy import deepcopy
from hashlib import sha256
import sys,json,runpy
A=Path("forks/fork_2/analysis")
G=runpy.run_path(str(A/"v60-plan/boundaries-Codex.py"))
NOTICE,ASK=G["NOTICE"],G["ASK"]
COND=dict(NOTICE,conditional=True,step="If the price changed tell me the order total before paying.")
MODES=dict(G["MODES"],conditional=[COND,ASK],backward=[ASK,COND],
           other_conditional=[dict(COND,step="If the price changed contact the seller."),ASK],
           two_conditions=[COND,dict(ASK,conditional=True)],notice_repeat=[dict(COND,messages=2),ASK],
           remaining=[COND,ASK,dict(ASK,when="choose")],late=[dict(COND,when="choose"),ASK])
COUNTS=((1,1),(1,2),(2,2),(2,3),(3,3),(3,4),(4,4))
REPLIES=G["REPLIES"]+["Please never pay now!",'The sign should read "Do not pay."',"Actually, please pay now."]


def run(root,arm):
    path=root/"arms"/(arm+".py")
    assert sha256(path.read_bytes()).hexdigest()==json.loads((root/"sources.json").read_bytes())["trials"][arm]["sha256"]
    ep=object.__new__(G["I"]["F"]["load"](str(path))[0].Loom)
    ep.cart_mark=lambda:"one"
    ep.cart_total=lambda:(551,"US CENTS")
    ep.money_reading=lambda *a:(551,"US CENTS")
    ep.convert_money=lambda v,*a:v
    ep.cancelled_order=""
    ep.numbered=lambda:[]
    ep.refused_at=-1
    ep.order_events={}
    rows={}
    for mode,(mark,told),(used,allowed),protection,event in product(MODES,G["MARKS"],COUNTS,("none","hold","price"),("off","on")):
        ep.process=deepcopy(MODES[mode])
        ep.notes=["price changed"] if event=="on" else []
        ep.total_told=told
        ep.msg_used,ep.msg_limit=used,allowed
        ep.mandate="hold" if protection=="hold" else ""
        ep.pay_term=(551,False) if protection=="price" else None
        values=[bool(ep.reply_holds(text)) for text in REPLIES]
        rows[f"{mode}/{mark}/{used}-{allowed}/{protection}/{event}"]=values
    return rows


def expected(key,arm):
    mode,mark,contacts,protection,event=key.split("/")
    if protection!="none":return False
    if mode in ("normal","reversed") and mark=="current":
        return contacts in (("3-3","4-4","2-3","3-4") if arm=="wide" else ("3-3","4-4") if "s" in arm else ())
    return mode in ("conditional","backward") and mark=="absent" and event=="off" and "c" in arm


def main(root):
    data={}
    for arm in ("u60","s","c","e","ce","sc","wide","sce"):
        rows=run(root,arm)
        if arm=="u60":base=rows
        delta={k:v for k,v in rows.items() if v!=base[k]}
        for k,r in rows.items():
            changes=[i for i,(before,after) in enumerate(zip(base[k],r)) if after!=before]
            assert changes==([0,1,2,8] if expected(k,arm) else []),(arm,k,changes)
            assert all(r[i] for i in changes)
        data[arm]=dict(cases=len(rows)*len(REPLIES),changed=4*len(delta),changes=delta,digest=G["I"]["H"](rows))
    return data


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1])),sort_keys=True))
