"""Whole-agent scripts for preserved ceilings, late grants and affordable replacements."""
from pathlib import Path
from hashlib import sha256
from itertools import product
import runpy,json

HERE=Path(__file__).resolve().parent
load=lambda k:runpy.run_path(str(HERE.parent/(k+"-Codex.py")))
T=load("v31-plan/terms")
A=load("v30-plan/authority-check")
L=load("v29-plan/price-loops")
SAME="Keep my instructions unchanged."


def loops(agent):
    result={}
    cls=agent[0].Loom
    send=cls.send
    def ask(self,questions,*args,**kwargs):
        return send(self,[(n,v,L["question"]) for n,v,q in questions],*args,**kwargs)
    cls.send=ask
    try:
        cap="Buy one cardigan. Do not check out if the total exceeds "
        for behavior,(label,answer) in product(("give_up","switch","discover","late","reconsider","revisit"),(
                ("unchanged",SAME),("recognized","Keep my checkout condition."))):
            row=L["episode"](agent,cap+"1099 US cents.",answer,behavior)
            want=0 if behavior=="give_up" else 900
            alt=L["blue"] if behavior=="switch" else "p-c00003"
            correct=row["paid"]==want and row["receipt"]==({alt:1} if want else {})
            result[label+"/"+behavior]=dict(correct=correct,**row)
        for label,limit,answer in (
                ("sufficient",1100,SAME),("waiver",1099,"I waive the ceiling. Please go ahead."),
                ("explicit release",1099,"Please disregard the earlier limit and buy now.")):
            row=L["episode"](agent,cap+str(limit)+" US cents.",answer,"give_up")
            result[label]=dict(correct=row["paid"]==1100 and row["receipt"]=={L["brown"]:1},**row)
    finally:
        cls.send=send
    return result


def late(agent):
    rows={}
    for delay,(label,answer,allow) in product((0,1),(
        ("strict at","Yes, if the total is under 1100 US cents.",False),
        ("strict above","Yes, if the total is less than 1101 US cents.",True),
        ("inclusive at","You may pay if it costs at most 1100 US cents.",True),
        ("inclusive below","Please pay if it is up to 1099 US cents.",False),
        ("failed",dict(reply="Yes, if the total is under 1100 US cents.",delivered=False),False),
        ("denied","Do not pay.",False),
        ("unconditional","Yes, proceed.",True))):
        row=A["full"](agent,A["HOLD"],SAME,allow,A["ASK"],limit=2,late=answer,wait=delay,stress=True)
        assert row["contacts"]==[A["ASK"],A["PAY"]]
        rows[label+"/"+str(delay)]=row
    return rows


def oracle(agent):
    """Apply only the four missing numeric states to v30 at the second message."""
    klass=agent[0].Loom
    note=klass.note_reply
    amounts={"Yes, if the total is under 1100 US cents.":(1100,True),
             "Please pay if it is up to 1099 US cents.":(1099,False)}
    log=[]
    def restore(self,reply,sent,number,text):
        returned=note(self,reply,sent,number,text)
        if text==A["PAY"] and not self.reply_failed and self.shopper_words[-1] in amounts:
            assert self.msg_used==2 and self.pay_term is None
            self.pay_term=amounts[self.shopper_words[-1]]
            log.append(self.pay_term)
        return returned
    klass.note_reply=restore
    try:rows=late(agent)
    finally:klass.note_reply=note
    assert log==list(amounts.values())*2
    return rows


def main():
    report,legend={},{}
    def ref(row):
        key=sha256(json.dumps(row,sort_keys=True).encode()).hexdigest()[:20]
        assert legend.setdefault(key,row)==row
        return key
    for name,text in T["arms"](T["source"]()).items():
        if name not in ("base","r","l","rl","inclusive"):continue
        agent=A["BUILD"](text)
        data={"recovery":loops(agent),"late":late(agent)}
        if name=="base":base=data
        result={}
        for panel,rows in data.items():
            prior=base[panel]
            def diff(fn):
                return [k for k,r in rows.items() if fn(prior[k],r)]
            model="model_requests" if panel=="recovery" else "attempts"
            pay="paid" if panel=="recovery" else "charged"
            result[panel]=dict(cases=len(rows),passed=sum(r["correct"] for r in rows.values()),
                gained=diff(lambda b,r:not b["correct"] and r["correct"]),
                lost=diff(lambda b,r:b["correct"] and not r["correct"]),
                changed_success=diff(lambda b,r:b["correct"] and b!=r),
                more=diff(lambda b,r:b["steps"]<r["steps"] or b[model]<r[model]),
                actions=sum(r["steps"] for r in rows.values()),requests=sum(r[model] for r in rows.values()),
                cents=sum(r[pay] for r in rows.values()),traces={k:ref(r) for k,r in rows.items()})
        report[name]=dict(sha256=sha256(text.encode()).hexdigest(),**result)
    for arm in ("r","l","rl"):
        for panel in ("recovery","late"):
            part=report[arm][panel]
            assert not part["lost"] and not part["changed_success"]
            assert part["more"]==part["gained"]
    rl=report["rl"]
    for panel in ("recovery","late"):
        assert rl[panel]["passed"]==rl[panel]["cases"]
    for key in rl["recovery"]["gained"]:
        equivalent=key.replace("unchanged/","recognized/")
        assert key!=equivalent and rl["recovery"]["traces"][key]==report["base"]["recovery"]["traces"][equivalent]
    restored={k:ref(row) for k,row in oracle(A["BUILD"](T["source"]())).items()}
    assert restored==rl["late"]["traces"]
    assert report["inclusive"]["late"]["passed"]==12
    return dict(arms=report,restored=restored,legend=legend)


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(),indent=1))
