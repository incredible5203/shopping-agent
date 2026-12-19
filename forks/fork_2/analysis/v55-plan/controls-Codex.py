"""Replay the same twelve authority studies. Keep the prior failure labels and all public deltas."""
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from functools import lru_cache
import runpy, json, sys

if hasattr(runpy,"_get_code_from_file"):
    runpy._get_code_from_file=lru_cache(None)(runpy._get_code_from_file)
A=Path("forks/fork_2/analysis")
BASE=runpy.run_path(str(A/"v52-plan/controls-Codex.py"))
C,P,X,T,W,load=[BASE[k] for k in ("C","P","X","T","W","load")]
prior={k:v["summary"] for k,v in BASE["read"](A/"v54-plan","pf-controls").items()}


def run(mode,path):
    original=sys.argv[:]
    try:
        if mode in P["GROUPS"]:
            return X["work"]((path,P["GROUPS"][mode].split(",")))
        if mode=="frozen":
            return load(A/"v50-build","independent")["run"](path)
        if mode=="replies":sys.argv.append("--cross")
        if mode in ("duty","answers","limits"):sys.argv.append("--duty")
        lib=load(T if mode in ("answers","limits") else W,"contact" if mode=="duty" else mode)
        return {mode:lib["work" if mode in ("replies","contrast","limits","answers") else "run"](path)}
    finally:sys.argv[:]=original


def measure(job):
    mode,root,trial=job
    path=root/"arms"/(trial+".py")
    pins=json.loads((root/"sources.json").read_bytes())["trials"]
    assert sha256(path.read_bytes()).hexdigest()==pins[trial]["sha256"]
    if mode=="lantern":
        current=BASE["work"]((mode,path))
        assert current==prior[mode]
        return dict(summary=current,changes={},flags={})
    data=run(mode,path)
    assert data.keys()==prior[mode].keys()
    report,changes,flags={},{},{}
    for label,rows in data.items():
        ref=prior[mode][label]
        stat=C["stats"](rows)
        report[label]={k:stat[k] for k in ref}
        if report[label]==ref:continue
        baseline=run(mode,root/"arms/u54.py")[label]
        assert C["stats"](baseline)["digest"]==ref["digest"]
        assert rows.keys()==baseline.keys()
        changed={k:dict(before=baseline[k],after=y) for k,y in rows.items() if y!=baseline[k]}
        changes[label]=changed
        flags[label]=C["compare"](baseline,rows)
    return dict(summary=report,changes=changes,flags=flags)


def main(root,trial):
    assert (root/"arms/u54.py").read_bytes()==Path("forks/fork_2/agent_v54.py").read_bytes()
    modes=sorted(prior,key=lambda k:-sum(t["cases"] for t in prior[k].values()))
    jobs=[(m,root,trial) for m in modes]
    out={}
    with ProcessPoolExecutor(4) as pool:
        for mode,record in zip(modes,pool.map(measure,jobs),strict=True):
            out[mode]=record
            print(mode,[(name,len(v)) for name,v in record["changes"].items()],file=sys.stderr,flush=True)
    return out


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1]),sys.argv[2] if len(sys.argv)>2 else "ustnr"),sort_keys=True))
