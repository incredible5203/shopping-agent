"""Determine which previously correct mixed paths changed only the stored numerical condition."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json,runpy

HERE=Path(__file__).resolve().parent
X=runpy.run_path(str(HERE/"amounts-check-Codex.py"))
C,K,S=X["C"],X["K"],X["S"]


def run():
    data=json.loads((HERE/"amounts-check-Codex.json").read_bytes())["trials"]
    proof={}
    with TemporaryDirectory() as work:
        for name,src in X["generated"]().items():
            assert S["snapshot"](src)["sha256"]==data[name]["sha256"]
            path=Path(work)/(name+".py")
            path.write_text(src)
            agent=K["F"]["load"](str(path))
            rows={k:C["project"](K["measure"](agent,*r)) for k,*r in K["cases"]()}
            if name=="p":baseline=rows
            saved=data[name]["groups"]["mixed"]
            assert C["digest"](rows)==saved["digest"]
            proof[name]={}
            for k,flags in saved["changes"].items():
                if "changed_success" not in flags:continue
                a,b=baseline[k],rows[k]
                assert {f for f in a if a[f]!=b[f]}=={"term"} and a.keys()==b.keys()
                proof[name][k]=dict(previous=a["term"],current=b["term"],calls=b["calls"],paid=b["paid"])
    return proof


if __name__=="__main__":
    print(json.dumps(run(),indent=1))
