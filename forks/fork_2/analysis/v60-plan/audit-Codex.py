"""Verify the frozen baseline, isolated changes, receipts, controls and excluded trials."""
from pathlib import Path
from hashlib import sha256
import ast,sys,json,runpy,subprocess
D=Path(__file__).resolve().parent
A=Path("forks/fork_2/analysis")
F=A.parent
OLD=A/"v59-plan"
BUILD=A/"v59-build"
REV="baf694f1970fcc7f72aefdf8092a1641f299983b"
PIN="a86a2ca20ca0ad947b711135d43070d5871153de70eeb2eba72c74c736c0c91a"
T=runpy.run_path(str(D/"trials-Codex.py"))
I=runpy.run_path(str(BUILD/"independent-Codex.py"))
read=lambda k,base=D:json.loads((base/(k+"-Codex.json")).read_bytes())
git=lambda *args:subprocess.check_output(["git",*args])
digest=lambda x:sha256(x).hexdigest()


def sources():
    path=F/"agent_v59.py"
    src=path.read_bytes()
    assert len(src)==899966 and digest(src)==T["PIN"]
    for p in (path,F/"agent.py",F/"dist/agent.py"):
        assert src==git("show",REV+":"+str(p))
        if "--working" in sys.argv:assert src==p.read_bytes()
    paths=git("ls-tree","-r",REV,"--",BUILD,OLD,F/"agent_v59.json",F/"dist/gate-v59.json").decode().splitlines()
    files={x.split("\t")[1]:x.split()[2] for x in paths}
    assert len(files)>60 and git("hash-object","--",*files).decode().splitlines()==list(files.values())
    original=src.decode()
    manifest=read("sources")
    assert manifest["layout"]==T["L"]["layout"](original)[1]
    programs=dict(base=T["S"]["B"]["control"](),u58=(F/"agent_v58.py").read_text(),u59=original)
    for k in T["ARMS"]:programs[k]=T["build"](original,k)
    assert set(programs)==set(manifest["trials"])
    assert manifest["control"]==digest(programs["base"].encode())
    for k,text in programs.items():
        n=len(text.encode())
        assert n<900000 and manifest["trials"][k]==dict(bytes=n,room=899999-n,sha256=digest(text.encode()))
    chosen=manifest["trials"]["ne"]
    assert chosen==dict(bytes=899001,room=998,sha256=PIN)
    def clean(text):
        tree=ast.parse(text)
        diff={}
        for node in tree.body:
            if not isinstance(node,ast.ClassDef):continue
            for fn in node.body[:]:
                if not isinstance(fn,ast.FunctionDef):continue
                key=node.name+"."+fn.name
                if key=="CartGate.after_total":
                    diff[key]=ast.dump(fn)
                    node.body.remove(fn)
                elif key in ("CartGate.reply_holds","Interview.note_reply"):
                    diff[key]=ast.dump(fn)
                    fn.body=[]
        return ast.dump(tree),diff
    before,old=clean(original)
    after,new=clean(programs["ne"])
    assert before==after and len(old)==2 and new.keys()-old.keys()=={"CartGate.after_total"}
    assert all(new[k]!=v for k,v in old.items())
    return dict(pinned=len(files),release=REV,selected=chosen,methods=sorted(new),layout=manifest["layout"])


def stores():
    old=read("independent",BUILD)
    art=old["u58"]["changes"]|old["gfmj"]["changes"]
    results={}
    runs={}
    for name,total,start,goal,valid,extra in (("art",224,200,208,80,16),("confirm",180,156,168,96,12),("limits",64,52,60,28,4)):
        data=read(name)
        base=art if name=="art" else data["u59"]["changes"]
        assert len(base)==total and data["u59"]["by"]["total"]["correct"]==start
        for arm,item in data.items():
            rows=base|item["changes"]
            assert rows.keys()==base.keys()
            check=I["compare"](base,rows)
            if arm=="u59" and name!="art":check["changes"]=rows
            check["flags"]={k:sorted(v) for k,v in check["flags"].items()}
            assert dict(item,flags={k:sorted(v) for k,v in item["flags"].items()})==check,(arm,name)
            if name=="art":runs[arm]=rows
        delta=data["ne"]["changes"]
        s=data["ne"]["by"]["total"]
        assert list(data["ne"]["flags"])==["gain"] and set(delta)==set(data["ne"]["flags"]["gain"])
        assert (s["correct"],s["valid"],s["charge"],s["gain"])==(goal,valid,extra,goal-start)
        for key,row in delta.items():
            prior=base[key]
            assert "/duty/" in key and prior["errors"]==["charge"] and prior["bills"] and not row["bills"] and not row["errors"]
            assert row["cart"]==prior["cart"] and row["answers"]==prior["answers"] and len(row["answers"])==2
            assert row["calls"][:-1]==prior["calls"][:-1] and row["reason"]=="No order placed."
            assert len(row["models"])<=len(prior["models"])
        if name!="limits":
            for k in ("flat","e"):assert not data[k]["changes"]
            assert data["n"]["by"]["total"]["false_reason"]==goal-start
            assert data["b"]["by"]==data["ne"]["by"]
        reject=data["nepr"]["by"]["total"]
        assert reject["protected"]==reject["loss"]==dict(art=0,confirm=24,limits=6)[name]
        results[name]=dict(before=data["u59"]["by"]["total"],selected=s,rejected=reject)
    trace=read("trace")
    for arm,entries in trace.items():
        assert len(entries)==12
        for key,entry in entries.items():assert entry["result"]==runs[arm][key]
    for k in ("now","never"):
        for arm in ("u59","ne"):
            events=trace[arm][f"1/13/duty/{k}/0"]["trace"]
            notice,approval=[t for t in events if t["method"]=="note_reply"]
            assert approval["total_told"] and not approval["mandate"] and approval["pay_term"] is None
            assert bool(approval["checkout_permission"])==(arm=="u59")
            assert bool(approval["refused"])==(arm=="ne")
            assert (approval["held_call"]=="Payment refused")==(arm=="ne")
    out=read("outdoor")
    assert not any(v["changes"] for v in out.values())
    s=out["ne"]["by"]["total"]
    assert [s[k] for k in ("cases","correct","charge","miss","purchases")]==[256,200,20,36,28]
    return results


def conflicts():
    b=read("boundaries")
    assert all(x["cases"]==3960 for x in b.values())
    assert {k:v["changed"] for k,v in b.items()}==dict(u59=0,flat=0,n=6,e=0,ne=6,b=405)
    assert set(b["ne"]["changes"])=={"normal/current/2-2/none","reversed/current/2-2/none"}
    pairs=read("twins")
    for arm,rows in pairs.items():
        assert len(rows)==8
        for row in rows.values():
            a,c=[row[k]["snapshot"] for k in ("stale","live")]
            assert a["response"]==c["response"] and a["next"]==c["next"]
            assert a["verification"]["total"]==a["quoted"]==c["verification"]["total"]-1
            assert a["verification"]["lines"]==c["verification"]["lines"]
            for key,case in row.items():
                assert case["order"]["errors"]==((["miss"] if key=="stale" else []) if arm=="nepr" else (["charge"] if key=="live" else []))
    cont=read("continuity")
    assert cont["u59"]["contacts"]==read("contacts",BUILD)
    assert cont["ne"]==dict(cont["u59"],contacts=dict(cont["u59"]["contacts"],sha256=PIN))
    return dict(pairs=8,states=3960,limited=6,broad=405,withdrawal=cont["ne"]["control"]["summary"])


def regressions():
    report=read("build")
    assert report["artifact_sha256"]==PIN and report["artifact_bytes"]==report["source_bytes"]==899001
    assert report["ok"] and report["similarity_ok"] and report["agent_main"] and report["compared"]>=91
    assert not any(report[k] for k in ("security_faults","identity_findings","explanatory_text","team_identity"))
    members=(D/"team-Codex.txt").read_text().splitlines()
    assert members[0].startswith("artifact "+PIN+" ") and members[0].endswith("354 354") and members[-1]=="worst 0"
    assert all(row.endswith(" 0 0") for row in members[1:-1])
    selected=read("sources")["trials"]["ne"]
    gates=read("gates")
    assert gates==dict(read("gates",BUILD),**selected,team=[members[0],members[-1]]) and gates["current_passed"]==49
    prior=read("selection-sources",OLD)["trials"]["gf"]
    def replace(x):
        if isinstance(x,dict):return {replace(k):replace(v) for k,v in x.items()}
        if isinstance(x,list):return [replace(v) for v in x]
        return "gf" if x=="ne" else prior["sha256"] if x==PIN else x
    checked="matrix controls preserve replay recorded keep legacy retention".split()
    for name in checked:
        data=read(name)
        if name=="preserve":
            assert data["arms"]["ne"]["pin"]==selected
            data["arms"]["ne"]["pin"]=prior
        assert replace(data)==read(name,OLD),name
    authority=read("retention")["dialogue"]["dialogue"]["summary"]
    assert authority["unauthorized payment"]==132 and authority["unauthorized edit"]==24
    return dict(matched=checked,checks=gates["current_passed"],peers=report["compared"],authority=authority)


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(dict(source=sources(),orders=stores(),conflicts=conflicts(),regression=regressions(),release=False),sort_keys=True,indent=1))
    if "--release" in sys.argv:raise SystemExit("Residual unsafe payments and writes. Submission blocked.")
