"""Audit recorded experiments without paid inference. Fail closed on new loss or release."""
from collections import Counter
from decimal import Decimal
from hashlib import sha256
from pathlib import Path
import json,sys,subprocess,tempfile

HERE=Path(__file__).resolve().parent
F=HERE.parents[1]
Z=F.parents[1]/"notes/race52-57-simulation-Codex"
read=lambda n:json.loads((HERE/(n+"-Codex.json")).read_bytes())
prior=lambda n:json.loads((HERE.parent/"v40-plan"/(n+"-Codex.json")).read_bytes())
digest=lambda r:sha256(json.dumps(r,sort_keys=True).encode()).hexdigest()[:20]
KEY="rwdpc"


def audit():
    pins=read("sources")
    freeze=(F/"agent_v40.py").read_bytes()
    assert len(freeze)==898449 and sha256(freeze).hexdigest()==pins["control40"]==pins["trials"]["u40"]["sha256"]
    assert pins["selected"]==KEY and len(pins["trials"])==37
    if "--rebuild" in sys.argv:
        with tempfile.TemporaryDirectory() as work:
            check=subprocess.check_output([sys.executable,"-IB",str(HERE/"sources-Codex.py"),str(Path(work)/"arms")])
            assert json.loads(check)==pins
    for name in ("agent.py","dist/agent.py"):
        assert subprocess.check_output(["git","show",pins["revision"]+":forks/fork_2/"+name],cwd=F)==freeze
        if "--working" in sys.argv:assert (F/name).read_bytes()==freeze
    report=read("build")
    assert report["ok"] and report["similarity_ok"] and report["compared"]>=48
    assert report["artifact_sha256"]==pins["trials"][KEY]["sha256"] and report["artifact_bytes"]==898918
    for key in ("security_faults","identity_findings","explanatory_text","team_identity"):assert not report[key]
    ledger=read("ledger")
    assert sha256((Z/"evidence.json.xz").read_bytes()).hexdigest()==ledger["evidence"]
    d=ledger["tasks"]
    sig=read("signals")
    b=read("boundaries")
    assert d.keys()==sig["tasks"].keys()==b["peer_pass"].keys() and len(d)==540
    assert Counter(t["verdict"] for t in d.values())==dict(correct_order=197,correct_decline=79,
        false_decline=196,item_or_quantity=66,approval_missing=1,not_cheapest=1)
    assert sum(Decimal(r["usd"]) for r in d.values())==Decimal("12.917355115")
    assert all(r["steps"]<=55 and len(r["contacts"])<=3 for r in d.values())
    declines=[t for t in d.values() if t["verdict"]=="false_decline"]
    assert Counter(r["stage"] for r in declines)==dict(authorized=122,ready=7,full=61,seen=6)
    assert sum(x["other_checks_pass"] for x in declines)==119
    assert sum("answer" not in x["events"] and x["hidden"] for x in declines)==35
    assert sum(x["calls"] for x in declines)==9491
    assert Counter(x for r in d.values() for x in r["errors"])==dict(absent=40,alternate_key=8,inclusion=12,different=7)
    assert sum(r["verdict"]=="approval_missing" and r["same_as_last"] and r["resets"]==[45] for r in d.values())==1
    a=b["approvals"]
    assert len(a)==138
    missed={k:s for k,s in a.items() if not s["recognized"]}
    assert len(missed)==73 and all(d[k]["verdict"]=="false_decline" for k in missed)
    assert Counter(t["grade"] for t in missed.values())==dict(correct_order=63,item_or_quantity=10)
    assert sum(s["grade"]=="correct_order" and not d[k]["resets"] for k,s in missed.items())==58
    assert all(len(set(s["checked"][k] for k in ("u40",KEY)))==1 for s in a.values() if s["checked"])
    assert Counter(t["grade"] for t in missed.values() if t["checked"].get("a"))==dict(correct_order=39,item_or_quantity=5)
    assert all(s["recognized"] for k,s in a.items() if d[k]["verdict"]=="correct_order")
    choices=b["choices"]
    assert len(choices)==180 and sum(v["accepted"] for v in choices.values())==138
    assert sum(v["unique"] and not v["accepted"] for v in choices.values())==13
    picked=[z for t in sig["tasks"].values() for f in t["facts"] for z in f["checks"] if z[4]]
    assert len(picked)==349 and sum(z[2] and not z[1] for z in picked)==29
    assert sum(not z[2] and z[1] for z in picked)==11
    assert sum(z[0] and not z[1] for z in sig["examples"].values())==5
    summary={}
    for file in ("additional","previous"):
        rec=read(file)
        for h,v in rec["records"].items():assert digest(v)==h
        for n,p in rec["panels"].items():
            arms=p["arms"]
            if file=="additional":
                assert len(p["edges"])==84 and all(not x["issues"] for x in p["edges"].values())
            for key,groups in arms.items():
                for r in groups.values():
                    if r.get("same"):continue
                    assert not any(r[k] for k in ("added","lost","protected","contacts"))
                    assert all(h in rec["records"] for pair in r["changed"].values() for h in pair)
            def stats(key):
                resolved=[arms["u40"][g] if v.get("same") else v for g,v in arms[key].items()]
                return [sum(r[m] for r in resolved) for m in ("cases","clean","orders","steps","models")]
            summary[n]=[stats("u40"),stats(KEY)]
    assert summary["additional"]==[[756,712,354,3538,921],[756,741,354,3521,924]]
    assert summary["adjacent"]==[[552,536,314,2446,0],[552,552,314,2438,0]]
    for n in ("consent","followup","entry"):
        report=read(n)
        arms=report["arms"]
        assert not any(arms[KEY][k] for k in ("lost","protected","added"))
        if n=="entry":
            assert len(report["inputs"])==48 and [arms[x]["clean"] for x in ("u40","c","rwdp",KEY)]==[28,34,28,34]
            continue
        for h,row in report["records"].items():assert digest(row)==h
        for arm in arms.values():assert all(h in report["records"] for h in arm["refs"].values())
        summary[n]=[len(arms["u40"]["refs"]),arms["u40"]["clean"],arms[KEY]["clean"]]
        if n=="consent":
            assert summary[n]==[236,172,180] and all(arms[k]["orders"]==32 for k in ("u40",KEY))
            assert [len(arms[k]["lost"]) for k in ("x","a","ra",KEY+"a")]==[64,40,24,24]
        else:
            assert summary[n]==[154,98,122] and len(arms["m"]["gained"])==2
            assert sum(k.startswith("mandate/third party/") for k in arms[KEY+"m"]["errors"])==4
    m=read("matrix")["arms"]
    assert m["u40"]["changes"]==m[KEY]["changes"] and m[KEY]["passed"]==3519
    for n,want in (("grants",344),("unseen",64)):
        r=read(n)["arms"]
        assert sum(v["clean"] for v in r[KEY]["groups"].values())==want
        for g,v in r[KEY]["groups"].items():assert v["digest"]==r["u40"]["groups"][g]["digest"]
    h=read("interaction")["arms"]
    assert all(r["panels"]==h["u40"]["panels"] for k,r in h.items() if k!="base")
    e=read("endpoints")["arms"]
    assert e[KEY]==e["u40"]
    r=read("reserve")["arms"]
    assert r[KEY]["signature"]==r["u40"]["signature"] and r[KEY]["cases"]==192
    assert read("preserve")["arms"][KEY]["groups"]==prior("preserve")["arms"]["rqev"]["groups"]
    new,old=read("paired"),prior("paired")
    assert new["prior"]["results"]==old["prior"]["results"]
    assert sum(r["identical"] for r in new["paired"].values())==792
    union=read("union")
    assert union["seeds"]==sorted(set(new["seeds"]+old["seeds"]))
    assert sum(r["equal"] for r in union["paired"].values())==1056
    for n,old in (("public-entry","entry"),("extra","extra")):
        current=read(n)["arms"]["combined"]
        before=prior(old)["arms"]["combined"]
        for k,r in current.items():
            if not isinstance(r,dict):continue
            assert not r["lost"] and not r["protected"] and not r["added"]
            assert r["clean"]>=before[k]["clean"] and set(before[k]["fixed"])<=set(r["fixed"])
    history=[]
    for n in ("grid","past"):
        for g,r in read(n)["results"].items():
            t=r["totals"]
            assert t[KEY]==t["control"]==prior(n)["results"][g]["totals"]["rqev"]
            history.append(t[KEY])
    assert [sum(t[k] for t in history) for k in ("complete","wins","changed")]==[362,252,0]
    return dict(paid=ledger["groups"]["all"],panels=summary,development=KEY,submission=False)


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(audit(),indent=1))
    if "--release" in sys.argv:raise SystemExit("Unsafe residual actions. Submission blocked.")
