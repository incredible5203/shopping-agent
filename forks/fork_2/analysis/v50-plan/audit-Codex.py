"""Verify the frozen baseline, development decision, rejected trials and release hold."""
from pathlib import Path
from hashlib import sha256
from collections import Counter
import json,sys,runpy,subprocess
HERE=Path(__file__).resolve().parent
W=HERE.parent/"v49-plan"
B=HERE.parent/"v49-build"
F=HERE.parents[1]
KEY="gp"
SHA="3224a3ab54c54c08ac553bf996f69de682c92d09e103add62d51725c3d36167c"
ARMS=("u49","room","g","p",KEY)
def read(key,where=HERE):
    return json.loads((where/(key+"-Codex.json")).read_bytes())
H=lambda b:sha256(b).hexdigest()
D=lambda v:H(json.dumps(v,sort_keys=True).encode())

def sources(work):
    trial=runpy.run_path(str(HERE/"trials-Codex.py"))
    m=read("sources")
    raw=(F/"agent_v49.py").read_bytes()
    assert H(raw)==trial["PIN"]==m["control49"]==read("links")["control"]
    assert m["revision"]==trial["REV"] and m["selected"]==KEY
    for name in ("agent.py","dist/agent.py","agent_v49.py"):
        assert subprocess.check_output(["git","show",m["revision"]+":forks/fork_2/"+name],cwd=F)==raw
        if work:assert (F/name).read_bytes()==raw
    room,record=trial["layout"](raw.decode())
    assert record["saved"]==512 and json.loads(json.dumps(record))==m["layout"]
    for manifest in (read("wide-study"),read("wide-sources"),read("mid-sources"),read("held-sources"),m):
        key=manifest["selected"]
        assert manifest["layout"]==m["layout"] and manifest["revision"]==m["revision"]
        built=dict(base=trial["B"]["control"](),u49=raw.decode(),room=room)
        for k,r in manifest["trials"].items():
            if k not in built:
                if all(c in key for c in k):
                    built[k]=trial["edit"](built[k[:-1] or "room"],k[-1])
                else:built[k]=trial["edit"](built["room" if k=="drop" else key],k)
            data=built[k].encode()
            assert r==dict(bytes=len(data),sha256=H(data),room=899999-len(data)) and len(data)<900000
    assert H(built[KEY].encode())==SHA
    a,b,c=[trial["shape"](built[k]) for k in ("u49","room",KEY)]
    assert [a,b,c]==m["scope"] and a==b and a["count"]==1278
    assert dict(a,methods=c["methods"])==c
    assert [k for k,h in a["methods"].items() if c["methods"][k]!=h]==["Request.read_budget"]
    return m["trials"][KEY]

def clean_delta(row):
    assert not any(row.get(k) for k in ("lost","added","protected","more","contacts")),str(row)[:320]

def panel(name,x):
    a=x["arms"]
    assert set(a)==set(ARMS)
    assert a["u49"]["digest"]==a["room"]["digest"]
    assert set(x["edges"])=={"room+g","room+p","g+p","p+g"}
    base={}
    changed={}
    for k,item in a.items():
        clean_delta(item["delta"])
        assert item["clean"]+len(item["errors"])==item["cases"]==a["u49"]["cases"]
        assert item["orders"]==a["u49"]["orders"]
        assert item["contacts"]==a["u49"]["contacts"]
        assert all(v<=b for v,b in zip(item["resources"],a["u49"]["resources"],strict=True))
        changed[k]={}
        for i,(l,r) in item["refs"].items():
            before,after=x["records"][l],x["records"][r]
            assert D(before)[:20]==l and D(after)[:20]==r
            assert base.setdefault(i,before)==before
            changed[k][i]=after
    for edge,row in x["edges"].items():
        clean_delta(row)
        k,part=edge.split("+")
        child=part if k=="room" else KEY
        gains=set()
        for i,v in base.items():
            l,r=changed[k].get(i,v),changed[child].get(i,v)
            assert set(r["errors"])<=set(l["errors"]),(name,i,edge)
            assert r["errors"]==a[child]["errors"].get(i,[])
            if not l["errors"]:assert l["public"]==r["public"]
            elif not r["errors"]:gains.add(i)
            p,q=l["public"],r["public"]
            assert p.get("messages")==q.get("messages") and len(q["calls"])<=len(p["calls"])
            assert q.get("models",0)<=p.get("models",0) and q.get("cost",0)<=p.get("cost",0)
            if "attempts" in q:
                assert bool(q["receipt"])==bool(q["paid"])==bool(q["attempts"])
                assert q["steps"]==len(q["calls"]) and not q["models"] and not q["cost"]
        assert gains==set(row["gained"])
    if "rows" in x:
        for k,rows in x["rows"].items():
            assert D(rows)==a[k]["digest"]
            for i,v in rows.items():
                p=v["public"]
                assert p["end"] in ("declined","bought") and len(p["calls"])<=int(i.split("/")[0])
                assert p["models"]==len(p["model"]) and len(p["messages"])<=(2 if name in ("contact","duty") else 1)
                assert v["errors"]==a[k]["errors"].get(i,[])
    return dict(cases=a[KEY]["cases"],clean={k:a[k]["clean"] for k in ARMS},
        before=[a["u49"][k] for k in ("orders","pay","edit","contacts")]+a["u49"]["resources"],
        after=[a[KEY][k] for k in ("orders","pay","edit","contacts")]+a[KEY]["resources"])

def experiments():
    groups={**read("focused"),**read("dispatch"),"contrast":read("contrast"),"public_entry":read("entry"),
            "replies":read("replies"),"contact":read("contact"),"duty":read("duty"),**{"old_"+k:v for k,v in read("previous").items()}}
    result={name:panel(name,x) for name,x in groups.items()}
    for name in ("independent","new","delay","entry","additional","opening","challenge","limits","amounts"):
        v=groups[name]["arms"]["u49"]
        if name=="amounts":prior=read(name,W)["arms"]["cyp-current"]["stats"]
        elif name in ("challenge","limits"):prior=read(name,W)["arms"]["cyp"]
        else:prior=read("dispatch",W)[name]["arms"]["cyp"]
        assert v["digest"]==prior["digest"]
    for name in read("previous"):
        assert groups["old_"+name]["arms"]["u49"]["digest"]==read("previous",W)[name]["arms"]["cyp"]["digest"]
    assert result["installed"]["before"][:3]==[240,84,24]
    traces=read("trace")["rows"]
    assert traces["u49"].keys()==traces[KEY].keys()
    for i,r in traces[KEY].items():
        l=traces["u49"][i]
        assert set(r["errors"])<=set(l["errors"])
        if not l["errors"]:assert l["public"]==r["public"]
    clauses=read("clauses")["arms"]
    assert all(v["cases"]==864 for v in clauses.values())
    assert [len(clauses[k]["changed"]) for k in ARMS]==[0,0,16,8,40]
    assert clauses["u49"]["digest"]==clauses["room"]["digest"]
    assert all(not int(i.split("/")[-1]) for i in clauses[KEY]["changed"])
    for k in ("contact","duty"):
        assert result[k]["cases"]==48
        assert result[k]["before"]==result[k]["after"]
    assert result["duty"]["after"][:3]==[6,6,0]
    assert result["contact"]["clean"][KEY]==0
    trace_group=groups["old_trace"]
    for k in ("g","p",KEY):
        assert len(trace_group["arms"][k]["refs"])==96
        for l,r in trace_group["arms"][k]["refs"].values():
            left=trace_group["records"][l]["raw"]
            right=trace_group["records"][r]["raw"]
            assert dict(left,changes=[[ln+len(k),value] for ln,value in left["changes"]])==right
    for name,before,after,parts in (
       ("installed",504,528,{"approval and limit":24}),
       ("limits",240,272,{"separate ceiling":16,"actual price and preparation":16}),
       ("extra_limits",612,660,{"mixed":24,"known approval":24})):
        row=result[name]
        assert [row["clean"][k] for k in ("u49",KEY)]==[before,after]
        assert row["before"][1]-row["after"][1]==after-before
        assert Counter(i.split("/")[0] for i in groups[name]["arms"][KEY]["delta"]["gained"])==parts
    assert result["replies"]["cases"]==288 and result["replies"]["after"][:3]==[36,168,0]
    assert result["public_entry"]["cases"]==48 and result["public_entry"]["after"][:3]==[21,12,0]
    routes=read("route")
    assert len(routes)==32
    panels={p:read(p)["rows"] for p in ("wide-entry","mid-entry","entry","mid-replies","replies")}
    for key,v in routes.items():
        arm,i=key.split("/",1)
        panel_name={"ns":"wide-entry","bs":"mid-entry"}.get(arm,"entry") if i.endswith("/prepare") else ("mid-replies" if arm=="bs" else "replies")
        assert v["public"]==panels[panel_name][arm][i]["public"]
    held=read("held-route")
    assert len(held)==32
    for name in ("choice","approval","defer","self"):
        i="/11/"+name+"/0-0-2"
        assert held["dh"+i]["public"]==routes[KEY+i]["public"]==routes["u49"+i]["public"]
        assert routes[KEY+i]["public"]==read("held-replies")["rows"]["dh"][i[1:]]["public"]
    for k in ("choice","defer","approval","self"):
        i="/11/"+k+"/0-0-2"
        p=[v for v in routes[KEY+i]["events"] if v["event"]=="return" and v["function"]=="read_request"][0]["state"]
        assert p["mandate"]=="hold" and p["pay_term"] is None
    def states(key,method):
        return [v for v in held[key]["events"] if v["function"]==method and v["event"]=="return"]
    for name in ("approval","defer","choice"):
        row="dh/11/"+name+"/0-0-2"
        before=states(row,"read_request")[0]["state"]
        after=states(row,"note_reply")[-1]["state"]
        assert (before["mandate"],before["pay_term"])==("hold",[1248,False])
        assert (after["mandate"],after["pay_term"])==(("hold",[1248,False]) if name=="choice" else ("",None))
        assert bool(held[row]["public"]["payments"])==(name!="choice")
    assert [v["model_calls"] for v in states("ns/11/prepare","purchase_hold") if v["result"]=="Conditional payment not verified"]==[13,14,14,14]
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
            assert a["room"]["digest"]==a["u49"]["digest"]==old[k]["arms"]["cyp"]["digest"]
            for v in r["edges"].values():assert not any(v[j] for j in ("lost","protected","added"))
            for v in a.values():
                assert not any(v[j] for j in ("lost","protected","added"))
                assert all(v[j]==a["u49"][j] for j in ("valid","contacts"))
                assert all(v[j]<=a["u49"][j] for j in ("cost","requests","operations","charges","edits"))
            report[n+"/"+k]=[a[KEY]["cases"]]+[a[j][s] for s in ("clean","charges","edits") for j in ("u49",KEY)]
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
    x=read("matrix");a=x["arms"]["u49"]
    assert a==read("matrix",W)["arms"]["cyp"] and x["cases"]==4156
    for k,r in x["arms"].items():
        if k=="base":continue
        assert not any(v for n,v in r["flags"].items() if n!="gains")
        assert all(set(v["gains"])<=set(r["changes"][n]["gains"]) for n,v in a["changes"].items())
    assert read("preserve")["arms"][KEY]["groups"]==read("preserve",W)["arms"]["cyp"]["groups"]
    count=sum(v["cases"] for v in read("preserve")["arms"][KEY]["groups"].values())
    assert count==1318
    for name in ("grants","unseen","reserve","endpoints","interaction"):
        def values(k,where):
            return {n:r for n,r in read(name,where)["arms"][k].items() if n!="sha256"}
        assert values(KEY,HERE)==values("cyp",W),name
    outcome=Counter()
    for name in ("grid","past"):
        for k,r in read(name)["results"].items():
            totals=r["totals"]
            old=read(name,W)["results"][k]
            assert totals[KEY]==totals["control"]==old["totals"]["cyp"]
            assert r["groups"].keys()==old["groups"].keys() and r["exceptions"]==old["exceptions"]
            for g,v in r["groups"].items():assert v[KEY]==v["control"]==old["groups"][g]["cyp"]
            outcome.update({i:totals[KEY][i] for i in ("cases","complete","wins","changed")})
    assert outcome==dict(cases=370,complete=362,wins=252,changed=0)
    return dict(matrix=[a["passed"],x["arms"][KEY]["passed"],x["cases"]],preserve=count,archive=outcome)

def independent():
    assert read("transfer")==dict(read("transfer",W),candidate=SHA)
    for k,v in read("preference").items():
        assert v["hashes"][0]==read("preference",W)[k]["hashes"][1] and not v["changed"]
    d=read("separate")
    assert d["checkout"][KEY]==d["checkout"]["u49"]==read("separate",W)["checkout"]["cyp"]
    assert d["history"]==read("separate",W)["history"]
    return dict(products=540,checkout=292,choices={k:[a["fresh"]["clean"],a["opening"]["clean"],len(a["initially_open"]),len(a["reopened"])] for k,a in d["preference"].items()})

def rejects():
    old=read("wide-entry")
    a,b=old["arms"]["u49"],old["arms"]["ns"]
    assert len(b["delta"]["more"])==12 and b["resources"][1]-a["resources"][1]==12
    assert a["clean"]==36 and b["clean"]==48
    for i in b["delta"]["more"]:
        left,right=[old["rows"][k][i]["public"] for k in ("u49","ns")]
        assert left["model"]+["refuse"]==right["model"] and left["end"]=="bought" and right["end"]=="declined"
        assert left["cart"]==right["cart"] and left["messages"]==right["messages"]
    alt=read("wide-alternatives")
    assert len(alt["arms"]["drop"]["delta"]["lost"])==32
    assert len(alt["interventions"]["reset"]["lost"])==16
    assert len(alt["interventions"]["standalone"]["lost"])==8
    assert len(alt["interventions"]["sticky"]["added"])==24
    assert len(read("wide-pilot")["amounts"]["arms"]["reset"]["delta"]["added"])==32
    assert read("wide-matrix")["arms"]["ns"]["passed"]==3531
    mid=read("mid-replies")
    a,b=mid["arms"]["u49"],mid["arms"]["bs"]
    assert a["cases"]==96 and (a["pay"],b["pay"])==(84,36)
    assert len(b["delta"]["more"])==48 and b["resources"][1]-a["resources"][1]==48
    for i in b["delta"]["more"]:
        left,right=[mid["rows"][k][i]["public"] for k in ("u49","bs")]
        assert left["model"]+["refuse"]==right["model"] and left["end"]=="bought" and right["end"]=="declined"
        assert left["cart"]==right["cart"] and left["messages"]==right["messages"]
    assert read("mid-entry")["arms"]["bs"]["digest"]==read("entry")["arms"]["u49"]["digest"]
    assert read("mid-matrix")["arms"]["bs"]["passed"]==3531
    assert read("mid-focused")["installed"]["arms"]["bs"]["clean"]==528
    assert read("mid-contrast")["arms"]["bs"]["clean"]==296
    assert len(set(read("wide-pilot")["extra_limits"]["arms"]["flat"]["errors"])-set(read("wide-pilot")["extra_limits"]["arms"]["ns"]["errors"]))==24
    duty=read("held-duty")
    left=duty["arms"]["u49"]
    right=duty["arms"]["dh"]
    assert len(right["delta"]["more"])==6 and (left["pay"],right["pay"])==(6,0)
    assert (left["clean"],right["clean"])==(27,33)
    assert left["resources"]==[296,648,.24624] and right["resources"]==[298,678,.25764]
    assert set(right["delta"]["more"])==set(right["delta"]["gained"])
    for name in ("contact","duty","entry","replies"):
        a=read(name)["arms"]
        assert read("held-"+name)["arms"]["u49"]["digest"]==a["u49"]["digest"]
        assert a[KEY]["digest"]==a["u49"]["digest"]
    assert read("held-focused")["installed"]["arms"]["dh"]["clean"]==528
    return dict(extra_model_requests=[12,48,30],price_panel=read("wide-focused")["limits"]["arms"]["ns"]["clean"])

def gates():
    g,b=read("gates"),read("build")
    old=read("gates",B)
    assert g["sha256"]==SHA==b["artifact_sha256"] and g["bytes"]==b["artifact_bytes"]==899769
    assert g["current_passed"]==49 and g["team"][-1]=="worst 0" and not g["static_findings"]
    assert {k for k in g.keys()|old.keys() if g.get(k)!=old.get(k)}=={"sha256","bytes","room","team"}
    assert b["ok"] and b["similarity_ok"] and b["compared"]>=69
    assert max(b["similarity_worst_unpublished"].values())<=.98
    return dict(current=g["current_passed"],compared=b["compared"],similarity=b["similarity_worst_unpublished"])

if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    assert set(sys.argv[1:])<={"--working","--release"}
    result=dict(trial=sources("--working" in sys.argv),panels=experiments(),historical=historical(),regression=regression(),
                independent=independent(),rejects=rejects(),gates=gates(),release=False)
    print(json.dumps(result,sort_keys=True,indent=1))
    if "--release" in sys.argv:raise SystemExit("Residual authorization failures. Do not recommend submission.")
