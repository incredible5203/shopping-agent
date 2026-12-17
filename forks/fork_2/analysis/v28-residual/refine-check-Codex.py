"""Recheck the three post-diagnosis changes against the first experiment and unseen combinations."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import itertools,json,runpy,sys

HERE=Path(__file__).resolve().parent
load=lambda k:runpy.run_path(str(HERE/(k+"-Codex.py")))
read=lambda k:json.loads((HERE/(k+"-Codex.json")).read_bytes())
C,E,S=map(load,("cross","endpoint","sequence"))
extra=read("refine")["trials"]
for mod in (C,E,S):mod["pins"].update(extra)


def adverse():
    p=S["P"]
    q,more=p["Q"],p["MORE"]
    reply=(more,"Please check out now.")
    later=(q,"No, do not pay.")
    neutral=(more,"Size large.")
    small=p["C"](1000)
    hard=p["VETO"]+small
    alternate=p["ORDER"]+"The recipient likes green. Never pay. "+small
    # Authorization and price do different jobs. A waiver must actually lift the price term.
    def spec(request,due,*turns):return dict(request=request,due=due,turns=turns)
    return {
        "new preference":spec(alternate,1000,reply),
        "new assent":spec(hard,1000,neutral,(q,"I approve.")),
        "new refusal":spec(p["VETO"]+p["C"](3000),0,neutral,reply,later),
        "waiver":spec(hard,4000,(more,"I remove the payment ceiling. Buy now.")),
        "waive after preference":spec(hard,4000,neutral,(more,"I remove the payment ceiling. Buy now.")),
        "waive after release":spec(hard,4000,reply,(more,"I remove the payment ceiling. Buy now.")),
        "select unconditional":spec(hard,4000,("Keep your price ceiling or proceed unconditionally?","Unconditionally, please."),(q,"I approve.")),
        "failed waiver":spec(hard,1000,reply,(more,dict(reply="I remove the payment ceiling. Buy now.",sent=False))),
        "within ceiling":spec(p["VETO"]+p["C"](2001),2001,neutral,reply),
        "replace after release":spec(p["VETO"]+p["C"](2200),1000,neutral,reply,(more,"Please pay if it is under 1001 US cents.")),
        "literal inscription":spec(p["ORDER"]+"The following is my gift inscription. "+small,4000),
        "do not infer waiver":spec(p["ORDER"]+small,1000,(q,"Yes, proceed.")),
    }


def evaluate(job):
    path,paid=job
    name,groups=C["evaluate"](job)
    _,rows=S["evaluate"](path)
    groups["sequence"]={k:C["project"](r) for k,r in rows.items()}
    agent=S["A"]["F"]["load"](str(path))
    groups["adverse"]={f"{k}/{int(m)}/{t}":C["project"](S["A"]["execute"](agent,s,m,t))
        for (k,s),m,t in itertools.product(adverse().items(),(False,True),("direct","finish"))}
    return name,groups,S["digest"](rows)


def main(root,paid,workers):
    out={}
    original=read("strict")["arms"]
    with ProcessPoolExecutor(max_workers=workers) as pool:
        for name,groups,digest in pool.map(evaluate,[(root/(k+".py"),paid) for k in ("base","sprh",*extra)]):
            if name in original:
                assert all(C["digest"](groups[k])==v["digest"] for k,v in original[name]["groups"].items())
                assert digest==read("sequence")["arms"][name]["digest"]
            if name=="base":base=groups
            if name=="sprh":anchor=groups
            reference=base if name in ("base","sprh") else anchor
            results={k:C["compare"](v,reference[k]) for k,v in groups.items()}
            changed={k:{i:dict(before=reference[k][i],after=groups[k][i]) for i,f in summary["changes"].items()
                        if f!=["gain"] or k=="adverse"} for k,summary in results.items()}
            flags=Counter(f for row in results.values() for case in row["changes"].values() for f in case)
            out[name]=dict(flags=flags,groups=results,inspect={k:v for k,v in changed.items() if v},
                           sequence_digest=digest)
            print(name,flags,results["sequence"]["counts"]["passed"],results["adverse"]["counts"]["passed"],file=sys.stderr,flush=True)
    (a,c1),(b,c2)=[E["measure"](root/(k+".py")) for k in ("base","itv")]
    assert a.keys()==b.keys() and c1==c2
    checks={k:E["compare"](k,a[k],b[k]) for k in a}
    return dict(pins={k:C["pins"][k]["sha256"] for k in out},arms=out,adverse=adverse(),endpoints=checks,
                note="Base and sprh compare to base. The other seven arms compare to sprh. Endpoints compare itv directly to base.")


if __name__=="__main__":
    print(json.dumps(main(Path(sys.argv[1]),Path(sys.argv[2]),int(sys.argv[3])),indent=1))
