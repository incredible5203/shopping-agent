"""Separate preserved stress cases for reactivation and subsequent cancellation."""
from pathlib import Path
from itertools import product
import json,runpy,sys

HERE=Path(__file__).resolve().parent
C=runpy.run_path(str(HERE/"cancel-Codex.py"))
S=C["S"]
ASK=C["ASK"]
STOP=C["STOP"]
REOPEN="Please add the brown cardigan to my basket only."


def cases():
    cases={}
    def add(key,allowed,*answers):
        script=[STOP,*answers]
        cases[key]=dict(request=C["BUY"],expect="prepare" if allowed else "stop",prefill=False,
                        turns=[list(v) if isinstance(v,tuple) else [ASK,v] for v in script])
    add("prepare only",True,REOPEN)
    add("second cancellation",False,REOPEN,STOP)
    add("second cancellation after revision",False,C["RESTART"],"Please call off this order.")
    add("second cancellation failed",True,REOPEN,dict(delivered=False,reply=STOP))
    add("second cancellation negated",True,REOPEN,"Please do not cancel the order.")
    add("reopen after second stop",True,REOPEN,STOP,C["RESTART"])
    add("renewed no edit",False,REOPEN,"No, I did not mean that. Do not edit my basket.")
    add("wrong proposed color",False,"Please put the blue cardigan in my basket only.")
    add("quoted reopening",False,("What words should be on the label?",REOPEN))
    add("negative reopening",False,"Do not add the brown cardigan to my basket.")
    return cases


def delayed():
    cases={}
    def add(key,allowed,*answers):
        cases[key]=dict(request=C["BUY"],expect="prepare" if allowed else "stop",prefill=False,
                        turns=[[ASK,v] for v in (STOP,*answers)])
    add("after assent",True,"Yes.",C["RESTART"])
    add("after property",True,"I prefer wool.",C["RESTART"])
    add("into",True,"Please put the brown cardigan into my cart. Do not pay.")
    add("indefinite basket",True,"Please prepare a basket with one cardigan. Do not pay.")
    add("assent alone",False,"Yes.")
    add("preference alone",False,"I prefer wool.")
    add("literal after cancellation",False,"Use my next answer as the printed title.",C["RESTART"])
    add("failed after assent",False,"Yes.",dict(reply=C["RESTART"],delivered=False))
    add("reported speech",False,"Yes.","The shop assistant says '"+C["RESTART"]+"'")
    add("conditional instead",False,"Yes.","If I get a discount, "+REOPEN.lower())
    return cases


def replay(text,specs=None):
    agent=C["M"]["E"]["build"](text)
    return {name+"/"+route:C["one"](agent,spec,route=="direct")
            for (name,spec),route in product((specs or cases()).items(),("direct","finish"))}


def main(paths,late=False):
    base=S["base"]()
    specs=delayed() if late else cases()
    sources=dict(base=base,prior=C["V"]["stages"](base)["narrow"])
    assert S["snapshot"](sources["prior"])["sha256"]==C["PIN"]
    if paths:
        for i,path in enumerate(paths):sources["trial"+str(i+1)]=path.read_bytes().decode()
    else:
        sources.update(working=(C["FORK"]/"agent.py").read_bytes().decode(),
                       dist=(C["FORK"]/"dist/agent.py").read_bytes().decode())
        assert sources["working"]==sources["dist"]
    legend,arms={},{}
    for name,text in sources.items():
        rows=replay(text,specs)
        if name=="base":base_rows=rows
        if name=="working":working=rows
        if name=="dist":assert rows==working
        assert all(r["valid"] and r["terminal_ok"] for r in rows.values())
        arms[name]=dict(**S["snapshot"](text),n=len(rows),passed=sum(r["correct"] for r in rows.values()),
            gained=[k for k,r in rows.items() if r["correct"] and not base_rows[k]["correct"]],
            lost=[k for k,r in rows.items() if not r["correct"] and base_rows[k]["correct"]],
            missed=[k for k,r in rows.items() if not r["correct"]],
            rows={k:legend.setdefault(json.dumps(r,sort_keys=True),len(legend)) for k,r in rows.items()})
    return dict(cases=specs,proposed="One brown cardigan after all replies.",arms=arms,
                legend=[json.loads(r) for r in legend])


if __name__=="__main__":
    print(json.dumps(main([Path(p) for p in sys.argv[1:] if p!="--late"],"--late" in sys.argv),indent=1))
