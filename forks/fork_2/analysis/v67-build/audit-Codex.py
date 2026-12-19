"""Verify the frozen decision, the installed v67 or its archive, and the independent visits."""
from pathlib import Path
from hashlib import sha256
import sys,json,runpy,subprocess,argparse,ast
HERE=Path(__file__).resolve().parent
A=Path("forks/fork_2/analysis")
F=A.parent
P=A/"v67-plan"
REV="e6cf8ad7eed58b4cf2cc88a15d4049d0314e63af"
PIN="ea18f9d8d4d3cda3421e09a39f9c1f54308e2c4600edec5c0efed0463be3577b"
H=lambda x:sha256(x).hexdigest()
read=lambda k,base=HERE:json.loads((base/(k+"-Codex.json")).read_bytes())
git=lambda *args:subprocess.check_output(["git","--no-optional-locks",*args])
REPORTS="stores kitchen rights questions fittings changes boundaries trace exceptions residuals previous matrix controls preserve replay recorded keep legacy retention".split()


def source(frozen):
    paths=(P,F/"update-plan-agent-v67-Codex-2026-12-19.md",F/"agent_v66.py",F/"agent_v66.json")
    files={s.split("\t")[1]:s.split()[2] for s in git("ls-tree","-r",REV,"--",*paths).decode().splitlines()}
    assert len(files)==46 and git("hash-object","--",*files).decode().splitlines()==list(files.values())
    plan=runpy.run_path(str(P/"audit-Codex.py"))
    orig=(F/"agent_v66.py").read_text()
    chosen=plan["T"]["build"](orig,"bfp").encode()
    versions=read("sources")["trials"]
    assert versions==read("sources",P)["trials"]
    compact=plan["T"]["build"](orig,"compact")
    assert [i for i,(l,r) in enumerate(zip(compact.splitlines(),chosen.decode().splitlines(),strict=True),1) if l!=r]==[8947]
    assert len(chosen)==899959 and H(chosen)==PIN
    assert git("show",REV+":"+str(F/"agent.py"))==git("show",REV+":"+str(F/"dist/agent.py"))==orig.encode()
    if frozen:
        assert chosen==(F/"agent_v67.py").read_bytes()
    else:assert chosen==(F/"agent.py").read_bytes()==(F/"dist/agent.py").read_bytes()
    def signatures(body):
        tree=ast.parse(body)
        return [(n.name,ast.dump(n.args)) for n in ast.walk(tree) if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef))]
    old=signatures(orig)
    new=signatures(chosen)
    assert len(old)==1281 and new==old
    if "--working" in sys.argv:raise SystemExit("Use --frozen for archive verification")
    info=plan["source"]()
    assert info==read("audit",P)["source"]
    return dict(pinned=len(files),plan=REV,planned=info["selected"],selected=versions["bfp"],preserved=len(old),methods=info["changes"])


def histories(work):
    return runpy.run_path(str(HERE/"history-Codex.py"))["histories"](work/"history")


def cancellations():
    from collections import Counter
    rows=read("staging")
    out={}
    for mode,cases in rows.items():
        labels=Counter(e for v in cases.values() for e in v["errors"])
        assert len(cases)==120 and labels=={"cart":32,"unauthorized edit":32,"missed order":8}
        for k,r in cases.items():
            name,n,filled,end=k.split("/")
            assert r["public"]["cost"]==0 and not r["public"]["models"]
            if "unauthorized edit" in r["errors"]:
                assert not int(filled) and r["public"]["writes"] and not r["public"]["paid"]
            if name in ("open","learned","resumed","authorized","prep","limited"):
                assert not r["errors"]
            if name=="ordinary":
                assert r["states"][1][2]=="stop" and r["states"][2][2]==""
            if "missed order" in r["errors"]:assert name=="new"
        out[mode]=dict(cases=len(cases),correct=sum(not v["errors"] for v in cases.values()),**labels)
    assert rows.keys()=={"event","plain"}
    return out


def independent():
    rows=read("travel")
    shop=runpy.run_path(str(HERE/"travel-Codex.py"))
    base=rows["u66"]["changes"]
    assert set(base)=={"/".join(map(str,k)) for k in shop["cases"]()} and len(base)==518
    assert set(rows)==set("u66 compact b f p bf bp fp bfp".split())
    for arm,record in rows.items():
        fresh=shop["B"]["compare"](base,base|record["changes"])
        if arm=="u66":fresh["changes"]=base
        assert all(fresh[k]==record[k] for k in ("digest","by","changes"))
        assert {k:sorted(v) for k,v in fresh["flags"].items()}=={k:sorted(v) for k,v in record["flags"].items()}
        assert set(record["flags"])<={"gain"}
        if arm=="u66":continue
        assert set(record["changes"])==set(record["flags"].get("gain",[]))
        for key,now in record["changes"].items():
            old=base[key]
            assert all(now[k]==old[k] for k in ("cart","events","messages","models","amount","allowed","packets"))
            assert now["actions"][:-1]==old["actions"][:-1] and old["actions"][-1][0]=="buy"
            assert not now["attempts"] and not now["bills"] and now["actions"][-1][0]=="refuse"
            assert not now["errors"] and not now["allowed"]
            if "/shared/" in key:assert now["actions"][-1][1]=={"choice":"leave"}
            else:assert now["reason"]=="No order placed."
            assert old["bills"] and "charge" in old["errors"]
    assert not rows["compact"]["changes"]
    b,f,p,bf,bp,fp,bfp=[rows[k]["changes"] for k in ("b","f","p","bf","bp","fp","bfp")]
    assert not set(b)&set(f) and not set(bf)&set(p)
    assert bp==b|p and fp==f|p and bfp==bf|p
    cross=set(bf)-set(b)-set(f)
    assert cross and all(k.endswith("-both") for k in cross)
    final=base|bfp
    limits={k:v for k,v in final.items() if k.split("/")[2] in ("below","equal","above")}
    assert len(limits)==90
    for k,row in limits.items():
        n,h,mode,ans=k.split("/")
        assert row["amount"]==dict(below=-1,equal=0,above=1)[mode]+(80 if n=="1" else 580)
        assert not row["errors"] and row["allowed"]==(mode=="below" or mode=="equal" and ans.split("-")[-1] in ("atmost","inclusive"))
    paths=read("path")
    harness=runpy.run_path(str(HERE/"path-Codex.py"))
    assert len(paths)==216 and set(paths)=={arm+"/"+k for arm in ("u66","b","f","p","bf","bfp") for k in harness["KEYS"]}
    for key,events in paths.items():
        arm,case=key.split("/",1)
        final=[e for e in events if e["method"]=="act" and e["advanced"]][-1]
        row=rows[arm]["changes"].get(case,base[case])
        assert final["args"]==row["actions"][-1][1] and final["step"]==len(row["actions"]),key
        if row!=base[case]:
            note=[e for e in events if e["method"]=="note_reply"][-1]
            assert note["held_call"]=="Payment refused" and not note["checkout_permission"]
    mixed=read("mixed")
    assert set(mixed)=={"u66","bfp"} and mixed["u66"]["order"]==mixed["bfp"]["order"]
    for arm,row in mixed.items():
        assert row["count"]==866 and row["digests"]==dict(luggage=rows[arm]["digest"],
              lighting=read("stores",P)["shops"]["lighting"][arm]["digest"])
    return {arm:record["by"]["total"] for arm,record in rows.items()}


def builder(report):
    assert report["artifact"]=="forks/fork_2/dist/agent.py" and report["ok"] and report["similarity_ok"]
    assert report["artifact_bytes"]==report["source_bytes"]==899959 and report["artifact_sha256"]==PIN
    assert report["compared"]>=100 and report["agent_main"] and report["size_ok"]
    assert not any(report[k] for k in ("security_faults","identity_findings","explanatory_text","team_identity"))


def evidence(work):
    if work:
        assert histories(work)==read("history")
        assert H((work/"history/arms/bfp.py").read_bytes())==PIN
        assert (work/"team.txt").read_bytes() in [(HERE/k).read_bytes() for k in ("team-Codex.txt","freeze-team-Codex.txt") if (HERE/k).exists()]
    assert read("history")==dict(reports=len(REPORTS),names=REPORTS,sha256=PIN)
    dev=read("development")
    builder(dev)
    gates=read("gates")
    team=(HERE/"team-Codex.txt").read_text().splitlines()
    assert team[0].startswith("artifact "+PIN+" ") and team[0].endswith("354 354") and team[-1]=="worst 0"
    assert all(t.endswith(" 0 0") for t in team[1:-1])
    assert gates==dict(read("gates",P),**read("sources")["trials"]["bfp"],team=[team[0],team[-1]]) and gates["current_passed"]==49 and gates["team"]==[team[0],team[-1]]
    return dict(checked=REPORTS,peers=dev["compared"],current=gates["current_passed"],
                authority=read("retention",P)["dialogue"]["dialogue"]["summary"])


def snapshot():
    meta=json.loads((F/"agent_v67.json").read_bytes())
    gate=json.loads((F/"dist/gate-v67.json").read_bytes())
    builder(gate)
    assert meta["artifact"]==dict(bytes=899959,sha256=PIN)
    assert meta["source"]==dict(path="forks/fork_2/agent.py",sha256=PIN,same_bytes_as_artifact=True)
    assert meta["version"]==67 and meta["version_file"]==str(F/"agent_v67.py")
    assert meta["build"].startswith("U68.") and meta["status"]=="not submitted"
    assert meta["paid_evaluations"]==meta["submissions"]==[]
    assert meta["gates"]["report"]==str(F/"dist/gate-v67.json")
    assert all(v==gate[k] for k,v in meta["gates"].items() if k!="report")
    for path in ("agent.py","dist/agent.py"):
        assert H(git("show",meta["build_commit"]+":"+str(F/path)))==PIN
    team=(HERE/"freeze-team-Codex.txt").read_text().splitlines()
    assert team[0].startswith("artifact "+PIN+" ") and team[-1]=="worst 0" and all(t.endswith(" 0 0") for t in team[1:-1])


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    parser=argparse.ArgumentParser()
    parser.add_argument("--work",type=Path)
    parser.add_argument("--frozen",action="store_true")
    parser.add_argument("--release",action="store_true")
    args=parser.parse_args()
    report=dict(source=source(args.frozen),independent=independent(),cancellations=cancellations(),evidence=evidence(args.work),release=False)
    if args.frozen:snapshot()
    print(json.dumps(report,indent=1,sort_keys=True))
    if args.release:raise SystemExit("Residual unsafe payments and writes. Submission blocked.")
