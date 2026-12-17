"""Profile the integrated v28 on archived v27 requests and compare against native traces."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from pathlib import Path
import json,runpy,sys

HERE=Path(__file__).resolve().parent
OLD=HERE.parent/"v27-paid"
M=runpy.run_path(str(HERE.parent/"v28-plan/replay-Codex.py"))
R,I=M["R"],M["I"]
prior={(r["cell"],r["task"]):r for r in I["read"](OLD/"impact-Codex.json")["episodes"]}
plan=I["read"](HERE.parent/"v28-plan/outcomes-Codex.json")
labels={(r[0],r[1]):dict(zip(plan["columns"],r,strict=True)) for r in plan["rows"]}
PIN="47e93caf68b77011cdc2f0a736e63f5ebb07dca6e68defc6faa9520a70796b08"
WATCH=set("""offer_choices request_scope purchase_hold note_reply read_budget refresh_checkout record_spending
review_verdict active_review review_objective replacements take_fit order_proven proven_basket
proven_candidates spending_hold refusal_repair judged_repair_plan swap_line checkout_refused
checkout_observed assignments_fit short_range line_faults check_payment_scope purchase_duty_hold""".split())


def sample(job):
    path,root,name,offset,count=job
    out=[]
    for j,(frozen,ep,disk,rows) in enumerate(R["records"]("v27",root,name)):
        if j%count!=offset: continue
        key=name,ep["task"]
        gold,label=prior[key],labels[key]
        clock=gold["clock"]=="provider estimate"
        rows.sort(key=lambda r:r["call"])
        native=R["replay"](frozen,ep,disk,rows,clock)
        assert native["summary"]["exact"] and I["sha"](frozen)==M["M"]["PIN"]
        events=Counter()
        exits=Counter()
        decisions=[]
        def profile(frame,event,value):
            if event!="return":return
            fn=frame.f_code.co_name
            if fn not in WATCH:
                return
            f=frame.f_locals
            a=f.get("self")
            if not a or frame.f_code is not getattr(getattr(type(a),fn,None),"__code__",None):return
            events[fn]+=1
            if fn in ("purchase_hold","proven_basket","checkout_refused","review_verdict","refresh_checkout"):
                effect=None
                if fn=="purchase_hold":
                    effect="clear" if not value else "review" if value==frame.f_globals["CART_VETO"] else (
                        "refresh" if value==frame.f_globals["REFRESH_VETO"] else "other")
                if fn=="review_verdict":effect=value
                if fn=="proven_basket":effect=len(value or {})
                decisions.append(dict(method=fn,caller=frame.f_back.f_code.co_name,step=a.step,
                    result=effect,held=sum(bool(q) for q in a.cart_lines.values()),quote=a.checkout_quote_pending,
                    pending=len(a.checkout_pending),reads=len(a.checkout_reads),revision=a.rows_rev,
                    key=sha256(repr(f["key"]).encode()).hexdigest()[:16] if "key" in f else None))
            if fn=="proven_candidates" and not value: events["empty_pool"]+=1
            if fn=="request_scope" and value: events["original_restriction"]+=1
            if fn in ("note_reply","read_budget","purchase_hold","record_spending") and getattr(a,"pay_term",None):
                events["conditional_price_observed"]+=1
            if fn=="purchase_hold" and a.mandate: events["held_authority"]+=1
            if fn=="offer_choices" and value is False and frame.f_back.f_code.co_name=="act":
                exits[json.dumps(dict(line=frame.f_lineno,owner_matches=len(f.get("match",[])),
                    contacts_left=a.msg_limit-a.msg_used,**{k:len(f[k]) for k in ("pool","ids","fields") if k in f}),sort_keys=True)]+=1
        old=sys.getprofile()
        try:
            sys.setprofile(profile)
            result=I["trace"](path,ep,disk,rows,clock,native["states"])
        finally:
            sys.setprofile(old)
        result.pop("states",None)
        assert result==gold["native"],(key,result,gold["native"])
        assert sum(exits.values())==label["choice"]
        out.append(dict(cell=name,task=ep["task"],correct=gold["credited"],outcome=label["outcome"],
            positions=label["positions"],credited=label["items"][1],contacts=label["contacts"],
            choice=label["choice"],review=label["review"],refresh=label["refresh"],remaining=label["last"],
            missing=label["misses"],profile=events,decisions=decisions,
            choice_exits=[dict(json.loads(k),count=n) for k,n in sorted(exits.items())]))
    return out


def main(path,root):
    assert I["sha"](path)==PIN
    jobs=[(path,root,k,i,n) for k in M["HISTORY"] for n in [4 if k in ("smoke-single","AE") else 2] for i in range(n)]
    with ProcessPoolExecutor(max_workers=4) as pool:
        rows=sorted((r for block in pool.map(sample,jobs) for r in block),key=lambda r:(r["cell"],r["task"]))
    assert len(rows)==len({(r["cell"],r["task"]) for r in rows})==74 and I["sha"](path)==PIN
    def totals(rows):
        counts=Counter()
        for r in rows:counts.update(r["profile"])
        return dict(cases=len(rows),outcomes=Counter(r["outcome"] for r in rows),profile=counts,
                    **{k:sum(r[k] for r in rows) for k in ("correct","positions","credited","choice","review","refresh","remaining")})
    return dict(control=I["sha"](M["M"]["FROZEN"]),tested=PIN,matched=len(rows),all=totals(rows),
                split={k:totals([r for r in rows if r["correct"]==ok]) for k,ok in (("won",True),("missed",False))},
                baskets=totals([r for r in rows if r["positions"]>1]),episodes=rows)


if __name__=="__main__":
    print(json.dumps(main(Path(sys.argv[1]),Path(sys.argv[2])),indent=2))
