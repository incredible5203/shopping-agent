"""Resolve two-item batch reads independently and explain every changed operation count."""
from pathlib import Path
from hashlib import sha256
import sys,json,runpy

HERE=Path(__file__).resolve().parent
P=runpy.run_path(str(HERE/"continuity-Codex.py"))
A,B=P["A"],P["B"]
grouped=runpy.run_path(str(P["BUILD"]/"batch-Codex.py"))["Shop"]
read=P["read"]


def main(root,pins,raw):
    for env in (A,B):env["L"]["start"].__globals__["Shop"]=grouped
    report={}
    for k in ("u44","rcg"):
        path=root/(k+".py")
        assert sha256(path.read_bytes()).hexdigest()==pins["trials"][k]["sha256"]
        result=P["run"](path)
        if not report:base=result
        for panel,rows in result.items():
            arms=raw["panels"][panel]
            old={**arms["u44"]["rows"],**arms[k]["rows"]}
            changes={}
            for i,v in rows.items():
                a,b=old[i]["public"],v["public"]
                assert {**a,"calls":["open_item" if c=="None" else c for c in a["calls"]]}==b
                assert v["errors"]==old[i]["errors"]
                parent=base[panel][i]
                if not parent["errors"]:assert parent["public"]==b
                diff=b["steps"]-parent["public"]["steps"]
                if diff:
                    assert abs(diff)==2 and i.endswith("/2/direct/False")
                    assert parent["errors"] and not v["errors"]
                    more=b if diff>0 else parent["public"]
                    assert more["calls"][-3:]==["open_item","open_item","end_without_buying"]
                    changes[i]=diff
            report.setdefault(panel,{})[k]=dict(checked=len(rows),changes=changes,
                paired_reads=sum("None" in v["public"]["calls"] for v in old.values()))
    return report


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    root,manifest,raw=map(Path,sys.argv[1:])
    print(json.dumps(main(root,read(manifest),read(raw)),indent=1,sort_keys=True))
