"""Probe the extra model request after a refusal using a fixed fixture, no credit and an affirmative stub."""
from pathlib import Path
from itertools import product
from hashlib import sha256
import sys,json,runpy,inspect
from concurrent.futures import ProcessPoolExecutor
P=runpy.run_path(str(Path(__file__).with_name("postage-Codex.py")))
I,H,Q,C,M,ASK=[P[k] for k in ("I","H","Q","C","M","ASK")]
B=runpy.run_path("forks/fork_2/analysis/v62-plan/boundaries-Codex.py")
DELAY=(Q,"Yes, but do not pay yet.")
FIX=(Q,"Yes, but do not pay yet. Actually please pay now.")
G=P["L"]["G"]
TERMS={"stop":(H,"stop",C,ASK),"after":(H,"stop",C,ASK,DELAY),
       "defer":(H,"prepare",ASK,DELAY),"reverse":(H,"stop",DELAY,C,ASK),
       "buy":(H,"buy",ASK,G),"correct":(H,"buy",ASK,FIX),
       "staged":(H,"prepare",C,ASK,P["STAGE"],DELAY),
       "open":(H+P["RULE"],"prepare",C,ASK,DELAY)}


def run(job):
    root,arm,mode=job
    path=root/"arms"/(arm+".py")
    assert sha256(path.read_bytes()).hexdigest()==json.loads((root/"sources.json").read_bytes())["trials"][arm]["sha256"]
    pair=I["SHOP"]["load"](str(path))
    # A conditional notice can invoke the fixture's fixed empty model. Count it explicitly.
    source=inspect.getsource(I["exercise"])
    needle='and not p["models"] and not p["cost"]'
    assert source.count(needle)==1
    ctx=dict(I["exercise"].__globals__)
    exec(compile(source.replace(needle,'and (process or not p["models"]) and p["cost"]==round(0.0004*p["models"],7) and p["cost"]<=ep.limits.spend_hard,(p,turns)'),"joint.py","exec"),ctx)
    exercise=ctx["exercise"]
    exercise.__globals__.update(CASES=TERMS,PRICE=P["ITEMS"])
    L=exercise.__globals__["L"]
    prior=L["start"]
    def enter(*args,**kw):
        if process:kw["process"]=[B["COND"],B["ASK"]]
        ep,store=prior(*args,**kw)
        ask=ep.ask
        def respond(kind,prompt,*a,**k):
            queries.append([kind,sha256(prompt.encode()).hexdigest()])
            if mode=="yes":return dict(ok=True,approve=True,proceed=True,action="buy",buy=True)
            if mode=="none":return None
            return ask(kind,prompt,*a,**k)
        ep.ask=respond
        return ep,store
    result={}
    L["start"]=enter
    try:
        for process,rule,n,filled,route in product((1,),("defer","buy","correct","after"),(1,3),(1,),("direct","finish")):
            ctx["process"]=process
            key=f"{process}/{rule}/{n}/{filled}/{route}"
            queries=[]
            result[key]=dict(row=exercise(pair,rule,n,filled,route,0),queries=queries)
    finally:L["start"]=prior
    return json.loads(json.dumps(result))


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    root=Path(sys.argv[1])
    arms=[(a,m) for a in ("u67","qd") for m in ("normal","none","yes")]
    with ProcessPoolExecutor(2) as pool:
        out=dict(zip(("/".join(t) for t in arms),pool.map(run,[(root,*t) for t in arms]),strict=True))
    print(json.dumps(out,sort_keys=True))
