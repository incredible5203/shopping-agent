"""Reapply the exact art store and the original approval/cap study on the frozen bytes."""
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import sys,json,runpy
A=Path("forks/fork_2/analysis")
I=runpy.run_path(str(A/"v59-build/independent-Codex.py"))
E=runpy.run_path(str(A/"v59-plan/outdoor-Codex.py"))


def work(job):
    root,arm,mode=job
    path=root/"arms"/(arm+".py")
    assert sha256(path.read_bytes()).hexdigest()==json.loads((root/"sources.json").read_bytes())["trials"][arm]["sha256"]
    if mode=="art":rows=I["run"](path)
    else:rows=E["run"](path)
    return arm,rows


def main(root,mode,arms):
    assert arms[0]=="u59"
    reference=A/("v59-build/independent-Codex.json" if mode=="art" else "v59-plan/selection-outdoor-Codex.json")
    earlier=json.loads(reference.read_bytes())
    original=earlier["u58"]["changes"]|earlier["gfmj" if mode=="art" else "gf"]["changes"]
    results={}
    with ProcessPoolExecutor(3) as pool:
        for arm,rows in pool.map(work,[(root,k,mode) for k in arms]):
            if arm in ("u59","flat"):assert rows==original
            item=I["compare"](original,rows) if mode=="art" else E["compare"](rows,original)
            results[arm]=item
            print(mode,arm,item["by"]["total"],file=sys.stderr,flush=True)
    return results


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1]),sys.argv[2],sys.argv[3:]),sort_keys=True))
