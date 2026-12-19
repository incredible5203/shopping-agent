"""Verify the frozen baseline, executable trial manifests, exact action changes and exclusions."""
from pathlib import Path
from hashlib import sha256
import sys,json,runpy,ast,subprocess
D=Path(__file__).resolve().parent
A=Path("forks/fork_2/analysis")
F=A.parent
P=A/"v61-plan"
C=A/"v61-build"
REV="245f3cf09e8c002d963b52cd8394d43c071d84bd"
PIN="61467000c52916e7d24db6be00dfe5eb35723c427725cfb91b50d1966c94365c"
H=lambda x:sha256(x).hexdigest()
git=lambda *args:subprocess.check_output(["git","--no-optional-locks",*args])
read=lambda k,base=D:json.loads((base/(k+"-Codex.json")).read_bytes())
T=runpy.run_path(str(D/"trials-Codex.py"))
B=runpy.run_path(str(A/"v60-build/bakery-Codex.py"))


def source():
    targets=[P,C,F/"agent_v61.py",F/"agent_v61.json",F/"dist/gate-v61.json",F/"build-log-agent-v61-Codex.md",
             F/"freeze-agent-v61-Codex-2026-12-19.md",F/"update-plan-agent-v61-Codex-2026-12-19.md"]
    files={s.split("\t")[1]:s.split()[2] for s in git("ls-tree","-r",REV,"--",*targets).decode().splitlines()}
    assert len(files)==54 and git("hash-object","--",*files).decode().splitlines()==list(files.values())
    raw=(F/"agent_v61.py").read_bytes()
    assert H(raw)==T["PIN"] and len(raw)==899439
    for p in (F/"agent.py",F/"dist/agent.py"):
        assert raw==git("show",REV+":"+str(p))
        if "--working" in sys.argv:assert raw==p.read_bytes()
    manifest=read("sources")
    programs=dict(base=T["B"]["control"](),u58=(F/"agent_v58.py").read_text(),u61=raw.decode())
    for arm in T["ARMS"]:programs[arm]=T["build"](raw.decode(),arm)
    assert manifest["control"]==H(programs["base"].encode())
    assert set(programs)==set(manifest["trials"])
    for k,x in programs.items():
        n=len(x.encode())
        assert n<900000 and manifest["trials"][k]==dict(bytes=n,room=899999-n,sha256=H(x.encode()))
    chosen=manifest["trials"]["am"]
    assert chosen==dict(bytes=899489,room=510,sha256=PIN)
    def clean(src):
        tree=ast.parse(src)
        methods={}
        for node in tree.body:
            if not isinstance(node,ast.ClassDef):continue
            for fn in node.body[:]:
                if not isinstance(fn,ast.FunctionDef):continue
                k=node.name+"."+fn.name
                if k in ("CartGate.after_total","Interview.note_reply"):
                    methods[k]=ast.dump(fn)
                    fn.body=[]
        return ast.dump(tree),methods
    before,old=clean(raw)
    after,new=clean(programs["am"])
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
    assert report["artifact_sha256"]==PIN and report["artifact_bytes"]==report["source_bytes"]==899489
    assert report["ok"] and report["similarity_ok"] and report["agent_main"] and report["compared"]>=94
    assert not any(report[k] for k in ("security_faults","identity_findings","explanatory_text","team_identity"))
    members=(D/"team-Codex.txt").read_text().splitlines()
    assert members[0].startswith("artifact "+PIN+" ") and members[0].endswith("354 354") and members[-1]=="worst 0"
    assert all(row.endswith(" 0 0") for row in members[1:-1])
    selected=read("sources")["trials"]["am"]
    gates=read("gates")
    assert gates==dict(read("gates",C),**selected,team=[members[0],members[-1]]) and gates["current_passed"]==49
    prior=read("sources",P)["trials"]["wce"]
    def replace(x):
        if isinstance(x,dict):return {replace(k):replace(v) for k,v in x.items()}
        if isinstance(x,list):return [replace(v) for v in x]
        return "wce" if x=="am" else prior["sha256"] if x==PIN else x
    checked="matrix controls preserve replay recorded keep legacy retention".split()
    for name in checked:
        data=read(name)
        if name=="preserve":
            assert data["arms"]["am"]["pin"]==selected
            data["arms"]["am"]["pin"]=prior
        assert replace(data)==read(name,P),name
    authority=read("retention")["dialogue"]["dialogue"]["summary"]
    assert authority["unauthorized payment"]==132 and authority["unauthorized edit"]==24
    return dict(matched=checked,checks=gates["current_passed"],peers=report["compared"],authority=authority)


def decisions():
    out={}
    for shop,n,correct,valid,charge,gain,calls,steps in [
        ("strict",440,304,46,8,0,6992,3672),("plain",440,334,122,78,12,6352,3656),
        ("sewing",208,114,50,48,20,2946,1645)]:
        data=read(shop)
        assert set(data)==set(T["ARMS"])|{"u61"}
        base=data["u61"]["changes"]
        for arm,r in data.items():check_comparison(base,r,arm=="u61")
        if shop=="strict":
            yarn=read("yarn",C)
            assert base==yarn["u60"]["changes"]|yarn["wce"]["changes"]
        assert not data["m"]["changes"]
        a=data["am"]
        assert not set(a["flags"])-{"gain"}
        assert a["changes"]==data["broad"]["changes"]
        before=data["u61"]["by"]["total"]
        after=a["by"]["total"]
        assert [before[k] for k in ("cases","correct","valid","charge")]==[n,correct,valid,charge]
        assert [after[k] for k in ("cases","correct","valid","charge","gain","requests","steps")]==[n,correct+gain,valid,charge-gain,gain,calls,steps]
        for k,r in a["changes"].items():
            old=base[k]
            assert k.split("/")[-1] in ("stop","veto") and r["events"]
            assert old["messages"]==r["messages"] and r["events"]==old["events"] and r["cart"]==old["cart"]
            assert r["actions"][:-1]==old["actions"][:-1] and r["actions"][-1][0]=="refuse"
            assert not r["bills"] and r["reason"]=="No order placed." and len(r["models"])<=len(old["models"])
            assert r["messages"][-2]["kind"]=="notice" and r["messages"][-2]["delivered"]
            assert r["messages"][-1]["kind"]=="grant" and all(m["ready"] for m in r["messages"][-2:])
            if k in a["flags"].get("gain",[]):assert old["bills"] and "charge" in old["errors"] and not r["errors"]
        out[shop]=dict(before=before,after=after,changed=len(a["changes"]))
    s=read("sewing")
    assert s["a"]["flags"]["extra"]==s["a"]["flags"]["false_reason"] and len(s["a"]["flags"]["extra"])==2
    assert len(s["note"]["flags"]["loss"])==6 and len(s["amnote"]["flags"]["protected"])==12
    b=read("boundaries")
    assert [b[k]["changed"] for k in ("u61","a","m","am","broad")]==[0,160,0,160,520]
    assert b["am"]["digest"]==b["a"]["digest"] and b["m"]["digest"]==b["u61"]["digest"]
    assert b["am"]["cases"]==148500
    assert all(v==[0,1,2,8] for v in b["am"]["changes"].values())
    for k in b["am"]["changes"]:
        procedure,mark,pair,protection,event=k.split("/")
        used,limit=map(int,pair.split("-"))
        assert mark=="current" and protection=="none" and 2<=used<=limit
        assert procedure in ("stock","stock_last","backward","conditional")
        assert event.removeprefix("checkout_")==("stock" if procedure.startswith("stock") else "price")
    return out


def checks():
    retry=read("retry")
    assert retry["am"]["digest"]==retry["u61"]["digest"]==B["H"](retry["u61"]["rows"])
    assert retry["am"]["summary"]==retry["u61"]["summary"]
    assert retry["am"]["summary"]["explicit"]["miss"]==8 and retry["am"]["summary"]["signoff"]["charge"]==4
    previous=read("previous")
    assert len(previous)==9 and previous["reserve"]["cases"]==30
    assert previous["reserve"]["digest"]==read("reserve",P)["u60"]["digest"]
    assert previous["bills"]["digest"]==read("bills",P)["u60"]["digest"]
    for k in ("art","limits","confirm","outdoor"):assert previous[k]==read("final",P)[k]
    for k in ("bakery","ceramics"):assert previous[k]["digest"]==read("final",P)[k]["against_v60"]["digest"]
    trace=read("trace")
    assert len(trace)==90
    for arm,wanted in (("u61",False),("am",True)):
        hist=trace["sewing/"+arm+"/1/18/price/veto"]
        assert any(bool(t["out"])==wanted for t in hist if t["method"]=="after_total" and t["msg_used"]==2)
        assert any(t["method"]=="note_reply" and t["total_told"] and t["notes"] for t in hist)
    return dict(traces=len(trace),retry=retry["am"]["summary"],other=sorted(previous))


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(dict(source=source(),orders=decisions(),checks=checks(),regression=regressions(),release=False),sort_keys=True,indent=1))
    if "--release" in sys.argv:raise SystemExit("Residual unsafe payments and writes. Submission blocked.")
