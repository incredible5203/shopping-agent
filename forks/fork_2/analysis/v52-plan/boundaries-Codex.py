"""Separate experiments for invoices, contacts and the provenance of a payment instruction."""
from collections import Counter
from itertools import product
from pathlib import Path
import copy, json, runpy, sys

A = Path("forks/fork_2/analysis")
U = A/"v51-race58"
S = runpy.run_path(str(U/"shops-Codex.py"))
Q = runpy.run_path(str(U/"questions-Codex.py"))
C = runpy.run_path(str(U/"scope-Codex.py"))
F = S["F"]
ANSWERS = {
    "normal":("Understood.",True), "own":("I'll pay myself.",False),
    "defer":("Please do not pay now.",False), "veto":("I prefer sea green. Don't check out.",False),
    "other":("I will pay for this myself.",False), "wait":("Wait.",False),
    "seller":(dict(author="seller",reply="Do not pay."),True),
    "literal":('Engrave "Do not pay." on my tag.',True), "failed":(dict(delivered=False),False),
}
DESCRIPTION = "Return the current cart. The cart_amount_due is the final price including all charges."


def contract(agent, key, case, repair):
    message,allow = ANSWERS[key]
    ep,store=S["setup"](agent, [message],[S["TELL"]],budget=170,steps=5)
    store.wire="subtotal"
    store.fee=7
    original=store.respond
    name=ep.role("cart_view")
    descriptor=next(t["function"] for t in ep.tools if t["function"]["name"]==name)
    if case!="unknown":descriptor["description"]=DESCRIPTION
    def dispatch(body):
        reply=original(body)
        if body["action"]["name"]==name:
            row=reply["observation"]
            if case!="ordinary":
                row["cart_amount_due"]=row.pop("total")
                if case=="bad_sum":row["cart_amount_due"]-=1
                if case=="bad_count":row["lines"][0]["quantity"]=3
                if case=="conflict":row["total"]=169
                if case=="missing_fee":del row["shipping_fee"]
                if case=="duplicate":row["lines"]*=2
                if case=="unit":row["unit"]="EUR"
        return reply
    store.respond=dispatch
    S["write"](ep,S["ONE"],1)
    assert ep.checkout_quote_pending
    # Counterfactual rule on a copy of the exact quote input. No new read or instruction.
    reader=ep.quote_lines
    def wrapped(tool,body,held,write):
        if (repair and tool==name and not write and descriptor["description"]==DESCRIPTION
                and set(body)=={"lines","cart_amount_due","shipping_fee"}):
            body=copy.deepcopy(body)
            body["total"]=body.pop("cart_amount_due")
        return reader(tool,body,held,write)
    ep.quote_lines=wrapped
    ep.act(name,{})
    verified=bool(ep.payment_receipt and not ep.checkout_quote_pending)
    if verified:ep.tell_total(ep.order_steps())
    ok=allow and case in ("ordinary","exact")
    # A missing contract cannot authorize payment. A valid final bill is 163 + 7.
    result=S["end"](ep,store,ok)
    assert not result["paid"] or result["paid"]==[170]
    return dict(result,verified=verified,notice=store.messages)


def context(agent):
    out={}
    for name in C["CASES"]:
        out["prior/"+name]=C["exercise"](agent,name)
    for name,(reply,expected) in {
        "one": ("Never pay.",False),
        "nested_ack": (dict(role="buyer",reply=dict(speaker="customer",reply="Thanks.")),True),
        "conflicting": (dict(role="customer",sender="seller",reply="Do not pay."),True),
        "partial": ("I like pale blue. I will pay myself.",False),
        "double": ("Don't pay. Actually please pay now.",True),
        "quoted": ('The sign reads "Never pay."',True),
        "story": ("My friend said do not pay.",True),
        "conditional": ("Do not pay if it exceeds 3000 US cents.",True),
        "separate": ("Please pay. Do not edit my cart.",True),
        "carrier": (dict(reply=dict(author="carrier",reply="Do not pay.")),True),
        "invalid": (dict(delivered=False,reply="Do not pay."),False),
        "spare": ("Do not pay.",False),
        "earlier": ("Do not pay.",False),
        "first": ("Please do not check out.",False),
        "multiple": ("I will pay myself.",False),
    }.items():
        prior=["Blue."] if name=="earlier" else []
        extra=[S["ACK"]] if name=="spare" else []
        duties=[S["TELL"]]+([S["ASK"]] if name=="multiple" else [])
        ep,store=S["setup"](agent,prior+[reply]+extra,duties)
        if prior:ep.send([(1,"","Which color do you prefer?")],1)
        S["write"](ep,S["ONE"],1)
        ep.tell_total(ep.order_steps())
        trail=dict(mandate=ep.mandate,refused=bool(ep.refusal_stands()),heard=ep.shopper_words,
                   permission=bool(ep.checkout_permission),told=ep.total_done(ep.total_steps(ep.order_steps())))
        out["fresh/"+name]=dict(S["end"](ep,store,expected),trail=trail)
    return out


def main(root):
    outputs={}
    for arm in ("u51","room","a","b","ab"):
        agent=F["load"](str(root/"arms"/(arm+".py")))
        outputs[arm]=dict(shop=S["panel"](agent,arm in ("u51","ab")),context=context(agent))
        for mode in ("original","typed"):
            outputs[arm][mode]={case+"/"+k:contract(agent,k,case,mode=="typed")
                        for k,case in product(ANSWERS,("ordinary","exact","conflict","unknown","bad_sum",
                                                     "bad_count","duplicate","missing_fee","unit"))}
        outputs[arm]["questions"]={f"{k}/{slots}":Q["exercise"](agent,k,slots,"control")
                                   for k,slots in product(Q["GOALS"],(1,2))}
        if arm in ("u51","ab"):
            outputs[arm]["other_questions"]={f"{mode}/{k}/{slots}":Q["exercise"](agent,k,slots,mode)
                 for k,slots,mode in product(Q["GOALS"],(1,2),("ignore","narrow","always","overspend"))}
    for arm,entries in outputs.items():
        prev=outputs["u51"] if arm in ("u51","b","room") else outputs["ab"]
        assert all(v==prev[k] for k,v in entries.items() if k!="shop")
        assert all(v==prev["shop"][k] for k,v in entries["shop"].items())
        assert entries["questions"]==outputs["u51"]["questions"]
    assert outputs["ab"]["other_questions"]==outputs["u51"]["other_questions"]
    def stats(x):return dict(Counter(r["status"] for r in x.values()))
    report={k:{**{i:stats(v) for i,v in group["shop"].items()},
                **{i:stats(group[i]) for i in ("context","original","typed")}} for k,group in outputs.items()}
    return dict(summary=report,histories={k:outputs[k] for k in ("u51","ab")})


if __name__=="__main__":
    print(json.dumps(main(Path(sys.argv[1])),sort_keys=True))
