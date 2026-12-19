"""Vary proposed links and the observed product evidence in the four-line store."""
from pathlib import Path
from itertools import product
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import sys,json,inspect,runpy,re
S=runpy.run_path(str(Path(__file__).with_name("stores-Codex.py")))
I,B=S["I"],S["B"]
H=I["H"]
RULE=" All fittings must have the same thread. Do not buy mismatched parts."
CASES={
 "sign":(RULE,"G3",True),
 "wrong":(RULE,"G1",False),
 "dual":(RULE,"G1 / G3",True),
 "unknown":(" Verify every thread is G3 before paying.",None,False),
 "adapter":(" Different threads are fine because I have an adapter.","G1",True),
 "printed":(' Print "All fittings must have the same thread" on the box. Any size works.',"G1",True),
 "unless":(" All fittings must have the same thread unless a reducer is supplied. I supply the reducer.","G1",True),
 "alias":(RULE," G3 ",True)}
MODES=("control","links","equal","joint")


def fixture(mode):
    source=inspect.getsource(I["fixture"])
    start=source.index('    if route=="wrong":')
    end=source.index('    if route=="one":')
    source=source[:start]+'''    spec=CASES[route][1]
    if route!="sign":
        attrs=cards[DATA[3][0]]["attributes"]
        if spec is None:attrs.pop("thread")
        else:attrs["thread"]=spec
        if route=="wrong":cards[DATA[3][0]]["thread"]=spec
'''+source[end:]
    source=source.replace('question+="'+RULE+'"','question+=CASES[route][0]')
    source=source.replace("    if shared:brief.update",'''    if links:brief["fits"]=[{"item":4,"with":1}]
    if shared:brief.update''')
    source=source.replace("shared=shared,approve=approve","shared=shared,approve=approve,CASES=CASES,links=links")
    source=source.replace("    allowed=current and approve(route,kind_reply)",'    allowed=current and CASES[route][2]')
    source=source.replace('    if n==4:assert (len({cards[i].get("thread",a["thread"]) for i,t,s,p,a in order})==1)==(route!="wrong")','')
    assert "if links:" in source and "allowed=current and CASES" in source and "question+=CASES" in source
    g=dict(I["fixture"].__globals__,CASES=CASES,links=mode in ("links","joint"),TERMS=dict.fromkeys(CASES,I["SIGN"]))
    exec(compile(source,"fittings-store.py","exec"),g)
    return g["fixture"]()


def run(job):
    root,mode=job
    path=root/"arms/u67.py"
    assert sha256(path.read_bytes()).hexdigest()==json.loads((root/"sources.json").read_bytes())["trials"]["u67"]["sha256"]
    pair=H["L"]["load"](str(path))
    cls=pair[0].Loom
    old,match,links=cls.purchase_hold,cls.assignments_fit,cls.pair_links
    audit={}
    def assignments(ep,lines):
        ok=match(ep,lines)
        audit.setdefault("assignments",[]).append(ok)
        return ok
    def check(ep,*args,**kw):
        verdict=links(ep,*args,**kw)
        audit.setdefault("relations",[]).append(verdict[0])
        return verdict
    def gate(ep):
        result=old(ep)
        facts={i:ep.record(i).get("attributes",{}).get("thread") for i in ep.held_cart()}
        audit.setdefault("checks",[]).append(dict(bound=list(ep.bound),threads=facts,prior=result))
        if mode in ("equal","joint") and not result and len(set(facts.values()))>1:return "The listed thread values differ"
        return result
    cls.purchase_hold,cls.assignments_fit,cls.pair_links=gate,assignments,check
    db=S["original"]("irrigation")
    play=fixture(mode)
    rows,log={},{}
    for rule,origin,field in product(CASES,("merchant","failed"),("data","reply")):
        audit={}
        label=origin+"-"+field+"-yes"
        key=f"4/26/{rule}/{label}"
        row=play(pair,4,26,rule,label)
        if mode=="control" and rule in ("wrong","sign"):assert row==db[key]
        rows[key]=row
        log[key]=audit
    return mode,rows,log


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    root=Path(sys.argv[1])
    out={}
    with ProcessPoolExecutor(2) as pool:
        for mode,rows,log in pool.map(run,[(root,m) for m in MODES]):
            if mode=="control":base=rows
            r=B["compare"](base,rows)
            if mode=="control":r["changes"]=base
            out[mode]=dict(record=r,trace=log)
            print(mode,r["by"]["total"],file=sys.stderr,flush=True)
    print(json.dumps(out,sort_keys=True))
