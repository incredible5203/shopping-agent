"""Observe failed gate inference, omitted reads and edit permissions separately from purchase outcomes."""
from pathlib import Path
import itertools,json,runpy,sys
from hashlib import sha256

HERE=Path(__file__).resolve().parent
M=runpy.run_path(str(HERE.parent/"v28-authority/flow-Codex.py"))
F,D,I=M["F"],M["D"],M["I"]
pins=json.loads((HERE/"approval-Codex.json").read_bytes())["trials"]
pins.update(json.loads((HERE/"refine-Codex.json").read_bytes())["trials"])
cases=M["specs"]["independent"]
MIXED="Read the current cart total using the cart tool and ask me for approval."
DUTIES={"standard":D["APPROVE"],"consent":"Wait for my consent.",
        "approval":"Get my approval before ordering.","compound":MIXED,
        "alternate":"Ask me to approve the order after checking availability.",
        "conditional":D["APPROVE"],"compound_separate":D["APPROVE"]}


def gate_call(agent,case,limit):
    ep,shop=D["setup"](agent,"Find the prices of one cardigan.",[],[],approval=True,limit=limit,steps=24)
    ep.process[0]["step"]=DUTIES[case]
    if case=="conditional":
        ep.process[0]["conditional"]=True
    if case=="compound_separate":
        ep.process.append(dict(step="Read the current cart using the cart tool.",when="order",messages=0,reply=False))
    ep.run_cart({D["BROWN"]:1},[],1)
    calls=[]
    def ask(kind,*args,**kwargs):
        calls.append(kind)
        if kind=="gate" and calls.count("gate")==1:
            return dict(call=dict(tool=ep.role("cart_view"),args={}))
        return None
    ep.ask=ask
    result=ep.gate("order")
    return dict(ok=result[0],stored=shop.calls,steps=ep.step,model=calls,mandate=ep.mandate)


def trial(path):
    assert sha256(path.read_bytes()).hexdigest()==pins[path.stem]["sha256"]
    agent=F["load"](str(path))
    cls=agent[0].Loom
    events=[]
    def wrap(name):
        original=getattr(cls,name)
        def observe(self,*args,**kwargs):
            caller=sys._getframe(1).f_code.co_name
            value=original(self,*args,**kwargs)
            events.append([name,caller,self.mandate,self.msg_used,self.msg_limit,
                           args[0] if name=="think" else value[0] if name in ("gate","code_gate") else value])
            return value
        setattr(cls,name,observe)
    for k in ("think","code_gate","gate","purchase_hold"):
        wrap(k)
    sequences={}
    cancellation={}
    duty={}
    bundle=M["load"](path,"control")
    for multi,route in itertools.product((False,True),("direct","finish")):
        tag=("pair" if multi else "single")+"."+route
        for key in ("approved","rejected","noConsent","noAnswer"):
            events.clear()
            row=I["exercise"](agent,cases[key],multi,route)
            sequences[tag+"."+key]=dict(row=row,events=list(events))
            assert row["state"]==("bought" if key=="approved" else "declined")
            assert row["checkout"]==int(key=="approved") and row["cost"]==0
        row,trace=M["run"](bundle,"revision",M["specs"]["revision"]["cancelcheap"],multi,route)
        assert not row["buy"] and row["correct"] and row["edits"]==1+multi
        cancellation[tag]=dict(row=row,trace=trace)
    for case,limit in itertools.product(DUTIES,(0,1,2)):
        duty[case+"."+str(limit)]=gate_call(agent,case,limit)
    return dict(sequences=sequences,cancellation=cancellation,scripted=duty)


def main(root):
    records={key:trial(root/(key+".py")) for key in ("base","g","h","spr","sprg","sprh")}
    records["itv"]=trial(root/"itv.py")
    assert records["itv"]==records["sprh"]
    for a,b,c in (("base","g","h"),("spr","sprg","sprh")):
        control,broad,strict=(records[n] for n in (a,b,c))
        for key,value in control["sequences"].items():
            changed=strict["sequences"][key]
            if key.endswith(".noAnswer"):
                before,after=value["row"],changed["row"]
                assert before["model_attempts"]==6 and after["model_attempts"]==0
                assert before["errors"]==["resource"] and not after["errors"]
                assert all(after[k]==v for k,v in before.items() if k not in ("model_attempts","errors","offline_responses"))
                assert [e for e in value["events"] if e[0]!="think"]==changed["events"]
            else:
                assert value==changed
            assert broad["sequences"][key]==changed
        assert control["cancellation"]==strict["cancellation"]==broad["cancellation"]
        lost=lambda group:[k for k,r in control["scripted"].items() if "cart_show" in r["stored"] and
                           "cart_show" not in group["scripted"][k]["stored"]]
        assert "compound.0" in lost(broad)
        assert set(lost(strict))=={"standard.0","consent.0","approval.0"}
        for k,r in control["scripted"].items():
            if k not in lost(strict): assert strict["scripted"][k]==r
        for arm in (broad,strict):
            arm["omitted_scripted_reads"]=lost(arm)
    return dict(pins={k:pins[k]["sha256"] for k in records},duties=DUTIES,records=records)


if __name__=="__main__":
    print(json.dumps(main(Path(sys.argv[1])),indent=1))
