"""Count actual skipped refresh setup and retained orders at the action reserve."""
from collections import Counter
from hashlib import sha256
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory
import json,runpy,sys

HERE=Path(__file__).resolve().parent
load=lambda k:runpy.run_path(str(k))
H=load(HERE.parent/"v28-residual/basket-Codex.py")
R,B=H["R"],H["B"]
M=load(HERE/"reserve-Codex.py")
digest=H["digest"]


def measure(path):
    agent=H["C"]["F"]["load"](str(path))
    cls=agent[0].Loom
    counts=Counter()
    for name in ("refresh_checkout","single_target","cart_ids","tail","checkout_quote_cart","purchase_hold"):
        def install(key):
            orig=getattr(cls,key)
            def count(self,*args,**kw):
                if key in ("refresh_checkout","purchase_hold") or sys._getframe(1).f_code.co_name=="refresh_checkout":
                    counts[key]+=1
                return orig(self,*args,**kw)
            setattr(cls,key,count)
        install(name)
    data={}
    def sample(k,run):
        counts.clear()
        row=run()
        data[k]=[row,dict(counts)]
    # The existing examples use two to four actions. Add single-action inputs independently.
    cases=set(tuple(row) for row in H["cases"])
    cases.update(product((False,True),(False,True),("possible","definite","cap"),(1,),(False,True)))
    for spec in sorted(cases):
        sample("stock/"+str(spec),lambda:R["probe"](agent,*spec))
    for spec in product((False,True),(1,2,3),("stock","stock_view","static_stock","cart","static","arguments","review","decline")):
        sample("loop/"+str(spec),lambda:B["challenge"](agent,*spec))
    for shared,left in product((False,True),(1,2,3)):
        for mode in ("pending","quote","approval","quiet"):
            def again():
                ep,store,*_=B["ROUTES"]["configure"](agent,shared,left)
                ep.checkout_pending={B["BLUE"]:{"stock"}}
                if mode=="pending":ep.pending_write=True
                if mode=="quote":
                    ep.checkout_quote_start=ep.cart_at,dict(ep.cart_lines)
                    ep.checkout_quote_pending=True
                if mode=="approval":
                    ep.process=[dict(when="order",step=R["D"]["APPROVE"],messages=1,reply=True)]
                    ep.msg_limit=ep.msg_used+1
                before=ep.step
                for _ in range(3):ep.refresh_checkout()
                steps=ep.step-before
                assert steps<left
                return dict(steps=steps,calls=store.calls,cart=store.cart,contacts=len(store.messages),
                            reads=len(ep.checkout_reads),pending=sorted(ep.checkout_pending),
                            quote=ep.checkout_quote_pending,approval=bool(ep.approval_hold(ep.order_approval_steps())))
            sample(f"repeat/{mode}/{int(shared)}/{left}",again)
    return data


def main(root,manifest,names):
    pins=json.loads(manifest.read_bytes())["trials"]
    with TemporaryDirectory() as work:
        paths={k:root/(k+".py") for k in names}
        assert all(sha256(p.read_bytes()).hexdigest()==pins[k]["sha256"] for k,p in paths.items())
        text=paths["base"].read_text()
        for tag,code in (("too_early",M["change"](text,True)),("cart_first",H["refresh"](text))):
            paths[tag]=Path(work)/(tag+".py")
            paths[tag].write_text(code)
        arms={}
        for name,path in paths.items():
            raw=measure(path)
            rows={k:v[0] for k,v in raw.items()}
            if name=="base":base=rows
            orders=lambda r:bool(r.get("order",r.get("purchased")))
            change=[k for k in rows if rows[k]!=base[k]]
            counters={}
            for key in ("stock","loop","repeat"):
                c=Counter()
                for k,(_,hits) in raw.items():
                    if k.startswith(key+"/"):c.update(hits)
                counters[key]=dict(c)
            arms[name]=dict(sha256=sha256(path.read_bytes()).hexdigest(),cases=len(rows),
                signature=digest(rows),orders=sum(map(orders,rows.values())),counts=counters,
                gained=[k for k in change if orders(rows[k]) and not orders(base[k])],
                lost=[k for k in change if orders(base[k]) and not orders(rows[k])],
                changes={k:dict(before=base[k],after=rows[k]) for k in change})
        assert all(arms[k]["lost"] for k in ("too_early","cart_first"))
        return dict(arms=arms,interpretation="Review and refresh remain online. Counts measure setup, never elapsed time or provider savings.")


if __name__=="__main__":
    print(json.dumps(main(Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3].split(",")),indent=1))
