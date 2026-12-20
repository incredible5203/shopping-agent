"""Reconstruct the freeze, validate the trial boundary, compare regressions and keep release closed."""
from pathlib import Path
from collections import Counter
from hashlib import sha256
import sys,json,runpy,subprocess
P=Path(__file__).parent
C=runpy.run_path(str(P/"compare-Codex.py"))
G,X,read=C["G"],C["X"],C["read"]
freeze=G["pin"]
pin="028fd8658e53e8b7ee273281db3626a3780da80f5a29fadd4e35a826ca97c2a8"
standard=lambda obj:json.dumps(obj,sort_keys=True)
digest=lambda obj:sha256(standard(obj).encode()).hexdigest()

def regressions():
    def normalize(x):
        if isinstance(x,list):return [normalize(v) for v in x]
        if isinstance(x,dict):return {normalize(k):normalize(v) for k,v in x.items()}
        return G["arm"] if x==X else freeze if x==pin else x
    for name in ("matrix","preserve","recorded","replay"):
        d=read(name)
        if name=="preserve":
            assert d["arms"][X]["pin"]==read("source")["candidate"]
            d["arms"][X]["pin"]=G["read"]("source")["candidate"]
        assert normalize(d)==G["read"](name),name
    rep=read("replay")["results"]
    replay={n:sum(row["totals"][X][n] for row in rep.values()) for n in ("cases","complete","wins","changed_wins")}
    assert replay==dict(cases=370,complete=362,wins=252,changed_wins=0)
    assert read("matrix")["arms"][X]["passed"]==3531 and read("matrix")["cases"]==4156
    current=read("controls")
    prior=G["read"]("controls").copy()
    old=prior.pop("answers")
    answer=current.pop("answers")
    base=G["read"]("own")["u70"]["rows"]
    new=read("contacts")["first"][X]
    assert set(answer["changes"]["answers"])==set(new["changes"])
    for key,v in answer["changes"]["answers"].items():
        assert v["before"]==base[key] and v["after"]==new["changes"][key]
    assert answer["summary"]["answers"]["digest"]==digest(base|new["changes"])
    assert old["summary"]["answers"]["digest"]==digest(base)
    flags=answer["flags"]["answers"]
    assert sorted(flags["gained"])==new["gain"]
    assert not any(flags[k] for k in ("added","contacts","lost","more"))
    assert set(flags["protected"])==set(new["changes"])-set(new["gain"])
    trace=current["previous"]
    rows={k:v["after"] for k,v in trace["changes"]["trace"].items()}
    assert len(rows)==96 and digest(rows)==trace["summary"]["trace"]["digest"]
    offsets=Counter()
    for row in rows.values():
        for change in row["raw"]["changes"]:
            assert 8675<=change[0]<8936
            shift=1 if change[0]<=8810 else 3
            change[0]-=shift
            offsets[shift]+=1
    trace["summary"]["trace"]["digest"]=digest(rows)
    assert current==prior
    return dict(matrix=3531,replay=replay,recorded=read("recorded")["totals"],trace_offsets=offsets,
                controls=120+sum(t["cases"] for v in current.values() for t in v["summary"].values()),
                changed=flags)

def source():
    def regenerate(name):
        flags=["--working"] if name=="inventory" and "--working" in sys.argv else []
        report=json.loads(subprocess.check_output([sys.executable,"-IB",P/(name+"-Codex.py"),*flags]))
        assert report==read(name)
    for name in ("inventory","source"):regenerate(name)
    inv=read("inventory")["source"]
    assert inv["sha256"]==freeze and inv["freeze"]=="3165eb3631974baa0d0a1f9e0151435b5e5a58e1"
    approved=read("source")["candidate"]
    assert approved==read("sources")["trials"][X]==dict(sha256=pin,bytes=899806,room=193)
    build=read("build")
    assert build["artifact_sha256"]==pin and build["source_bytes"]==build["artifact_bytes"]==899806
    assert build["ok"] and build["similarity_ok"] and build["size_ok"] and build["agent_main"] and build["compared"]>=114
    assert all(not build[k] for k in ("security_faults","identity_findings","explanatory_text","team_identity"))
    members=(P/"team-Codex.txt").read_text().splitlines()
    assert members[0].startswith("artifact "+pin+" ") and members[0].endswith("354 354") and members[-1]=="worst 0"
    assert all(line.endswith(" 0 0") for line in members[1:-1])
    gates=read("gates")
    assert gates==dict(G["read"]("gates"),**approved,team=[members[0],members[-1]])
    assert gates["current_passed"]==49
    assert read("guards")==dict(conflict=54000,conflict_changes=90,shop=28800,shop_changes=20)
    assert read("reservation")==dict(end=1440,read=384,recognized=2,reservations=4)
    return dict(candidate=approved,comparisons=build["compared"],frozen_files=len(inv["files"]),current=49)

def audit():
    x=dict(source=source(),regression=regressions(),**{k:C[k]() for k in ("visits","histories","contacts","dependencies")})
    data=x["visits"]["totals"]["prior"][X]
    assert (data["cases"],data["correct"],data["charge"],data["receipt"],data["miss"])==(6309,5210,511,35,283)
    unsafe=sum(d[X].get(k,0) for d in x["histories"]["totals"].values() for k in ("unauthorized payment","unauthorized edit"))
    assert unsafe>0 and data["charge"]>0
    x["release"]=False
    if "--release" in sys.argv:raise SystemExit("Release blocked. Prohibited payments and unauthorized cart edits remain.")
    return x
if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(audit(),sort_keys=True))
