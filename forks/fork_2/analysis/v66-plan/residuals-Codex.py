"""Count errors per panel, preserving overlapping labels and exact histories for payment and cart review."""
from pathlib import Path
from collections import Counter
import sys,runpy,json
S=runpy.run_path(str(Path(__file__).with_name("stores-Codex.py")))
A=S["A"]
read=lambda d,k:json.loads((d/(k+".json")).read_bytes())


def describe(rows):
    by={}
    for key,v in rows.items():
        n,h,mode,answer=key.split("/")
        for err in v["errors"]:
            g=by.setdefault(err,dict(modes=Counter(),answers=Counter(),lines=Counter(),keys=[]))
            for k,value in (("modes",mode),("answers",answer),("lines",n)):g[k][value]+=1
            g["keys"].append(key)
    return dict(cases=len(rows),imperfect=sum(bool(v["errors"]) for v in rows.values()),tags=by)


def main(root):
    data={}
    for shop,record in dict(read(root,"stores")["shops"],audio=read(root,"audio")).items():
        baseline=record["u65"]["changes"] if shop=="audio" else S["original"](shop)
        result=baseline|record["cny"]["changes"]
        data[shop]=dict(v65=describe(baseline),trial=describe(result))
        assert data[shop]["trial"]["imperfect"]==len(result)-record["cny"]["by"]["total"]["correct"]
    original=S["read"]("residuals")
    for group in ("dialogue","revisions"):
        v=read(root,"authority")["u65"][group]
        assert v["digest"]==original[group]["digest"]==read(root,"retention")["dialogue"][group]["digest"]
        assert {k:m for k,m in v["by"].items() if k!="total" and m["correct"]!=m["cases"]}==original[group]["failures"]
        data[group]=original[group]
    return data


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1])),sort_keys=True))
