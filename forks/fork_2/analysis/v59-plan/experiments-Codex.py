"""Reproduce the v58 decision data, vary one boundary at a time and preserve all public differences."""
from pathlib import Path
from functools import lru_cache
from hashlib import sha256
from concurrent.futures import ProcessPoolExecutor
import runpy,sys,json
if hasattr(runpy,"_get_code_from_file"):runpy._get_code_from_file=lru_cache(None)(runpy._get_code_from_file)
A=Path("forks/fork_2/analysis")
P=A/"v58-plan"
read=lambda k:json.loads((P/(k+"-Codex.json")).read_bytes())
load=lambda k:runpy.run_path(str(P/(k+"-Codex.py")))
S=load("reserve")
B=S["B"]
H=B["H"]


def run(job):
    mode,root,arm=job
    path=root/"arms"/(arm+".py")
    assert sha256(path.read_bytes()).hexdigest()==json.loads((root/"sources.json").read_bytes())["trials"][arm]["sha256"]
    data=S["exercise"]((root,arm))[1] if mode=="reserve" else B["entry" if mode=="entry" else "staged"](path)
    return mode,arm,json.loads(json.dumps(data))


def main(root,arms):
    assert arms[0]=="u58"
    result={}
    jobs=[]
    for mode in ("entry","reserve","stage"):
        ref=read("reserve") if mode=="reserve" else read("bills")[mode]
        base=ref["u57"]["changes"]|ref["bct"]["changes"]
        result[mode]=dict(base=base)
        jobs.extend((mode,root,k) for k in arms)
    with ProcessPoolExecutor(4) as pool:
        for mode,arm,rows in pool.map(run,jobs):
            base=result[mode]["base"]
            if arm in ("u58","flat"):assert rows==base,mode
            item=B["compare"](rows,base)
            result[mode][arm]=item
            print(mode,arm,item["by"]["total"],file=sys.stderr,flush=True)
    for mode in result:del result[mode]["base"]
    return result


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1]),sys.argv[2:]),sort_keys=True))
