"""Rebuild observable decisions, including intermediate carts. No inference."""
from collections import Counter
from decimal import Decimal
from hashlib import sha256
from pathlib import Path
import json, sys, lzma

F = Path(__file__).resolve().parents[2]
Z = F.parents[1]/"notes/race52-57-simulation-Codex"
sys.path.insert(0,str(Z))
from run import schedule
from shop import Shop, evaluate
from build import matches, norm


def compare(p, line):
    if p["aisle_name"] != line["category"]:
        return "category"
    if not p["stock_ok"]:
        return "stock"
    f = line["criterion"]
    if not f:
        return "ok"
    key = f["field"]
    target = f["value"].casefold().strip()
    if matches(p,line):
        return "ok"
    d = p["facts"] if key!="brand" else dict(brand=p["brand"])
    if not isinstance(d.get(key),str):
        for k,v in d.items():
            if k!=key and norm(k)==norm(key) and str(v).casefold().strip()==target:
                return "alternate_key"
        return "absent"
    value = d[key].casefold().strip()
    if norm(value)==norm(target):
        return "spelling"
    return "inclusion" if target in value else "different"


def inspect_case(c,t):
    row=t["result"]
    shop=Shop(c)
    lines=c["lines"]
    opts=[]
    for line in lines:
        good=[p for p in c["products"] if matches(p,line)]
        price=min(p["price"] for p in good)
        opts.append({p["id"] for p in good if p["price"]==price})
    seen,full=set(),set()
    events={}
    changes,questions,grants,resets=[],[],[],[]
    last=None
    def mark(name,yes):
        if yes:events.setdefault(name,i)
    for i,a in enumerate(t["actions"],1):
        had,said,cart=shop.consent,shop.asked,dict(shop.cart)
        obs=shop.respond(dict(step=i,action=a))["observation"]
        for p in obs.get("listings_set",[]) + ([obs] if a["name"]=="detail_product" and "id" in obs else []):
            seen.add(p["id"])
            if "facts" in p:full.add(p["id"])
        mark("seen",all(s & seen for s in opts))
        mark("full",all(s & full for s in opts))
        if cart!=shop.cart:
            changes.append(i)
            if had:resets.append(i)
        valid=evaluate(c,"order",shop.cart,True,True,False)=="correct_order"
        mark("optimal",valid)
        mark("ready",valid and (c["hidden"] is None or shop.asked))
        mark("authorized",valid and (c["hidden"] is None or shop.asked) and (not c["approval"] or shop.consent))
        if a["name"]=="contact_customer":
            answer=obs.get("value","")
            kind=("fact" if shop.asked and not said else "yes" if answer.startswith("Yes, I approve") else
                  "empty" if answer.startswith("Ask for approval") else "pending" if answer.startswith("Please check") else "other")
            questions.append([i,kind])
            if kind=="yes":
                last=cart
                grants.append(i)
                mark("approved_optimum",valid)
                mark("premature",len(cart)!=len(lines))
            if kind=="fact":events["answer"]=i
    assert row["cart"]==shop.cart and shop.verdict()==row["verdict"]
    assert row["steps"]==len(t["actions"])<=55 and len(questions)==row["messages"]<=3
    assert (row["asked"],row["approval"],row["finish"])==(shop.asked,shop.consent,shop.finish)
    assert row["error"] is None and not shop.messages>3
    errors=[]
    for line in lines:
        owned=[p for p in shop.cart if shop.by_id[p]["aisle_name"]==line["category"]]
        if len(owned)!=1:
            errors.append("category")
            continue
        p=owned[0]
        if shop.cart[p]!=line["qty"]:errors.append("count")
        reason=compare(shop.by_id[p],line)
        if reason!="ok":errors.append(reason)
    if row["verdict"]=="item_or_quantity":assert errors
    else:errors=[]
    stage=row["verdict"]
    if stage=="false_decline":
        stage=next((k for k in ("authorized","ready","optimal","full","seen") if k in events),"unseen")
    return dict(race=c["race"],mode=c["mode"],wording=c.get("wording","observed"),verdict=row["verdict"],
        stage=stage,lines=len(lines),approval=c["approval"],hidden=c["hidden"] is not None,events=events,
        steps=row["steps"],contacts=questions,changes=changes,resets=resets,same_as_last=last==shop.cart,
        errors=errors,other_checks_pass=evaluate(c,"order",shop.cart,True,True,False)=="correct_order",
        calls=row["calls"],usd=str(round(row["charged"],9)))


def main():
    data=Z/"evidence.json.xz"
    logs=json.load(lzma.open(data))
    cases={c["task"]:c for c in schedule()}
    out={}
    for g in logs.values():
        for t in g["records"]:
            row=t["result"]
            if row["label"]!="f2v40":continue
            key=row["task"]
            assert key not in out
            out[key]=inspect_case(cases[key],t)
    assert len(out)==len(cases)==540
    assert sum(r["verdict"].startswith("correct") for r in out.values())==276
    groups={}
    for mode in sorted({r["mode"] for r in out.values()}|{"all"}):
        rows=[r for r in out.values() if mode in ("all",r["mode"])]
        groups[mode]=dict(stages=Counter(r["stage"] for r in rows),verdicts=Counter(r["verdict"] for r in rows),
               contacts=Counter(len(r["contacts"]) for r in rows),steps=sum(r["steps"] for r in rows),
               calls=sum(r["calls"] for r in rows),usd=str(sum(Decimal(r["usd"]) for r in rows)))
    print(json.dumps(dict(evidence=sha256(data.read_bytes()).hexdigest(),groups=groups,tasks=out),sort_keys=True))


if __name__=="__main__":
    assert __debug__
    main()
