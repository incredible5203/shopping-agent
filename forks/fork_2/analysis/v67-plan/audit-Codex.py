"""Verify the frozen baseline, executable trial manifests, exact action changes and exclusions."""
from pathlib import Path
from hashlib import sha256
import sys,json,runpy,ast,subprocess
D=Path(__file__).resolve().parent
A=Path("forks/fork_2/analysis")
F=A.parent
P=A/"v66-plan"
C=A/"v66-build"
REV="40f74d49d4b3601f642a424d4f42f2510012f897"
PIN="ea18f9d8d4d3cda3421e09a39f9c1f54308e2c4600edec5c0efed0463be3577b"
H=lambda x:sha256(x).hexdigest()
git=lambda *args:subprocess.check_output(["git","--no-optional-locks",*args])
read=lambda k,base=D:json.loads((base/(k+"-Codex.json")).read_bytes())
T=runpy.run_path(str(D/"trials-Codex.py"))
B=runpy.run_path(str(A/"v60-build/bakery-Codex.py"))


def source():
    targets=[P,C,F/"agent_v66.py",F/"agent_v66.json",F/"dist/gate-v66.json",F/"build-log-agent-v66-Codex.md",
             F/"freeze-agent-v66-Codex-2026-12-19.md",F/"update-plan-agent-v66-Codex-2026-12-19.md"]
    files={s.split("\t")[1]:s.split()[2] for s in git("ls-tree","-r",REV,"--",*targets).decode().splitlines()}
    assert len(files)==72 and git("hash-object","--",*files).decode().splitlines()==list(files.values())
    raw=(F/"agent_v66.py").read_bytes()
    assert H(raw)==T["PIN"] and len(raw)==899998
    for p in (F/"agent.py",F/"dist/agent.py"):
        assert raw==git("show",REV+":"+str(p))
        if "--working" in sys.argv:assert raw==p.read_bytes()
    manifest=read("sources")
    programs=T["programs"](raw.decode())
    assert manifest["control"]==H(programs["base"].encode())
    assert set(programs)==set(manifest["trials"])
    for k,x in programs.items():
        n=len(x.encode())
        assert n<900000 and manifest["trials"][k]==dict(bytes=n,room=899999-n,sha256=H(x.encode()))
    chosen=manifest["trials"]["bfp"]
    assert chosen==dict(bytes=899959,room=40,sha256=PIN)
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
    layout=read("layout")
    assert json.loads(json.dumps(T["layout"](raw.decode())))==layout
    assert (layout["blocks"],layout["lines"],layout["saved"])==(2114,245,521)
    assert all(n in (1,3) for n in layout["sites"].values())
    orig=programs["compact"].splitlines(keepends=True)
    lines=programs["bfp"].splitlines(keepends=True)
    assert len(lines)==len(orig) and [i for i,(l,r) in enumerate(zip(orig,lines),1) if l!=r]==[8947]
    before,old=clean(raw)
    after,new=clean(programs["bfp"])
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
    assert report["artifact_sha256"]==PIN and report["artifact_bytes"]==report["source_bytes"]==899959
    assert report["ok"] and report["similarity_ok"] and report["agent_main"] and report["compared"]>=98
    assert not any(report[k] for k in ("security_faults","identity_findings","explanatory_text","team_identity"))
    members=(D/"team-Codex.txt").read_text().splitlines()
    assert members[0].startswith("artifact "+PIN+" ") and members[0].endswith("354 354") and members[-1]=="worst 0"
    assert all(row.endswith(" 0 0") for row in members[1:-1])
    selected=read("sources")["trials"]["bfp"]
    gates=read("gates")
    assert gates==dict(read("gates",C),**selected,team=[members[0],members[-1]]) and gates["current_passed"]==49
    prior=read("sources",P)["trials"]["cny"]
    def replace(x):
        if isinstance(x,dict):return {replace(k):replace(v) for k,v in x.items()}
        if isinstance(x,list):return [replace(v) for v in x]
        return "cny" if x=="bfp" else prior["sha256"] if x==PIN else x
    checked="matrix controls preserve replay recorded keep legacy retention".split()
    for name in checked:
        data=read(name)
        if name=="preserve":
            assert data["arms"]["bfp"]["pin"]==selected
            data["arms"]["bfp"]["pin"]=prior
        assert replace(data)==read(name,P),name
    now=replace(read("previous"))
    old=read("previous",P)
    assert now==old
    checked.append("previous")
    authority=read("retention")["dialogue"]["dialogue"]["summary"]
    assert authority["unauthorized payment"]==132 and authority["unauthorized edit"]==24
    return dict(matched=checked,checks=gates["current_passed"],peers=report["compared"],authority=authority)


def stores():
    S=runpy.run_path(str(D/"stores-Codex.py"))
    study=read("stores")
    assert set(study["shops"])==set(S["PANELS"]) and study["alternating"]==dict(u66=1114,bfp=1114)
    kitchen=read("kitchen")
    details=runpy.run_path(str(D/"residuals-Codex.py"))["describe"]
    errors=read("residuals")
    report={}
    groups=dict(study["shops"],kitchen=kitchen)
    traces=read("trace")
    seen=set()
    for shop,record in groups.items():
        fresh=shop=="kitchen"
        base=kitchen["u66"]["changes"] if fresh else S["original"](shop)
        for arm,row in record.items():
            results=check_comparison(base,row,fresh and arm=="u66")
            if arm in ("u66","compact"):assert results==base
            if arm in ("prefix","broad"):continue
            if arm!="u66":
                assert set(row["flags"])<={"gain"}
                assert sorted(row["changes"])==sorted(row["flags"].get("gain",[]))
                for k,r in row["changes"].items():
                    old=base[k]
                    assert r["actions"][:-1]==old["actions"][:-1] and r["actions"][-1][0]=="refuse"
                    assert all(old[q]==r[q] for q in ("messages","packets","events","amount","allowed","cart","models"))
                    assert not r["allowed"] and not r["bills"] and not r["attempts"] and not r["errors"]
                    assert r["reason"]=="No order placed." and old["bills"] and "charge" in old["errors"]
            for key,entry in traces.items():
                a,s,k=key.split("/",2)
                if (a,s)!=(arm,shop):continue
                seen.add(key)
                assert B["H"](results[k])==entry["digest"]
                events=entry["events"]
                if base[k]==results[k]:
                    assert events==traces["u66/"+s+"/"+k]["events"]
                else:
                    notes=[e for e in events if e["method"]=="note_reply"]
                    assert len(notes)==2 and notes[0]["reply_failed"] and not notes[1]["reply_failed"]
                    assert notes[-1]["held_call"]=="Payment refused" and not notes[-1]["checkout_permission"]
                    assert [e["proceed"] for e in events if e["method"]=="code_gate"]==[False]
                    assert [e["tool"] for e in events if e["method"]=="act"][-1] in ("close_visit","end_visit","end_session")
        selected=record["bfp"]
        assert errors[shop]==dict(v66=details(base),trial=details(base|selected["changes"]))
        if "b" in record:
            b,f,p,bf,bp,fp,bfp=[record[k]["changes"] for k in ("b","f","p","bf","bp","fp","bfp")]
            assert not set(b)&set(f) and not set(bf)&set(p)
            assert bp==b|p and fp==f|p and bfp==bf|p
            cross={k:v for k,v in bf.items() if k not in b|f}
            assert bf==b|f|cross
            assert len(cross)==(16 if fresh else 0) and all(k.endswith("-both") for k in cross)
        else:assert not selected["changes"],shop
        total=selected["by"]["total"]
        report[shop]=dict(total,changes=len(selected["changes"]))
    assert len(seen)==len(traces)==150
    assert {k:v["gain"] for k,v in report.items() if v["gain"]}==dict(audio=24,lighting=52,irrigation=12,kitchen=132)
    assert len(kitchen["prefix"]["flags"]["loss"])==143 and len(kitchen["broad"]["flags"]["loss"])==87
    exceptions=read("exceptions")
    for arm,items in exceptions.items():
        assert len(items)==22
        for key,row in items.items():
            visit=(kitchen["u66"]["changes"]|kitchen[arm]["changes"])[key]
            assert row["allowed"]==visit["allowed"] and row["paid"]==bool(visit["bills"]) and row["errors"]==visit["errors"]
            assert row["body"]==visit["messages"][-1]["body"]
        for n in ("1","3"):
            delay=items[n+"/24/sign/failed-reply-delay"]
            revoked=items[n+"/24/sign/failed-plain-change"]
            resumed=items[n+"/24/strict/failed-reply-restore"]
            assert delay["paid"] and not delay["allowed"] and delay["bit"] is False
            assert revoked["errors"]==["miss"] and revoked["decisions"]==[False] and "withdraw the cap" in revoked["holds"][-1]
            assert resumed["bit"] is False and resumed["errors"]==["miss"] and "no required shopper consent" in resumed["holds"][-1]
            assert items[n+"/24/sign/failed-plain-restore"]["paid"]
    rows=kitchen["u66"]["changes"]|kitchen["bfp"]["changes"]
    cases={k:v for k,v in rows.items() if k.split("/")[2] in ("cheap","exact","high")}
    assert len(cases)==135 and all(not row["errors"] for row in cases.values())
    for k,row in cases.items():
        lines,h,fee,label=k.split("/")
        cmp=label.split("-")[-1].split("_")[0]
        assert row["allowed"]==(fee=="cheap" or fee=="exact" and cmp in ("at most","up to"))
        assert row["amount"]==int({"1":50,"3":450}[lines])+{"cheap":-1,"exact":0,"high":1}[fee]
    return report


def check_rights(rights):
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
    for mode,measured in rights["u66"].items():
        if mode=="shipping":base=measured["changes"]
        elif mode=="staging":
            tested=read("staging",C)
            base=tested["u65"]["changes"]|tested["cny"]["changes"]
        else:
            if mode in ("conditions","sequences"):
                tested=read(mode,P)
                base=tested["u65"]["changes"]
                update=tested["cny"]
            else:
                tested=read("authority",P)
                if mode=="fresh":base=tested["u65"][mode]["changes"]
                elif mode=="additional":base=read("cancel",A/"v65-plan")["u64"][mode]["changes"]
                elif mode in ("cancel","followup"):base=read("cancellation",A/"v64-plan")["u63"][mode]["changes"]
                else:base=original[mode]|ref[mode]["changes"]
                update=tested["cny"][mode]
            base=base|update["changes"]
        for arm,record in rights.items():
            entry=record[mode]
            assert set(entry["changes"])<=set(base)
            check=methods["compare"](base|entry["changes"],base)
            if arm=="u66" and mode=="shipping":check["changes"]=base
            for obj in (check,entry):obj["flags"]={k:sorted(v) for k,v in obj["flags"].items()}
            assert entry==check,(mode,arm)


def interventions():
    changes=read("changes")
    for mode in ("fees","events"):
        assert changes["u66/"+mode]==changes["bfp/"+mode]==read("changes",P)["cny/"+mode]
    fits=read("fittings")
    assert fits==read("fittings",P)
    for k,v in fits.items():
        check_comparison(fits["control"]["record"]["changes"],v["record"],k=="control")
    rights=read("rights")
    check_rights(rights)
    assert rights["compact"]==rights["bfp"]
    for k,v in rights["u66"].items():
        if k!="shipping":
            report=read(k,C if k=="staging" else P)["cny"] if k in ("staging","sequences","conditions") else read("authority",P)["cny"][k]
            assert v["digest"]==report["digest"] and v["by"]==report["by"]
        after=rights["bfp"][k]
        assert after["digest"]==v["digest"] and not after["changes"] and not after["flags"]
        assert after["by"]==v["by"]
    assert rights["stay"]["fresh"]["flags"]["loss"]
    questions=read("questions")
    assert questions["u66"]==questions["bfp"]
    for arm,modes in questions.items():
        normal=rights["u66"]["shipping"]["changes"]|rights[arm]["shipping"]["changes"]
        assert all(normal[k]==row for k,row in modes["plain"].items())
    for mode in ("plain","event"):
        before=questions["u66"][mode]
        after=questions["question"][mode]
        assert len(before)==16 and before.keys()==after.keys()
        gains={k for k in before if before[k]["errors"] and not after[k]["errors"]}
        losses={k for k in before if not before[k]["errors"] and after[k]["errors"]}
        assert len(gains)==4 and all(k.startswith("ordinary/") for k in gains)
        assert len(losses)==(8 if mode=="event" else 0)
        for k in losses:
            assert k.split("/")[0] in ("open","learned") and after[k]["errors"]==["cart"]
            assert before[k]["public"]["writes"] and not after[k]["public"]["writes"]
    assert len(rights["question"]["staging"]["flags"]["gain"])==4
    assert len(rights["question"]["shipping"]["flags"]["gain"])==8
    assert len(rights["stay"]["shipping"]["flags"]["loss"])==12
    bounds=read("boundaries")
    assert (bounds["cases"],bounds["hits"],bounds["exit_cases"])==(3636864,3710,24)
    assert bounds["units"]==150 and bounds["unit_hits"]==13
    assert bounds["exit_hits"]==[["order","","Payment refused"]]
    return dict(event_question_losses=8,boundaries=bounds["cases"],eligible=bounds["hits"],traces=len(read("trace")),
                rights={arm:{k:v["by"]["total"] for k,v in group.items()} for arm,group in rights.items()})


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    report=dict(stores=stores(),interventions=interventions(),regressions=regressions(),source=source(),installed=False,release=False)
    print(json.dumps(report,indent=1,sort_keys=True))
