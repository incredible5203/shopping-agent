"""Verify every previously observed order right and compare the selected program by action."""
from pathlib import Path
import runpy,sys,json
P=Path("forks/fork_2/analysis/v68-plan")
T=runpy.run_path(str(P/"rights-Codex.py"))
R=T["R"]
if __name__=="__main__":
    root,target=Path(sys.argv[1]),sys.argv[2]
    control=json.loads((P/"rights-Codex.json").read_bytes())["qd"]
    base=T["work"]((root,"u68"))[1]
    result={}
    for arm in ("u68",target):
        data=base if arm=="u68" else T["work"]((root,arm))[1]
        db={}
        for name,rows in data.items():
            row=R["compare"](rows,base[name])
            if arm=="u68":assert row["digest"]==control[name]["digest"],name
            db[name]=row
            print(arm,name,row["by"]["total"],file=sys.stderr,flush=True)
        result[arm]=db
    print(json.dumps(result,sort_keys=True))
