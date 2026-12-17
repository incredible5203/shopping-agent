"""Keep both original assertions and completed arms if a disposable intervention fails a check."""
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import traceback,sys,json,runpy

HERE=Path(__file__).resolve().parent
M=runpy.run_path(str(HERE.parent/"v29-plan/matrix-Codex.py"))


def run(job):
    path,_,pin=job
    assert sha256(path.read_bytes()).hexdigest()==pin["sha256"]
    try:return M["evaluate"](job),None
    except AssertionError as exc:
        frames=traceback.extract_tb(exc.__traceback__)
        return (path.stem,None),[dict(file=Path(f.filename).name,line=f.lineno,source=f.line) for f in frames]


def main(root,paid,manifest):
    pins=json.loads(manifest.read_bytes())["trials"]
    rows,failures={},{}
    with ProcessPoolExecutor(max_workers=4) as pool:
        for (name,data),failed in pool.map(run,[(root/(n+".py"),paid,p) for n,p in pins.items()]):
            if failed:
                failures[name]=failed
                print(name,failed[-1],file=sys.stderr,flush=True)
                continue
            if name=="base":base=data
            assert data.keys()==base.keys()
            reports={k:M["compare"](v,base[k]) for k,v in data.items()}
            flags={f:sum(len(r[f]) for r in reports.values()) for f in
                   ("gains","losses","changed_success","increases","changed_contacts")}
            rows[name]=dict(sha256=pins[name]["sha256"],flags=flags,groups=reports)
            print(name,flags,file=sys.stderr,flush=True)
    return dict(pins={k:v["sha256"] for k,v in pins.items()},arms=rows,failures=failures)


if __name__=="__main__":print(json.dumps(main(*map(Path,sys.argv[1:])),indent=1))
