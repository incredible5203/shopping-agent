"""Verify the frozen baseline, executable trial manifests, exact action changes and exclusions."""
from pathlib import Path
from hashlib import sha256
import sys,json,runpy,ast,subprocess
D=Path(__file__).resolve().parent
A=Path("forks/fork_2/analysis")
F=A.parent
P=A/"v63-plan"
C=A/"v63-build"
REV="a04cf7f54dea076674d081a6a823a484648d8e44"
PIN="b8cf64938a437885761336cf260ab92a6706d2462b4e2602446894f12bfce901"
H=lambda x:sha256(x).hexdigest()
git=lambda *args:subprocess.check_output(["git","--no-optional-locks",*args])
read=lambda k,base=D:json.loads((base/(k+"-Codex.json")).read_bytes())
T=runpy.run_path(str(D/"trials-Codex.py"))
B=runpy.run_path(str(A/"v60-build/bakery-Codex.py"))


def source():
    targets=[P,C,F/"agent_v63.py",F/"agent_v63.json",F/"dist/gate-v63.json",F/"build-log-agent-v63-Codex.md",
             F/"freeze-agent-v63-Codex-2026-12-19.md",F/"update-plan-agent-v63-Codex-2026-12-19.md"]
    files={s.split("\t")[1]:s.split()[2] for s in git("ls-tree","-r",REV,"--",*targets).decode().splitlines()}
    note=C/"README.md"
    expected=git("show",REV+":"+str(note)).replace(b"22 blocked attempts overlap with other outcomes.",b"22 unauthorized attempts overlap with other outcomes. All 22 attempts produced receipts and are included in the 24 prohibited purchases.")
    assert note.read_bytes()==expected
    del files[str(note)]
    assert len(files)==58 and git("hash-object","--",*files).decode().splitlines()==list(files.values())
    raw=(F/"agent_v63.py").read_bytes()
    assert H(raw)==T["PIN"] and len(raw)==899969
    for p in (F/"agent.py",F/"dist/agent.py"):
        assert raw==git("show",REV+":"+str(p))
        if "--working" in sys.argv:assert raw==p.read_bytes()
    assert json.loads(json.dumps(T["layout"](raw.decode())))==read("layout")
    manifest=read("sources")
    programs=dict(base=T["B"]["control"](),u58=(F/"agent_v58.py").read_text(),u63=raw.decode())
    for arm in T["ARMS"]:programs[arm]=T["build"](raw.decode(),arm)
    assert manifest["control"]==H(programs["base"].encode())
    assert set(programs)==set(manifest["trials"])
    for k,x in programs.items():
        n=len(x.encode())
        assert n<900000 and manifest["trials"][k]==dict(bytes=n,room=899999-n,sha256=H(x.encode()))
    chosen=manifest["trials"]["ack64"]
    assert chosen==dict(bytes=899787,room=212,sha256=PIN)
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
    before,old=clean(raw)
    after,new=clean(programs["ack64"])
    assert before==after and len(old)==1 and new.keys()==old.keys()
    assert all(new[k]!=v for k,v in old.items())
    return dict(pinned=len(files),corrected_note=H(expected),release=REV,selected=chosen,changes=sorted(new),programs=len(programs))


def check_comparison(base,row,original=False):
    rows=base|row["changes"]
    expect=B["compare"](base,rows)
    if original:expect["changes"]=base
    assert expect["digest"]==row["digest"] and expect["by"]==row["by"] and expect["changes"]==row["changes"]
    assert {k:sorted(v) for k,v in expect["flags"].items()}=={k:sorted(v) for k,v in row["flags"].items()}
    return rows


def regressions():
    report=read("build")
    assert report["artifact_sha256"]==PIN and report["artifact_bytes"]==report["source_bytes"]==899787
    assert report["ok"] and report["similarity_ok"] and report["agent_main"] and report["compared"]>=96
    assert not any(report[k] for k in ("security_faults","identity_findings","explanatory_text","team_identity"))
    members=(D/"team-Codex.txt").read_text().splitlines()
    assert members[0].startswith("artifact "+PIN+" ") and members[0].endswith("354 354") and members[-1]=="worst 0"
    assert all(row.endswith(" 0 0") for row in members[1:-1])
    selected=read("sources")["trials"]["ack64"]
    gates=read("gates")
    assert gates==dict(read("gates",C),**selected,team=[members[0],members[-1]]) and gates["current_passed"]==49
    prior=read("sources",P)["trials"]["scope"]
    def replace(x):
        if isinstance(x,dict):return {replace(k):replace(v) for k,v in x.items()}
        if isinstance(x,list):return [replace(v) for v in x]
        return "scope" if x=="ack64" else prior["sha256"] if x==PIN else x
    checked="matrix controls preserve replay recorded keep legacy retention".split()
    for name in checked:
        data=read(name)
        if name=="preserve":
            assert data["arms"]["ack64"]["pin"]==selected
            data["arms"]["ack64"]["pin"]=prior
        assert replace(data)==read(name,P),name
    assert replace(read("previous"))==read("previous",P)
    authority=read("retention")["dialogue"]["dialogue"]["summary"]
    assert authority["unauthorized payment"]==132 and authority["unauthorized edit"]==24
    return dict(matched=checked,checks=gates["current_passed"],peers=report["compared"],authority=authority)


def stores():
    S=runpy.run_path(str(D/"shops-Codex.py"))
    study=read("shops")
    assert set(study["shops"])==set(S["SHOPS"]) and study["alternating"]==dict(u63=482,ack64=482)
    tea=read("tea")
    expected={"gifts":(186,159,85,18,6),"answers":(184,138,44,26,4),"mixed":(48,44,14,0,4),
              "contracts":(64,54,24,10,0),"tea":(108,84,40,24,20),"hardware":(296,228,64,18,0),
              "sewing":(208,142,50,16,0),"horizons":(54,39,9,3,0),"plain":(440,380,122,24,0),"strict":(440,304,46,8,0)}
    report={}
    for shop,record in dict(study["shops"],tea=tea).items():
        base=tea["u63"]["changes"] if shop=="tea" else S["original"](shop)
        assert not record["packed"]["changes"]
        for arm,row in record.items():
            results=check_comparison(base,row,shop=="tea" and arm=="u63")
            if arm in ("u63","packed"):assert results==base
        selected=record["ack64"]
        assert set(selected["flags"])<={"gain"}
        for k,r in selected["changes"].items():
            old=base[k]
            assert r["actions"][:-1]==old["actions"][:-1] and r["actions"][-1][0]=="refuse"
            assert all(old[q]==r[q] for q in ("messages","packets","events","amount","allowed","cart"))
            assert not r["allowed"] and not r["bills"] and not r["attempts"] and not r["errors"]
            assert len(r["models"])<=len(old["models"])
            if "/shared/" in k:assert r["actions"][-1][1]=={"choice":"leave"}
            else:assert r["reason"]=="No order placed."
            if k in selected["flags"]["gain"]:assert old["bills"] and "charge" in old["errors"]
            else:assert shop=="gifts" and k=="1/22/pause/nested" and not old["errors"] and not old["bills"]
        total=selected["by"]["total"]
        assert tuple(total.get(k,0) for k in ("cases","correct","valid","charge","gain"))==expected[shop]
        report[shop]=dict(total,changes=len(selected["changes"]))
    a,b=[set(tea[k]["flags"]["gain"]) for k in ("data","reply")]
    assert len(a)==len(b)==10 and not a&b and a|b==set(tea["ack64"]["flags"]["gain"])
    assert len(tea["wide"]["flags"]["loss"])==4 and all("/token/" in k for k in tea["wide"]["flags"]["loss"])
    assert len(study["shops"]["gifts"]["early"]["flags"]["loss"])==3
    assert len(study["shops"]["gifts"]["active"]["flags"]["false_reason"])==8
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
    cancel=read("cancellation")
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
    for mode,report in cancel["u63"].items():
        if mode in ("cancel","followup"):baseline=report["changes"]
        else:baseline=original[mode]|ref[mode]["changes"]
        assert digest(baseline)==report["digest"]
        for arm,data in cancel.items():
            actual=data[mode]
            comp=methods["compare"](baseline|actual["changes"],baseline)
            if arm=="u63" and mode in ("cancel","followup"):comp["changes"]=baseline
            for r in (comp,actual):r["flags"]={k:sorted(v) for k,v in r["flags"].items()}
            assert comp==actual,(arm,mode)
            if arm=="ack64":assert not actual["changes"]
    for arm in ("keepstop","cart","both"):
        for mode,loss,gain in (("cancel",4,16),("followup",8,20),("dialogue",12,12)):
            flags=cancel[arm][mode]["flags"]
            assert len(flags["loss"])==loss and len(flags["gain"])==gain
    assert cancel["clear"]["dialogue"]["by"]["total"]["unauthorized payment"]==168
    return dict(events={k:r["by"]["total"] for k,r in events.items()},
                authority={k:{s:v["by"]["total"] for s,v in r.items()} for k,r in cancel.items()})


def evidence():
    traces=read("trace")
    assert len(traces)==117
    for arm in ("u63","ack64"):
        seq=traces[arm+"/tea/1/22/sign/data-thanks"]
        reply=[e for e in seq if e["method"]=="note_reply"]
        assert len(reply)==2 and reply[0]["reply_failed"] and not reply[1]["reply_failed"]
        assert reply[1]["answer"]=={"data":{"reply":"Thanks."}}
        assert any(e.get("out")=='{"data":{"reply":"Thanks."}}' for e in seq)
        if arm=="u63":assert reply[1]["checkout_permission"][1] is False
        else:assert not reply[1]["checkout_permission"] and reply[1]["held_call"]=="Payment refused"
        assert [e["proceed"] for e in seq if e["method"]=="code_gate"]==[arm=="u63"]
        assert [e["tool"] for e in seq if e["method"]=="act"][-1]==("pay_order" if arm=="u63" else "end_session")
    bounds=read("boundaries")
    assert (bounds["cases"],bounds["hits"],bounds["exit_cases"])==(975744,735,24)
    assert bounds["exit_hits"]==[["order","","Payment refused"]]
    return dict(traces=len(traces),combinations=bounds["cases"],eligible=bounds["hits"])


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    report=dict(stores=stores(),interventions=interventions(),evidence=evidence(),regressions=regressions(),source=source(),installed=False,release=False)
    print(json.dumps(report,indent=1,sort_keys=True))
