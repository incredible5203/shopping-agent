"""Causal state swaps after an automatic question and shorter scripted entry runs."""
from pathlib import Path
from hashlib import sha256
from itertools import product
import json,runpy,sys

HERE=Path(__file__).resolve().parent
E=runpy.run_path(str(HERE.parent/"v31-build/structure-entry-Codex.py"))
PINS=json.loads((HERE/"sources-Codex.json").read_bytes())["trials"]
CASES={k:E["CASES"][k] for k in ("unsolicited refusal","unsolicited limit","automatic accepted","automatic cap")}
CASES.update({"inclusive":(E["HOLD"],[E["EQUAL"]],None,True),
              "open strict":(E["BUY"],[E["STRICT"]],None,False),
              "explicit permission":(E["BUY"],["Yes, proceed."],None,True)})


def run(agent,spec,steps,swap=None):
    module=agent[0]
    entry=module.agent_main
    note=module.Loom.note_reply
    log=[]
    def limited(payload):
        payload["environment"]["policy_view"]["max_steps"]=steps
        return entry(payload)
    def observed(self,*a):
        def state():return [self.mandate,self.pay_term]
        before=state()
        result=note(self,*a)
        actual=state()
        if swap:
            field,value=swap
            setattr(self,field,value)
        log.append([before,actual,state()])
        return result
    module.agent_main=limited
    module.Loom.note_reply=observed
    try:r=E["one"](agent,spec)["result"]
    finally:
        module.agent_main=entry
        module.Loom.note_reply=note
    assert len(log)==1 and r["steps"]<=steps
    assert r["contacts"]==["What color or material would you like for the cardigan?"]
    assert r["receipt"]==({E["B"]:1} if r["charged"] else {})
    assert (r["status"],r["charged"]) in {("bought",1100),("declined",0)}
    assert [a for a in r["calls"] if a.startswith("checkout")]==(["checkout 1100"] if r["charged"] else [])
    return dict(correct=r["charged"]==1100*spec[-1] and r["cart"]=={E["B"]:1},state=log[0],public=r)


def main(root):
    arms,agents={},{}
    for k in ("base","dto","dtos"):
        path=root/(k+".py")
        assert sha256(path.read_bytes()).hexdigest()==PINS[k]["sha256"]
        agent=agents[k]=E["F"]["load"](str(path))
        rows={key+"/"+str(steps):run(agent,spec,steps)
              for (key,spec),steps in product(CASES.items(),(10,12,16,24))}
        if k=="base":base=rows
        def diff(test):return [key for key,r in rows.items() if test(base[key],r)]
        arms[k]=dict(passed=sum(r["correct"] for r in rows.values()),cases=len(rows),
             gains=diff(lambda b,r:not b["correct"] and r["correct"]),
             losses=diff(lambda b,r:b["correct"] and not r["correct"]),
             changed_success=diff(lambda b,r:b["correct"] and b["public"]!=r["public"]),
             missed=diff(lambda b,r:not r["correct"]),
             more=diff(lambda b,r:any(r["public"][x]>b["public"][x] for x in ("steps","simulated_usd"))),rows=rows)
    assert arms["dto"]==arms["dtos"]
    swaps={}
    for key in ("unsolicited refusal","unsolicited limit","open strict"):
        field="mandate" if key.endswith("refusal") else "pay_term"
        idx=int(field=="pay_term")
        a,b=[arms[k]["rows"][key+"/24"] for k in ("base","dtos")]
        assert not a["correct"] and b["correct"]
        assert a["state"][1][1-idx]==b["state"][1][1-idx]
        def swap(k,target):
            r=run(agents[k],CASES[key],24,(field,target["state"][1][idx]))
            assert r["public"]==target["public"] and r["state"][-1]==target["state"][-1]
            return r["state"]
        swaps[key]=dict(field=field,restore=swap("base",b),erase=swap("dtos",a))
    return dict(cases=CASES,arms=arms,swaps=swaps)


if __name__=="__main__":
    assert __debug__
    print(json.dumps(main(Path(sys.argv[1])),indent=1))
