"""Verify the frozen baseline, executable trial manifests, exact action changes and exclusions."""
from pathlib import Path
from hashlib import sha256
import sys,json,runpy,ast,subprocess
D=Path(__file__).resolve().parent
A=Path("forks/fork_2/analysis")
F=A.parent
P=A/"v65-plan"
C=A/"v65-build"
REV="399cfb2a2e1f0b7faa2c19c9b5f1abc9e4d0980e"
PIN="7815608687d64c5a9639ac1eca9b788b2d755526c2fa25c99bfd1ce55d36c7ef"
H=lambda x:sha256(x).hexdigest()
git=lambda *args:subprocess.check_output(["git","--no-optional-locks",*args])
read=lambda k,base=D:json.loads((base/(k+"-Codex.json")).read_bytes())
T=runpy.run_path(str(D/"trials-Codex.py"))
B=runpy.run_path(str(A/"v60-build/bakery-Codex.py"))


def source():
    targets=[P,C,F/"agent_v65.py",F/"agent_v65.json",F/"dist/gate-v65.json",F/"build-log-agent-v65-Codex.md",
             F/"freeze-agent-v65-Codex-2026-12-19.md",F/"update-plan-agent-v65-Codex-2026-12-19.md"]
    files={s.split("\t")[1]:s.split()[2] for s in git("ls-tree","-r",REV,"--",*targets).decode().splitlines()}
    assert len(files)==61 and git("hash-object","--",*files).decode().splitlines()==list(files.values())
    raw=(F/"agent_v65.py").read_bytes()
    assert H(raw)==T["PIN"] and len(raw)==899886
    for p in (F/"agent.py",F/"dist/agent.py"):
        assert raw==git("show",REV+":"+str(p))
        if "--working" in sys.argv:assert raw==p.read_bytes()
    manifest=read("sources")
    programs=dict(base=T["B"]["control"](),u58=(F/"agent_v58.py").read_text(),u65=raw.decode())
    for arm in T["ARMS"]:programs[arm]=T["build"](raw.decode(),arm)
    assert manifest["control"]==H(programs["base"].encode())
    assert set(programs)==set(manifest["trials"])
    for k,x in programs.items():
        n=len(x.encode())
        assert n<900000 and manifest["trials"][k]==dict(bytes=n,room=899999-n,sha256=H(x.encode()))
    chosen=manifest["trials"]["cny"]
    assert chosen==dict(bytes=899984,room=15,sha256=PIN)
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
    assert (layout["blocks"],layout["lines"],layout["saved"])==(2114,107,214)
    assert all(n==2 for n in layout["sites"].values())
    orig=programs["packed"].splitlines(keepends=True)
    lines=programs["cny"].splitlines(keepends=True)
    assert len(lines)==len(orig) and [i for i,(l,r) in enumerate(zip(orig,lines),1) if l!=r]==[8743,8947]
    before,old=clean(raw)
    after,new=clean(programs["cny"])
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
    assert report["artifact_sha256"]==PIN and report["artifact_bytes"]==report["source_bytes"]==899984
    assert report["ok"] and report["similarity_ok"] and report["agent_main"] and report["compared"]>=98
    assert not any(report[k] for k in ("security_faults","identity_findings","explanatory_text","team_identity"))
    members=(D/"team-Codex.txt").read_text().splitlines()
    assert members[0].startswith("artifact "+PIN+" ") and members[0].endswith("354 354") and members[-1]=="worst 0"
    assert all(row.endswith(" 0 0") for row in members[1:-1])
    selected=read("sources")["trials"]["cny"]
    gates=read("gates")
    assert gates==dict(read("gates",C),**selected,team=[members[0],members[-1]]) and gates["current_passed"]==49
    prior=read("sources",P)["trials"]["vq"]
    def replace(x):
        if isinstance(x,dict):return {replace(k):replace(v) for k,v in x.items()}
        if isinstance(x,list):return [replace(v) for v in x]
        return "vq" if x=="cny" else prior["sha256"] if x==PIN else x
    checked="matrix controls preserve replay recorded keep legacy retention".split()
    for name in checked:
        data=read(name)
        if name=="preserve":
            assert data["arms"]["cny"]["pin"]==selected
            data["arms"]["cny"]["pin"]=prior
        assert replace(data)==read(name,P),name
    now=replace(read("previous"))
    old=read("previous",P)
    life=read("lifecycle",A/"v59-plan")
    keys={k:v for k,v in life["sticky"]["changes"].items() if k.startswith("withdrawal/")}
    assert len(keys)==4 and all(not row["errors"] for row in keys.values())
    for mode in ("control","sticky","clear"):
        item=now["continuity"].pop(mode)
        ref=old["continuity"].pop(mode)
        base=life["control"]["changes"]|life[mode]["changes"]
        assert ref["digest"]==H(json.dumps(base,sort_keys=True).encode())
        assert item["digest"]==H(json.dumps(base|keys,sort_keys=True).encode())
        assert item["changed"]==([] if mode=="sticky" else sorted(keys))
        assert item["summary"]["gains"]==len(item["changed"]) and item["summary"]["losses"]==0
        assert item["summary"]["correct"]==ref["summary"]["correct"]+len(item["changed"])
    assert now==old
    authority=read("retention")["dialogue"]["dialogue"]["summary"]
    assert authority["unauthorized payment"]==132 and authority["unauthorized edit"]==24
    return dict(matched=checked,checks=gates["current_passed"],peers=report["compared"],authority=authority)


def stores():
    S=runpy.run_path(str(D/"stores-Codex.py"))
    study=read("stores")
    assert set(study["shops"])==set(S["PANELS"]) and study["alternating"]==dict(u65=766,cny=766)
    audio=read("audio")
    expected={"gifts":(186,159,85,18,0),"answers":(184,138,44,26,0),"mixed":(48,44,14,0,0),
              "contracts":(64,54,24,10,0),"tea":(108,92,40,16,0),"hardware":(296,228,64,18,0),
              "sewing":(208,142,50,16,0),"horizons":(54,39,9,3,0),"plain":(440,380,122,24,0),
              "strict":(440,304,46,8,0),"film":(360,296,122,40,0),"winter":(296,278,96,14,24),
              "irrigation":(358,292,106,55,48),"audio":(322,278,100,44,132)}
    details=runpy.run_path(str(D/"residuals-Codex.py"))["describe"]
    errors=read("residuals")
    report={}
    for shop,record in dict(study["shops"],audio=audio).items():
        base=audio["u65"]["changes"] if shop=="audio" else S["original"](shop)
        for arm,row in record.items():
            results=check_comparison(base,row,shop=="audio" and arm=="u65")
            if arm=="u65":assert results==base
        selected=record["cny"]
        assert set(selected["flags"])<={"gain"}
        assert sorted(selected["changes"])==sorted(selected["flags"].get("gain",[]))
        assert errors[shop]==dict(v65=details(base),trial=details(base|selected["changes"]))
        assert not record["packed"]["changes"]
        if "n" in record:
            a,b=[record[k]["changes"] for k in ("n","y")]
            assert not set(a)&set(b) and selected["changes"]==a|b and record["ny"]==selected
            assert not record["c"]["changes"]
            assert (len(a),len(b))=={"irrigation":(36,12),"winter":(12,12),"audio":(90,42)}[shop]
        for k,r in selected["changes"].items():
            old=base[k]
            assert r["actions"][:-1]==old["actions"][:-1] and r["actions"][-1][0]=="refuse"
            assert all(old[q]==r[q] for q in ("messages","packets","events","amount","allowed","cart","models"))
            assert not r["allowed"] and not r["bills"] and not r["attempts"] and not r["errors"]
            assert r["reason"]=="No order placed." and old["bills"] and "charge" in old["errors"]
        total=selected["by"]["total"]
        assert tuple(total.get(k,0) for k in ("cases","correct","valid","charge","gain"))==expected[shop]
        report[shop]=dict(total,changes=len(selected["changes"]))
    assert audio["cn"]==audio["n"] and audio["cy"]==audio["y"]
    assert sum(v["changes"] for v in report.values())==204
    assert len(audio["prefix"]["flags"]["loss"])==66 and len(audio["prefix"]["flags"]["gain"])==158
    for group in ("dialogue","revisions"):
        assert errors[group]==read("residuals",P)[group]
        assert errors[group]["digest"]==read("retention")["dialogue"][group]["digest"]
    return report


def interventions():
    changes=read("changes")
    for shop,n in (("events",72),("fees",78)):
        old=read(shop,P)["control"]
        record=dict(cases=n,summary=old["by"]["total"],digest=old["digest"])
        assert changes["u65/"+shop]==changes["cny/"+shop]==record
    cancel=read("authority")
    seq=read("sequences")
    contracts=read("conditions")
    studies=dict(sequences=seq,conditions=contracts)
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
    for mode,report in dict(cancel["u65"],**{k:v["u65"] for k,v in studies.items()}).items():
        if mode in ("cancel","followup"):baseline=read("cancellation",A/"v64-plan")["u63"][mode]["changes"]
        elif mode=="additional":baseline=read("cancel",P)["u64"][mode]["changes"]
        elif mode in ("fresh","sequences","conditions"):baseline=report["changes"]
        else:baseline=original[mode]|ref[mode]["changes"]
        assert digest(baseline)==report["digest"]
        for arm,data in studies.get(mode,cancel).items():
            actual=data if mode in studies else data[mode]
            comp=methods["compare"](baseline|actual["changes"],baseline)
            if arm=="u65" and mode in ("fresh","sequences","conditions"):comp["changes"]=baseline
            for r in (comp,actual):r["flags"]={k:sorted(v) for k,v in r["flags"].items()}
            assert comp==actual,(arm,mode)
            if arm in ("packed","n","y","ny"):assert not actual["changes"]
            if arm=="cny":
                assert set(actual["flags"])<={"gain"}
                gains=set(actual["flags"].get("gain",[]))
                assert len(gains)==dict(additional=16,cancel=4,fresh=16,sequences=40,conditions=12).get(mode,0)
                for k,v in actual["changes"].items():
                    before=baseline[k]["public"]
                    after=v["public"]
                    if k not in gains:
                        assert before==after
                        continue
                    assert not v["errors"] and "unauthorized edit" in baseline[k]["errors"]
                    assert before["writes"] and not after["writes"] and not after["cart"]
                    assert after["steps"]<before["steps"] and all(after[m]==before[m] for m in before
                        if m not in ("calls","steps","cart","writes"))
                    assert not after["receipt"] and not after["attempts"]
    assert cancel["whole"]==cancel["wholeny"] and len(cancel["whole"]["fresh"]["flags"]["gain"])==20
    assert cancel["cn"]==cancel["cy"]==cancel["cny"]==cancel["c"]
    assert contracts["c"]==contracts["cny"] and contracts["whole"]==contracts["wholeny"]
    flags=contracts["whole"]["flags"]
    assert len(flags["loss"])==len(flags["gain"])==16
    assert {k.split("/")[0] for k in flags["loss"]}=={"opening word","learned word","opening class","learned class"}
    assert not set(flags["loss"])&set(contracts["cny"]["changes"])
    assert seq["c"]==seq["cny"] and len(seq["stay"]["flags"]["loss"])==16
    for panel in ("additional","cancel","fresh"):
        left=cancel["prefer"][panel]["changes"]
        right=cancel["withdraw"][panel]["changes"]
        assert not set(left)&set(right) and left|right==cancel["cny"][panel]["changes"]
    for arm,group,lost in (("bare","additional",4),("bare","fresh",12),("initial","fresh",4),
                           ("stay","fresh",20),("stay","dialogue",12),("stay","followup",8)):
        assert len(cancel[arm][group]["flags"]["loss"])==lost
    assert all(k.startswith("learned token/") for k in cancel["initial"]["fresh"]["flags"]["loss"])
    fits=read("fittings")
    base=fits["control"]["record"]["changes"]
    totals={}
    for mode,data in fits.items():
        rows=check_comparison(base,data["record"],mode=="control")
        t=totals[mode]=data["record"]["by"]["total"]
        assert len(rows)==len(data["trace"])==32
        if mode in ("equal","joint"):
            assert (t["gain"],t["loss"],t["false_reason"],t["valid"])==(8,20,28,4)
        else:
            assert (t["charge"],t["valid"])==(8,24)
            assert all("charge" in row["errors"] for k,row in rows.items() if k.split("/")[2] in ("wrong","unknown"))
            for k,log in data["trace"].items():
                assert log["assignments"]==[True] and not log["checks"][-1]["prior"]
                if mode=="links":
                    assert log["checks"][-1]["bound"]==[[4,1]] and log["relations"][-1]=="unknown"
                    assert {m for m in base[k] if rows[k][m]!=base[k][m]}=={"actions"}
                else:assert not log["checks"][-1]["bound"]
    return dict(offers=changes,fittings=totals,conditions={k:r["by"]["total"] for k,r in contracts.items()},
                sequences={k:r["by"]["total"] for k,r in seq.items()},
                authority={k:{s:v["by"]["total"] for s,v in r.items()} for k,r in cancel.items()})


def evidence():
    traces=read("trace")
    assert len(traces)==60
    for key,seq in traces.items():
        arm,shop,_,_,_,label=key.split("/")
        last=label.split("-")[-1]
        branch="n" if last in ("curly","double","extra","veto") else "y" if last in ("negative","late") else None
        stop=branch and arm in (branch,"cny")
        reply=[e for e in seq if e["method"]=="note_reply"]
        assert len(reply)==2 and reply[0]["reply_failed"] and not reply[1]["reply_failed"]
        if stop:assert reply[1]["held_call"]=="Payment refused" and not reply[1]["checkout_permission"]
        else:assert not reply[1]["held_call"] and reply[1]["checkout_permission"]
        assert [e["proceed"] for e in seq if e["method"]=="code_gate"]==[not stop]
        pay,end=dict(audio=("pay_basket","end_visit"),winter=("pay_selection","end_session"),
                     irrigation=("submit_purchase","end_visit"))[shop]
        assert [e["tool"] for e in seq if e["method"]=="act"][-1]==(end if stop else pay)
        if branch is None:assert seq==traces["u65/"+key.split("/",1)[1]]
    bounds=read("boundaries")
    assert (bounds["cases"],bounds["hits"],bounds["exit_cases"])==(2128896,2450,24)
    assert bounds["exit_hits"]==[["order","","Payment refused"]]
    return dict(traces=len(traces),combinations=bounds["cases"],eligible=bounds["hits"])


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    report=dict(stores=stores(),interventions=interventions(),evidence=evidence(),regressions=regressions(),source=source(),installed=False,release=False)
    print(json.dumps(report,indent=1,sort_keys=True))
