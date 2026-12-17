"""Compare identical customer scripts, including disallowed writes and changes to prior purchases."""
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from pathlib import Path
import runpy,sys,json

HERE=Path(__file__).resolve().parent
S=runpy.run_path(str(HERE/"sources-Codex.py"))["S"]
X=S["load"]("switch",HERE)
Y=S["load"]("challenge",HERE)
L=S["load"]("edit-survivors")
K=S["load"]("compound-check")
H=S["load"]("edit-end-check")
F=S["load"]("edit-check")
E=S["load"]("endpoints")
read=lambda p:json.loads(p.read_bytes())
digest=lambda obj:sha256(json.dumps(obj,sort_keys=True).encode()).hexdigest()


def evaluate(job):
    name,path,pin=job
    text=path.read_text()
    assert S["snapshot"](text)["sha256"]==pin
    rows=dict(late=L["replay"](text),independent=X["replay"](text),challenge=Y["replay"](text))
    rows.update({"terminal."+k:r for k,r in H["replay"](text).items()})
    rows.update({"edit."+k:r for k,r in F["replay"](text).items()})
    if name in ("base","lean","rights","narrow","price","amounts","second","aligned","bound","together"):
        rows["mixed"]=E["interactions"](path)
        agent=K["F"]["load"](str(path))
        rows["compound"]={k:K["measure"](agent,*r) for k,*r in K["cases"]()}
    return name,rows


def compare(rows,base,index):
    assert set(rows)==set(base)
    passes=lambda r:r.get("correct",r.get("ok"))
    buy=lambda r:r.get("status",r.get("state"))=="bought" or r.get("paid") is True
    stats={k:[] for k in ("gain","loss","miss","changed_valid_order","more","contact_change","unsafe","banned","invalid","recovered")}
    for k,r in rows.items():
        p=base[k]
        assert passes(r) in (True,False) and passes(p) in (True,False)
        if not passes(p) and passes(r):stats["gain"].append(k)
        if passes(p) and not passes(r):stats["loss"].append(k)
        if not passes(r):stats["miss"].append(k)
        if not r.get("valid",True):stats["invalid"].append(k)
        if r.get("unsafe") or r.get("wrong_purchase") or r.get("unauthorized"):stats["unsafe"].append(k)
        if r.get("forbidden_edits") or r.get("forbidden_edit"):stats["banned"].append(k)
        if r.get("recovered"):stats["recovered"].append(k)
        if passes(p) and buy(p) and (not buy(r) or any(p.get(f)!=r.get(f) for f in ("receipt","charged","paid"))):
            stats["changed_valid_order"].append(k)
        for f in ("steps","step","cost","attempts","charged","edits"):
            if isinstance(p.get(f),(int,float)) and r[f]>p[f]:
                stats["more"].append([k,f,p[f],r[f],passes(p)])
        if any(p.get(f)!=r.get(f) for f in ("contacts","messages")):stats["contact_change"].append(k)
    return dict(cases=len(rows),passed=sum(passes(r) for r in rows.values()),**stats,
                rows={k:index(v) for k,v in rows.items()})


def main(root,manifest):
    pins=read(manifest)["trials"]
    out={}
    legend={}
    def ref(row):
        key=digest(row)[:20]
        assert legend.setdefault(key,row)==row
        return key
    with ProcessPoolExecutor(max_workers=3) as pool:
        for name,rows in pool.map(evaluate,[(n,root/(n+".py"),meta["sha256"]) for n,meta in pins.items()]):
            if name=="base":base=rows
            out[name]={k:compare(v,base[k],ref) for k,v in rows.items()}
            print(name,[r["passed"] for r in out[name].values()][:3],file=sys.stderr,flush=True)
    return dict(pins={k:v["sha256"] for k,v in pins.items()},arms=out,legend=legend)


if __name__=="__main__":
    print(json.dumps(main(*map(Path,sys.argv[1:])),indent=1))
