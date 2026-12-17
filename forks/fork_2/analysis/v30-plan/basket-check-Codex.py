"""Preserve original read outcomes, then probe hidden comparison results at a real checkout hold."""
from hashlib import sha256
from pathlib import Path
import json,runpy,tempfile

HERE=Path(__file__).resolve().parent
FORK=HERE.parents[1]
C=runpy.run_path(str(HERE/"basket-Codex.py"))
E=runpy.run_path(str(HERE.parent/"v29-review/evidence-check-Codex.py"))
F=E["F"]
A,X,Y,Z=(E[k] for k in ("A","X","Y","Z"))
CASES=("nested","direct","flat","missing","new-product","multiple-units","other-price","receipt-change",
       "different-detail","stale-compare","stock-change","single-item","no-mismatch","mixed-owners",
       "checkout-pending","pending-edit","failed-edit","approval","choice","no-pay","cancellation",
       "no-batch","over-total","no-substitute","shuffled","two-options")


def fresh(m,client,case):
    listing=F["LIB"]["listing"]
    noun="pullover" if case=="new-product" else "hoodie"
    qty=2 if case=="multiple-units" else 1
    items=[("cardigan","Cardigans",1,["color: blue"]),(noun,noun.title()+"s",qty,["color: black"])]
    if case=="single-item":items=items[1:]
    if case=="mixed-owners":items.append(items[-1])
    card=listing(A,"Cardigans",900,{"color":"blue","material":"cotton"})
    def row(ident,price,color):
        r=listing(ident,noun.title()+"s",price,{"color":color,"material":"cotton"})
        r["in_stock"]=3
        return r
    x=row(X,300,"black" if case=="no-mismatch" else "red")
    y=row(Y,420,"black" if case=="two-options" else "yellow")
    z=row(Z,525 if case=="other-price" else 480,"green" if case=="no-substitute" else "black")
    listings=[card,x,y,z] if case!="shuffled" else [z,x,card,y]
    if case=="single-item":listings.remove(card)
    store=E["Store"](listings)
    store.variant={"flat":"regular","missing":"broken-compare"}.get(case,"nested")
    store.observed=[]
    store.compare={i:dict(v,attributes=v["attributes"].copy()) for i,v in store.listings.items()}
    for i,line in store.listings.items():
        if i not in (A,X):line.pop("attributes")
    attempts=[]
    cap=1300 if case=="over-total" else 2000
    cart=[(X,qty)] if case=="single-item" else [(A,1),(X,qty)]
    e=F["episode"](m,client,store,items,budget=cap,cart=cart,model=lambda body:attempts.append(sha256(body.encode()).hexdigest()))
    store.listings={v["item_id"]:v for v in listings}
    if case in ("different-detail","stale-compare"):store.listings[Z]["attributes"]["color"]="green"
    if case=="stock-change":store.listings[Z]["in_stock"]=False
    if case=="receipt-change":store.listings[Z]["price"]=535
    e.request="Buy "+("one blue cardigan and " if case!="single-item" else "")+str(qty)+" black "+noun+("s" if qty>1 else "")+" for at most "+str(cap)+" in total."
    if case=="mixed-owners":e.request+=" Add another black "+noun+"."
    if case!="no-batch":
        e.roles["compare"]="compare_items"
        e.schemas["compare_items"]={"type":"object","properties":{"items":{"type":"array","items":{"type":"string"},"maxItems":2}},"required":["items"]}
        e.facts_from["compare_items"]=True
    if case not in ("direct","different-detail","stock-change","receipt-change","no-batch"):e.facts_from[e.role("open")]=False
    if case in ("approval","choice"):
        e.request+=" Ask before checkout." if case=="approval" else " Let me choose."
        e.process=[{"when":"order" if case=="approval" else "choose","step":"Ask me to approve","messages":1,"reply":True}]
        e.msg_limit=2
    if case=="checkout-pending":e.checkout_pending[X]={"price"}
    if case=="pending-edit":e.pending_write=True
    if case=="failed-edit":e.failed_edits=1
    if case=="no-pay":
        e.request+=" Do not check out."
        e.mandate="hold"
    if case=="cancellation":
        e.cancelled_order="Cancel my order."
        e.cart_cancelled=True
    def pending():
        return dict(write=bool(e.pending_write),checkout=sorted(e.checkout_pending),failed=e.failed_edits)
    phases={"entry":pending()}
    rank=e.rank_unstated
    def observed_rank():
        phases["rank"]=pending()
        return rank()
    e.rank_unstated=observed_rank
    feedback=e.buy_holds() or ""
    reads=store.calls.copy()
    observed=dict(steps=e.step,remaining=e.left(),reserve=e.finish_keep(),held=e.held_cart(),full=sorted(e.full),
                  ok=e.compare_ok,bad=e.compare_bad,width=e.compare_room(),contacts=e.msg_used,
                  models=len(attempts),holds=bool(feedback),observations=store.observed)
    # End through the real local fallback. No model is assumed to act on a changed message.
    F["force_end"](e,m,e.request)
    result=F["outcome"](e,store)
    charge=sum(store.listings[i]["price"]*q for i,q in result["bought"].items())
    return dict(feedback=dict(bytes=len(feedback.encode()),sha256=sha256(feedback.encode()).hexdigest(),
                              names_target=Z in feedback,near="Listings already read whose own records" in feedback,
                              extra="Aura read these listings" in feedback,per_row="one step each" in feedback),
                reads=reads,comparison=observed,models=attempts,contacts=store.messages,remaining=e.left(),
                phases=phases,cost_limit=cap,charge=charge,expected_unit_counts=result["bought"]=={A:1,Z:qty},
                offered_stock=store.listings[Z]["in_stock"],actual_color=store.listings[Z]["attributes"]["color"],
                **result)


def run():
    base=(FORK/"agent_v29.py").read_text()
    assert sha256(base.encode()).hexdigest()==C["PIN"]
    report={}
    with tempfile.TemporaryDirectory() as temp:
        for name,source in C["arms"](base).items():
            file=Path(temp)/(name+".py")
            file.write_text(source)
            m,c=F["load"](str(file))
            report[name]=dict(sha256=sha256(source.encode()).hexdigest(),size=len(source.encode()),
                              original={k:E["episode"](m,c,k) for k in E["CASES"]},
                              fresh={k:fresh(m,c,k) for k in CASES})
    for k in E["CASES"]:
        a,b,u,v=(r["original"][k] for r in report.values())
        assert a==b and u==v
        assert a["before"]==u["before"] and len(a["reads"])==len(u["reads"])
        assert a["after"]==u["after"] and u["after"]["remaining"]>=u["after"]["reserve"]
        assert not u["contacts"] and not u["models"] and u["remaining"]>=0 and u["status"] in ("bought","declined")
        if k in E["GAIN"]:
            assert a["status"]=="declined" and u["bought"]=={A:1,Z:u["before"]["qty"]}
            assert u["charge"]<=u["before"]["cap"] and u["reads"][1]=="open_item "+Z
        if k in E["WIN"]+E["HOLD"]:assert a==u and a["status"]==("bought" if k in E["WIN"] else "declined")
        if k in E["RISK"]:
            assert a["bought"]=={A:1,X:1}
            if k=="wrong-choice":assert u["charge"]==a["charge"]+180
            else:assert u["status"]=="declined"
    changes={}
    for k in CASES:
        ref,trial,old,both=(r["fresh"][k] for r in report.values())
        for a,b in ((ref,trial),(old,both)):
            assert all(a[t]==b[t] for t in a if t!="feedback"),(k,[t for t in a if a[t]!=b[t]])
            assert a["remaining"]>=0 and a["outcome"] in ("bought","declined") and a["charge"]<=a["cost_limit"]
        if ref["feedback"]!=trial["feedback"]:
            changes[k]=dict(bytes_added=trial["feedback"]["bytes"]-ref["feedback"]["bytes"],
                            already_named=ref["feedback"]["names_target"],state=ref["outcome"],charge=ref["charge"])
    assert "nested" in changes and changes["nested"]["already_named"] and changes["nested"]["bytes_added"]>0
    # Keep both entry-state failures visible even though the original refresh resolved
    # those flags before the candidate's late check. The release test fails.
    protected={"approval","choice","checkout-pending","pending-edit","failed-edit","cancellation","no-pay",
               "direct","flat","no-mismatch","no-batch"}
    failed=sorted(set(changes)&protected)
    assert failed==["checkout-pending","pending-edit"]
    for k,field in zip(failed,("checkout","write")):
        p=report["visible"]["fresh"][k]["phases"]
        assert p["entry"][field] and not p["rank"][field]
    stale=report["visible"]["fresh"]["stale-compare"]
    assert stale["outcome"]=="bought" and stale["actual_color"]=="green"
    assert report["visible"]["fresh"]["over-total"]["outcome"]=="declined"
    assert report["visible"]["fresh"]["nested"]["feedback"]["per_row"]
    return dict(changes=changes,protected=sorted(protected),protected_changes=failed,
                passes=not failed and not changes,counts=dict(original=len(E["CASES"]),fresh=len(CASES)),arms=report)


if __name__=="__main__":print(json.dumps(run(),indent=1))
