"""Inspect both paid archives. Reconstruct store state only, then probe isolated decisions."""
from pathlib import Path
from collections import Counter
from hashlib import sha256
import sys,json,runpy,lzma

HERE=Path(__file__).resolve().parent
A=HERE.parent
PA=A/"v46-paid"
OLD=A/"v41-plan"
S=runpy.run_path(str(OLD/"signals-Codex.py"))
L,F=S["L"],S["F"]
R=runpy.run_path(str(PA/"report-Codex.py"))
PIN="18d9bbd3689c70cf96653a2b62494e87f8b4ba25a0b13527fcf1b3bf8762843b"


def load():
    data=(PA/"evidence-Codex.json.xz").read_bytes()
    assert sha256(data).hexdigest()=="a68717e7c5057b3486818ef4e14f15986da0c1d04e06b15a46b924f42cd16d81"
    panel,old=R["R"]["prior"]()
    allrows=[t for g in json.loads(lzma.decompress(data)).values() for t in g["records"]]
    tasks={t["result"]["task"]:t for t in allrows}
    assert set(tasks)==set(old) and len(allrows)==len(tasks)==540
    return panel,old,tasks


def history(case,t):
    result=t["result"]
    out=L["inspect_case"](case,t)
    out["last"]=R["terminal"](case,result)
    shop=S["Shop"](case)
    details={}
    visits=[]
    wrong=[]
    first={}
    for i,a in enumerate(t["actions"],1):
        before=dict(shop.cart)
        obs=shop.respond(dict(step=i,action=a))["observation"]
        for p in obs.get("listings_set",[])+([obs] if a["name"]=="detail_product" and "id" in obs else []):
            if "facts" in p:details.setdefault(p["id"],i)
        if shop.cart!=before:
            for key,qty in shop.cart.items():
                if qty<=before.get(key,0):continue
                first.setdefault(key,i)
                item=shop.by_id[key]
                line=next((x for x in case["lines"] if x["category"]==item["aisle_name"]),None)
                error=L["compare"](item,line) if line else "category"
                if error!="ok":wrong.append([i,key,error,key in details])
        if a["name"]=="contact_customer":
            visits.append([i,len(shop.cart),len(details),shop.asked,shop.consent])
    out.update(contacts_at=visits,first_add=first,wrong_writes=wrong,
               final_details={k:details.get(k) for k in shop.cart})
    if result["verdict"]=="item_or_quantity":
        assert all(k not in ("category","stock","count") for k in out["errors"])
    return out


def probe(agent,c,t):
    d=S["probe"](agent,c,t)
    result=t["result"]
    # Hold the last cart, known facts and the recorded query fixed. Do not copy model output.
    ep,_=S["fixture"](agent,c)
    scope=ep.request_scope()
    req=[]
    for f in d["facts"]:
        n=f["owner"]
        q=c["lines"][n-1]
        need=q["criterion"]["field"]+": "+q["criterion"]["value"]
        for k,good,tight,loose,picked,state in f["checks"]:
            if k not in result["cart"]:continue
            req.append([n,k,good,tight,loose,
                        ep.review_requirement(k,n,need,result["cart"],True)["state"]])
    return dict(approval=d["approval"],scope=scope,requirements=req,choice=d.get("choice"))


def main():
    file=A.parent/"agent_v46.py"
    assert sha256(file.read_bytes()).hexdigest()==PIN
    agent=F["load"](str(file))
    panel,old,current=load()
    rows={}
    for case in panel:
        k=case["task"]
        b=current[k]
        a=old[k]
        rows[k]=dict(previous=a["result"]["verdict"],**history(case,b),probe=probe(agent,case,b))
    assert Counter(row["verdict"] for row in rows.values())==Counter(
        correct_order=198,correct_decline=79,item_or_quantity=72,false_decline=191)
    return dict(pin=PIN,tasks=rows)


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(),sort_keys=True))
