"""Preserve seven store families, the interleaved set, aquarium paths and customer history by key."""
from pathlib import Path
from functools import lru_cache
from collections import Counter
import json,sys,runpy
from hashlib import sha256
if hasattr(runpy,"_get_code_from_file"):runpy._get_code_from_file=lru_cache(None)(runpy._get_code_from_file)
A=Path("forks/fork_2/analysis")
P=A/"v58-plan"
R=A/"v58-build"
read=lambda d,k:json.loads((d/(k+"-Codex.json")).read_bytes())
load=lambda d,k:runpy.run_path(str(d/(k+"-Codex.py")))
H=lambda x:sha256(json.dumps(x,sort_keys=True).encode()).hexdigest()


def panels(root,arm):
    path=root/"arms"/(arm+".py")
    assert sha256(path.read_bytes()).hexdigest()==json.loads((root/"sources.json").read_bytes())["trials"][arm]["sha256"]
    out={}
    I=load(R,"independent")
    data=read(R,"independent")
    for mode,item in data.items():
        prev=item["control"]|item["changes"]
        rows=json.loads(json.dumps(I[mode](path,False)))
        assert rows.keys()==prev.keys()
        paired=I["compare"](prev,rows)
        out[mode]=dict(summary=paired["total"],changes={k:v for k,v in rows.items() if v!=prev[k]},digest=H(rows))
    S=load(P,"paths")
    pair=S["F"]["load"](str(path))
    prior=read(P,"paths")
    expected=prior["u57"]["studio"]["changes"]|prior["bct"]["studio"]["changes"]
    current=S["studio"](pair)
    assert current==S["studio"](pair,True)==expected
    out["interleaved"]=dict(cases=len(current),digest=H(current))
    return out


def dialogue(root,arm):
    D=load(P,"dialogue")
    pinned=read(P,"dialogue")["bct"]
    result={}
    for mode,record in D["test"]((root,arm))[1].items():
        before=pinned[mode]
        assert record["digest"]==before["digest"]
        result[mode]=dict(digest=record["digest"],summary=record["by"]["total"])
    return result


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    root,arm=Path(sys.argv[1]),sys.argv[2]
    print(json.dumps(dict(fresh=panels(root,arm),dialogue=dialogue(root,arm)),sort_keys=True))
