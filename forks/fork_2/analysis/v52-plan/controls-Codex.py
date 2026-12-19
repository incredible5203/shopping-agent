"""Re-evaluate retained oracles and compare every action to the recorded selected v51 trial."""
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
import json, sys, runpy
if hasattr(runpy,"_get_code_from_file"):
    runpy._get_code_from_file=lru_cache(None)(runpy._get_code_from_file)
A=Path("forks/fork_2/analysis")
T=A/"v51-plan"
W=A/"v50-plan"
P=runpy.run_path(str(T/"compare-Codex.py"))
X=runpy.run_path(str(W/"compare-Codex.py"))
C=X["X"]["C"]
load=lambda folder,k:runpy.run_path(str(folder/(k+"-Codex.py")))
read=lambda folder,k:json.loads((folder/(k+"-Codex.json")).read_bytes())
D=lambda o:sha256(json.dumps(o,sort_keys=True).encode()).hexdigest()


def work(job):
    mode,path=job
    original=sys.argv[:]
    try:
        if mode in P["GROUPS"]:
            data=X["work"]((path,P["GROUPS"][mode].split(",")))
        elif mode=="frozen":
            data=load(A/"v50-build","independent")["run"](path)
        elif mode=="lantern":
            s=load(A/"v51-build","independent")
            ag=s["FIX"]["F"]["load"](str(path))
            rows={key:s["play"](ag,*v) for key,v in s["cases"]().items()}
            assert json.loads(json.dumps(rows))==read(A/"v51-build","independent")["rows"]["v51"]
            return {mode:dict(digest=D(rows),cases=len(rows))}
        else:
            if mode=="replies":sys.argv.append("--cross")
            if mode in ("duty","answers","limits"):sys.argv.append("--duty")
            lib=load(T if mode in ("answers","limits") else W,"contact" if mode=="duty" else mode)
            data={mode:lib["work" if mode in ("replies","contrast","limits","answers") else "run"](path)}
        ref=read(T,mode)
        result={}
        for label,rows in data.items():
            previous=(ref[label] if mode in P["GROUPS"] or mode=="frozen" else ref)["arms"]["ab"]
            stat=C["stats"](rows)
            assert stat["digest"]==previous["digest"], (mode,path,label,stat["digest"],previous["digest"])
            result[label]={k:stat[k] for k in ("digest","clean","pay","edit","cases","both")}
        return result
    finally:
        sys.argv[:]=original


if __name__=="__main__":
    root=Path(sys.argv[1])
    pins=json.loads((root/"sources.json").read_bytes())["trials"]
    modes=sys.argv[2:] or ["frozen","lantern","duty","limits","answers","contact","entry","replies","contrast",*P["GROUPS"]]
    jobs=[(m,root/"arms"/(k+".py")) for m in modes for k in pins if k!="base"]
    for _,p in jobs:assert sha256(p.read_bytes()).hexdigest()==pins[p.stem]["sha256"]
    report={}
    with ProcessPoolExecutor(4) as pool:
        for (m,p),v in zip(jobs,pool.map(work,jobs),strict=True):
            assert report.setdefault(m,v)==v
            print(m,p.stem,flush=True,file=sys.stderr)
    print(json.dumps(dict(arms=list(pins)[1:],studies=report),indent=1,sort_keys=True))
