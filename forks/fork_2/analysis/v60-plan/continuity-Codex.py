"""Reproduce the cancellation, hidden lines, spare approval, contacts and prepared price histories."""
from pathlib import Path
from itertools import product
from hashlib import sha256
from functools import lru_cache
import runpy,sys,json
if hasattr(runpy,"_get_code_from_file"):runpy._get_code_from_file=lru_cache(None)(runpy._get_code_from_file)
A=Path("forks/fork_2/analysis")
P=A/"v59-plan"
B=A/"v59-build"
read=lambda d,k:json.loads((d/(k+"-Codex.json")).read_bytes())
load=lambda d,k:runpy.run_path(str(d/(k+"-Codex.py")))
L,C,E,H=[load(d,k) for d,k in ((P,"lifecycle"),(P,"cart"),(B,"early"),(B,"contacts"))]
digest=lambda x:sha256(json.dumps(x,sort_keys=True).encode()).hexdigest()


def check(root,arm):
    path=root/"arms"/(arm+".py")
    assert sha256(path.read_bytes()).hexdigest()==json.loads((root/"sources.json").read_bytes())["trials"][arm]["sha256"]
    result={}
    old=read(P,"lifecycle")
    for mode in ("control","sticky","clear"):
        rows=json.loads(json.dumps(L["run"](path,mode)))
        assert rows==old["control"]["changes"]|old[mode]["changes"]
        result[mode]=dict(summary=old[mode]["summary"],digest=digest(rows))
    agent=C["I"]["X"]["F"]["load"](str(path))
    carts={}
    for policy,fee,rule in product((False,True),(0,93),("standard","pay")):
        x,y=[C["exercise"](agent,policy,hidden,fee,rule) for hidden in (False,True)]
        carts[f"{int(policy)}/{fee}/{rule}"]=dict(full=x,delta=y)
    assert json.loads(json.dumps(carts))==read(P,"cart")
    result["cart"]=dict(cases=16,digest=digest(carts))
    prev=read(B,"early")
    actual=E["run"](path)
    assert actual==prev["u58"]["changes"]|prev["gfmj"]["changes"]
    result["early"]=dict(cases=len(actual),digest=digest(actual))
    data=H["main"](root,arm)
    assert data["digests"]==read(B,"contacts")["digests"]
    result["contacts"]=data
    return result


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    root=Path(sys.argv[1])
    print(json.dumps({arm:check(root,arm) for arm in ("u59","ne")},sort_keys=True))
