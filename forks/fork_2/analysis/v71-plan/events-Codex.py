"""Repeat offer interventions on both programs. These probes cannot authorize a build."""
from pathlib import Path
from functools import lru_cache
import sys,runpy,re,json
if hasattr(runpy,"_get_code_from_file"):
    runpy._get_code_from_file=lru_cache(None)(runpy._get_code_from_file)
F=Path("forks/fork_2/analysis/v65-plan")
def study(root,arm,kind):
    file=F/(kind+"-Codex.py")
    src=file.read_text()
    assert src.count("arms/u64.py")==src.count('["u64"]')==1
    ctx=dict(__file__=str(file),__name__="harness")
    exec(compile(src.replace("arms/u64.py","arms/"+arm+".py").replace('["u64"]','["'+arm+'"]'),str(file),"exec"),ctx)
    original=ctx["install"]
    def install(cls,mode):
        if mode not in ("amount","reset"):return original(cls,mode)
        old=cls.note_reply
        def see(ep,*args,**kw):
            result=old(ep,*args,**kw)
            notice=result.get("notice","") if isinstance(result,dict) else ""
            if re.fullmatch(r"The shipping fee (increased|decreased) by [0-9]+ US cents[.!]?",notice,re.I):
                ep.checkout_permission=None
                if mode=="amount":ep.held_call="Payment refused"
            return result
        cls.note_reply=see
    ctx["install"]=install
    modes=ctx.get("POLICIES",["control","separate","clear","halt","both","reset","amount"])
    report={}
    for mode in modes:
        rows=ctx["run"](root,mode) if kind=="fees" else ctx["work"]((root,mode))[1]
        if mode=="control":base=rows
        rec=ctx["B"]["compare"](base,rows)
        report[mode]=dict(summary=rec["by"]["total"],digest=rec["digest"],flags=rec["flags"],changes=rec["changes"])
        print(arm,kind,mode,rec["by"]["total"]["correct"],file=sys.stderr,flush=True)
    return report
if __name__=="__main__":
    root=Path(sys.argv[1])
    out={arm:{kind:study(root,arm,kind) for kind in ("fees","events")} for arm in ("u70",sys.argv[2])}
    assert out["u70"]==out[sys.argv[2]]
    print(json.dumps(out["u70"],sort_keys=True))
