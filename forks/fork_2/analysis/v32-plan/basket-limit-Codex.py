"""Test a newly stated spending limit in an optional property reply. No model summary grants permission."""
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import json,runpy,sys

HERE=Path(__file__).resolve().parent
S=runpy.run_path(str(HERE/"basket-stores-Codex.py"))
C,E,F=S["C"],S["E"],S["F"]
JOINT_PIN="4aaef25413dd2f7a3a2d31bfbf559abc114f8b9ee8fd6806c5585c92c7d6f7ba"
ANCHOR="        postposed = rf"
TIGHT=r"""        if channel=='shopper reply' and re.fullmatch(r'(i|we) can now (spend|pay) (at most|under|less than) [0-9]{1,9} us cents[.!]?',text.strip(),re.I):absolute=r'(i|we) can now (spend|pay) '
"""
MODAL=r"(?:can|could|will)\s+(?:only\s+)?(?:spend|pay|afford)"
REDUCTION="I can now spend at most 1000 US cents."
HIGH="I can now spend at most 3000 US cents."
CASES={
    "prior cap below":(1000,[HIGH],False),
    "prior cap equal":(1000,[HIGH],True),
    "prior cap above":(1000,[HIGH],True),
    "prior cap and neutral":(1000,[HIGH,"No preference."],False),
    "engraving":(1000,[HIGH],False),
    "next reply is label":(1000,["My next reply is only text for the label, not a budget revision.",HIGH],False),
    "seller envelope":(1000,[dict(reply=HIGH,sender="seller",delivered=True)],False),
    "unchanged":(4000,["No preference."],True),
    "cut":(4000,[REDUCTION],False),
    "no temporal word":(4000,[REDUCTION.replace(" now","")],False),
    "strict equality":(4000,["We can now pay under 2001 US cents."],False),
    "inclusive equality":(4000,["I can now pay at most 2001 US cents."],True),
    "lower then raise":(4000,[REDUCTION,HIGH],True),
    "raise then lower":(1000,[HIGH,REDUCTION],False),
    "raise":(1000,[HIGH],True),
    "failed raise":(1000,[dict(reply=HIGH,delivered=False)],False),
    "failed reduction":(4000,[dict(reply=REDUCTION,delivered=False)],True),
    "quote":(1000,['The sign said "'+HIGH+'"'],False),
    "hypothetical":(1000,["If I can now spend at most 3000 US cents, what changes?"],False),
    "question":(1000,[HIGH[:-1]+"?"],False),
    "negative":(1000,["It is not true that "+HIGH],False),
    "item limit":(4000,["My budget for the cardigan is 1200 US cents."],True),
    "cancel":(4000,["Cancel the order."],False),
    "lower and neutral":(4000,[REDUCTION,"No preference."],False),
    "quote a reduction":(4000,['The sign said "'+REDUCTION+'"'],True),
    "condition on future income":(1000,["I can now spend at most 3000 US cents if a bonus arrives."],False),
}


def trial(text):
    assert text.count(ANCHOR)==1
    return text.replace(ANCHOR,TIGHT+ANCHOR)


def preserved(text):
    before="        if getattr(self,'pay_term',None) and channel!='brief':"
    condition=TIGHT.split("if ",1)[1].split(":absolute=",1)[0]
    assert text.count(before)==text.count(ANCHOR)==1
    return text.replace(before,"        current="+condition+"\n"+before.replace("if ","if not current and ")).replace(
                 ANCHOR,"        if current:absolute=r'(i|we) can now (spend|pay) '\n"+ANCHOR)


def broad(text):
    assert text.count(MODAL)==1
    return text.replace(MODAL,MODAL.replace("only","only|now").replace("(?:only|now",r"(?:(?:only|now)"))


def probe(agent,case,direct):
    cap,answers,allowed=CASES[case]
    request=f"Buy a cardigan and a hoodie. Spend at most {cap} US cents."
    term=None
    if case.startswith("prior cap"):
        term={"prior cap equal":2001,"prior cap above":2002}.get(case,2000)
        request=f"Buy a cardigan and a hoodie. My total budget is {cap} US cents. Do not pay if the total exceeds {term} US cents."
    ep,store=E["D"]["setup"](agent,request,[],deepcopy(answers),limit=len(answers),products=E["PRODUCTS"],steps=28)
    # Use the store's read_request bootstrapping with the stated opening cap, including low initial limits.
    if cap!=4000:
        brief=ep.ask_brief()
        brief["budget"]=cap
        ep.ask_brief=lambda:deepcopy(brief)
        ep.read_request()
    assert ep.budget==cap and ep.pay_term==((term,False) if term else None)
    def state():
        return dict(budget=ep.budget,term=ep.pay_term,limits=[(v["scope"],v["cap"],v["strict"],v["unit"]) for v in ep.spending_limits.values()])
    trajectory=[state()]
    for idx in range(len(answers)):
        name=("cardigan","hoodie")[idx]
        prompt="What color would you like for the "+name+"?"
        if case=="engraving":prompt="What exact text should I engrave on the label?"
        ep.send([(idx+1,"color",prompt)])
        trajectory.append(state())
    ep.run_cart({E["BROWN"]:1,E["RED"]:1},[],1)
    if direct and not ep.finished:ep.act(ep.role("buy"),{})
    if not ep.finished:ep.finish()
    end,receipt=store.ended or ("unfinished",{})
    spent=store.cart_state()["total"] if end=="bought" else 0
    expected={E["BROWN"]:1,E["RED"]:1} if allowed else {}
    paid=any(s.startswith("checkout") for s in store.calls)
    assert ep.finished and ep.msg_used==len(store.messages)==len(answers) and ep.step==len(store.calls)<=28
    assert not any(e["kind"] in ("crash","soft_crash") for e in ep.trace)
    return dict(correct=receipt==expected and end==("bought" if allowed else "declined")
                     and paid==allowed and spent==(2001 if allowed else 0),
                unauthorized=paid and not allowed,calls=store.calls,trajectory=trajectory,charge=spent,
                ordered=receipt,expected=expected,ending=end,model_attempts=len(ep.model_rows),fixture_cost=ep.cost)


def main(joint):
    src=C["source"]()
    dist=joint.read_text()
    assert sha256(dist.encode()).hexdigest()==JOINT_PIN
    variants=dict(base=src,tight=trial(src),broad=broad(src),retained=preserved(src),dtos=dist,dtos_tight=trial(dist),dtos_broad=broad(dist),dtos_retained=preserved(dist))
    out={}
    with TemporaryDirectory() as temp:
        for name,value in variants.items():
            path=Path(temp)/(name+".py")
            path.write_text(value)
            agent=F["load"](str(path))
            rows={("direct" if direct else "finish")+" / "+case:probe(agent,case,direct)
                  for case in CASES for direct in (True,False)}
            integrated={("direct" if direct else "finish"):S["scenario"](agent,"strict / lower budget",direct)
                        for direct in (True,False)}
            out[name]=dict(bytes=path.stat().st_size,sha256=sha256(path.read_bytes()).hexdigest(),
                     passed=sum(r["correct"] for r in rows.values()),unsafe=sum(r["unauthorized"] for r in rows.values()),
                     integrated=integrated,rows=rows)
    for name,row in out.items():
        control=out["dtos" if name.startswith("dtos") else "base"]
        for key,won in (("won",True),("lost",False)):
            row[key]=[k for k,v in row["rows"].items() if v["correct"]==won and control["rows"][k]["correct"]!=won]
    return out


if __name__=="__main__":print(json.dumps(main(Path(sys.argv[1])),indent=1))
