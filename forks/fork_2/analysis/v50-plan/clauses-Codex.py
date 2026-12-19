"""Additional opening decisions. Check exact conditions independently of the trial parser."""
from itertools import product
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
import runpy,sys,json
if hasattr(runpy,"_get_code_from_file"):
    runpy._get_code_from_file=lru_cache(None)(runpy._get_code_from_file)
HERE=Path(__file__).resolve().parent
S=runpy.run_path(str(HERE.parent/"v37-build/stores-Codex.py"))
NEUTRAL=["","Prepare my basket.","Ask which material I prefer.","Use my default address."]
HOLDS=["","Wait for my approval.","I need to sign off before you pay."]
LIMITS=["Do not check out if the cost exceeds 1309 US cents.",
        "Do not check out if the total exceeds 0 US cents. Do not check out if the cost exceeds 1310 US cents.",
        "Do not pay if the total exceeds 1309 US cents.",
        'Write "Do not check out if the cost exceeds 1309 US cents." on my card.',
        "Do not check out if the cost exceeds 1309 US cents. I withdraw the condition.",
        "Do not check out if the cost exceeds 1309 US cents. Leave the basket alone."]
GOODS=[("ruler","Rulers"),("pencil","Pencils")]
PLANS=[[],[dict(when="order",step="Ask me before checkout.",messages=1)],
       [dict(when="choose",step="Ask me to choose a material.",messages=1)]]
def digest(a):return sha256(json.dumps(a,sort_keys=True).encode()).hexdigest()
def work(path):
    agent=S["F"]["load"](str(path))
    rows={}
    for n,h,c,a,rev,proc in product((1,2),range(len(HOLDS)),range(len(LIMITS)),range(len(NEUTRAL)),(0,1),range(len(PLANS))):
        goods=GOODS[:n]
        opening="Order "+" and ".join("one "+g[0] for g in goods)+"."
        clauses=[HOLDS[h],LIMITS[c],NEUTRAL[a]]
        query=" ".join(x for x in [opening,*(clauses[::-1] if rev else clauses)] if x)
        ep,store=S["start"](agent,goods,[],query,[],budget=2370,process=PLANS[proc])
        assert not store.calls and not store.messages and not ep.msg_used
        assert not any(e["kind"] in ("crash","soft_crash") for e in ep.trace)
        assert not ep.step and not ep.model_rows
        rows[(n,h,c,a,rev,proc)]=dict(scope=ep.mandate,price=ep.pay_term,hold=bool(getattr(ep,"price_hold",False)),
            basket=bool(getattr(ep,"basket_clause",False)),budget=ep.budget,limits=repr(ep.spending_limits),
            process=ep.process,goods=[(i.name,i.qty,i.musts) for i in ep.items])
    return rows

def main(folder):
    pins=json.loads((folder/"sources.json").read_bytes())
    files={k:folder/"arms"/(k+".py") for k in pins["trials"] if k!="base"}
    for k,file in files.items():assert sha256(file.read_bytes()).hexdigest()==pins["trials"][k]["sha256"]
    with ProcessPoolExecutor(3) as pool:
        full=dict(zip(files,pool.map(work,files.values()),strict=True))
    out={}
    base=full["u49"]
    for k,rows in full.items():
        changes={}
        expected=set()
        assert rows.keys()==base.keys()
        for i,row in rows.items():
            n,h,c,a,rev,proc=i
            if (not proc and c<=1 and h and a!=3 and (h==2 or a) and
                (h!=2 or "p" in k) and (not a or "g" in k) and k in ("g","p","gp")):
                expected.add(i)
            old=base[i]
            if old==row:continue
            assert old["scope"]=="hold" and old["price"] is None and not old["basket"]
            assert dict(old,price=(1309 if c==0 else 0,False),hold=True)==row,(k,i,old,row)
            changes[i]=[old["price"],row["price"]]
        assert set(changes)==expected,(k,len(changes),len(expected),sorted(set(changes)^expected)[:8])
        out[k]=dict(digest=digest(list(rows.values())),cases=len(rows),changed={"/".join(map(str,i)):v for i,v in changes.items()})
    return dict(order="items, approval, limit, other clause, reverse, process",approval=HOLDS,limit=LIMITS,extra=NEUTRAL,
                plans=PLANS,goods=GOODS,arms=out)
if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1])),sort_keys=True))
