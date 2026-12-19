"""Cross approval and envelope shapes using the executable predicates from the proposed program."""
from pathlib import Path
from itertools import product
from hashlib import sha256
from collections import Counter
import sys,json,ast,runpy,re
A=Path("forks/fork_2/analysis")
G=runpy.run_path(str(A/"v62-plan/boundaries-Codex.py"))
C=runpy.run_path(str(A/"v63-plan/contracts-Codex.py"))
ASK,NOTICE=G["ASK"],G["COND"]
MODES=dict(normal=[NOTICE,ASK],reverse=[ASK,NOTICE],stock=[G["STOCK"],ASK],
           repeat=[NOTICE,dict(ASK,messages=2)],extra=[NOTICE,ASK,ASK],sole=[ASK],
           preference=[dict(NOTICE,when="choose"),ASK],conditional=[NOTICE,dict(ASK,conditional=True)])
WORDS=["Thanks.","THANK  YOU!!","Noted.","Thank you very much.","Thanks?","Yes","Thanks, proceed.",
       "Not yet.",'Write "Thanks" on the card.',"Thanks for asking.","Do not pay. Actually please pay now.",
       "Thanks. Do not pay.","Thank you, please never pay now!","Noted?","Thanks??","Thanks. Please pay now.",
       "Thanks. Do not pay. Actually please pay now.",
       "Yes. Actually do not pay.","Noted, don’t pay now!","THANK YOU???","Yes. Never pay?",
       "Yes. Do not pay. Actually please pay now.","Yes. Never pay in person.","Yes, proceed."]
VETO=["Yes, but never pay.","Yes, but please don’t pay for this order.","Thank you. Do not pay for the order.",
      "Yes, only below fifty cents.","Yes only up to 49 US cents.","Yes, only less than 50 cents."]
OK=["Yes, only at most 50 cents.","Yes, only under 51 cents.","Yes, only below 50 dollars.",
    "Yes, only under 5.0 cents.","Yes, only below cents.","Yes, only below a hundred cents.",
    "Yes, only below 50 cents per item.","Yes, but do not pay for this order. I changed my mind. Pay.",
    "Yes. Never pay for the order in cash.","Yes, only below 50 cents?","Yes, only under 1234567890 cents."]
VETO+=["Yes, but do not pay yet.","Thank you. Please don't pay yet!", "Noted. Don’t pay yet."]
OK+=["Yes, but do not pay yet. Actually please pay now.",'Print "do not pay yet". Yes.',"Yes, never pay now yet.","Yes, never pay. yet."]
WORDS+=VETO+OK
BRIEFS=dict(C["REQUESTS"],trade="I have to sign off.",negation="I do not need to sign off.",mention="She must sign off.")
ORIGINS=("plain","reply","delivered","sent","nested","merchant","double","array","sibling","deep","number","unknown","fault","empty")
PERMIT={"signoff","must","trade","polite","token","custom"}


def main(root):
    path=root/"arms/qd.py"
    assert sha256(path.read_bytes()).hexdigest()==json.loads((root/"sources.json").read_bytes())["trials"]["qd"]["sha256"]
    module=C["H"]["L"]["load"](str(path))[0]
    ep=object.__new__(module.Loom)
    ep.numbered=lambda:[]
    ep.refused_at=-1
    tree=ast.parse(path.read_bytes())
    pieces={}
    for fn in ast.walk(tree):
        if not isinstance(fn,ast.FunctionDef) or fn.name not in ("note_reply","code_gate"):continue
        for node in ast.walk(fn):
            if isinstance(node,ast.Assign) and len(node.targets)==1 and isinstance(node.targets[0],ast.Name):
                name=node.targets[0].id
                if name in ("instruction","direct","brief"):
                    assert name not in pieces
                    pieces[name]=compile(ast.Expression(node.value),str(path),"eval")
            if isinstance(node,ast.If):
                text=ast.unparse(node.test)
                if "PAY_VETO" in text and "ack" in text:pieces["neutral"]=compile(ast.Expression(node.test),str(path),"eval")
                if "self.held_call" in text and "not held" in text:pieces["exit"]=compile(ast.Expression(node.test),str(path),"eval")
    assert set(pieces)=={"neutral","exit","instruction","direct","brief"}
    fn=next(n for n in ast.walk(tree) if isinstance(n,ast.FunctionDef) and n.name=="note_reply")
    branch=next(n for n in ast.walk(fn) if isinstance(n,ast.If) and ast.unparse(n.test)=="approval is not None and (not self.reply_failed)")
    assert ast.unparse(branch.body[0]).startswith("ack = ") and isinstance(branch.body[1],ast.If)
    extract=compile(ast.Module(body=branch.body[:2],type_ignores=[]),str(path),"exec")
    groups=Counter()
    values=[]
    for mode,event,told,used in product(MODES,("none","price","stock","checkout_price"),(False,True),(1,2,3)):
        ep.process=MODES[mode]
        ep.total_told=("x",(320,"US CENTS")) if told else None
        ep.notes=[event+" changed"] if event in ("price","stock") else []
        ep.order_events={("price",1):2} if event=="checkout_price" else {}
        ep.msg_limit,ep.msg_used=2,used
        active=event=="stock" if mode=="stock" else event in ("price","checkout_price")
        eligible=mode in ("normal","reverse","stock") and not active and not told and used==2
        for scenario,w,form,protection in product(BRIEFS,WORDS,ORIGINS,("free","term","hold")):
            ep.request=BRIEFS[scenario]
            ep.mandate="hold" if protection=="hold" else ""
            answer=dict(plain=w,reply={"reply":w},delivered={"reply":w,"delivered":True},
                        sent={"reply":w,"sent":True},nested={"data":{"reply":w}},merchant={"author":"merchant","reply":w},
                        double={"reply":{"reply":w}},array={"data":[{"reply":w}]},sibling={"data":{"reply":w},"meta":True},
                        deep={"data":{"reply":{"reply":w}}},number={"reply":{"reply":5}},unknown={"box":{"reply":w}},
                        fault={"data":{"reply":w,"failed":True}},empty={})[form]
            ctx=dict(self=ep,GROUND_NUMBERS=module.GROUND_NUMBERS,approval=((),(50,"US CENTS")),PAY_VETO=module.PAY_VETO,re=re,answer=answer,words=ep.spoken(answer),active=protection=="term")
            for name in ("instruction","direct","brief"):ctx[name]=eval(pieces[name],ctx)
            exec(extract,ctx)
            decision=bool(eval(pieces["neutral"],ctx))
            token=w in (WORDS[0],WORDS[4],WORDS[14]) and scenario in ("token","polite") or w in (WORDS[1],WORDS[19]) and scenario=="custom"
            wanted=eligible and scenario in PERMIT and w in WORDS[:5]+WORDS[11:15]+WORDS[17:21]+VETO and not token and form in (*ORIGINS[:3],"nested","double") and protection=="free"
            assert decision==wanted,(mode,event,told,used,scenario,w,form,protection,ctx["instruction"])
            if decision:groups[scenario]+=1
            values.append(decision)
    # Reuse the compiled predicate with a valid active context and unusual quotes.
    ep.request="I must sign off."
    ep.process=MODES["normal"]
    ep.msg_used,ep.mandate,ep.notes,ep.order_events,ep.total_told=2,"",[],{},None
    boundary=[]
    for unit,due in product(("US CENTS","CENTS","USD","CAD",""),(None,0,49,50,51,100)):
        for terms in ("below","under","less than","at most","up to"):
            w=f"Yes, only {terms} fifty cents."
            ctx.update(answer=w,words=w,active=False,approval=((),(due,unit)))
            for name in ("instruction","direct","brief"):ctx[name]=eval(pieces[name],ctx)
            exec(extract,ctx)
            decision=bool(eval(pieces["neutral"],ctx))
            want=unit=="US CENTS" and due is not None and not (due<=50 if terms in ("at most","up to") else due<50)
            assert decision==want,(w,due,unit,decision)
            boundary.append(decision)
    exit_hits=[]
    for stage,held,marker in product(("order","choose","search"),("","veto"),("","Payment refused","Payment withheld","Shopping cancelled")):
        ep.held_call=marker
        hit=bool(eval(pieces["exit"],dict(self=ep,stage=stage,held=held)))
        assert hit==(stage=="order" and not held and marker=="Payment refused")
        if hit:exit_hits.append([stage,held,marker])
    return dict(units=len(boundary),unit_hits=sum(boundary),cases=len(values),hits=sum(values),by_request=groups,digest=sha256(bytes(values)).hexdigest(),
                exit_cases=24,exit_hits=exit_hits,answers=WORDS,origins=ORIGINS,requests=BRIEFS)


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1])),sort_keys=True))
