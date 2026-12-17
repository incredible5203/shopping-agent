"""Vary stock-bearing cart rows before and after a refusal without changing checkout checks."""
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from pathlib import Path
import json
import runpy
import sys
import tempfile


HERE = Path(__file__).resolve().parent
S, M = [runpy.run_path(str(HERE/(key+"-Codex.py"))) for key in ("source","basket-replay")]
D = runpy.run_path(str(HERE.parent/"v25-build/duties.py"))
B, P = M["TRIAL"],M["P"]


def trial(source, require_receipt):
    anchor = "if self.checkout_quote_pending else (\n            self.role('offer'), self.role('open'), cart_tool)"
    assert source.count(anchor)==1
    rule = "len(ids)>1 and all(self.checkout_pending[i]=={'stock'} for i in ids)"
    if require_receipt:
        rule += """ and self.payment_receipt
            and len(self.payment_receipt.get('lines',[]))==len(lines)
            and all(self.checkout_stock_value(row) is not None for row in self.payment_receipt['lines'])"""
    return source.replace(anchor,anchor.replace("if self.checkout_quote_pending else",
                          "if self.checkout_quote_pending or ("+rule+") else"))


def probe(agent, old, current, event, left, bundle=False):
    ep,store=D["setup"](agent,"Buy one cardigan and one hoodie.",[],[],products=("cardigan","hoodie"),limit=0,steps=24)
    cart={D["BROWN"]:1,"p-h00001":1}
    original=store.cart_state
    visible=old
    def report():
        observation=original()
        if visible:
            for line in observation["lines"]:
                line["in_stock"]=True
        return observation
    store.cart_state=report
    assert ep.run_cart(cart,[],1) and ep.act(ep.role("cart_view"),{})
    assert all(("in_stock" in line)==old for line in ep.payment_receipt["lines"])
    # Inject a refusal at the observation boundary. No new checkout has been dispatched yet.
    text = "One of these items "+("is" if event=="definite" else "may be")+" out of stock."
    ep.checkout_refused({"observation":{"message":text}},dispatched=True)
    assert set(ep.checkout_pending)==set(cart)
    if event=="cap":
        assert ep.record_spending("My budget is now 1700 US cents.", "shopper reply")
        assert ep.budget==1700
    visible=current
    if bundle:
        original_read=store.respond
        def alternative(body):
            reply=original_read(body)
            if body["action"]["name"]==ep.role("open"):
                assert "observation" in reply
                reply["observation"]={"listing":reply["observation"],
                                      "related":[store.listings[i].copy() for i in cart]}
            return reply
        store.respond=alternative
    start=ep.step
    ep.max_steps=start+left
    ep.act(ep.role("buy"),{})
    if not ep.finished:
        ep.finish()
    end, bag=store.ended
    paid=end=="bought"
    charge=store.cart_state()["total"] if paid else 0
    assert end in ("bought","declined") and ep.finished and ep.step==len(store.calls)<=ep.max_steps
    assert not paid or bag==cart and charge==2001 and not ep.checkout_pending and event=="possible"
    assert not ep.msg_used and not ep.cost and not store.messages and ep.buys==int(paid)
    assert not any(e["kind"] in ("crash","soft_crash") for e in ep.trace)
    return dict(order=paid,receipt=bag,charge=charge,edits=sum(store.writes.values()),steps=ep.step-start,
                attempts=len(ep.model_rows),pending=len(ep.checkout_pending),actions=store.calls[start:])


def measure(job):
    return M["measure"](job)


def replay(paths, roots, worker=measure):
    jobs=[]
    for version,root in zip(("v26","v27"),roots,strict=True):
        facts=P["read"](HERE.parent/(version+"-paid/impact-Codex.json"))
        for name in P["CELLS"]:
            selected={c["task"]:c.get("native",c)["vetoes"] for c in facts.get("selected",facts.get("episodes"))
                      if c["cell"]==name and c.get("native",c).get("vetoes")}
            if selected:
                jobs.append((root,version,name,selected,paths))
    with ProcessPoolExecutor(3) as pool:
        rows=[{k:v for k,v in row.items() if k!="calls_to_checkout"} for group in pool.map(worker,jobs) for row in group]
    assert len(rows)==13
    return rows


def main(roots):
    source=S["source"]()
    cases=list(product((False,True),(False,True),("possible","definite","cap"),(2,3,4,5)))
    paths={"base":S["FROZEN"]}
    with tempfile.TemporaryDirectory() as work:
        for name,compact,prior in (("cart",False,False),("prior",False,True),("d_prior",True,True)):
            path=Path(work)/(name+".py")
            path.write_text(trial(S["reserve"](source,"d" if compact else "raw")[0],prior))
            paths[name]=path
        result={}
        for name,path in paths.items():
            agent=D["F"]["load"](str(path))
            rows=[probe(agent,*c) for c in cases]
            if name=="base":
                old=rows
            def changed(fn):
                return [i for i,(a,b) in enumerate(zip(old,rows,strict=True)) if fn(a,b)]
            result[name]=dict(source=S["snapshot"](path.read_text()),orders=sum(r["order"] for r in rows),
                gained=changed(lambda a,b:b["order"] and not a["order"]),lost=changed(lambda a,b:a["order"] and not b["order"]),
                steps=sum(r["steps"] for r in rows),added_steps=changed(lambda a,b:b["steps"]>a["steps"]),traces=rows)
        assert result["prior"]["traces"]==result["d_prior"]["traces"]
        assert result["cart"]["lost"] and result["prior"]["lost"]
        return dict(case_key=["prior cart has stock","fresh cart has stock","refusal or budget","steps left"],
                    cases=cases,results=result,legacy=B["recovery"]({"base":paths["base"],"d_prior":paths["d_prior"]}),
                    recorded=replay(paths,roots))


if __name__=="__main__":
    print(json.dumps(main(list(map(Path,sys.argv[1:]))),indent=2))
