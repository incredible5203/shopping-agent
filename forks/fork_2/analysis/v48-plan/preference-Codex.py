"""Recreate the same decisions with a new shop for each arm. Never continue a paid transcript."""
from pathlib import Path
from hashlib import sha256
from functools import lru_cache
import runpy,sys,json
if __name__=="__main__" and hasattr(runpy,"_get_code_from_file"):
    runpy._get_code_from_file=lru_cache(None)(runpy._get_code_from_file)
HERE=Path(__file__).resolve().parent
Q=HERE.parent/"v47-plan"
P=runpy.run_path(str(Q/"preference-Codex.py"))


def main(root,manifest,key):
    old=json.loads((Q/"preference-all-Codex.json").read_bytes())["safety"]
    def selected(folder,combined):
        for k in ("u47",key):
            path=root/(k+".py")
            assert sha256(path.read_bytes()).hexdigest()==manifest["trials"][k]["sha256"]
            yield k,P["F"]["load"](str(path))
    P["main"].__globals__["agents"]=selected
    rows=P["main"](root,root/(key+".py"),manifest)
    rows=json.loads(json.dumps(rows,sort_keys=True))
    assert rows["u47"]==old
    result={}
    for n in ("rows","fresh","opening"):
        a,b=[rows[k][n] for k in ("u47",key)]
        assert set(a)==set(b)
        changed={i:[v,b[i]] for i,v in a.items() if b[i]!=v}
        result[n]=dict(count=len(a),changed=changed,hashes=[sha256(json.dumps(v,sort_keys=True).encode()).hexdigest() for v in (a,b)])
        if n=="rows":
            result[n]["pending"]=[sum(bool(v["before_retry"]["open"]) for v in z.values() if "before_retry" in v) for z in (a,b)]
        else:
            result[n]["clean"]=[sum(v["correct"] for v in z.values()) for z in (a,b)]
    return result


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    root=Path(sys.argv[1])
    pins=json.loads(Path(sys.argv[2]).read_bytes())
    print(json.dumps(main(root,pins,pins["selected"]),sort_keys=True))
