"""Verify the frozen baseline, executable trial manifests, exact action changes and exclusions."""
from pathlib import Path
from hashlib import sha256
import sys,json,runpy,ast,subprocess
D=Path(__file__).resolve().parent
A=Path("forks/fork_2/analysis")
F=A.parent
P=A/"v62-plan"
C=A/"v62-build"
REV="b471ce46aaabf7c6c2e8651c6e6f31a4598d26be"
PIN="c9293bf9f27814fbf4d852ea93db5fd740c6f86875cfed485e16fb22ae8b66fa"
H=lambda x:sha256(x).hexdigest()
git=lambda *args:subprocess.check_output(["git","--no-optional-locks",*args])
read=lambda k,base=D:json.loads((base/(k+"-Codex.json")).read_bytes())
T=runpy.run_path(str(D/"trials-Codex.py"))
B=runpy.run_path(str(A/"v60-build/bakery-Codex.py"))


def source():
    targets=[P,C,F/"agent_v62.py",F/"agent_v62.json",F/"dist/gate-v62.json",F/"build-log-agent-v62-Codex.md",
             F/"freeze-agent-v62-Codex-2026-12-19.md",F/"update-plan-agent-v62-Codex-2026-12-19.md"]
    files={s.split("\t")[1]:s.split()[2] for s in git("ls-tree","-r",REV,"--",*targets).decode().splitlines()}
    assert len(files)==53 and git("hash-object","--",*files).decode().splitlines()==list(files.values())
    raw=(F/"agent_v62.py").read_bytes()
    assert H(raw)==T["PIN"] and len(raw)==899489
    for p in (F/"agent.py",F/"dist/agent.py"):
        assert raw==git("show",REV+":"+str(p))
        if "--working" in sys.argv:assert raw==p.read_bytes()
    manifest=read("sources")
    programs=dict(base=T["B"]["control"](),u58=(F/"agent_v58.py").read_text(),u62=raw.decode())
    for arm in T["ARMS"]:programs[arm]=T["build"](raw.decode(),arm)
    assert manifest["control"]==H(programs["base"].encode())
    assert set(programs)==set(manifest["trials"])
    for k,x in programs.items():
        n=len(x.encode())
        assert n<900000 and manifest["trials"][k]==dict(bytes=n,room=899999-n,sha256=H(x.encode()))
    chosen=manifest["trials"]["scope"]
    assert chosen==dict(bytes=899903,room=96,sha256=PIN)
    def clean(src):
        tree=ast.parse(src)
        methods={}
        for node in tree.body:
            if not isinstance(node,ast.ClassDef):continue
            for fn in node.body[:]:
                if not isinstance(fn,ast.FunctionDef):continue
                k=node.name+"."+fn.name
                if k in ("CartGate.code_gate","Interview.note_reply"):
                    methods[k]=ast.dump(fn)
                    fn.body=[]
        return ast.dump(tree),methods
    before,old=clean(raw)
    after,new=clean(programs["scope"])
    assert before==after and len(old)==2 and new.keys()==old.keys()
    assert all(new[k]!=v for k,v in old.items())
    return dict(pinned=len(files),release=REV,selected=chosen,changes=sorted(new),programs=len(programs))


def check_comparison(base,row,original=False):
    rows=base|row["changes"]
    expect=B["compare"](base,rows)
    if original:expect["changes"]=base
    assert expect["digest"]==row["digest"] and expect["by"]==row["by"] and expect["changes"]==row["changes"]
    assert {k:sorted(v) for k,v in expect["flags"].items()}=={k:sorted(v) for k,v in row["flags"].items()}
    return rows


def regressions():
    report=read("build")
    assert report["artifact_sha256"]==PIN and report["artifact_bytes"]==report["source_bytes"]==899903
    assert report["ok"] and report["similarity_ok"] and report["agent_main"] and report["compared"]>=96
    assert not any(report[k] for k in ("security_faults","identity_findings","explanatory_text","team_identity"))
    members=(D/"team-Codex.txt").read_text().splitlines()
    assert members[0].startswith("artifact "+PIN+" ") and members[0].endswith("354 354") and members[-1]=="worst 0"
    assert all(row.endswith(" 0 0") for row in members[1:-1])
    selected=read("sources")["trials"]["scope"]
    gates=read("gates")
    assert gates==dict(read("gates",C),**selected,team=[members[0],members[-1]]) and gates["current_passed"]==49
    prior=read("sources",P)["trials"]["am"]
    def replace(x):
        if isinstance(x,dict):return {replace(k):replace(v) for k,v in x.items()}
        if isinstance(x,list):return [replace(v) for v in x]
        return "am" if x=="scope" else prior["sha256"] if x==PIN else x
    checked="matrix controls preserve replay recorded keep legacy retention".split()
    for name in checked:
        data=read(name)
        if name=="preserve":
            assert data["arms"]["scope"]["pin"]==selected
            data["arms"]["scope"]["pin"]=prior
        assert replace(data)==read(name,P),name
    authority=read("retention")["dialogue"]["dialogue"]["summary"]
    assert authority["unauthorized payment"]==132 and authority["unauthorized edit"]==24
    return dict(matched=checked,checks=gates["current_passed"],peers=report["compared"],authority=authority)


def compare(shop,base,reports):
    for arm,report in reports.items():
        check_comparison(base,report,arm=="u62")
    result=reports["scope"]
    assert not (set(result["flags"])-{"gain"}),shop
    for key,now in result["changes"].items():
        old=base[key]
        assert now["cart"]==old["cart"] and now["messages"]==old["messages"]
        assert now["reason"] in ("Skipped","No order placed.") and now["actions"][-1][0]=="refuse"
        assert now["actions"][:-1]==old["actions"][:len(now["actions"])-1]
        assert not now["bills"] and not now.get("attempts")
        assert len(now.get("packets",()))<=len(old.get("packets",()))
        if now["events"]!=old["events"]:
            assert shop=="hardware" and "/refused/" in key and not now["events"]
            assert old["attempts"]==[old["events"][0][0]] and not old["bills"]
        if shop in ("answers","contracts","mixed"):
            assert "charge" in old["errors"] and not old["allowed"] and not now["allowed"]
            assert key.split("/")[-1] in ("thanks","thanks2","delivered","long","noted")
            assert now["models"]==old["models"] and now["packets"]==old["packets"]
    t=result["by"]["total"]
    sizes={k:v["gain"] for k,v in result["by"].items() if k.startswith("size/")}
    return dict(total=t,changed=len(result["changes"]),gains=sizes)


def shops():
    out={}
    expected=dict(answers=(184,134,44,30,24),contracts=(64,54,24,10,14),mixed=(48,40,14,4,12),
                  plain=(440,380,122,24,34),strict=(440,304,46,8,0),sewing=(208,142,50,16,8),
                  hardware=(296,228,64,18,8),horizons=(54,39,9,3,0))
    panels=read("panels")
    assert set(panels)=={"plain","strict","sewing","hardware","horizons"}
    for shop,record in panels.items():
        old=read(shop,C if shop in ("hardware","horizons") else P)
        base=old["u61"]["changes"]|old["am"]["changes"]
        assert B["H"](base)==old["am"]["digest"]
        assert set(record)=={"scope","nm","block","expanded","strict"}
        assert record["scope"]==record["block"]
        out[shop]=compare(shop,base,record)
    for shop in ("answers","contracts","mixed"):
        record=read(shop)
        base=record["u62"]["changes"]
        cases=runpy.run_path(str(D/(shop+"-Codex.py")))["cases"]()
        assert {"/".join(map(str,k)) for k in cases}==set(base)
        out[shop]=compare(shop,base,record)
    for shop,data in out.items():
        t=data["total"]
        assert tuple(t[k] for k in ("cases","correct","valid","charge","gain"))==expected[shop],shop
    assert out["strict"]["changed"]==out["horizons"]["changed"]==0
    assert out["answers"]["changed"]==26 and out["answers"]["gains"]=={"size/1":10,"size/3":14}
    answers=read("answers")
    assert len(answers["strict"]["flags"]["protected"])==26 and len(answers["early"]["flags"]["contacts"])==7
    assert not answers["dispatch"]["changes"] and len(answers["nm"]["flags"]["false_reason"])==17
    assert len(answers["expanded"]["flags"]["extra"])==6 and len(answers["short"]["flags"]["gain"])==16
    assert len(panels["plain"]["strict"]["flags"]["protected"])==76
    assert len(panels["sewing"]["nm"]["flags"]["extra"])==12
    contracts=read("contracts")
    for arm,n in (("block",8),("intent",4),("literal",4),("short",0)):
        assert len(contracts[arm]["flags"].get("loss",[]))==n
    residual=read("residuals")
    historical=read("retention",P)["dialogue"]
    for k in ("dialogue","revisions"):
        assert residual[k]["digest"]==historical[k]["digest"]
        assert sum(v["cases"]-v["correct"] for v in residual[k]["failures"].values())==(
            historical[k]["summary"]["cases"]-historical[k]["summary"]["correct"])
    for k,rec in out.items():
        total=rec["total"]
        for arm,count in (("scope",total["correct"]),("v62",total["correct"]-total["gain"])):
            assert residual[k][arm]["imperfect"]==total["cases"]-count
        assert sum(residual[k]["scope"]["tags"]["charge"]["modes"].values())==total["charge"]
    return out


def checks():
    retry=read("retry")
    old=read("retry",P)["u61"]
    assert retry["u62"]["digest"]==old["digest"] and not retry["u62"]["changes"]
    assert retry["scope"]["digest"]==B["H"](old["rows"]|retry["scope"]["changes"])
    assert len(retry["scope"]["changes"])==4 and retry["scope"]["summary"]["signoff"]["correct"]==32
    assert retry["scope"]["summary"]["explicit"]==old["summary"]["explicit"]
    bound=read("boundaries")
    assert (bound["cases"],bound["hits"],bound["exit_cases"])==(418176,441,24)
    assert bound["exit_hits"]==[["order","","Payment refused"]]
    trace=read("trace")
    assert len(trace)==94
    for arm in ("u62","nm","scope"):
        chain=trace["answers/"+arm+"/1/22/signoff-author/thanks"]
        first,second=[e for e in chain if e["method"]=="note_reply"]
        assert first["reply_failed"] and not first["checkout_permission"]
        assert not second["reply_failed"] and second["answer"]=={"reply":"Thanks."}
        if arm=="u62":assert second["checkout_permission"][1] is False
        else:assert second["checkout_permission"] is None and second["held_call"]=="Payment refused"
        assert next(e["proceed"] for e in chain if e["method"]=="code_gate")==(arm!="scope")
        calls=[e for e in chain if e["method"]=="act" and e["tool"]=="submit_order"]
        assert (len(calls),sum(e["advanced"] for e in calls))=={"u62":(1,1),"nm":(5,0),"scope":(0,0)}[arm]
    return dict(trace_count=len(trace),grid=bound["cases"],hits=bound["hits"],retry=retry["scope"]["summary"])


def earlier():
    record=read("previous")
    prior=read("previous",P)
    old=prior["continuity"]["contacts"]
    assert old["sha256"]==T["PIN"]
    old["sha256"]=PIN
    assert len(record)==9 and prior==record
    return sorted(record)


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(dict(source=source(),panels=shops(),diagnosis=checks(),other=earlier(),
                          regressions=regressions(),release=False),indent=1,sort_keys=True))
