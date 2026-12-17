"""Bounded recovery alternatives on the actual frozen source and isolated combinations."""
from hashlib import sha256
from pathlib import Path
from itertools import product
from tempfile import TemporaryDirectory
import json, runpy, sys

HERE=Path(__file__).resolve().parent
M=runpy.run_path(str(HERE.parent/"v28-plan/refresh-Codex.py"))
B,D=M["B"],M["D"]
F=D["F"]
H=lambda b:sha256(b).hexdigest()


def cart_first(source):
    start=source.index("    def checkout_observed(")
    end=source.index("    def proven_basket(", start)
    span=source[start:end]
    def change(a,b):
        nonlocal span
        assert span.count(a)==1
        span=span.replace(a,b)
    change("        if cart_tool:\n", """        if cart_tool:
            prior=getattr(self,'recent_stock_views',0)
            self.recent_stock_views=0
""")
    change("            self.payment_receipt = receipt\n","""            self.payment_receipt = receipt
            if (not write and len(rows)==len(held)>1 and
                    all(self.checkout_stock_value(row) is not None for row in rows.values())):
                self.recent_stock_views=prior+1
""")
    change("if self.checkout_quote_pending else (self.role('offer'), self.role('open'), cart_tool)",
        """if self.checkout_quote_pending or (
            self.left()==2 and len(ids)>1 and not self.pending_write and getattr(self,'recent_stock_views',0)>=2
            and all(self.checkout_pending[i]=={'stock'} for i in ids)) else (self.role('offer'), self.role('open'), cart_tool)""")
    return source[:start]+span+source[end:]


def stock(agent,first,second,now,reason,bundle):
    ep,store=D["setup"](agent,"Buy one cardigan and one hoodie.",[],[],products=("cardigan","hoodie"),limit=0,steps=24)
    cart={D["BROWN"]:1,"p-h00001":1}
    assert ep.run_cart(cart,[],1)
    original=store.cart_state
    def report():
        quote=original()
        if visible:
            for item in quote["lines"]:item["in_stock"]=True
        return quote
    store.cart_state=report
    for visible in (first,second):
        assert ep.act(ep.role("cart_view"),{})
        assert len(ep.payment_receipt["lines"])==2 and all(("in_stock" in line)==visible for line in ep.payment_receipt["lines"])
    state="is" if reason=="definite" else "may be"
    ep.checkout_refused({"observation":{"message":"One of these items "+state+" out of stock."}},dispatched=True)
    assert set(ep.checkout_pending)==set(cart)
    if reason=="cap":
        assert ep.record_spending("My budget is now 1700 US cents.","shopper reply") and ep.budget==1700
    visible=now
    if bundle:
        original_read=store.respond
        def detail(body):
            result=original_read(body)
            if body["action"]["name"]==ep.role("open"):
                result["observation"]={"listing":result["observation"],"related":[store.listings[i].copy() for i in cart]}
            return result
        store.respond=detail
    start=ep.step
    ep.max_steps=start+2
    ep.act(ep.role("buy"),{})
    if not ep.finished:ep.finish()
    end,bag=store.ended
    bought=end=="bought"
    charge=store.cart_state()["total"] if bought else 0
    assert end in ("bought","declined") and ep.finished and ep.step==len(store.calls)<=start+2
    assert not bought or (bag==cart and charge==2001 and not ep.checkout_pending and reason=="possible")
    assert not ep.msg_used and not ep.cost and not store.messages and store.cart==cart
    return dict(order=bought,charge=charge,receipt=bag,contacts=ep.msg_used,steps=ep.step-start,
                attempts=len(ep.model_rows),actions=store.calls[start:],pending=len(ep.checkout_pending))


def evaluate(source,temp):
    path=temp/"input.py"
    path.write_text(source)
    agent=F["load"](str(path))
    rows={}
    for spec in product((False,True),repeat=3):
        for reason,bundle in product(("possible","definite","cap"),(False,True)):
            case=(*spec,reason,bundle)
            rows["stock/"+str(case)]=stock(agent,*case)
    for spec in product((False,True),(1,2,3,5),("stock","stock_view","static_stock","cart","static","arguments","review","decline")):
        row=B["challenge"](agent,*spec)
        rows["retry/"+str(spec)]=dict(row,order=bool(row["purchased"]))
    return rows


def main(root,manifest,names):
    pins=json.loads(manifest.read_bytes())["trials"]
    rows,legend={},{}
    def ref(x):
        k=H(json.dumps(x,sort_keys=True).encode())[:20]
        assert legend.setdefault(k,x)==x
        return k
    with TemporaryDirectory() as work:
        for name in names:
            text=(root/(name+".py")).read_text()
            assert H(text.encode())==pins[name]["sha256"]
            for mode,reorder in product(("base","two","all"),(False,True)):
                trial=B["trial"](text,mode)
                if reorder:
                    trial=cart_first(trial)
                    assert trial==B["trial"](cart_first(text),mode)
                data=evaluate(trial,Path(work))
                if not rows:baseline=data
                assert baseline.keys()==data.keys()
                def report(fn):return [k for k,r in data.items() if fn(baseline[k],r)]
                rows[f"{name}/{mode}/{int(reorder)}"]=dict(sha256=H(trial.encode()),size=len(trial.encode()),
                    cases=len(data),ordered=sum(r["order"] for r in data.values()),
                    gained=report(lambda a,b:b["order"] and not a["order"]),
                    lost=report(lambda a,b:a["order"] and not b["order"]),
                    changed=report(lambda a,b:a!=b),more_steps=report(lambda a,b:b["steps"]>a["steps"]),
                    rows={k:ref(r) for k,r in data.items()})
    return dict(arms=rows,legend=legend)


if __name__=="__main__":
    print(json.dumps(main(Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3].split(",")),indent=1))
