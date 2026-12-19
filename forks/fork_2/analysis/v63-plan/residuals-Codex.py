"""Identify the actual error groups behind totals without adding overlapping failures."""
from pathlib import Path
from collections import Counter
import json,sys
A=Path("forks/fork_2/analysis")
P=A/"v62-plan"
C=A/"v62-build"
read=lambda d,k:json.loads((d/(k+"-Codex.json")).read_bytes())


def failures(rows):
    issue={}
    for k,v in rows.items():
        n,h,mode,answer=k.split("/")
        for err in v["errors"]:
            group=issue.setdefault(err,dict(modes=Counter(),answers=Counter(),lines=Counter()))
            group["modes"][mode]+=1
            group["answers"][answer]+=1
            group["lines"][n]+=1
    return dict(cases=len(rows),imperfect=sum(bool(v["errors"]) for v in rows.values()),tags=issue)


def main(root):
    data={}
    for panel in ("answers","mixed","contracts","panels"):
        report=json.loads((root/(panel+".json")).read_bytes())
        for shop,record in (report.items() if panel=="panels" else [(panel,report)]):
            if panel=="panels":
                db=read(C if shop in ("hardware","horizons") else P,shop)
                base=db["u61"]["changes"]|db["am"]["changes"]
            else:base=record["u62"]["changes"]
            now=base|record["scope"]["changes"]
            data[shop]=dict(v62=failures(base),scope=failures(now))
            assert data[shop]["scope"]["imperfect"]==len(now)-record["scope"]["by"]["total"]["correct"]
    archive=read(A/"v58-plan","dialogue")["bc"]
    authority=read(P,"retention")["dialogue"]
    for k,x in authority.items():
        assert x["digest"]==archive[k]["digest"] and x["summary"]==archive[k]["by"]["total"]
        tags={name:r for name,r in archive[k]["by"].items() if name!="total" and r["correct"]!=r["cases"]}
        assert sum(r["cases"]-r["correct"] for r in tags.values())==x["summary"]["cases"]-x["summary"]["correct"]
        data[k]=dict(digest=x["digest"],failures=tags)
    return data


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1])),sort_keys=True,indent=1))
