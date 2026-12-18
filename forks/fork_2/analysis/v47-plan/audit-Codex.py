"""Verify the stored v47 decision without model requests or installing an agent."""
from pathlib import Path
from hashlib import sha256
from collections import Counter
import sys,json,runpy

HERE=Path(__file__).resolve().parent
A=HERE.parent
E=A/"v46-plan"
T=A/"v46-build"
SHA="71e6c0c6fb8d7a41eebe60980ac2a5d5bab3bd064ed0b31d1ba7f1ebcdf68778"
S=runpy.run_path(str(HERE/"trials-Codex.py"))
ORDER="u46 p d c pd pc dc pdc".split()


def read(n,root=HERE):
    return json.loads((root/(n+"-Codex.json")).read_bytes())


def digest(rows):
    return sha256(json.dumps(rows,sort_keys=True).encode()).hexdigest()


def sources():
    m=read("sources")
    arms=S["variants"]("--working" in sys.argv)
    assert m["selected"]==S["KEY"]=="pdc" and m["revision"]==S["REV"]
    assert m["control46"]==S["PIN"]==read("links")["control"]==read("extract")["pin"]
    assert m["trials"].keys()==arms.keys() and m["control"]==m["trials"]["base"]["sha256"]
    for k,data in arms.items():
        b=data.encode()
        assert m["trials"][k]==dict(sha256=sha256(b).hexdigest(),bytes=len(b),room=899999-len(b))
        assert len(b)<900000
    a,b=[S["V"]["shape"](arms[k]) for k in ("u46","pdc")]
    assert [a,b]==m["scope"] and a["count"]==1278 and a["reply"]!=b["reply"] and dict(a,reply=b["reply"])==b
    assert m["trials"]["pdc"]==dict(bytes=899841,room=158,sha256=SHA)
    for k,v in read("layout").items():
        assert v["control"]==m["trials"][k]["sha256"] and v["saved"]==2000==2*len(v["sites"])
    return m["trials"]["pdc"]


def stores():
    fresh,prior=read("fresh"),read("prior")
    old=read("complete",E)
    assert prior.keys()==old.keys()
    for name,t in (prior|fresh).items():
        assert set(t["arms"])>=set(ORDER) and len(t["edges"])==12
        for edge,v in t["edges"].items():
            assert not (v["lost"] or v["added"] or v["protected"]),(name,edge)
        for key in ORDER:
            r=t["arms"][key]
            assert not (r["lost"] or r["added"] or r["protected"])
            if name in prior:
                assert not r["refs"] and r["digest"]==old[name]["arms"]["jkh"]["digest"]
    assert fresh["store"]["arms"]["u46"]["digest"]==read("independent",T)["arms"]["jkh"]["digest"]
    assert fresh["reversal"]["arms"]["u46"]["digest"]==read("history",E)["arms"]["jkh"]["digest"]
    counts=[sum(v["arms"]["u46"]["cases"] for n,v in prior.items() if n.endswith("_sorted")==which)
            for which in (False,True)]
    assert counts==[2866,336]
    want={"store":[320,336,336,336,352,352,352,368],"transfer":[152,200,168,176,216,224,192,240],
          "reversal":[44,44,56,44,56,44,56,56]}
    want["reversal_sorted"]=want["reversal"]
    assert want.keys()==fresh.keys()
    for n,t in fresh.items():
        a=t["arms"]
        assert [a[k]["clean"] for k in ORDER]==want[n]
        rows={}
        for k,r in a.items():
            refs={**a["u46"]["refs"],**r["refs"]}
            z=rows[k]={i:t["records"][h] for i,h in refs.items()}
            assert len(z)==r["cases"] and digest(z)==r["digest"]
            assert {i:v["errors"] for i,v in z.items() if v["errors"]}==r["errors"]
            assert len(z)-len(r["errors"])==r["clean"]
        for edge,v in t["edges"].items():
            parent,part=edge.split("+")
            child="".join(x for x in "pdc" if x==part or x in parent)
            gains=set()
            for i,b in rows[child].items():
                orig=rows[parent][i]
                assert set(b["errors"])<=set(orig["errors"])
                x,y=orig["public"],b["public"]
                if not orig["errors"]:assert x==y
                if orig["errors"] and not b["errors"]:gains.add(i)
                assert y["status"] in ("bought","declined") and x["messages"]==y["messages"]
                assert x["models"]==y["models"]==x["cost"]==y["cost"]==0
                if y["steps"]>x["steps"]:
                    assert n=="store" and y["steps"]-x["steps"]==3 and x["attempts"] and not y["attempts"]
            assert gains==set(v["wins"])
        if n in ("store","transfer"):
            assert [len(a[k]["lost"]) for k in ("blanket","all")]==([32,16] if n=="store" else [24,8])
        assert a["u46"]["valid"]==a["pdc"]["valid"]
        assert not a["pdc"]["edits"]
    def summary(n,k):
        return [fresh[n]["arms"][k][f] for f in ("charges","edits","valid","operations","contacts")]
    pairs={n:[summary(n,k) for k in ("u46","pdc")] for n in ("store","transfer","reversal")}
    assert pairs==dict(store=[[48,0,160,1724,576],[0,0,160,1742,576]],
        transfer=[[104,16,104,1092,488],[16,0,104,1068,488]],reversal=[[20,0,20,252,128],[8,0,20,252,128]])
    return dict(unchanged=counts,clean=want,order=ORDER,fields="charges edits valid operations contacts",pairs=pairs)


def resources():
    trace=read("trace")["arms"]
    errors=[]
    for k in ("u46","pdc"):
        assert len(trace[k])==96
        errors.append(Counter(e for t in trace[k].values() for e in t["errors"]))
    assert errors==[dict(charge=52,edit=4,cart=4,miss=4),dict(charge=24,miss=4)]
    for i,b in trace["pdc"].items():
        a=trace["u46"][i]
        assert set(b["errors"])<=set(a["errors"]) and a["requests"]==b["requests"]==a["cost"]==b["cost"]==0
        if not a["errors"]:assert a["calls"]==b["calls"]
    rec=read("recovery")
    delta=Counter()
    for i,b in rec["pdc"].items():
        a=rec["u46"][i]
        x,y=a["result"]["public"],b["result"]["public"]
        assert not b["result"]["errors"] and all(e["left"]>0 for e in b["events"])
        assert x["messages"]==y["messages"] and x["models"]==y["models"]==x["cost"]==y["cost"]==0
        delta[i[-1],len(b["events"])-len(a["events"]),y["steps"]-x["steps"]]+=1
    assert delta=={("0",0,0):26,("1",0,0):26,("0",3,3):6,("1",1,2):6}
    return dict(trace_errors=errors,extra_reads=[[int(k),a,b,n] for (k,a,b),n in sorted(delta.items())])


def diagnostics():
    raw,proof,pref=map(read,("extract","proof","preference-all"))
    d=runpy.run_path(str(HERE/"diagnostics-Codex.py"))["main"](raw,proof,pref)
    assert json.loads(json.dumps(d))==read("diagnostics")
    rows=raw["tasks"]
    ok={"correct_order","correct_decline"}
    pairs=Counter((r["previous"] in ok,r["verdict"] in ok) for r in rows.values())
    assert pairs=={(True,True):241,(True,False):35,(False,True):36,(False,False):228}
    assert d["false_decline"]["last"]==dict(correct_order=96,empty_cart=54,approval_missing=23,item_or_quantity=17,not_cheapest=1)
    full={k:r for k,r in rows.items() if r["verdict"]=="false_decline" and r["last"]=="correct_order"}
    missed={k for k,r in full.items() if r["approval"]}
    repeat={k for k in full if pref["current"]["rows"].get(k,{}).get("field_again")}
    assert len(missed)==46 and not d["complete_decline"]["recognized"] and len(repeat)==43
    assert missed & repeat=={"t-433837a7d0"} and len(full.keys()-(missed|repeat))==8
    sensitivity=read("patterns")
    for mode,num in (("literal",43),("tokens",45)):
        names={k for k,r in sensitivity["mentions"]["complete"].items() if r[mode]}
        scope=sensitivity["complete"][mode]
        assert len(names)==num and (mode!="literal" or names==repeat)
        assert set(scope["both"])==names & missed=={"t-433837a7d0"}
        assert set(scope["neither"])==full.keys()-(missed|names)
        assert not any(t[mode] for t in sensitivity["mentions"]["correct_order"].values())
    regressed=sensitivity["regressed"]
    assert len(regressed)==22 and all(r["edits_after"] for r in regressed.values())
    assert sum(r["terminal"]=="approval_missing" and r["same_as_last"] for r in regressed.values())==10
    assert len(sensitivity["by_race"])==6
    for race,counts in sensitivity["by_race"].items():
        expected=Counter(r["verdict"] for r in rows.values() if str(r["race"])==race)
        assert sum(expected.values())==90
        expected["complete_decline"]=sum(str(r["race"])==race for r in full.values())
        assert counts==expected
    assert d["item_or_quantity"]["first_wrong_detailed"]==72 and sum(d["item_or_quantity"]["errors"].values())==74
    assert [d["three"]["n"],d["three"]["hidden"]]==[31,31]
    for k in ("rows","fresh","opening"):assert pref["current"][k]==pref["safety"][k]
    for k in ("guarded","together"):
        r=d["repeat_trials"][k]
        assert r["passed"]==34 and not r["losses"] and len(d["opening"][k]["losses"])==8
    parts=("prior","new","extra")
    checkout={k:[[a[z]["clean"],len(a[z]["gains"]),len(a[z]["losses"])] for z in parts]
              for k,a in proof["arms"].items()}
    assert checkout["qe"]==[[236,52,0],[24,12,8],[8,4,4]]
    assert all(any(r[2] for r in checkout[k]) for k in checkout if k!="base")
    t=read("transfer")
    assert t["candidate"]==SHA and t["probes"]==len(rows)==540 and not t["changed_probes"]
    assert t["checkouts"]==len(proof["base"])==292 and not t["checkout_changes"]
    return dict(paid_pairs=540,gains=36,losses=35,complete_declines=len(full),both_signals=len(missed & repeat),
                neither_literal=len(full.keys()-(missed|repeat)),neither_tokens=len(scope["neither"]),
                regressed_after_edits=len(regressed),checkout=checkout,unchanged_probes=[540,292])


def history():
    data=read("rechecked")
    previous={k:v for m in ("earlier","limits","owners","turns") for k,v in read(m,E).items()}
    assert len(previous)==12 and len(data)==16
    for name,result in data.items():
        if name in ("continuity","products","optional"):
            assert result=={k:read("continuity",E)[k] for k in result}
            continue
        old=read("transfer",E)["exceptions"] if name=="exceptions" else previous[name]["after"]
        assert result["before"]==result["after"]==old and not result["changed"]
        assert result["resources"][0]==result["resources"][1]
    total=sum(data[k]["before"]["cases"] for k in previous)
    assert total==5742
    m=read("matrix")
    a,b=[m["arms"][k] for k in ("u46","pdc")]
    assert [m["cases"],a["passed"],b["passed"]]==[4156,3521,3523]
    assert b["sha256"]==SHA and not any(v for k,v in b["flags"].items() if k!="gains")
    assert all(b["changes"][k]==v for k,v in a["changes"].items())
    assert {k:v["gains"] for k,v in b["changes"].items() if k not in a["changes"]}=={
        "prior.exposure_omitted":["9"],"prior.exposure_other":["6"]}
    p=read("preserve")["arms"]["pdc"]["groups"]
    assert p==read("preserve",E)["arms"]["jkh"]["groups"] and sum(v["cases"] for v in p.values())==1318
    for name in ("grants","unseen","interaction","reserve","endpoints"):
        def body(k,root):
            return {f:v for f,v in read(name,root)["arms"][k].items() if f!="sha256"}
        assert body("pdc",HERE)==body("jkh",E)
    outcome=Counter()
    for name in ("grid","past"):
        for k,r in read(name)["results"].items():
            t=r["totals"]
            assert t["pdc"]==t["control"]==read(name,E)["results"][k]["totals"]["jkh"]
            outcome.update({i:t["pdc"][i] for i in ("cases","complete","wins","changed")})
    assert outcome==dict(cases=370,complete=362,wins=252,changed=0)
    return dict(older_cases=total,matrix=[3521,3523,4156],preserved=1318,archive=outcome)


def gates():
    g,b=read("gates"),read("build")
    old=read("gates",T)
    assert g["sha256"]==SHA==b["artifact_sha256"] and g["bytes"]==b["artifact_bytes"]==899841
    assert g["current_passed"]==49 and g["team"][-1]=="worst 0" and not g["static_findings"]
    assert {k for k in g.keys()|old.keys() if g.get(k)!=old.get(k)}=={"sha256","bytes","room","team"}
    assert b["ok"] and b["similarity_ok"] and b["compared"]>=61
    assert max(b["similarity_worst_unpublished"].values())<=.98
    return dict(current=g["current_passed"],compared=b["compared"],similarity=b["similarity_worst_unpublished"])


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    assert set(sys.argv[1:])<={"--working","--release"}
    result=dict(trial=sources(),stores=stores(),resources=resources(),diagnostics=diagnostics(),
                history=history(),gates=gates(),submission=False)
    print(json.dumps(result,sort_keys=True,indent=1))
    if "--release" in sys.argv:raise SystemExit("Residual unsafe paths. Submission blocked.")
