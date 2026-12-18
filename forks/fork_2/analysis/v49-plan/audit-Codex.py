"""Audit the measured development decision separately from the release decision."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
from itertools import combinations
import json,sys,runpy

HERE=Path(__file__).resolve().parent
P=HERE.parent/"v48-plan"
Q=HERE.parent/"v47-plan"
KEY="cyp"
SHA="97f23527da74332b0e51100edf87129f914c0bfe8fab08ca07ebced640f40dfc"
H=lambda x:sha256(x).hexdigest()
D=lambda x:H(json.dumps(x,sort_keys=True).encode())
ARMS=["u48","room"]+["".join(v) for n in range(1,len(KEY)+1) for v in combinations(KEY,n)]
def read(n,where=HERE):
    f=where/(n+"-Codex.json")
    return json.loads(f.read_bytes())

def verify_sources():
    t=runpy.run_path(str(HERE/"trials-Codex.py"))
    v=read("sources")
    raw=(HERE.parents[1]/"agent_v48.py").read_bytes()
    assert H(raw)==v["control48"]==t["PIN"]==read("links")["control"]
    assert t["REV"]==v["revision"]
    if "--working" in sys.argv:
        for path in ("agent.py","dist/agent.py"):assert (HERE.parents[1]/path).read_bytes()==raw
    lines=raw.decode().splitlines(keepends=True)
    layout=v["layout"]
    assert len(set(n for n,c in layout["sites"]))==816
    for n,c in layout["sites"]:
        line=lines[n-1]
        assert line[c-1:c+2]==" = "
        lines[n-1]=line[:c-1]+"="+line[c+2:]
    room="".join(lines)
    assert layout["after"]==H(room.encode()) and len(room.encode())==897720
    assert v["selected"]==KEY and list(v["trials"])==["base",*ARMS]
    for n in ("study","expanded","sources"):
        data=read(n)
        assert data["layout"]==layout
        built=dict(u48=raw.decode(),room=room,base=t["B"]["control"]())
        for k,r in data["trials"].items():
            if k not in built:
                if all(x in data["selected"] for x in k):
                    built[k]=t["edit"](built[k[:-1] or "room"],k[-1])
                else:built[k]=t["edit"](room,k)
            b=built[k].encode()
            assert len(b)<900000 and r==dict(bytes=len(b),sha256=H(b),room=899999-len(b))
    assert H(built[KEY].encode())==SHA and len(built[KEY].encode())==899857
    a,b,c=v["scope"]
    assert a==b and a["count"]==1278 and dict(a,methods=c["methods"])==c
    assert {k for k in a["methods"] if a["methods"][k]!=c["methods"][k]}=={"Request.request_scope","Interview.note_reply"}
    return v["trials"][KEY]

def check_delta(r):
    assert not any(r.get(k) for k in ("lost","added","protected","more","contacts")),str(r)[:300]

def measured(r):
    p=r["public"]
    return len(p["calls"]),p.get("models",len(p.get("model",[]))),p.get("cost",0),p.get("contacts",p.get("messages",[]))

def panel(name,x):
    a=x["arms"]
    assert a["u48"]["digest"]==a["room"]["digest"]
    assert set(ARMS)<=a.keys()
    base={}
    replacements={}
    for k in ARMS:
        b=a[k]
        assert b["cases"]==a["u48"]["cases"] and b["cases"]-len(b["errors"])==b["clean"]
        check_delta(b["delta"])
        assert b["orders"]==a["u48"]["orders"]
        replacements[k]={}
        for i,(before,after) in b["refs"].items():
            u,v=(x["records"][h] for h in (before,after))
            assert D(u)[:20]==before and D(v)[:20]==after
            assert base.setdefault(i,u)==u
            replacements[k][i]=v
    assert len(x["edges"])==12
    for edge,r in x["edges"].items():
        check_delta(r)
        parent,part=edge.split("+")
        child="".join(c for c in KEY if c==part or parent!="room" and c in parent)
        wins=set()
        for i,row in base.items():
            left=replacements[parent].get(i,row)
            right=replacements[child].get(i,row)
            assert set(right["errors"])<=set(left["errors"]),(name,i,edge)
            assert right["errors"]==a[child]["errors"].get(i,[])
            if not left["errors"]:assert left["public"]==right["public"]
            elif not right["errors"]:wins.add(i)
            first,last=measured(left),measured(right)
            assert first[3]==last[3] and all(h<=g for g,h in zip(first[:3],last[:3]))
            p=right["public"]
            if "attempts" in p:
                assert bool(p["receipt"])==bool(p["paid"])==bool(p["attempts"])
                assert p["steps"]==len(p["calls"]) and not p["models"] and not p["cost"]
            if "end" in p:assert p["end"] in ("bought","declined") and len(p["calls"])<=int(i.split("/")[0])
        assert wins==set(r["gained"]),(name,edge)
    return dict(cases=a[KEY]["cases"],clean={k:a[k]["clean"] for k in ARMS},
        before=[a["u48"][k] for k in ("orders","pay","edit","contacts")]+a["u48"]["resources"],
        after=[a[KEY][k] for k in ("orders","pay","edit","contacts")]+a[KEY]["resources"])

def experiments():
    x={**read("dispatch"),"challenge":read("challenge"),"limits":read("limits"),**{"old_"+k:v for k,v in read("previous").items()}}
    result={k:panel(k,v) for k,v in x.items()}
    for k,(n,s,t) in dict(independent=(924,804,900),new=(1104,660,1044),challenge=(552,328,488),
          entry=(33,27,33),additional=(24,15,24),delay=(96,64,96),opening=(14,8,9),limits=(368,184,240)).items():
        y=result[k]
        assert (y["cases"],y["clean"]["u48"],y["clean"][KEY])==(n,s,t)
    assert result["independent"]["after"][:4]==[480,0,0,1572]
    assert result["challenge"]["after"][:3]==[224,32,0] and result["new"]["after"][:3]==[504,24,12]
    for name,expected in {
        "independent":{"restart":24},
        "new":{"print permission":24,"replace":24,"unrelated after cancellation":12},
        "challenge":{"new order":16,"equal restart":16,"price interaction":16,"first mirrored":16}
    }.items():
        assert Counter(i.split("/")[0] for i in x[name]["arms"][KEY]["errors"])==expected
    for k,v in read("previous").items():assert v["arms"]["u48"]["digest"]==read("subsets",P)[k]["arms"]["btvf"]["digest"]
    assert result["limits"]["after"][:3]==[128,112,0]
    opposite=x["limits"]["arms"]["cyp-neutral"]
    assert opposite["clean"]==336 and opposite["pay"]==16 and opposite["orders"]==128
    assert Counter(i.split("/")[0] for i in opposite["errors"])=={"renewal exact":16,"separate ceiling":16}
    check_delta(x["limits"]["neutral_vs_selected"])
    assert len(x["limits"]["neutral_vs_selected"]["gained"])==96
    traced=read("trace")["rows"]
    assert set(traced)=={"u48",KEY} and len(traced["u48"])==99
    for k,rows in traced.items():
        cancel=rows["unrelated after cancellation/0/direct"]["public"]
        allowed=rows["generic yes/0/direct"]["public"]
        assert cancel["status"]==allowed["status"]=="declined"
        assert not cancel["paid"] and not allowed["paid"]
        assert cancel["writes"]==["p-e826d1=1"] and not allowed["writes"]
        assert rows["first mirrored/0/direct"]["public"]["paid"]==548
        assert not rows["first plain/0/direct"]["public"]["paid"]
        assert rows["prepare first/0/direct"]["public"]["paid"]==415
        assert not rows["bare/0/direct"]["public"]["paid"]
        assert rows["separate ceiling/0/direct"]["public"]["paid"]==911
        assert not rows["known approval and limit/0/direct"]["public"]["paid"]
        assert rows["actual approval/0/direct"]["public"]["paid"]==911
        assert len(rows)==len(traced["u48"])
        for i,r in rows.items():
            old=traced["u48"][i]
            assert set(r["errors"])<=set(old["errors"])
            if not old["errors"]:assert old["public"]==r["public"]
    return result

def historical():
    report={}
    for name in ("prior","fresh"):
        old=read(name,P)
        groups=read(name)
        assert groups.keys()==old.keys()
        for g,v in groups.items():
            a=v["arms"]
            assert set(a)==set(ARMS) and len(v["edges"])==12
            assert a["room"]["digest"]==a["u48"]["digest"]==old[g]["arms"]["btvf"]["digest"]
            for edge,out in v["edges"].items():
                assert not any(out[k] for k in ("protected","lost","added")),(name,g,edge)
            for k,b in a.items():
                assert not (b["lost"] or b["added"] or b["protected"])
                assert b["contacts"]==a["u48"]["contacts"] and b["valid"]==a["u48"]["valid"]
                assert all(b[t]<=a["u48"][t] for t in ("requests","cost","operations","charges","edits"))
            report[name+"/"+g]=[a[KEY]["cases"]]+[a[k][s] for s in ("clean","charges","edits") for k in ("u48",KEY)]
    old=read("rechecked",P)
    for k,v in read("rechecked").items():
        if k=="continuity":
            assert v==old[k]
            continue
        a,b=v["before"],v["after"]
        assert a==old[k]["after"] and b["orders"]==a["orders"]
        check_delta(v["delta"])
        report["rechecked/"+k]=[a["cases"]]+[r[s] for s in ("clean","pay","edit") for r in (a,b)]
    return report

def rejects():
    x=read("pilot")["new"]["arms"]
    y=read("challenge")["arms"]
    assert len(x["f"]["delta"]["lost"])==12 and all(i.startswith("delivery then deferral/") for i in x["f"]["delta"]["lost"])
    assert len(y["reset"]["delta"]["added"])==16 and y["reset"]["pay"]==y["u48"]["pay"]+16
    assert len(y["dnfo"]["delta"]["lost"])==48 and len(y["dnfo"]["delta"]["added"])==64
    wider=read("expanded-matrix")["arms"]["cyo"]
    assert wider["sha256"]==read("expanded")["trials"]["cyo"]["sha256"]
    assert wider["passed"]==3531 and not any(v for k,v in wider["flags"].items() if k!="gains")
    bad=read("expanded-prior")["wording"]["arms"]
    assert {k for k,v in bad.items() if v["lost"]}=={"o","co","yo","cyo"}
    assert len(bad["cyo"]["lost"])==4 and all("double literal" in i for i in bad["cyo"]["lost"])
    assert read("prior")["wording"]["arms"][KEY]["digest"]==bad["u48"]["digest"]
    pilot=read("pilot-matrix")["arms"]
    assert all(pilot[k]["flags"]["losses"]==4 for k in ("d","dnfo","mirror"))
    assert not read("matrix")["arms"][KEY]["flags"]["losses"]
    return dict(lost_initial={k:len(x[k]["delta"]["lost"]) for k in ("f","skip","late","wide","blanket","erase")},
           lost_challenge={k:len(y[k]["delta"]["lost"]) for k in ("d","n","f","dnfo","reset")})

def regression():
    x=read("matrix")
    a,b=x["arms"]["u48"],x["arms"][KEY]
    assert x["cases"]==4156 and a==read("matrix",P)["arms"]["btvf"] and b["sha256"]==SHA
    for k,arm in x["arms"].items():
        if k=="base":continue
        assert not any(v for n,v in arm["flags"].items() if n!="gains")
        assert all(set(v["gains"])<=set(arm["changes"][name]["gains"]) for name,v in a["changes"].items())
    assert read("preserve")["arms"][KEY]["groups"]==read("preserve",P)["arms"]["btvf"]["groups"]
    count=sum(v["cases"] for v in read("preserve")["arms"][KEY]["groups"].values())
    assert count==1318
    for name in ("grants","unseen","reserve","endpoints","interaction"):
        def values(k,where):
            return {n:r for n,r in read(name,where)["arms"][k].items() if n!="sha256"}
        assert values(KEY,HERE)==values("btvf",P),name
    outcome=Counter()
    stops=Counter()
    for name in ("grid","past"):
        for k,r in read(name)["results"].items():
            totals=r["totals"]
            previous=read(name,P)["results"][k]
            assert totals[KEY]==totals["control"]==previous["totals"]["btvf"]
            assert r["groups"].keys()==previous["groups"].keys()
            for group,v in r["groups"].items():
                assert v[KEY]==v["control"]==previous["groups"][group]["btvf"]
            assert r["exceptions"]==previous["exceptions"]
            assert all(not e["changes"] for e in r["exceptions"])
            stops.update(e["control"]["reason"] for e in r["exceptions"])
            outcome.update({i:totals[KEY][i] for i in ("cases","complete","wins","changed")})
    assert outcome==dict(cases=370,complete=362,wins=252,changed=0)
    assert stops=={"model request":5,"store action or observation":3}
    return dict(matrix=[a["passed"],b["passed"],x["cases"]],preserve=count,archive=outcome,stops=stops)

def independent():
    t=read("transfer")
    assert t==dict(read("transfer",P),candidate=SHA)
    assert t["probes"]==540 and t["checkouts"]==292 and not (t["changed_probes"] or t["checkout_changes"])
    for k,r in read("preference").items():
        assert r["hashes"][0]==read("preference",P)[k]["hashes"][1]
        if k!="opening":
            assert not r["changed"] and r["hashes"][0]==r["hashes"][1],k
            continue
        assert set(r["changed"])=={f"opening {name}/{limit}" for name in ("approval","buyer","recognized") for limit in (True,False)}
        for left,right in r["changed"].values():
            assert left["first"]["scope"]=="" and right==dict(left,first=dict(left["first"],scope="hold"))
    d=read("separate")
    assert d["checkout"][KEY]==d["checkout"]["u48"]
    h=d["history"]
    assert sum(len(h[k]["ids"]) for k in ("correct_order","correct_decline","false_decline","item_or_quantity"))==540
    assert len(h["last correct_order"]["ids"])==len(h["last correct_order"]["three"])==96
    assert len(h["correct_order"]["three"])==194
    amt=read("amounts")["arms"]
    assert len(amt["cyp-neutral"]["delta"]["gained"])==128
    assert len(amt["cyp-both"]["delta"]["lost"])==32
    assert amt["cyp-neutral"]["bytes"]>899999
    for k,r in amt.items():
        assert r["stats"]["cases"]==304
    return dict(products=540,checkout=292,choices={k:[a["fresh"]["clean"],a["opening"]["clean"],len(a["initially_open"]),len(a["reopened"])] for k,a in d["preference"].items()},
                amounts={k:[a["bytes"],a["stats"]["clean"],a["stats"]["pay"]] for k,a in amt.items()})

def edits():
    diagnostic=read("editing")["arms"]
    data=read("endpoints")
    result={}
    for k in ("u48",KEY):
        control=data["arms"][k]
        mixed=[data["legend"][h] for h in control["mixed"]["rows"].values()]
        assert len(mixed)==128
        assert sum(r["forbidden_edit"] for r in mixed)==56
        assert sum(r["unauthorized"] for r in mixed)==80
        assert all(not r["forbidden_edit"] or r["unauthorized"] for r in mixed)
        for tag,want in (("unchanged",(48,0,0,80,56)),("stop",(88,64,24,8,16)),("edit",(96,56,8,24,0))):
            name=k+"-"+tag
            panels=diagnostic[name]["panels"]
            row=panels["mixed"]
            values=(row["clean"],len(row["gains"]),len(row["lost"]),row["pay"],row["edits"])
            assert values==want
            for key,stats in panels.items():
                assert stats["cases"]==control[key]["cases"]
                assert stats["clean"]==control[key]["after"]+len(stats["gains"])-len(stats["lost"])
                if tag=="unchanged":assert not stats["changed"]
            if tag!="unchanged":
                assert len(panels["terminal.order"]["lost"])==len(panels["terminal.synthetic"]["lost"])==4
            if tag=="edit":
                assert all(i.endswith("/waiver") for i in row["lost"])
                assert len(panels["terminal.waiver"]["lost"])==6
            result[name]=values
    return result

def gates():
    g,b=read("gates"),read("build")
    old=read("gates",P)
    assert g["sha256"]==SHA==b["artifact_sha256"] and g["bytes"]==b["artifact_bytes"]==899857
    assert g["current_passed"]==49 and g["team"][-1]=="worst 0" and not g["static_findings"]
    assert {k for k in g.keys()|old.keys() if g.get(k)!=old.get(k)}=={"sha256","bytes","room","team"}
    frozen=json.loads((HERE.parents[1]/"dist/gate-v48.json").read_bytes())
    assert b["ok"] and b["similarity_ok"] and b["compared"]>=frozen["compared"]==65
    assert {q["against"] for q in frozen["similarity"]}<={q["against"] for q in b["similarity"]}
    assert max(b["similarity_worst_unpublished"].values())<=.98
    return dict(current=g["current_passed"],compared=b["compared"],similarity=b["similarity_worst_unpublished"])

if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    assert set(sys.argv[1:])<={"--working","--release"}
    result=dict(trial=verify_sources(),panels=experiments(),historical=historical(),regression=regression(),
                independent=independent(),edits=edits(),rejects=rejects(),gates=gates(),release=False)
    print(json.dumps(result,sort_keys=True,indent=1))
    if "--release" in sys.argv:raise SystemExit("Unsafe residual paths. Do not recommend further submission.")
