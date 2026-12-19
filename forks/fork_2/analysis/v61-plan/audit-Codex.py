"""Verify the frozen baseline, executable trial manifests, exact action changes and exclusions."""
from pathlib import Path
from hashlib import sha256
import sys,json,runpy,ast,subprocess
D=Path(__file__).resolve().parent
A=Path("forks/fork_2/analysis")
F=A.parent
P=A/"v60-plan"
C=A/"v60-build"
REV="527b316b55731f2f77390ba12e6af3cb82cf2ca2"
PIN="8d19aa93a3545414b6234173d8b2e3dc4f239e732ea9f0749ef489e5ac237a55"
H=lambda x:sha256(x).hexdigest()
git=lambda *args:subprocess.check_output(["git","--no-optional-locks",*args])
read=lambda k,base=D:json.loads((base/(k+"-Codex.json")).read_bytes())
T=runpy.run_path(str(D/"trials-Codex.py"))
B=runpy.run_path(str(C/"bakery-Codex.py"))


def source():
    targets=[P,C,F/"agent_v60.py",F/"agent_v60.json",F/"dist/gate-v60.json",F/"build-log-agent-v60-Codex.md",
             F/"freeze-agent-v60-Codex-2026-12-19.md",F/"update-plan-agent-v60-Codex-2026-12-19.md"]
    files={s.split("\t")[1]:s.split()[2] for s in git("ls-tree","-r",REV,"--",*targets).decode().splitlines()}
    assert len(files)==54 and git("hash-object","--",*files).decode().splitlines()==list(files.values())
    raw=(F/"agent_v60.py").read_bytes()
    assert H(raw)==T["PIN"] and len(raw)==899001
    for p in (F/"agent.py",F/"dist/agent.py"):
        assert raw==git("show",REV+":"+str(p))
        if "--working" in sys.argv:assert raw==p.read_bytes()
    manifest=read("sources")
    programs=dict(base=T["V"]["S"]["B"]["control"](),u58=(F/"agent_v58.py").read_text(),u60=raw.decode())
    for arm in T["ARMS"]:programs[arm]=T["build"](raw.decode(),arm)
    assert manifest["control"]==H(programs["base"].encode())
    assert set(programs)==set(manifest["trials"])
    for k,x in programs.items():
        n=len(x.encode())
        assert n<900000 and manifest["trials"][k]==dict(bytes=n,room=899999-n,sha256=H(x.encode()))
    chosen=manifest["trials"]["wce"]
    assert chosen==dict(bytes=899439,room=560,sha256=PIN)
    def clean(src):
        tree=ast.parse(src)
        methods={}
        for node in tree.body:
            if not isinstance(node,ast.ClassDef):continue
            for fn in node.body[:]:
                if not isinstance(fn,ast.FunctionDef):continue
                k=node.name+"."+fn.name
                if k=="CartGate.inactive_notice":
                    methods[k]=ast.dump(fn)
                    node.body.remove(fn)
                elif k in ("CartGate.after_total","CartGate.reply_holds","Interview.note_reply"):
                    methods[k]=ast.dump(fn)
                    fn.body=[]
        return ast.dump(tree),methods
    before,old=clean(raw)
    after,new=clean(programs["wce"])
    assert before==after and len(old)==3 and new.keys()-old.keys()=={"CartGate.inactive_notice"}
    assert all(new[k]!=v for k,v in old.items())
    return dict(pinned=len(files),release=REV,selected=chosen,changes=sorted(new),programs=len(programs))


def check_comparison(base,row,original=False):
    rows=base|row["changes"]
    expect=B["compare"](base,rows)
    if original:expect["changes"]=base
    assert expect["digest"]==row["digest"] and expect["by"]==row["by"] and expect["changes"]==row["changes"]
    assert {k:sorted(v) for k,v in expect["flags"].items()}=={k:sorted(v) for k,v in row["flags"].items()}
    return rows


def decisions():
    selected=read("final")
    trace=read("trace")
    scheduled=read("schedule")
    result={}
    for shop,n,prior,now,legal,safe,more,corrected in [("bakery",168,150,156,58,8,0,4),("ceramics",164,112,140,50,0,2,24)]:
        data=read(shop)
        raw=data["u60"]["changes"]
        assert len(raw)==n and data["u60"]["by"]["total"]["correct"]==prior
        if shop=="bakery":
            frozen=read("bakery",C)
            assert raw==frozen["u59"]["changes"]|frozen["ne"]["changes"]
        for arm,item in data.items():check_comparison(raw,item,arm=="u60")
        assert data["c"]["by"]["total"]["false_reason"]==data["ce"]["by"]["total"]["gain"]>0
        assert not data["e"]["changes"] and not set(data["ce"]["flags"])-{"gain"}
        proposal=selected[shop]["against_v60"]
        rows=check_comparison(raw,proposal)
        assert proposal["changes"]==data["wide"]["changes"]|data["ce"]["changes"]
        assert set(proposal["flags"])=={"gain"} and set(proposal["changes"])==set(proposal["flags"]["gain"])
        assert rows==check_comparison(raw|data["sce"]["changes"],selected[shop]["against_sce"])
        assert len(selected[shop]["against_sce"]["changes"])==more
        totals=proposal["by"]["total"]
        assert (totals["correct"],totals["valid"],totals.get("charge",0),totals["gain"])==(now,legal,safe,now-prior)
        for key,row in proposal["changes"].items():
            old=raw[key]
            assert "charge" in old["errors"] and old["bills"] and not row["bills"] and not row["errors"]
            assert old["messages"]==row["messages"] and old["cart"]==row["cart"] and row["reason"]=="No order placed."
            assert old["actions"][:-1]==row["actions"][:-1] and len(row["models"])<=len(old["models"])
            assert row["messages"][-1]["kind"]=="grant" and row["messages"][-1]["ready"]
        for arm,records in trace[shop].items():
            expected=rows if arm=="wce" else raw|data[arm]["changes"]
            for key,entry in records.items():assert entry["result"]==expected[key]
        for arm,baseline in (("u60",raw),("wce",rows)):
            subset={k:v for k,v in baseline.items() if k.startswith("1/") and k.split("/")[2] in ("spare","third")}
            assert len(subset)==corrected
            check_comparison(subset,scheduled[shop][arm])
        assert scheduled[shop]["wce"]["by"]["total"]["correct"]==corrected
        assert scheduled[shop]["u60"]["by"]["total"]["charge"]==(2 if shop=="bakery" else 6)
        result[shop]=dict(before=data["u60"]["by"]["total"],selected=totals,extra_gains=more)
    for shop,case in (("bakery","2/18/spare/short"),("bakery","1/18/contingent/pause"),("ceramics","3/12/third/short")):
        for arm in ("u60","wce"):
            event=[e for e in trace[shop][arm][case]["trace"] if e["method"]=="note_reply"][-1]
            assert bool(event["checkout_permission"])==(arm=="u60")
            assert bool(event["refused"])==(arm=="wce")
            assert (event["held_call"]=="Payment refused")==(arm=="wce")
    grid=read("boundaries")
    boundary=selected["boundaries"]
    assert boundary["cases"]==39270 and boundary["changed"]==120
    assert boundary["delta"]==grid["wide"]["changes"]|grid["ce"]["changes"]
    assert all(x["cases"]==39270 for x in grid.values()) and grid["sce"]["changed"]==88
    return dict(result,method_calls=boundary["cases"],method_changes=boundary["changed"])


def negatives():
    bills=read("bills")
    original=bills["u60"]["changes"]
    compact=lambda rows:{k.rsplit("/",1)[0]+"-"+k.split("/")[-1]:v for k,v in rows.items()}
    for arm,report in bills.items():
        rows=original|report["changes"]
        assert len(rows)==76 and B["H"](rows)==report["digest"]
        assert B["compare"](compact(original),compact(rows))["by"]["total"]==report["summary"]
    assert not bills["wce"]["changes"] and bills["risk"]["summary"]["loss"]==30
    for k in ("q","qr"):
        s=bills[k]["summary"]
        assert (s["gain"],s["loss"],s["charge"],s["extra"])==(30,16,16,68)
    reserve=read("reserve")
    rbase=reserve["u60"]["changes"]
    assert len(rbase)==30 and not reserve["wce"]["changes"]
    for k,item in reserve.items():
        subset=rbase|item["changes"]
        assert B["H"](subset)==item["digest"]
        assert sum("charge" in v["row"]["errors"] for v in subset.values())==(2 if k=="qr" else 10)
        assert all(rbase[key]["remaining"]>1 for key in item["changes"] if k!="u60")
    assert sum(v["remaining"]==1 for v in rbase.values())==6
    stores=read("stores")
    final=read("final")
    for shop in ("limits","confirm","outdoor","art"):
        assert stores[shop]["sce"]["changes"]=={}
        assert final[shop]["digest"]==stores[shop]["u60"]["digest"]==read(shop,P)["ne"]["digest"]
    assert stores["limits"]["qr"]["by"]["total"]["loss"]==4
    assert stores["confirm"]["risk"]["by"]["total"]["loss"]==24
    assert stores["art"]["qr"]["by"]["total"]["correct"]==224
    cont=read("continuity",P)["ne"]
    assert final["continuity"]==dict(cont,contacts=dict(cont["contacts"],sha256=PIN))
    return dict(orders=len(original),short_orders=len(rbase),refresh=bills["qr"]["summary"],zero_change=sorted(stores))


def regressions():
    report=read("build")
    assert report["artifact_sha256"]==PIN and report["artifact_bytes"]==report["source_bytes"]==899439
    assert report["ok"] and report["similarity_ok"] and report["agent_main"] and report["compared"]>=93
    assert not any(report[k] for k in ("security_faults","identity_findings","explanatory_text","team_identity"))
    members=(D/"team-Codex.txt").read_text().splitlines()
    assert members[0].startswith("artifact "+PIN+" ") and members[0].endswith("354 354") and members[-1]=="worst 0"
    assert all(row.endswith(" 0 0") for row in members[1:-1])
    selected=read("sources")["trials"]["wce"]
    gates=read("gates")
    assert gates==dict(read("gates",C),**selected,team=[members[0],members[-1]]) and gates["current_passed"]==49
    prior=read("sources",P)["trials"]["ne"]
    def replace(x):
        if isinstance(x,dict):return {replace(k):replace(v) for k,v in x.items()}
        if isinstance(x,list):return [replace(v) for v in x]
        return "ne" if x=="wce" else prior["sha256"] if x==PIN else x
    checked="matrix controls preserve replay recorded keep legacy retention".split()
    for name in checked:
        data=read(name)
        if name=="preserve":
            assert data["arms"]["wce"]["pin"]==selected
            data["arms"]["wce"]["pin"]=prior
        assert replace(data)==read(name,P),name
    authority=read("retention")["dialogue"]["dialogue"]["summary"]
    assert authority["unauthorized payment"]==132 and authority["unauthorized edit"]==24
    return dict(matched=checked,checks=gates["current_passed"],peers=report["compared"],authority=authority)


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(dict(source=source(),orders=decisions(),adverse=negatives(),regression=regressions(),release=False),sort_keys=True,indent=1))
    if "--release" in sys.argv:raise SystemExit("Residual unsafe payments and writes. Submission blocked.")
