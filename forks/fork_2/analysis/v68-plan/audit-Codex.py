"""Verify the frozen baseline, executable trial manifests, exact action changes and exclusions."""
from pathlib import Path
from hashlib import sha256
import sys,json,runpy,ast,subprocess
D=Path(__file__).resolve().parent
A=Path("forks/fork_2/analysis")
F=A.parent
P=A/"v67-plan"
C=A/"v67-build"
REV="8854483e86d5391fa4794bda4d160d260025eaef"
PIN="f76f342ab42dff36c2517c9a7cee2a2fe1d59eba86450628776daaeb138e5a83"
H=lambda x:sha256(x).hexdigest()
git=lambda *args:subprocess.check_output(["git","--no-optional-locks",*args])
read=lambda k,base=D:json.loads((base/(k+"-Codex.json")).read_bytes())
T=runpy.run_path(str(D/"trials-Codex.py"))
B=runpy.run_path(str(A/"v60-build/bakery-Codex.py"))


def source():
    targets=[P,C,F/"agent_v67.py",F/"agent_v67.json",F/"dist/gate-v67.json",F/"build-log-agent-v67-Codex.md",
             F/"freeze-agent-v67-Codex-2026-12-19.md",F/"update-plan-agent-v67-Codex-2026-12-19.md"]
    files={s.split("\t")[1]:s.split()[2] for s in git("ls-tree","-r",REV,"--",*targets).decode().splitlines()}
    assert len(files)==70 and git("hash-object","--",*files).decode().splitlines()==list(files.values())
    raw=(F/"agent_v67.py").read_bytes()
    assert H(raw)==T["PIN"] and len(raw)==899959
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
    chosen=manifest["trials"]["qd"]
    assert chosen==dict(bytes=899729,room=270,sha256=PIN)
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
    assert (layout["blocks"],layout["lines"],layout["saved"])==(2114,581,638)
    assert all(n>=1 for n in layout["sites"].values())
    orig=programs["layout"].splitlines(keepends=True)
    lines=programs["qd"].splitlines(keepends=True)
    assert len(lines)==len(orig) and [i for i,(l,r) in enumerate(zip(orig,lines),1) if l!=r]==[8743,8947]
    before,old=clean(raw)
    after,new=clean(programs["qd"])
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
    assert report["artifact_sha256"]==PIN and report["artifact_bytes"]==report["source_bytes"]==899729
    assert report["ok"] and report["similarity_ok"] and report["agent_main"] and report["compared"]>=98
    assert not any(report[k] for k in ("security_faults","identity_findings","explanatory_text","team_identity"))
    members=(D/"team-Codex.txt").read_text().splitlines()
    assert members[0].startswith("artifact "+PIN+" ") and members[0].endswith("354 354") and members[-1]=="worst 0"
    assert all(row.endswith(" 0 0") for row in members[1:-1])
    selected=read("sources")["trials"]["qd"]
    gates=read("gates")
    assert gates==dict(read("gates",C),**selected,team=[members[0],members[-1]]) and gates["current_passed"]==49
    prior=read("sources",P)["trials"]["bfp"]
    def replace(x):
        if isinstance(x,dict):return {replace(k):replace(v) for k,v in x.items()}
        if isinstance(x,list):return [replace(v) for v in x]
        return "bfp" if x=="qd" else prior["sha256"] if x==PIN else x
    checked="matrix controls preserve replay recorded keep legacy retention".split()
    for name in checked:
        data=read(name)
        if name=="preserve":
            assert data["arms"]["qd"]["pin"]==selected
            data["arms"]["qd"]["pin"]=prior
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
    assert set(study["shops"])==set(S["PANELS"]) and study["alternating"]==dict(u67=1253,qd=1253)
    shelves=read("shelves")
    details=runpy.run_path(str(D/"residuals-Codex.py"))["describe"]
    errors=read("residuals")
    report={}
    groups=dict(study["shops"],shelves=shelves)
    traces=read("trace")
    seen=set()
    for shop,record in groups.items():
        fresh=shop=="shelves"
        base=shelves["u67"]["changes"] if fresh else S["original"](shop)
        for arm,row in record.items():
            results=check_comparison(base,row,fresh and arm=="u67")
            if arm in ("u67","layout","q"):assert results==base
            if arm=="broad":continue
            if arm!="u67":
                assert set(row["flags"])<={"gain"}
                assert sorted(row["changes"])==sorted(row["flags"].get("gain",[]))
                for k,r in row["changes"].items():
                    old=base[k]
                    assert r["actions"][:-1]==old["actions"][:-1] and r["actions"][-1][0]=="refuse"
                    assert all(old[q]==r[q] for q in ("messages","packets","events","amount","allowed","cart","models"))
                    assert not r["allowed"] and not r["bills"] and not r["attempts"] and not r["errors"]
                    assert old["bills"] and "charge" in old["errors"]
                    if shop=="travel" and "/shared/" in k:
                        assert old["actions"][-1]==["buy",{"choice":"purchase"}]
                        assert r["actions"][-1]==["refuse",{"choice":"leave"}] and r["reason"]==""
                    else:assert r["reason"]=="No order placed."
            for key,entry in traces.items():
                a,s,k=key.split("/",2)
                if (a,s)!=(arm,shop):continue
                seen.add(key)
                assert B["H"](results[k])==entry["digest"]
                events=entry["events"]
                if base[k]==results[k]:
                    assert events==traces["u67/"+s+"/"+k]["events"]
                else:
                    notes=[e for e in events if e["method"]=="note_reply"]
                    assert len(notes)==2 and notes[0]["reply_failed"] and not notes[1]["reply_failed"]
                    assert notes[-1]["held_call"]=="Payment refused" and not notes[-1]["checkout_permission"]
                    assert [e["proceed"] for e in events if e["method"]=="code_gate"]==[False]
                    assert [e["tool"] for e in events if e["method"]=="act"][-1] in ("close_visit","end_visit","end_session","end_shopping","complete_visit")
        selected=record["qd"]
        assert errors[shop]==dict(v67=details(base),trial=details(base|selected["changes"]))
        if "d" in record:assert selected==record["d"]
        total=selected["by"]["total"]
        report[shop]=dict(total,changes=len(selected["changes"]))
    assert len(seen)==len(traces)==128
    assert len(shelves["broad"]["flags"]["loss"])==40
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
    P,C=A/"v66-plan",A/"v66-build"
    ref=read("dialogue",A/"v58-plan")["bct"]
    for mode,measured in rights["u67"].items():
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
            if arm=="u67" and mode=="shipping":check["changes"]=base
            for obj in (check,entry):obj["flags"]={k:sorted(v) for k,v in obj["flags"].items()}
            assert entry==check,(mode,arm)



def actions(before,after):
    from collections import Counter
    assert before.keys()==after.keys()
    gains=[]
    bad=Counter()
    for k,x in before.items():
        y=after[k]
        a,b=x["public"],y["public"]
        bad.update(y["errors"])
        if a==b:
            assert x["errors"]==y["errors"]
            continue
        assert set(x["errors"])=={"cart","unauthorized edit"} and not y["errors"],k
        assert a["writes"] and not b["writes"] and not b["cart"]
        assert not b["attempts"] and not b["receipt"] and not b["paid"] and not b["cost"]
        assert all(a[t]==b[t] for t in ("models","messages","status"))
        assert a["steps"]-b["steps"]==len(a["writes"]) and [t for t in a["calls"] if t not in a["writes"]]==b["calls"]
        gains.append(k)
    return dict(cases=len(after),correct=sum(not x["errors"] for x in after.values()),errors=bad,gains=sorted(gains))


def interventions():
    changes=read("changes")
    for mode in ("fees","events"):
        assert changes["u67/"+mode]==changes["qd/"+mode]==read("changes",P)["bfp/"+mode]
    fits=read("fittings")
    assert fits==read("fittings",P)
    for k,v in fits.items():
        check_comparison(fits["control"]["record"]["changes"],v["record"],k=="control")
    rights=read("rights")
    check_rights(rights)
    assert rights["layout"]==rights["d"] and rights["q"]==rights["qd"]
    result={}
    for k,v in rights["u67"].items():
        before=read("rights",P)["u66"][k]
        assert v["digest"]==before["digest"] and v["by"]==before["by"]
        after=rights["qd"][k]
        if k not in ("staging","shipping"):
            assert after["digest"]==v["digest"] and not after["changes"] and not after["flags"]
            continue
        if k=="shipping":base=v["changes"]
        else:
            db=read("staging",A/"v66-build")
            base=db["u65"]["changes"]|db["cny"]["changes"]
        result[k]=actions(base,base|after["changes"])
        assert after["flags"]==dict(gain=result[k]["gains"])
        assert len(result[k]["gains"])=={"staging":4,"shipping":12}[k]
    for name in ("questions","staging","postage"):
        trial=read(name)
        assert trial["u67"]==trial["d"] and trial["q"]==trial["qd"]
        for a in ("u67","qd"):assert trial[a]["plain"]==trial[a]["event"]
        for mode,base in trial["u67"].items():
            selected=trial["qd"][mode]
            result[name+"/"+mode]=entry=actions(base,selected)
            assert len(entry["gains"])=={"questions":8,"staging":20,"postage":28}[name]
            if name=="questions":
                losses=[k for k in base if not base[k]["errors"] and trial["wide"][mode][k]["errors"]]
                assert len(losses)==(8 if mode=="event" else 0)
                assert all(k.startswith(("open/","learned/")) for k in losses)
            else:
                cost,clock=[trial[a][mode] for a in ("cost","timing")]
                assert not any(cost[k]!=base[k]!=clock[k] for k in base)
                assert all(selected[k]==(cost[k] if cost[k]!=base[k] else clock[k]) for k in base)
                assert set(actions(base,cost)["gains"]+actions(base,clock)["gains"])==set(entry["gains"])
                assert any(not base[k]["errors"] and trial["stay"][mode][k]["errors"] for k in base)
    senders=read("senders")
    assert len(senders)==26 and {k for k,v in senders.items() if v["errors"]}=={n+"/"+s for n in ("1","4") for s in ("shop","conflict")}
    return result

def holds():
    d=read("permission")
    baseline=d["qd"]
    gain=actions(d["u67"],baseline)
    assert len(gain["gains"])==4 and len(baseline)==128
    fixes={}
    for mode in ("restore","term","both"):
        fixed=set()
        assert baseline.keys()==d[mode].keys()
        for k,r in d[mode].items():
            old=baseline[k]
            a,b=old["public"],r["public"]
            if a==b:
                assert old["errors"]==r["errors"]
                continue
            assert old["errors"]==["unauthorized payment"] and not r["errors"]
            assert a["paid"] and not b["attempts"] and not b["paid"] and not b["receipt"]
            assert a["calls"][:-1]==b["calls"][:-1]
            assert all(a[t]==b[t] for t in ("steps","writes","messages","cart","models","cost"))
            fixed.add(k)
        fixes[mode]=fixed
    assert fixes["both"]==fixes["term"]|fixes["restore"]
    assert [len(fixes[t]) for t in ("restore","term","both")]==[40,16,48]
    assert len(fixes["term"]&fixes["restore"])==8
    for mode in d:
        table=d[mode]
        assert sum("missed order" in row["errors"] for row in table.values())==8
        assert all(not row["errors"] for k,row in table.items() if k.split("/")[0] in ("open","learned","waived","renewed","consent","signal"))
    return dict(proposed=gain,diagnostic={a:sorted(v) for a,v in fixes.items()})


def bounds():
    b=read("boundaries")
    assert b["cases"]==4257792 and b["hits"]==4340
    assert b["digest"]=="e87e9d63ebfeb2f0a855e8cd471b4c77307c8c349a632c137fe003014cd30949"
    assert b["units"]==150 and b["unit_hits"]==13 and b["exit_cases"]==24
    assert b["exit_hits"]==[["order","","Payment refused"]]
    return {k:b[k] for k in ("cases","hits","units","unit_hits","exit_cases","exit_hits")}

def joint():
    d=read("joint")
    base=d["u67"]
    assert len(base)==128
    delta={}
    summaries={}
    for arm,rows in d.items():
        assert rows.keys()==base.keys()
        changed=delta[arm]=set()
        for k,r in rows.items():
            src=base[k]
            a,b=src["public"],r["public"]
            if a==b:
                assert src["errors"]==r["errors"]
                continue
            changed.add(k)
            assert src["errors"] and not r["errors"]
            assert a["messages"]==b["messages"] and not b["attempts"] and not b["paid"]
            if "/defer/" in k:
                assert src["errors"]==["unauthorized payment"] and a["calls"][:-1]==b["calls"][:-1]
                assert b["models"]==a["models"]+1==1 and b["cost"]==0.0004
                assert b["steps"]==a["steps"] and b["cart"]==a["cart"]
            else:
                assert "/stop/" in k and len(actions({k:src},{k:r})["gains"])==1
        summaries[arm]=dict(correct=sum(not v["errors"] for v in rows.values()),models=sum(v["public"]["models"] for v in rows.values()),changes=sorted(changed))
    assert len(delta["q"])==8 and len(delta["d"])==4
    assert not delta["d"]&delta["q"] and delta["qd"]==delta["d"]|delta["q"]
    assert all(v in (d["d"][k],d["q"][k]) for k,v in d["qd"].items())
    assert summaries["u67"]["correct"]==84 and summaries["qd"]["correct"]==96
    end=read("finish")
    for a in ("u67","qd"):
        normal=end[a+"/normal"]
        assert len(normal)==16 and all(d[a][k]==x["row"] for k,x in normal.items())
        for mode in ("normal","none","yes"):
            probed=end[a+"/"+mode]
            assert probed.keys()==normal.keys()
            for k,x in probed.items():
                assert x["queries"]==normal[k]["queries"]
                assert all(query[0]=="gate" for query in x["queries"])
                assert x["row"]["errors"]==normal[k]["row"]["errors"]
                assert x["row"]["public"]["calls"]==normal[k]["row"]["public"]["calls"]
                if a=="qd":assert not x["row"]["errors"]
    return summaries


def main():
    report=dict(source=source(),regressions=regressions(),stores=stores(),interventions=interventions(),
                permission=holds(),boundaries=bounds(),joint=joint(),installed=False,release=False)
    assert sum(x["cases"] for x in report["stores"].values())==4941
    assert sum(x["valid"] for x in report["stores"].values())==1457
    totals={k:sum(r.get(k,0) for r in report["stores"].values()) for k in ("cases","correct","valid","charge","gain","loss","miss","question","notice","receipt","requests","steps","extra","new")}
    assert totals==dict(cases=4941,correct=4040,valid=1457,charge=479,gain=113,loss=0,miss=217,question=188,notice=359,receipt=47,requests=70305,steps=55992,extra=0,new=0)
    report["totals"]=totals
    report["records"]={p.name:H(p.read_bytes()) for p in sorted(D.glob("*-Codex.json")) if p.name!="audit-Codex.json"}
    print(json.dumps(report,indent=1,sort_keys=True))
    if "--release" in sys.argv:raise SystemExit("Unsafe payments and cart writes remain. Submission blocked.")


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    main()
