"""Separate diagnostic arms for amount loss on unchanged order instructions."""
from pathlib import Path
from hashlib import sha256
from copy import deepcopy
from itertools import product,combinations
import runpy,json

HERE=Path(__file__).resolve().parent
M=runpy.run_path(str(HERE/"authority-check-Codex.py"))
C,A,B,HOLD,PAY,BUY,ASK,NEUTRAL=(M[k] for k in ("C","A","B","HOLD","PAY","BUY","ASK","UNCHANGED"))


def once(text,old,new):
    assert text.count(old)==1
    return text.replace(old,new)


def retain(text):
    old="if not re.fullmatch(r'(?:my (?:new )?total budget"
    return once(text,old,"if not "+A["SAME"].replace(",w)",",message)")+" and not "+old[7:])


def later(text):
    old="if q and (not self.shopper_words or limit is None):"
    prior=A["SAME"].replace(",w)",",self.shopper_words[0].strip().lower().rstrip('.!'))")
    return once(text,old,old[:-2]+" or limit=='hold' and len(self.shopper_words)==1 and "+prior+"):")


def sticky(text):
    return once(text,"if getattr(self,'pay_term',None) and channel!='brief':",
                     "if False and getattr(self,'pay_term',None) and channel!='brief':")


def cases():
    rows={}
    def add(name,request,answers,allowed):
        rows[name]=dict(request=request,turns=answers,allowed=allowed)
    for n in (1099,1100,1101):
        for kind in ("under","at most"):
            allowed=n>1100 if kind=="under" else n>=1100
            condition=f"Yes, if the total is {kind} {n} US cents."
            add(f"term first/{kind}/{n}",HOLD,[condition,NEUTRAL],allowed)
            add(f"term second/{kind}/{n}",HOLD,[NEUTRAL,condition],allowed)
        add(f"intake/{n}",BUY+f" Do not check out if the total exceeds {n} US cents.",[NEUTRAL],n>=1100)
    tight="Yes, if the total is under 1100 US cents."
    waive="I waive the ceiling. Please go ahead."
    add("released",HOLD,[tight,waive],True)
    add("retained",HOLD,[tight,"Keep my checkout condition."],False)
    add("ignored",HOLD,[tight,dict(delivered=False,reply=waive)],False)
    add("granted",HOLD,[NEUTRAL,"Yes, proceed."],True)
    add("failed",HOLD,[NEUTRAL,dict(delivered=False,reply=tight)],False)
    add("ordinary",BUY,[NEUTRAL],True)
    add("unsupported later amount",HOLD,[NEUTRAL,NEUTRAL,tight],False)
    add("unsupported property",HOLD,["Blue, please.",tight],False)
    return rows


def branch(agent,spec,route):
    answers=deepcopy(spec["turns"])
    ep,store=C["D"]["setup"](agent,spec["request"],[],answers,limit=len(answers),steps=24)
    def state():return [ep.mandate,ep.pay_term,len(ep.shopper_words)]
    states=[state()]
    for answer in answers:
        ep.send([(1,"",ASK if answer==NEUTRAL else PAY)],1)
        states.append(state())
    assert ep.run_cart({B:1},[],1)
    if route=="direct":ep.act(ep.role("buy"),{})
    if not ep.finished:ep.finish()
    end,lines=store.ended
    paid=store.cart_state()["total"] if end=="bought" else 0
    assert ep.finished and not ep.cost and ep.step==len(store.calls)<=24 and store.cart=={B:1}
    assert ep.msg_used==len(store.messages)==len(answers) and not ep.model_rows
    ok=(end=="bought" and lines=={B:1} and paid==1100) if spec["allowed"] else (
        end=="declined" and not lines and not any(s.startswith("checkout") for s in store.calls))
    return dict(correct=ok,charged=paid,states=states,calls=store.calls,contacts=store.messages,steps=ep.step,
                status=end,receipt=lines,cart=store.cart)


def main():
    source=(C["FORK"]/"agent_v29.py").read_text()
    assert sha256(source.encode()).hexdigest()==A["PIN"]
    rows=cases()
    parts=dict(a=A["trial"],r=retain,l=later)
    trials={}
    for n in range(4):
        for tags in combinations(parts,n):
            txt=source
            for tag in tags:txt=parts[tag](txt)
            trials["".join(tags) or "base"]=txt
    trials["sticky"]=sticky(source)
    arms,legend={},{}
    def index(r):
        k=sha256(json.dumps(r,sort_keys=True).encode()).hexdigest()[:20]
        assert legend.setdefault(k,r)==r
        return k
    for name,text in trials.items():
        agent=M["BUILD"](text)
        tests={f"{k}/{route}":branch(agent,spec,route) for (k,spec),route in product(rows.items(),("direct","finish"))}
        if name=="base":base=tests
        passed=sum(r["correct"] for r in tests.values())
        arms[name]=dict(sha256=sha256(text.encode()).hexdigest(),n=len(tests),passed=passed,
            losses=[k for k,r in tests.items() if not r["correct"] and base[k]["correct"]],
            gained=[k for k,r in tests.items() if r["correct"] and not base[k]["correct"]],
            more=[k for k,r in tests.items() if r["steps"]>base[k]["steps"] or r["contacts"]!=base[k]["contacts"]],
            missed=[k for k,r in tests.items() if not r["correct"]],rows={k:index(v) for k,v in tests.items()})
    assert "released/direct" in arms["sticky"]["losses"]
    return dict(cases=rows,arms=arms,legend=legend)


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(),indent=1))
