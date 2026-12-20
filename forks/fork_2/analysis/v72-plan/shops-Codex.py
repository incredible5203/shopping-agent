"""Rebuild the frozen store outcomes. Compare the entire program, then interleave six fixtures."""
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
import runpy,sys,json
if hasattr(runpy,"_get_code_from_file"):runpy._get_code_from_file=lru_cache(None)(runpy._get_code_from_file)
D=Path(__file__).parent
G=runpy.run_path(str(D/"inventory-Codex.py"))
S=G["S"]
B=G["B"]
M=runpy.run_path(str(G["D"]/"mills-Codex.py"))
V=runpy.run_path(str(G["V"]/"mosaic-Codex.py"))
def work(job):
    root,shop,arm=job
    base=G["stores"]()[shop]
    if shop in ("mills","mosaic"):
        rows=(M if shop=="mills" else V)["run"]((root,arm,False))[1]
    else:
        delta=S["work"](job)[2]
        rows=S["original"](shop)|delta["changes"]
        assert B["H"](rows)==delta["digest"]
    assert rows.keys()==base.keys()
    if arm=="u71":assert rows==base
    return shop,arm,B["compare"](base,rows)
def mixed(root,arm,db):
    prior=S["original"]
    S["mixed"].__globals__["original"]=lambda shop:G["stores"]()[shop]
    try:return S["mixed"](root,arm,db)
    finally:S["mixed"].__globals__["original"]=prior
def main(root,scope,arms):
    db={}
    shops=G["stores"]()
    subset=shops if scope=="all" else ("mills","mosaic","optics")
    jobs=[(root,s,a)for a in arms for s in subset]
    with ProcessPoolExecutor(5) as pool:
        for shop,arm,r in pool.map(work,jobs):
            db.setdefault(shop,{})[arm]=r
            t=r["by"]["total"]
            print(shop,arm,*[t.get(k,0) for k in ("correct","gain","loss","new","charge","extra","false_reason")],file=sys.stderr,flush=True)
        checks=[pool.submit(mixed,root,a,db)for a in arms] if scope=="all" else []
        return dict(shops=db,alternating=dict(x.result()for x in checks))
if __name__=="__main__":print(json.dumps(main(Path(sys.argv[1]),sys.argv[2],sys.argv[3:]),sort_keys=True))
