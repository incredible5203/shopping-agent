"""Short horizons and an isolated substitution of correct interpretation on optional questions."""
from pathlib import Path
import runpy,sys,json
from copy import deepcopy

HERE=Path(__file__).resolve().parent
P=runpy.run_path(str(HERE/"public-Codex.py"))
X,L,E=P["X"],P["L"],P["E"]
D=X["D"]


def run(path):
    agent=L["F"]["load"](str(path))
    module=agent[0]
    entry,hear=module.agent_main,module.Interview.hear
    def bounded(inp):
        inp["environment"]["policy_view"]["max_steps"]=limit
        return entry(inp)
    def correct(ep,*args,**kwargs):
        original=hear(ep,*args,**kwargs)
        heard.append(deepcopy(original))
        return dict(needs=[dict(item=1,need="color: "+case["color"])])
    out={}
    module.agent_main=bounded
    try:
        for limit in (10,12,16,20,24):
            rows=out["required/"+str(limit)]={}
            for key,case in P["cases"]().items():
                if not key.startswith("required"):continue
                result=L["public"](agent,key,case)
                assert len(result["public"]["calls"])<=limit
                rows[key]=result
        for mode in ("original","interpreted"):
            module.Interview.hear=hear if mode=="original" else correct
            rows=out["optional/"+mode]={}
            for key,case in P["cases"]().items():
                if not key.startswith(("optional-ordinary/","optional-wait/","optional-exact/","optional-low/","optional-stop/")):continue
                heard=[]
                result=E["fresh"](agent,key,case)
                p=result["public"]
                assert len(p["calls"])<=24
                rows[key]=dict(errors=p["errors"],public=p,state=result["state"],returned=heard)
    finally:
        module.agent_main,module.Interview.hear=entry,hear
    return json.loads(json.dumps(out))


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    paths=list(map(Path,sys.argv[1:]))
    assert paths[0].read_bytes()==(HERE.parents[1]/"agent_v38.py").read_bytes()
    reports=X["compare"](paths,run,subset=False)
    for k in ("u38","vote"):
        groups=reports["arms"][k]["groups"]
        assert groups["required/24"]["digest"]==json.loads((HERE/"public-Codex.json").read_bytes())["arms"][k]["groups"]["required"]["digest"]
    print(json.dumps(reports,indent=1))
