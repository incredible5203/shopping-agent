"""One transition per arm and a combined program. Record actions, receipts and holds by case."""
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
import runpy,sys,json
from collections import Counter
if hasattr(runpy,"_get_code_from_file"):runpy._get_code_from_file=lru_cache(None)(runpy._get_code_from_file)
D=Path(__file__).parent
G=runpy.run_path(str(D/"inventory-Codex.py"))
R=runpy.run_path(str(G["D"]/"rights-Codex.py"))
E=runpy.run_path(str(G["V"]/"orders-Codex.py"))
N=runpy.run_path(str(D/"loom-Codex.py"))
compare=G["M"]["compare"]

def all_rows(job):
    root,arm,scope=job
    out={}
    if scope=="all":
        out.update(R["work"]((root,arm,"all"))[1])
        out.update({"easel/"+k:v for k,v in E["work"]((root,arm))[1].items()})
    if scope=="tools":out.update(R["fixed"](root,arm))
    for k,v in N["work"]((root,arm))[1].items():out["loom/"+k]=v
    return arm,out

def main(root,scope,arms):
    old=G["dialogs"]()
    data={}
    with ProcessPoolExecutor(4) as pool:
        for arm,db in pool.map(all_rows,[(root,x,scope)for x in arms]):
            for group,rows in db.items():
                if arm=="u71" and group.startswith("loom/"):old[group]=rows
                if arm in ("u71","layout"):assert rows==old[group]
                record=compare(old[group],rows)
                if arm=="u71" and group.startswith("loom/"):record["changes"]=rows
                data.setdefault(group,{})[arm]=record
                print(group,arm,record["correct"],len(record["gain"]),len(record["loss"]),len(record["new"]),len(record["public"]),file=sys.stderr,flush=True)
    return data
if __name__=="__main__":
    print(json.dumps(main(Path(sys.argv[1]),sys.argv[2],sys.argv[3:]),sort_keys=True))
