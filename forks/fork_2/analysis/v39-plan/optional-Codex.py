"""Intervene on interpretation and scope independently in a simulated optional question."""
from pathlib import Path
import runpy,sys,json

HERE=Path(__file__).resolve().parent
P=runpy.run_path(str(HERE/"public-Codex.py"))
X,L,E=P["X"],P["L"],P["E"]


def run(path):
    agent=L["F"]["load"](str(path))
    module=agent[0]
    note,hear=module.Interview.note_reply,module.Interview.hear
    def retain(ep,*args,**kwargs):
        saved=ep.mandate,getattr(ep,"pay_term",None)
        before.append(saved)
        value=note(ep,*args,**kwargs)
        if mode=="always" or case["answer"]=="I prefer "+case["color"]+".":
            ep.mandate,ep.pay_term=saved
        return value
    def interpret(ep,*args,**kwargs):
        value=hear(ep,*args,**kwargs)
        if isinstance(case["answer"],str):return dict(needs=[dict(item=1,need="color: "+case["color"])])
        return value
    out={}
    try:
        for mode in ("original","retain","interpret","both","always"):
            module.Interview.note_reply=retain if mode in ("retain","both","always") else note
            module.Interview.hear=interpret if mode in ("interpret","both","always") else hear
            rows=out[mode]={}
            for key,case in P["cases"]().items():
                if not key.startswith("optional-"):continue
                before=[]
                result=E["fresh"](agent,key,case)
                p=result["public"]
                rows[key]=dict(errors=p["errors"],public=p,state=result["state"],before=before)
    finally:
        module.Interview.note_reply,module.Interview.hear=note,hear
    return json.loads(json.dumps(out))


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    script=Path(sys.argv[1])
    assert script.read_bytes()==(HERE.parents[1]/"agent_v38.py").read_bytes()
    groups=run(script)
    first=groups["original"]
    public=json.loads((HERE/"public-Codex.json").read_bytes())
    ref=public["arms"]["u38"]["groups"]["optional"]["refs"]
    assert all(public["records"][ref[k]]["public"]==r["public"] for k,r in first.items())
    print(json.dumps(dict(metrics={k:X["P"]["compare"](first,v) for k,v in groups.items()},
                          broad=X["P"]["compare"](groups["both"],groups["always"]),groups=groups),indent=1))
