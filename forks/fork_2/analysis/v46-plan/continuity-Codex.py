"""Check the finalist against frozen populated carts and complete product entry histories."""
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import sys,json,runpy

HERE=Path(__file__).resolve().parent
OLD=HERE.parent/"v45-plan"
read=lambda n,r=HERE:json.loads((r/(n+"-Codex.json")).read_bytes())
D=lambda x:sha256(json.dumps(x,sort_keys=True).encode()).hexdigest()


def run(n):
    study=runpy.run_path(str(OLD/(n+"-Codex.py")))
    raw=study["run"](path)
    out={}
    if n=="continuity":
        for name,rows in raw.items():
            prior=read(n,OLD)["panels"][name]
            assert D(rows)==D({**prior["u44"]["rows"],**prior["rcg"]["rows"]})
            ref=read("cart")["panels"][name]["u45"]
            assert D(rows)==ref["digest"]
            out[name]={k:ref[k] for k in ("cases","digest","clean","charges","edits","contacts","operations")}
    else:
        prior=read(n,OLD)
        old=prior["arms"]["rcg"]
        base={**prior["baseline"],**{i:prior["records"][h] for i,(_,h) in old["refs"].items()}}
        assert D(raw)==D(base)
        P=study["P"]
        summary=P["stats"](raw)
        assert summary=={k:old[k] for k in summary}
        costs=[round(sum(P["counts"](v)[j] for v in raw.values()),7) for j in range(3)]
        assert costs==old["totals"]
        out[n]={k:v for k,v in summary.items() if k!="errors"}
        out[n]["totals"]=costs
    return out


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    path=Path(sys.argv[1])
    assert sha256(path.read_bytes()).hexdigest()==read("finalists")["trials"]["jkh"]["sha256"]
    with ProcessPoolExecutor(3) as pool:
        out={k:v for r in pool.map(run,("continuity","products","optional")) for k,v in r.items()}
    print(json.dumps(out,sort_keys=True))
