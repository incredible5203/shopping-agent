"""Independently replay the high-risk inventories, layout, shared expression and isolated rules."""
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import runpy,sys,json
D=Path(__file__).parent
S=runpy.run_path(str(D/"stores-Codex.py"))
def replay(job):
    root,shop,arm=job
    return S["work"](job)
def main(root,arm):
    jobs=[(root,s,a) for s in ("press","optics","fountain") for a in ("u70","layout","shared","s","b","t","sb","sbt","blanket",arm)]
    result={}
    with ProcessPoolExecutor(4) as pool:
        for shop,k,x in pool.map(replay,jobs):
            result.setdefault(shop,{})[k]=x
            t=x["by"]["total"]
            print(shop,k,t["correct"],t["gain"],t["loss"],t["new"],file=sys.stderr,flush=True)
    return result
if __name__=="__main__":
    print(json.dumps(main(Path(sys.argv[1]),sys.argv[2]),sort_keys=True))
