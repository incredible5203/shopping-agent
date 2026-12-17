"""Join the paid decisions to the first demonstrated rejection state. No provider requests."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from pathlib import Path
import json, runpy, sys

HERE=Path(__file__).resolve().parent
PAID=HERE.parent/"v29-paid"
M=runpy.run_path(str(PAID/"impact-Codex.py"))
R,I=M["R"],M["I"]
read,sha=M["read"],M["sha"]
PIN=M["PINS"]["v29"]
R["PLAN"]["HISTORY"]=read(PAID/"results-Codex.json")["cells"]
key=lambda r:(r["cell"],r["task"])
DATA,DETAIL,REPLAY=[{key(r):r for r in rows} for rows in (
    map(json.loads,(PAID/"episodes-Codex.jsonl").read_text().splitlines()),
    read(PAID/"details-Codex.json")["episodes"], read(PAID/"impact-Codex.json")["episodes"])]
WATCH=set("""checkout_refused refresh_checkout checkout_note_stock checkout_observed purchase_hold
review_verdict active_review spending_hold choice_due offer_choices proven_candidates proven_basket
order_proven note_reply finish check_payment_scope review_objective short_range carry_out
line_faults assignments_fit refusal_stands checkout_quote_cart single_target repair_basket""".split())


def classify(r,d,g):
    if r["correct"]:return "credited "+r["ending"]
    if g["holds"]:return "choice withheld"
    if r["ending"]=="declined":
        if d["attempts"]:return "declined after "+d["event"]
        return "declined before checkout"
    if len(d["grades"])>1:return "partial order"
    return d["event"]+" / "+r["result"]


def profile_one(path, ep, disk, calls, name):
    k=name,ep["task"]
    r,d,h=DATA[k],DETAIL[k],REPLAY[k]
    clock=h["clock"]=="provider estimate"
    calls.sort(key=lambda c:c["call"])
    assert sha(path)==PIN and h["v29"]["exact"]
    traces=[]
    counts, decisions, refresh, scope=Counter(), [], [], []
    def profile(frame,event,value):
        if event!="return":return
        if frame.f_code.co_name=="run":
            a=frame.f_locals.get("self")
            if a is not None and type(a).__name__=="Loom":traces[:]=a.trace
        if frame.f_code.co_name not in WATCH:return
        f=frame.f_locals
        n=frame.f_code.co_name
        a=f.get("self")
        if a is None or frame.f_code is not getattr(getattr(type(a),n,None),"__code__",None):return
        counts[n]+=1
        if n=="proven_candidates" and not value:counts["empty_candidates"]+=1
        if n=="spending_hold" and value:counts["spending_objection"]+=1
        if n=="note_reply" and getattr(a,"pay_term",None):counts["conditional"]+=1
        if n in ("purchase_hold","checkout_refused","refresh_checkout","proven_basket","finish"):
            state=dict(at=a.step,caller=frame.f_back.f_code.co_name,method=n,line=frame.f_lineno,
                left=a.max_steps-a.step,revision=a.cart_at,cart=sorted(i for i,q in a.cart_lines.items() if q),
                pending={i:sorted(v) for i,v in a.checkout_pending.items()},quote=a.checkout_quote_pending,
                contacts_left=a.msg_limit-a.msg_used)
            if n=="purchase_hold":
                state.update(reason=value or "clear",spending=bool(a.mandate))
            if n=="proven_basket":state.update(available=len(value or {}))
            if n=="checkout_refused":
                state.update(grounds=sorted(f.get("grounds",[])),active_scopes=len(a.checkout_stock_scopes))
            if n=="refresh_checkout":
                state.update(attempts=len(a.checkout_reads),ids=f.get("ids",[]))
                refresh.append(state)
            decisions.append(state)
        if n=="checkout_note_stock":
            scope.append([a.step, f["ident"],f["status"],f["tool"]])
    old=sys.getprofile()
    try:
        sys.setprofile(profile)
        observed=I["trace"](path,ep,disk,calls,clock)
    finally:sys.setprofile(old)
    observed.pop("states",None)
    assert observed=={k:v for k,v in h["v29"].items() if k!="observed"},k
    assert counts["offer_choices"] or counts["purchase_hold"] or counts["finish"], k
    assert len(decisions)==sum(counts[n] for n in ("purchase_hold","checkout_refused","refresh_checkout","proven_basket","finish"))
    assert len(refresh)==h["v29"]["observed"].get("refresh_calls",0), k
    assert sum(t["kind"]=="checkout_blocked" for t in traces)==sum(observed["vetoes"].values()), k
    types=Counter(t["kind"] for t in traces)
    refused=next((i+1 for i,c in enumerate(disk["canonical_calls"]) if c["name"]=="submit_purchase"),None)
    stock=d["event"]=="stock"
    ref_id=(r["checkout"] or {}).get("line") if stock else None
    changed=[]
    for i,op in enumerate(disk["canonical_calls"],1):
        if refused and i>refused and op["name"]=="put_quantity":
            args=op["args"]
            changed.append([i,args.get("article"),args.get("verb_type"),args.get("count_needed")])
    matches=[m for m in changed if m[1]==ref_id and m[2]=="plus"] if ref_id else []
    return dict(cell=name,task=k[1],outcome=classify(r,d,observed),correct=r["correct"],event=d["event"],
        ending=r["ending"],grade=r["result"],items=sum(v=="correct" for v in r["goals"].values()),
        n=len(r["goals"]),positions=d["grades"],prior_positions=d["previous_grades"],cents=d["cents"],
        steps=r["actions"],calls=r["calls"],cost=r["usd"],contacts=d["contacts"],attempts=d["attempts"],
        first_checkout=refused,stock_line=ref_id,stock_history=scope,writes=changed,readd=len(matches),
        holds=sum(observed["holds"].values()),vetoes=observed["vetoes"],profile=counts,decisions=decisions,
        review_kinds={k:v for k,v in types.items() if k.startswith(("review_","checkout_","proven_","stated_","ending_"))})


def group(job):
    archive,name,offset,parts=job
    return [profile_one(path,ep,disk,calls,name) for i,(path,ep,disk,calls) in
            enumerate(R["records"]("v29",archive,name)) if i%parts==offset]


def main(root):
    assert DATA.keys()==DETAIL.keys()==REPLAY.keys() and len(DATA)==74
    jobs=[(root,n,i,p) for n in M["CELLS"] for p in (4 if n in ("smoke-single","AE") else 2,) for i in range(p)]
    with ProcessPoolExecutor(4) as pool:
        rows=sorted((v for a in pool.map(group,jobs) for v in a),key=key)
    assert {key(r) for r in rows}==DATA.keys() and len(rows)==74
    def totals(rows):
        return dict(n=len(rows),credit=sum(r["correct"] for r in rows),outcomes=Counter(r["outcome"] for r in rows),
             actions=sum(r["steps"] for r in rows),readded=sum(r["readd"] for r in rows),
             holds=sum(r["holds"] for r in rows),vetoes=sum(sum(r["vetoes"].values()) for r in rows),
             repeated=sum(r["attempts"]>1 for r in rows),positions=sum(r["n"] for r in rows),
             credited_products=sum(r["items"] for r in rows))
    return dict(sha256=PIN,totals=totals(rows),events={e:totals([r for r in rows if r["event"]==e])
        for e in sorted({r["event"] for r in rows})},episodes=rows)


if __name__=="__main__":
    print(json.dumps(main(Path(sys.argv[1])),indent=1))
