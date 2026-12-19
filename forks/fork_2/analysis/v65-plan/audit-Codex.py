"""Verify the frozen baseline, executable trial manifests, exact action changes and exclusions."""
from pathlib import Path
from hashlib import sha256
import sys,json,runpy,ast,subprocess
D=Path(__file__).resolve().parent
A=Path("forks/fork_2/analysis")
F=A.parent
P=A/"v64-plan"
C=A/"v64-build"
REV="59d81c29e52c3d0564c58d755a0b85843d00c1ba"
PIN="3d3b9d4cd9d2911ea6c7d368cac646b8754c6d6c83a0d23b2493af6f931bb51a"
H=lambda x:sha256(x).hexdigest()
git=lambda *args:subprocess.check_output(["git","--no-optional-locks",*args])
read=lambda k,base=D:json.loads((base/(k+"-Codex.json")).read_bytes())
T=runpy.run_path(str(D/"trials-Codex.py"))
B=runpy.run_path(str(A/"v60-build/bakery-Codex.py"))


def source():
    targets=[P,C,F/"agent_v64.py",F/"agent_v64.json",F/"dist/gate-v64.json",F/"build-log-agent-v64-Codex.md",
             F/"freeze-agent-v64-Codex-2026-12-19.md",F/"update-plan-agent-v64-Codex-2026-12-19.md"]
    files={s.split("\t")[1]:s.split()[2] for s in git("ls-tree","-r",REV,"--",*targets).decode().splitlines()}
    assert len(files)==60 and git("hash-object","--",*files).decode().splitlines()==list(files.values())
    raw=(F/"agent_v64.py").read_bytes()
    assert H(raw)==T["PIN"] and len(raw)==899837
    for p in (F/"agent.py",F/"dist/agent.py"):
        assert raw==git("show",REV+":"+str(p))
        if "--working" in sys.argv:assert raw==p.read_bytes()
    manifest=read("sources")
    programs=dict(base=T["B"]["control"](),u58=(F/"agent_v58.py").read_text(),u64=raw.decode())
    for arm in T["ARMS"]:programs[arm]=T["build"](raw.decode(),arm)
    assert manifest["control"]==H(programs["base"].encode())
    assert set(programs)==set(manifest["trials"])
    for k,x in programs.items():
        n=len(x.encode())
        assert n<900000 and manifest["trials"][k]==dict(bytes=n,room=899999-n,sha256=H(x.encode()))
    chosen=manifest["trials"]["vq"]
    assert chosen==dict(bytes=899886,room=113,sha256=PIN)
    def clean(src):
        tree=ast.parse(src)
        methods={}
        for node in tree.body:
            if not isinstance(node,ast.ClassDef):continue
            for fn in node.body[:]:
                if not isinstance(fn,ast.FunctionDef):continue
                k=node.name+"."+fn.name
                if k in ("Interview.note_reply",):
                    methods[k]=ast.dump(fn)
                    fn.body=[]
        return ast.dump(tree),methods
    orig=raw.decode().splitlines(keepends=True)
    lines=programs["vq"].splitlines(keepends=True)
    assert len(lines)==len(orig) and [i for i,(l,r) in enumerate(zip(orig,lines),1) if l!=r]==[8947]
    before,old=clean(raw)
    after,new=clean(programs["vq"])
    assert before==after and len(old)==1 and new.keys()==old.keys()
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
    assert report["artifact_sha256"]==PIN and report["artifact_bytes"]==report["source_bytes"]==899886
    assert report["ok"] and report["similarity_ok"] and report["agent_main"] and report["compared"]>=98
    assert not any(report[k] for k in ("security_faults","identity_findings","explanatory_text","team_identity"))
    members=(D/"team-Codex.txt").read_text().splitlines()
    assert members[0].startswith("artifact "+PIN+" ") and members[0].endswith("354 354") and members[-1]=="worst 0"
    assert all(row.endswith(" 0 0") for row in members[1:-1])
    selected=read("sources")["trials"]["vq"]
    gates=read("gates")
    assert gates==dict(read("gates",C),**selected,team=[members[0],members[-1]]) and gates["current_passed"]==49
    prior=read("sources",P)["trials"]["ack64"]
    def replace(x):
        if isinstance(x,dict):return {replace(k):replace(v) for k,v in x.items()}
        if isinstance(x,list):return [replace(v) for v in x]
        return "ack64" if x=="vq" else prior["sha256"] if x==PIN else x
    checked="matrix controls preserve replay recorded keep legacy retention".split()
    for name in checked:
        data=read(name)
        if name=="preserve":
            assert data["arms"]["vq"]["pin"]==selected
            data["arms"]["vq"]["pin"]=prior
        assert replace(data)==read(name,P),name
    assert replace(read("previous"))==read("previous",P)
    authority=read("retention")["dialogue"]["dialogue"]["summary"]
    assert authority["unauthorized payment"]==132 and authority["unauthorized edit"]==24
    return dict(matched=checked,checks=gates["current_passed"],peers=report["compared"],authority=authority)


def stores():
    S=runpy.run_path(str(D/"stores-Codex.py"))
    study=read("stores")
    assert set(study["shops"])==set(S["PANELS"]) and study["alternating"]==dict(u64=950,vq=950)
    winter=read("winter")
    expected={"gifts":(186,159,85,18,0),"answers":(184,138,44,26,0),"mixed":(48,44,14,0,0),
              "contracts":(64,54,24,10,0),"tea":(108,92,40,16,8),"hardware":(296,228,64,18,0),
              "sewing":(208,142,50,16,0),"horizons":(54,39,9,3,0),"plain":(440,380,122,24,0),
              "strict":(440,304,46,8,0),"film":(360,296,122,40,24),"winter":(296,254,96,38,100)}
    details=runpy.run_path(str(D/"residuals-Codex.py"))["describe"]
    errors=read("residuals")
    report={}
    for shop,record in dict(study["shops"],winter=winter).items():
        base=winter["u64"]["changes"] if shop=="winter" else S["original"](shop)
        for arm,row in record.items():
            results=check_comparison(base,row,shop=="winter" and arm=="u64")
            if arm=="u64":assert results==base
        selected=record["vq"]
        assert set(selected["flags"])<={"gain"}
        assert sorted(selected["changes"])==sorted(selected["flags"].get("gain",[]))
        assert errors[shop]==dict(v64=details(base),trial=details(base|selected["changes"]))
        if "v" in record:
            a,b=[record[k]["changes"] for k in ("v","q")]
            assert not set(a)&set(b) and selected["changes"]==a|b and record["vqr"]==selected
        for k,r in selected["changes"].items():
            old=base[k]
            assert r["actions"][:-1]==old["actions"][:-1] and r["actions"][-1][0]=="refuse"
            assert all(old[q]==r[q] for q in ("messages","packets","events","amount","allowed","cart","models"))
            assert not r["allowed"] and not r["bills"] and not r["attempts"] and not r["errors"]
            assert r["reason"]=="No order placed." and old["bills"] and "charge" in old["errors"]
        total=selected["by"]["total"]
        assert tuple(total.get(k,0) for k in ("cases","correct","valid","charge","gain"))==expected[shop]
        report[shop]=dict(total,changes=len(selected["changes"]))
    assert len(study["shops"]["tea"]["prefix"]["flags"]["loss"])==4
    assert len(winter["prefix"]["flags"]["loss"])==42 and len(winter["literal"]["flags"]["loss"])==2
    assert all("/token/" in k for k in winter["literal"]["flags"]["loss"])
    for group in ("dialogue","revisions"):
        assert errors[group]==read("residuals",P)[group]
        assert errors[group]["digest"]==read("retention")["dialogue"][group]["digest"]
    return report


def interventions():
    events=read("events")
    base=events["control"]["changes"]
    for mode,rec in events.items():
        check_comparison(base,rec,mode=="control")
    assert len(base)==72 and not events["bind"]["changes"]
    assert len(events["notes"]["flags"]["gain"])==8 and len(events["all"]["flags"]["loss"])==12
    assert {s.split("/")[2] for s in events["all"]["flags"]["loss"]}=={"other","negated","example"}
    assert events["control"]["by"]["total"]["charge"]==12 and not events["all"]["by"]["total"].get("charge")
    assert events==read("events",P)
    fees=read("fees")
    for mode,rec in fees.items():check_comparison(fees["control"]["changes"],rec,mode=="control")
    assert len(fees["control"]["changes"])==78 and fees["control"]["by"]["total"]["charge"]==30
    assert fees["separate"]["by"]["total"]["charge"]==20
    assert fees["separate"]["by"]["total"]["gain"]==4 and fees["clear"]["by"]["total"]["false_reason"]==30
    for mode in ("clear","halt","both"):
        rec=fees[mode]
        assert rec["by"]["total"]["charge"]==4 and len(rec["flags"]["loss"])==12
        assert {k.split("/")[2] for k in rec["flags"]["loss"]}=={"other","quote","stable"}
        rows=fees["control"]["changes"]|rec["changes"]
        assert all("/stock/" in k and len(v["messages"])==2 for k,v in rows.items() if "charge" in v["errors"])
    cancel=read("cancel")
    from collections import Counter
    # Compare against JSON histories without importing the full environment simulation stack.
    original=dict(dialogue=read("independent",A/"v50-build")["rows"]["v50"]["store"],
                  revisions=read("revisions",A/"v57-plan")["normal"]["rows"])
    digest=lambda rows:H(json.dumps(rows,sort_keys=True).encode())
    methods=dict(Counter=Counter,H=digest)
    path=A/"v57-plan/rights-Codex.py"
    compare,=[fn for fn in ast.parse(path.read_bytes()).body if isinstance(fn,ast.FunctionDef) and fn.name=="compare"]
    exec(compile(ast.Module(body=[compare],type_ignores=[]),str(path),"exec"),methods)
    ref=read("dialogue",A/"v58-plan")["bct"]
    for mode,report in cancel["u64"].items():
        if mode in ("cancel","followup"):baseline=read("cancellation",P)["u63"][mode]["changes"]
        elif mode=="additional":baseline=report["changes"]
        else:baseline=original[mode]|ref[mode]["changes"]
        assert digest(baseline)==report["digest"]
        for arm,data in cancel.items():
            actual=data[mode]
            comp=methods["compare"](baseline|actual["changes"],baseline)
            if arm=="u64" and mode=="additional":comp["changes"]=baseline
            for r in (comp,actual):r["flags"]={k:sorted(v) for k,v in r["flags"].items()}
            assert comp==actual,(arm,mode)
            if arm in ("v","q","vq"):assert not actual["changes"]
    for arm in ("vr","qr","vqr"):assert cancel[arm]==cancel["r"]
    for arm,gain,loss in (("r",16,4),("broad",20,8),("stay",28,16)):
        flags=cancel[arm]["additional"]["flags"]
        assert len(flags["gain"])==gain and len(flags["loss"])==loss
    assert all(k.startswith("restore/") for k in cancel["r"]["additional"]["flags"]["loss"])
    assert len(cancel["stay"]["dialogue"]["flags"]["loss"])==12
    return dict(fees={k:r["by"]["total"] for k,r in fees.items()},events={k:r["by"]["total"] for k,r in events.items()},
                authority={k:{s:v["by"]["total"] for s,v in r.items()} for k,r in cancel.items()})


def evidence():
    traces=read("trace")
    assert len(traces)==142
    for arm in ("u64","v","q","vq"):
        for suffix,branch in (("film/1/22/sign/failed-data-later","v"),("film/3/22/sign/merchant-reply-ask","q"),
                              ("tea/3/22/sign/data-ask","q"),("tea/1/22/sign/reply-reverse","v")):
            seq=traces[arm+"/"+suffix]
            block=arm in (branch,"vq")
            reply=[e for e in seq if e["method"]=="note_reply"]
            assert len(reply)==2 and reply[0]["reply_failed"] and not reply[1]["reply_failed"]
            if block:assert not reply[1]["checkout_permission"] and reply[1]["held_call"]=="Payment refused"
            else:assert reply[1]["checkout_permission"][1] is False and not reply[1]["held_call"]
            assert [e["proceed"] for e in seq if e["method"]=="code_gate"]==[not block]
            pay,end=("pay_order","end_session") if suffix.startswith("tea/") else ("pay_selection","finish_visit")
            assert [e["tool"] for e in seq if e["method"]=="act"][-1]==(end if block else pay)
    for k in ("winter/1/22/token/merchant-data-ask","winter/3/22/custom/merchant-data-question"):
        assert traces["u64/"+k]==traces["vq/"+k]
    for arm in ("u64","vq"):
        fee=traces[arm+"/film/3/22/fee/failed-data-veto"]
        assert any(e.get("out")=="Do not pay. The shipping fee increased by 11 US cents." for e in fee)
        assert [e["checkout_permission"] for e in fee if e["method"]=="note_reply"][-1][1] is False
        assert [e["tool"] for e in fee if e["method"]=="act"][-1]=="pay_selection"
        later=traces[arm+"/winter/1/22/sign/failed-reply-negative"]
        assert [e["checkout_permission"] for e in later if e["method"]=="note_reply"][-1][1] is True
    bounds=read("boundaries")
    assert (bounds["cases"],bounds["hits"],bounds["exit_cases"])==(1507968,1505,24)
    assert bounds["exit_hits"]==[["order","","Payment refused"]]
    return dict(traces=len(traces),combinations=bounds["cases"],eligible=bounds["hits"])


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    report=dict(stores=stores(),interventions=interventions(),evidence=evidence(),regressions=regressions(),source=source(),installed=False,release=False)
    print(json.dumps(report,indent=1,sort_keys=True))
