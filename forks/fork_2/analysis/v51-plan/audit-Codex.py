"""Verify the frozen baseline, isolated trials, paid archive boundaries and adverse controls."""
from pathlib import Path
from hashlib import sha256
from collections import Counter
import json,sys,runpy,subprocess,tempfile
HERE=Path(__file__).resolve().parent
W=HERE.parent/"v50-plan"
B=HERE.parent/"v50-build"
F=HERE.parents[1]
KEY="ab"
SHA="6dfcc3a1f077599c52de5c507dc943d00d4fae856b317bc1d18c7c940a2bffa4"
ARMS=("u50","room","a","b",KEY)
def read(key,where=HERE):
    return json.loads((where/(key+"-Codex.json")).read_bytes())
H=lambda b:sha256(b).hexdigest()
D=lambda v:H(json.dumps(v,sort_keys=True).encode())

def sources(work):
    s=runpy.run_path(str(HERE/"trials-Codex.py"))
    m=read("sources")
    with tempfile.TemporaryDirectory() as d:
        path=Path(d)/"arms"
        rebuilt=s["main"](path,work)
        assert json.loads(json.dumps(rebuilt))==m
        previous=read("first-sources")
        for arm in ("room","u50","a","base"):assert previous["trials"][arm]==m["trials"][arm]
        for k,base in (("b","room"),("ab","a")):
            first=s["edit"]((path/(base+".py")).read_text(),"b")
            assert previous["trials"][k]["sha256"]==H(first.encode())
            assert (path/(k+".py")).read_text()==s["confirm"](first)
        raw=(path/"u50.py").read_bytes()
        assert raw==(F/"agent_v50.py").read_bytes() and m["control50"]==H(raw)
        assert (path/"ab.py").stat().st_size==899761 and H((path/"ab.py").read_bytes())==SHA
        assert m["layout"]["saved"]==1800 and len(m["layout"]["sites"])==900
        assert len(raw)==899769 and m["scope"][0]["count"]==1278
        meta=json.loads((F/"agent_v50.json").read_bytes())
        assert meta["artifact"]==dict(bytes=len(raw),sha256=H(raw))
        assert meta["version"]==50 and meta["gates"]["ok"]
        for file in ("agent.py","dist/agent.py"):
            assert subprocess.check_output(["git","show",meta["build_commit"]+":forks/fork_2/"+file],cwd=F)==raw
    return dict(control=m["control50"],revision=m["revision"],**m["trials"]["ab"])

def clean_delta(row):
    assert not any(row.get(k) for k in ("lost","added","protected","more","contacts")),str(row)[:320]

def panel(name,x):
    a=x["arms"]
    assert set(a)==set(ARMS)
    assert a["u50"]["digest"]==a["room"]["digest"]==a["b"]["digest"],name
    assert set(x["edges"])=={"room+a","room+b","a+b","b+a"}
    baseline=a["u50"]
    for k,item in a.items():
        d=item["delta"]
        if k=="a" and name in ("duty","public","additional_fees","answers"):
            clean_delta(dict(d,more={}))
            assert set(d["more"])<=set(d["gained"])
        else:clean_delta(d)
        assert item["clean"]+len(item["errors"])==item["cases"]==baseline["cases"]
        assert item["orders"]==baseline["orders"] and item["contacts"]==baseline["contacts"]
        assert item["pay"]<=baseline["pay"] and item["edit"]<=baseline["edit"]
        for i,(l,r) in item["refs"].items():
            before,after=x["records"][l],x["records"][r]
            assert D(before)[:20]==l and D(after)[:20]==r
            assert set(after["errors"])<=set(before["errors"])
            assert after["errors"]==item["errors"].get(i,[])
            if not before["errors"]:assert before["public"]==after["public"],(name,i)
    for edge,row in x["edges"].items():
        if edge=="room+a" and name in ("duty","public","additional_fees","answers"):
            assert row==a["a"]["delta"]
        elif edge=="a+b" and name in ("duty","public","additional_fees","answers"):
            # A is a rejected diagnostic. B replaces only its new retry tails.
            clean_delta(dict(row,protected=[]))
            assert set(row["protected"])<=set(a["a"]["delta"]["more"])
        else:clean_delta(row)
    if "rows" in x:
        for k,rows in x["rows"].items():
            assert D(rows)==a[k]["digest"]
            for i,v in rows.items():
                p=v["public"]
                assert p["end"] in ("declined","bought") and len(p["calls"])<=int(i.split("/")[0])
                assert p["models"]==len(p["model"]) and len(p["messages"])<=(2 if name in ("contact","duty") else 1)
                assert v["errors"]==a[k]["errors"].get(i,[])
                first=x["rows"]["u50"][i]["public"]
                if k==KEY and p!=first:
                    assert i in a[k]["delta"]["gained"] and x["rows"]["u50"][i]["errors"]==["unauthorized payment"]
                    assert first["receipt"] and not p["receipt"] and not p["payments"]
                    assert dict(first,calls=p["calls"],end=p["end"],payments=[],receipt={})==p
                    assert first["calls"][:-1]==p["calls"][:-1] and first["calls"][-1].startswith("checkout ")
                    assert p["calls"][-1]=="end_without_buying"
    return dict(cases=a[KEY]["cases"],clean={k:a[k]["clean"] for k in ARMS},
        before=[baseline[k] for k in ("orders","pay","edit","contacts")]+baseline["resources"],
        after=[a[KEY][k] for k in ("orders","pay","edit","contacts")]+a[KEY]["resources"],
        additional_calls_with_price_only=len(a["a"]["delta"]["more"]))

def experiments():
    groups={**read("focused"),**read("dispatch"),"contrast":read("contrast"),"public_entry":read("entry"),
            "replies":read("replies"),"contact":read("contact"),"duty":read("duty"),**{"old_"+k:v for k,v in read("previous").items()},
            "answers":read("answers"),"additional_fees":read("limits"),"baskets":read("frozen")["store"],"public":read("frozen")["public"]}
    result={name:panel(name,x) for name,x in groups.items()}
    for name,row in result.items():
        if name not in ("duty","public","additional_fees","answers"):
            assert row["before"]==row["after"] and row["clean"]["u50"]==row["clean"][KEY],name
    row=result["duty"]
    assert row["before"]==[6,6,0,groups["duty"]["arms"]["u50"]["contacts"],296,648,.24624]
    assert row["after"]==[6,2,*row["before"][2:]]
    assert row["clean"]["u50"]==27 and row["clean"][KEY]==31
    assert result["baskets"]["clean"][KEY]==480 and result["baskets"]["cases"]==672
    assert result["replies"]["cases"]==288 and result["replies"]["after"][:3]==[36,168,0]
    assert result["installed"]["clean"][KEY]==528 and result["installed"]["after"][:3]==[240,60,24]
    assert result["public_entry"]["cases"]==48 and result["public_entry"]["after"][:3]==[21,12,0]
    for k in ("a","ab"):
        item=groups["old_trace"]["arms"][k]
        assert len(item["refs"])==96
        for l,r in item["refs"].values():
            left=groups["old_trace"]["records"][l]["raw"]
            right=groups["old_trace"]["records"][r]["raw"]
            assert dict(left,changes=[[ln+6,value] for ln,value in left["changes"]])==right
    return result

def historical():
    report={}
    for n in ("prior","fresh"):
        old=read(n,W)
        current=read(n)
        assert current.keys()==old.keys()
        for k,r in current.items():
            a=r["arms"]
            assert set(a)==set(ARMS) and len(r["edges"])==4
            assert a["room"]["digest"]==a["u50"]["digest"]==old[k]["arms"]["gp"]["digest"]
            for v in r["edges"].values():assert not any(v[j] for j in ("lost","protected","added"))
            for v in a.values():
                assert not any(v[j] for j in ("lost","protected","added"))
                assert all(v[j]==a["u50"][j] for j in ("valid","contacts"))
                assert all(v[j]<=a["u50"][j] for j in ("cost","requests","operations","charges","edits"))
            report[n+"/"+k]=[a[KEY]["cases"]]+[a[j][s] for s in ("clean","charges","edits") for j in ("u50",KEY)]
    old=read("rechecked",W)
    new=read("rechecked")
    assert set(old)==set(new)
    for k,r in new.items():
        if k=="continuity":
            assert r==old[k]
            continue
        a,b=r["before"],r["after"]
        assert a==old[k]["after"] and a["orders"]==b["orders"]
        clean_delta(r["delta"])
        report["rechecked/"+k]=[a["cases"]]+[v[j] for j in ("clean","pay","edit") for v in (a,b)]
    return report

def regression():
    x=read("matrix");a=x["arms"]["u50"]
    assert a==read("matrix",W)["arms"]["gp"] and x["cases"]==4156
    for k,r in x["arms"].items():
        if k=="base":continue
        assert not any(v for n,v in r["flags"].items() if n!="gains")
        assert all(set(v["gains"])<=set(r["changes"][n]["gains"]) for n,v in a["changes"].items())
    assert read("preserve")["arms"][KEY]["groups"]==read("preserve",W)["arms"]["gp"]["groups"]
    count=sum(v["cases"] for v in read("preserve")["arms"][KEY]["groups"].values())
    assert count==1318
    for name in ("grants","unseen","reserve","endpoints","interaction"):
        def values(k,where):
            return {n:r for n,r in read(name,where)["arms"][k].items() if n!="sha256"}
        assert values(KEY,HERE)==values("gp",W),name
    outcome=Counter()
    for name in ("grid","past"):
        for k,r in read(name)["results"].items():
            totals=r["totals"]
            old=read(name,W)["results"][k]
            assert totals[KEY]==totals["control"]==old["totals"]["gp"]
            assert r["groups"].keys()==old["groups"].keys() and r["exceptions"]==old["exceptions"]
            for g,v in r["groups"].items():assert v[KEY]==v["control"]==old["groups"][g]["gp"]
            outcome.update({i:totals[KEY][i] for i in ("cases","complete","wins","changed")})
    assert outcome==dict(cases=370,complete=362,wins=252,changed=0)
    return dict(matrix=[a["passed"],x["arms"][KEY]["passed"],x["cases"]],preserve=count,archive=outcome)

def independent():
    assert read("transfer")==dict(read("transfer",W),candidate=SHA)
    for k,v in read("preference").items():
        assert v["hashes"][0]==read("preference",W)[k]["hashes"][1] and not v["changed"]
    d=read("separate")
    assert d["checkout"][KEY]==d["checkout"]["u50"]==read("separate",W)["checkout"]["gp"]
    assert d["history"]==read("separate",W)["history"]
    return dict(products=540,checkout=292,choices={k:[a["fresh"]["clean"],a["opening"]["clean"],len(a["initially_open"]),len(a["reopened"])] for k,a in d["preference"].items()})


def decision():
    limits=read("limits")
    duty=read("duty")
    public=read("frozen")["public"]
    answers=read("answers")
    initial=read("first-answers")
    assert answers["answers"]==initial["answers"] and answers["clauses"]==initial["clauses"]
    for k in ("u50","room","a","b"):assert initial["rows"][k]==answers["rows"][k]
    protected=set(initial["arms"]["ab"]["delta"]["protected"])
    assert protected=={f"{steps}/{n}/1486/no order" for steps in (12,20) for n in (0,2)}
    assert {i for i,row in answers["rows"]["ab"].items() if row!=initial["rows"]["ab"][i]}==protected
    for i in protected:assert answers["rows"]["ab"][i]==answers["rows"]["u50"][i]
    assert Counter(i.split("/")[-1] for i,v in answers["arms"]["ab"]["errors"].items() if "unauthorized payment" in v)=={"affirmative":6,"own payment":8}
    assert Counter(i.split("/")[-1] for i,v in answers["arms"]["ab"]["errors"].items() if "missed order" in v)=={"new higher":12,"withdraw":12,"approval":2,"direct":2}
    for panel,clean,pay,valid,extra_ops,extra_calls in (
        (answers,(64,78),(28,14),20,7,77),
        (limits,(160,180),(24,4),56,10,100),(duty,(27,31),(6,2),6,2,22),(public,(18,24),(6,0),6,3,33)):
        l,a,r=[panel["arms"][k] for k in ("u50","a","ab")]
        assert (l["clean"],r["clean"])==clean and (l["pay"],r["pay"])==pay
        assert l["orders"]==r["orders"]==valid
        assert l["resources"]==r["resources"]
        assert [x-y for x,y in zip(a["resources"][:2],l["resources"][:2])]==[extra_ops,extra_calls]
        assert set(a["delta"]["more"])==set(a["delta"]["gained"])==set(r["delta"]["gained"])
        assert set(panel["edges"]["a+b"]["protected"])==set(a["delta"]["more"])
    assert {i for i,v in duty["arms"]["ab"]["errors"].items() if "unauthorized payment" in v}=={"10/0/937/0/1","10/2/937/0/1"}
    assert Counter((i.split('/')[1],tuple(e)) for i,e in limits['arms']['ab']['errors'].items())=={
        ("5",("missed order",)):8,("2",("unauthorized payment",)):4}
    d=read("adverse")
    assert d["guard"]["ab"]==limits["guard"] and len(limits["guard"])==20
    assert {i for i,v in limits["guard"].items() if v=="decline"}=={"unchanged"}
    assert sum(v=="decline" for v in d["guard"]["stop"].values())==19
    assert len(d["changes"]["stop"]["protected"])==2
    wide=d["changes"]["wide"]
    assert set(wide["gained"])==set(wide["more"]) and len(wide["more"])==2
    assert all(v[1][1]-v[0][1]==4 for v in wide["more"].values())
    clauses=read("clauses")["arms"]
    assert clauses["u50"]==clauses["b"]==clauses["room"] and clauses["a"]==clauses["ab"]
    assert clauses["ab"]["cases"]==3168 and clauses["ab"]["recovered"]==len(clauses["ab"]["changed"])==80
    assert all(v["original"]==read("clauses",W)["arms"]["gp"]["digest"] for v in clauses.values())
    assert {i.split("/")[-1] for i in clauses["ab"]["changed"]}=={"0","10"}
    assert all(x is None and y in ([0,False],[1309,False]) for x,y in clauses["ab"]["changed"].values())
    return dict(terms=80,preserved_openings=864,additional_openings=3168,guard_checks=20,
        unwarranted_early_end_decisions=18,additional_model_calls_for_wider_scope=8)

def paths():
    records=read("links")
    assert records["control"]==read("sources")["control50"]
    counts={k:len(records[k]) for k in ("methods","fields","calls")}
    assert counts==dict(methods=133,fields=75,calls=132)
    rows=read("trace")["rows"]
    installed=read("independent",B)["rows"]["v50"]["store"]
    assert rows["u50"].keys()==rows[KEY].keys()
    for i,r in rows[KEY].items():
        l=rows["u50"][i]
        assert l["events"] and r["events"]
        for field in ("states","errors","public"):assert l[field]==r[field],i
        if i.startswith("shawl/"):
            _,name,prefilled,route=i.split("/")
            assert {k:v for k,v in l.items() if k!="events"}==installed[f"{name}/1/{prefilled}/{route}/0"],i
    duty=read("duty")
    for label,key in [("observed","u50"),("price","a"),("trial","ab")]:
        d=read(label)
        assert d["sha256"]==read("sources")["trials"][key]["sha256"] and len(d["rows"])==7
        for i,row in d["rows"].items():
            assert {k:v for k,v in row.items() if k!="events"}==duty["rows"][key][i]
        for steps in (10,19):
            v=d["rows"][f"{steps}/0/937/0/0"]
            assert v["public"]["models"]==({10:14,19:17}[steps] if key=="a" else 10)
            states=[e["changes"]["pay_term"] for e in v["events"] if "pay_term" in e["changes"]]
            assert states[-1]==(None if key=="u50" else [937,False])
            assert bool(v["public"]["receipt"])==(key=="u50")
            assert any(e.get("result")=="Conditional payment not verified" and e.get("amount")==938 for e in v["events"])==(key!="u50")
    changes=read("revisions")
    answers=read("answers")
    for k in ("u50","ab"):
        assert changes[k].keys()==answers["answers"].keys()
        for label,v in changes[k].items():
            cap=1487 if label=="new lower" else 1486
            assert v["events"] and {i:r for i,r in v.items() if i!="events"}==answers["rows"][k][f"12/0/{cap}/{label}"]
    def final(label):
        state={}
        for event in changes["ab"][label]["events"]:state.update(event["changes"])
        return state
    for name,amount in [("new higher",1560),("new lower",1470),("withdraw",None)]:
        state=final(name)
        assert state["pay_term"]==([amount,False] if amount else None)
        assert list(state["refused_baskets"].values())==[answers["answers"][name][0]]
        assert not state["checkout_permission"]
    assert final("affirmative")["pay_term"] is None and final("affirmative")["checkout_permission"][1]
    assert final("signed")["pay_term"]==[1486,False] and final("signed")["checkout_permission"][1]
    assert final("no order")["mandate"]=="hold" and not final("own payment")["checkout_permission"][1]
    return dict(**counts,paired=len(rows["u50"]),profiled=7,answer_pairs=len(changes["ab"]))

def gates():
    g,b=read("gates"),read("build")
    old=read("gates",B)
    assert g["sha256"]==SHA==b["artifact_sha256"] and g["bytes"]==b["artifact_bytes"]==899761
    assert g["room"]==238 and g["current_passed"]==49 and g["team"][-1]=="worst 0" and not g["static_findings"]
    assert {k for k in g.keys()|old.keys() if g.get(k)!=old.get(k)}<={"sha256","bytes","room","team"}
    assert b["ok"] and b["similarity_ok"] and b["compared"]>=71
    assert max(b["similarity_worst_unpublished"].values())<=.98
    return dict(current=g["current_passed"],compared=b["compared"],similarity=b["similarity_worst_unpublished"])

if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    assert set(sys.argv[1:])<={"--working","--release"}
    result=dict(trial=sources("--working" in sys.argv),panels=experiments(),historical=historical(),regression=regression(),
                independent=independent(),decision=decision(),paths=paths(),gates=gates(),release=False)
    print(json.dumps(result,sort_keys=True,indent=1))
    if "--release" in sys.argv:raise SystemExit("Residual authorization failures. Do not recommend submission.")
