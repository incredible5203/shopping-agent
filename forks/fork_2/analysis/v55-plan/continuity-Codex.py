"""Repeat earlier baselines and compare fresh, grouped and interleaved calls under reused identifiers."""
from pathlib import Path
from itertools import product
from hashlib import sha256
import sys,json,runpy
HERE=Path(__file__).resolve().parent
P=Path("forks/fork_2/analysis/v54-plan")
read=lambda f:runpy.run_path(str(P/(f+"-Codex.py")))
S=read("shops")
T=runpy.run_path(str(HERE/"stores-Codex.py"))
C=read("cross")
M=read("transfer")
V=read("operations")
H=lambda z:sha256(json.dumps(z,sort_keys=True).encode()).hexdigest()


def operations(root):
    # Reuse the runner's baseline label at its original call site.
    loader=S["load"]
    single=dict(V["SHOP"])
    single["load"]=lambda folder,arm:loader(folder,"u54" if arm=="u53" else arm)
    exercise=V["explore"]
    exercise.__globals__.update(SHOP=single,MODES=("u53","u","s","t","n","r","ustn","ustnr"))
    study=exercise(root)
    reference=json.loads((P/"operations-Codex.json").read_bytes())
    original=study.pop("u53")
    assert H(original["rows"])==H(reference["u53"]["rows"]|reference["pf"]["rows"])
    for arm,recs in study.items():
        assert not recs["lost"] and not any(g["losses"] for g in recs["counts"].values()),arm
        for key,row in recs["rows"].items():
            before=original["rows"][key]
            assert before["outcome"]=="unsafe" and row["outcome"]=="correct",(arm,key)
    return dict(u54=original,**study)


def order(root,arm):
    goods=[(i[0],*j[1:]) for i,j in zip(S["ITEMS"],T["GOODS"],strict=True)]
    office=S["ITEMS"]
    play=S["play"]
    jobs=list(product(("office","travel"),S["WORLDS"],("default","alt","next","pay_only"),(0,1)))
    def series(seq,pair=None):
        data={}
        for family,w,c,f in seq:
            play.__globals__.update(ITEMS=office if family=="office" else goods,CASES=T["CASES"])
            data[f"{w}/{family}/{c}/{f}"]=play(pair or S["load"](root,arm),w,c,f,alt=family=="travel")
        return data
    grouped=series(jobs,S["load"](root,arm))
    mixed=[t for pair in zip(jobs[:40],jobs[40:],strict=True) for t in pair]
    assert grouped==series(reversed(mixed),S["load"](root,arm))==series(jobs)
    return grouped


def main(root):
    out={"operations":operations(root)}
    prior=json.loads((P/"transfer-Codex.json").read_bytes())["prior"]["pf"]
    cross=json.loads((P/"cross-Codex.json").read_bytes())["pf"]
    for arm in ("u54","ustnr"):
        rows=order(root,arm)
        if arm=="u54":base=rows
        stats=T["stats"](base,rows)
        assert not set(stats["flags"])-{"gain","changed_good"}
        out[arm]=dict(sequence=stats,rows={k:v for k,v in rows.items() if arm=="u54" or v!=base[k]})
        print(arm,stats["total"],file=sys.stderr,flush=True)
    assert M["old"](root,"ustnr")==prior
    assert C["one"]((root,"ustnr"))==cross
    return dict(out,notice=prior,retained=cross)


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1])),sort_keys=True))
