"""Confirm the same public observations repeatedly, with and without the reply observer."""
from hashlib import sha256
from pathlib import Path
import runpy,sys,json

HERE=Path(__file__).resolve().parent
FORK=HERE.parents[1]
P=HERE.parent/"v40-plan"
S=runpy.run_path(str(HERE.parent/"v38-build/stores-Codex.py"))
L=S["L"]
read=lambda k:json.loads((P/(k+"-Codex.json")).read_bytes())


def check(root):
    cross=read("cross")
    pins=read("refined")["trials"]
    records={}
    for name,p in (("u39",FORK/"agent_v39.py"),("qev",root/"qev.py"),("rqev",FORK/"dist/agent.py")):
        assert sha256(p.read_bytes()).hexdigest()==pins[name]["sha256"]
        prior=cross["arms"][name]["groups"]["freeze/entry"]["digest"]
        result=[]
        for i in range(3):
            agent=S["F"]["load"](str(p))
            tests=list(S["public"]().items())
            if i==1:tests.reverse()
            rows={}
            for k,s in tests:
                try:rows[k]=L["public"](agent,k,s)
                except AssertionError as exc:raise AssertionError((name,i,k)) from exc
            actual=S["P"]["digest"](rows)
            assert actual==prior,(name,i,actual,prior)
            result.append(actual)
        records[name]=dict(source=pins[name]["sha256"],cases=len(rows),observations=result)
    return records


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(check(Path(sys.argv[1])),indent=1))
