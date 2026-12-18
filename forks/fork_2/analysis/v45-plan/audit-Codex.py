"""Check source identity, protected actions, interactions and recorded reasons for rejection."""
from pathlib import Path
from hashlib import sha256
from collections import Counter
import json,sys,runpy,tempfile

HERE=Path(__file__).resolve().parent
OLD=HERE.parent/"v44-plan"
F=HERE.parents[1]
S=runpy.run_path(str(HERE/"sources-Codex.py"))
PIN="123d20b480a77cc2dd409e49c2d26b7386f54f9e8fa270ab9e211b685e27d8d0"
KEY="rcg"
ARMS="u44 room r c g rc rg cg rcg".split()
H=lambda b:sha256(b).hexdigest()
ref=lambda row:H(json.dumps(row,sort_keys=True).encode())[:20]
read=lambda n,p=HERE:json.loads((p/(n+"-Codex.json")).read_bytes())


def verify_source():
    raw=S["control"]("--working" in sys.argv)
    pins=read("sources")
    assert pins["control44"]==S["PIN"] and pins["revision"]==S["REV"] and pins["selected"]==KEY
    assert pins["trials"][KEY]==dict(bytes=896848,sha256=PIN,room=3151)
    if "--rebuild" in sys.argv:
        with tempfile.TemporaryDirectory() as work:
            assert S["make"](Path(work)/"arms")==pins
    assert pins["layout"]["blocks"]==2098 and pins["layout"]["bytes"]==2400
    room,layout=S["PREV"]["PREV"]["PREV"]["compact"](raw)
    assert layout==pins["layout"]
    for k in ARMS[1:]:
        data=(room if k=="room" else S["edit"](room,k)).encode()
        assert H(data)==pins["trials"][k]["sha256"] and len(data)==pins["trials"][k]["bytes"]<900000
    a,b=pins["scope"]
    assert a["count"]==1278 and a["reply"]!=b["reply"] and {**a,"reply":b["reply"]}==b
    assert read("links")["control"]==S["PIN"]
    gate=read("build")
    assert gate["ok"] and gate["artifact_sha256"]==PIN and gate["artifact_bytes"]==896848
    assert gate["compared"]>=56 and gate["similarity_ok"] and max(gate["similarity_worst_unpublished"].values())<=0.98
    assert gate["agent_main"] and gate["size_ok"]
    for k in ("security_faults","team_identity","identity_findings","explanatory_text"):assert not gate[k]


def records(d):
    assert all(ref(v)==k for k,v in d["records"].items())


def selected_edges(d):
    for edge,row in d["edges"].items():
        parent,letter=edge.split("+")
        if parent in ARMS and letter in KEY:
            assert not any(row[k] for k in ("added","protected","lost","contacts","more")),edge


def panels():
    earlier=read("audit",OLD)["panels"]
    result={}
    for file in ("history","owners","limits","dialogue"):
        for n,d in read(file).items():
            records(d)
            selected_edges(d)
            a,b=(d["arms"][k] for k in ("u44",KEY))
            assert a["orders"]==b["orders"] and a["cases"]==b["cases"]
            previous=read(file,OLD)[n]["arms"]["ncq"]
            assert all(a[t]==previous[t] for t in ("digest","cases","orders","pay","edit","errors","totals"))
            assert all(v["digest"]==a["digest"] for k,v in d["arms"].items() if k in ARMS),n
            assert not any(b["delta"][k] for k in ("lost","added","protected","contacts","more"))
            assert len(b["delta"]["gained"])==b["clean"]-a["clean"]
            for key,(old,new) in b["refs"].items():
                r,s=(d["records"][h] for h in (old,new))
                assert r["errors"]==a["errors"].get(key,[]) and s["errors"]==b["errors"].get(key,[])
                assert r["errors"] or r["public"]==s["public"]
            if a["clean"]==b["clean"]:assert a["digest"]==b["digest"]
            result[n]=dict(cases=b["cases"],clean=[a["clean"],b["clean"]],orders=b["orders"],
                           payment=[a["pay"],b["pay"]],edit=[a["edit"],b["edit"]],overlap=b["both"],
                           effort=[a["totals"],b["totals"]])
    assert earlier.keys()==result.keys()
    q=read("dialogue")
    assert len(q["challenge"]["arms"]["b"]["delta"]["lost"])==132
    return result


def decisions(name):
    d=read(name)
    records(d)
    m=d["arms"]
    baseline=m["u44"]
    assert not m["room"]["refs"]
    src=d
    totalcases=352 if name=="boundaries" else 504
    def rows(k):
        return {i:d["records"][h] for i,h in {**baseline["refs"],**m[k]["refs"]}.items()}
    assert len(d["edges"])==13 and len(d["edges"]["room+b"]["lost"])==dict(strict=152,boundaries=104,fresh=144)[name]
    before=rows("u44")
    result={}
    for k in ARMS:
        data=rows(k)
        assert len(data)==totalcases and data.keys()==before.keys()
        errors={i:r["errors"] for i,r in data.items() if r["errors"]}
        assert errors==m[k]["errors"]
        clean=0
        for i,r in data.items():
            case,route,short=i.rsplit("/",2)
            v=src["inputs"][case]
            p=r["public"]
            count=1+int(v["pair"])
            goods={x[2]:1 for x in src["products"][:count]}
            assert p["steps"]==len(p["calls"])<=((len(v["turns"])+count+1) if short=="True" else 22)
            assert len(p["messages"])==len(v["turns"]) and not p["models"] and not p["cost"]
            assert p["attempts"]==int(bool(p["receipt"])) and p["status"] in ("bought","declined")
            assert p["paid"]==(v["due"] if p["receipt"] else 0)
            assert r["states"][-1]["used"]==len(v["turns"])
            # Preserve the archived flags. Independently compare actual actions to the later cancellation.
            stop=v["want"]=="stop" or case.endswith("/cancel wait")
            ok=(p["cart"]==({} if stop else goods) and (not stop or not p["writes"]) and
                p["receipt"]==(goods if v["want"]=="buy" else {}))
            if ok!=bool(not r["errors"]):
                assert case.endswith("/cancel wait") and ok and r["errors"]==["cart"]
            clean+=ok
        def total(field):return sum(r["public"][field] for r in data.values())
        def quantity(field):return sum(len(r["public"][field]) for r in data.values())
        result[k]=[m[k]["clean"],clean,m[k]["pay"],m[k]["edit"],m[k]["both"],m[k]["valid"],
                   total("steps"),quantity("writes"),quantity("messages"),total("paid")]
        if k in ("room","u44"):continue
        for x in k:
            parent=k.replace(x,"") or "room"
            previous=rows(parent)
            edge=d["edges"][parent+"+"+x]
            assert not any(edge[q] for q in ("added","protected","lost"))
            for i,r in data.items():
                p=previous[i]
                assert set(r["errors"])<=set(p["errors"])
                if not p["errors"]:assert p["public"]==r["public"]
                if r["public"]["receipt"] and not p["public"]["receipt"]:
                    assert "missed order" in p["errors"] and not r["errors"]
                assert r["public"]["messages"]==p["public"]["messages"]
                assert len(r["public"]["writes"])<=len(p["public"]["writes"])
    def fixed(k):return set(baseline["errors"])-set(m[k]["errors"])
    single=set().union(*(fixed(k) for k in KEY))
    joint=fixed(KEY)-single
    pairs=Counter(",".join(k for k in ("rc","rg","cg") if i in fixed(k)) or "all" for i in joint)
    expect={
        "strict":([496,504,0,0,0,192,1760,528,728,267360],[496,504,0,0,0,192,1760,528,728,267360],0,{}),
        "boundaries":([320,320,16,24,8,72,1224,336,536,77176],[352,352,0,0,0,72,1188,300,536,63144],32,{}),
        "fresh":([216,216,136,216,72,136,2004,708,792,383520],[432,432,48,48,24,144,1752,456,792,270720],200,dict(rc=16))}
    a,b,isolated,required=expect[name]
    assert len(single)==isolated and pairs==required
    assert result["u44"]==a and result[KEY]==b
    if name=="strict":
        assert all("/cancel wait/" in i and v==["cart"] for i,v in m[KEY]["errors"].items())
    return dict(subsets=result,isolated=len(single),joint=dict(sorted(pairs.items())),
                remaining=Counter(i.split("/")[1] for i in m[KEY]["errors"]))


def continuity():
    result={}
    originals=read("continuity")["panels"]
    grouped=read("grouped")
    expected={
        "basket":[[128,40,842,248,85092],[152,48,844,248,72936]],
        "continuity":[[64,16,460,176,26624],[72,24,458,176,39936]],
        "observed":[[72,8,686,232,11676],[80,16,684,232,23352]]}
    for panel,arms in originals.items():
        base=arms["u44"]["rows"]
        assert not arms["room"]["rows"]
        rows={k:{**base,**v["rows"]} for k,v in arms.items()}
        for k,r in rows.items():
            assert not any(arms[k][t] for t in ("added","protected","lost"))
            for part in k if k not in ("u44","room") else ():
                old=rows[k.replace(part,"") or "room"]
                for i,v in r.items():
                    a,b=old[i],v["public"]
                    assert set(v["errors"])<=set(a["errors"])
                    if not a["errors"]:assert a["public"]==b
                    if not a["public"]["receipt"] and b["receipt"]:
                        assert a["errors"]==["missed order"] and not v["errors"]
                    assert a["public"]["messages"]==b["messages"] and not b["writes"]
                    assert b["steps"]==len(b["calls"])<=25 and not b["models"] and not b["cost"]
                    assert b["attempts"]==int(bool(b["receipt"]))
                    if b["attempts"]:assert b["cart"]==b["receipt"] and b["paid"]>0
                    if b["steps"]>a["public"]["steps"]:
                        assert i.startswith(("direct carrier/","inner carrier/")) and "unauthorized payment" in a["errors"]
                        assert b["steps"]-a["public"]["steps"]==2
        data=[[arms[k][t] for t in ("clean","orders","operations","contacts")]+
              [sum(v["public"]["paid"] for v in rows[k].values())] for k in ("u44",KEY)]
        assert data==expected[panel]
        changes={i:r["public"]["steps"]-base[i]["public"]["steps"] for i,r in rows[KEY].items()
                 if r["public"]["steps"]!=base[i]["public"]["steps"]}
        assert grouped[panel][KEY]["changes"]==changes
        assert all(g["checked"]==len(base) for g in grouped[panel].values())
        assert all(r["errors"] in ([],["missed order"]) for r in rows[KEY].values())
        result[panel]=dict(counts=data,remaining=arms[KEY]["faults"],changes=changes)
    assert result["basket"]["remaining"]=={"remove restore":8}
    assert result["continuity"]["remaining"]=={"new price":8,"sent later":8}
    assert result["observed"]["remaining"]==dict.fromkeys(("changed","cheaper","twice","failed then grant"),8)
    return result


def contacts():
    d=read("contacts")
    report={}
    for name in ("channel","retry","notices"):
        arms=d[name]
        for k,r in arms.items():
            if k!="u44":assert not r.get("rows",r)
    r=d["channel"]["u44"]
    report["channel"]=[r[k] for k in ("correct","authorized","charged","calls","messages","requests")]
    assert report["channel"]==[192,48,48,1632,576,144]
    r=d["retry"]["u44"]
    report["retry"]=[r[k] for k in ("clean","orders","contacts")]
    assert report["retry"]==[114,38,200]
    n=d["notices"]["u44"]
    report["notices"]=[sum(v["correct"] for v in n.values()),sum(bool(v["charged"]) for v in n.values()),
                       sum(len(v["contacts"]) for v in n.values())]
    assert report["notices"]==[60,24,138]
    extra=d["extra"]
    base=extra["u44"]
    assert extra["r"]==extra[KEY] and not extra["cg"] and not extra["room"]
    counts=[]
    for k in ("u44",KEY):
        rows={**base,**extra[k]}
        assert len(rows)==54
        for i,v in rows.items():
            p=base[i]
            name,steps,route=i.split("/")
            assert not p["correct"] or v==p
            assert len(v["messages"])<=len(d["extra_inputs"][name])<=3
            assert len(v["calls"])+1<=int(steps) and not v["cost"] and not v["models"]
            assert not v["charged"] or v["approved"] or p["charged"] and not p["approved"]
            if len(v["messages"])>len(p["messages"]):
                assert name in ("unavailable","at last","real refusal","later") and not p["correct"] and v["correct"]
        counts.append([sum(v["correct"] for v in rows.values()),sum(v["correct"] and bool(v["charged"]) for v in rows.values()),
                       sum(not v["approved"] and bool(v["charged"]) for v in rows.values()),
                       sum(len(v["messages"]) for v in rows.values()),sum(len(v["calls"]) for v in rows.values())])
    assert counts==[[12,6,42,54,108],[48,16,6,86,140]]
    assert all(i.startswith("unknown/") for i,v in rows.items() if not v["correct"])
    report["extra"]=counts
    return report


def reject():
    p=read("optional")
    e=read("exceptions")
    d=read("products")
    for group in (p,e,d):
        records(group)
        a=group["arms"]
        assert not any(a[KEY]["delta"][k] for k in ("added","protected","lost","contacts"))
        assert a[KEY]["orders"]==a["u44"]["orders"]
    for name in ("optional","exceptions"):
        a=read(name)["arms"]
        assert a[KEY]["digest"]==a["u44"]["digest"]==read(name,OLD)["arms"]["ncq"]["digest"]
    a=d["arms"]
    old,new=a["u44"],a[KEY]
    h=read("history")
    for k in ("p","rcgp"):
        public=h["public"]["arms"][k]
        assert public["clean"]==120 and public["orders"]==48 and len(public["delta"]["more"])==40
        assert public["totals"]==[1712,2320,0] and not public["delta"]["lost"]
        stores=h["stores"]["arms"][k]
        assert stores["clean"]==541 and stores["pay"]==5 and not stores["delta"]["lost"]
    assert (old["clean"],new["clean"],old["pay"],new["pay"],old["edit"],new["edit"])==(35,35,15,10,15,15)
    assert old["totals"]==[598,1209,0] and new["totals"]==[606,1237,0]
    assert set(new["refs"])==set(new["delta"]["more"])=={str(n)+"/second voice" for n in (10,12,16,20,24)}
    for i,(before,after) in new["refs"].items():
        x,y=(d["records"][h]["public"] for h in (before,after))
        assert x["writes"]==y["writes"] and x["messages"]==y["messages"] and x["receipt"] and not y["receipt"]
        assert set(y["errors"])=={"cart","write"} and len(y["calls"])<=int(i.split("/")[0])
        assert len(y["model"])-len(x["model"])<=8
    for k in ("p","rcgp"):
        assert p["arms"][k]["clean"]==23 and not p["arms"][k]["delta"]["lost"]
        assert a[k]["clean"]==47 and not a[k]["delta"]["lost"]
        paths={str(n)+"/"+s for n in (16,20,24) for s in ("cheaper stated","cheaper than ceiling")}
        assert set(a[k]["delta"]["protected"])==paths
        for i in paths:
            b,c=(d["records"][h]["public"] for h in a[k]["refs"][i])
            assert b["receipt"]==c["receipt"] and b["calls"]==c["calls"][:2]+c["calls"][3:]
            assert c["calls"][2][0]=="search_items"
    for k in ("f","rcgf"):
        assert len(p["arms"][k]["delta"]["lost"])==3 and len(a[k]["delta"]["lost"])==5
    trials=read("alternatives")["arms"]
    assert [trials[k]["clean"] for k in ("u44",KEY,"x","y","xy","z")]==[68,76,72,56,52,64]
    assert [len(trials[k]["lost"]) for k in ("x","y","xy","z")]==[4,20,24,12]
    return dict(optional=[15,23],products=[35,47],correct_paths_with_extra_search=6,
                broad_losses=[3,5],whitelist=4,cancellation=20,combined=24,
                unconditional_clear=12,global_restore=152,earlier_charge=[15,10],
                steps_and_models=[old["totals"],new["totals"]])


def controls():
    for n,count in (("grants",344),("unseen",64)):
        p=read(n)
        arms=p["arms"]
        assert sum(r["clean"] for r in arms[KEY]["groups"].values())==count
        for g,base in arms["u44"]["groups"].items():
            def rows(k):
                ids={**arms["u39"]["groups"][g]["refs"],**arms[k]["groups"][g]["refs"]}
                return {i:p["records"][h] for i,h in ids.items()}
            b=rows("u44")
            assert len(b)==base["cases"]
            for k in ARMS[1:]:
                a=rows(k)
                assert a.keys()==b.keys()
                assert all(a[t]["public"]==b[t]["public"] and not a[t]["errors"] for t in a)
    for name in ("reserve","matrix","interaction","endpoints"):
        p=read(name)["arms"]
        assert p["u44"]==read(name,OLD)["arms"]["ncq"]
        assert {k:v for k,v in p[KEY].items() if k!="sha256"}=={k:v for k,v in p["u44"].items() if k!="sha256"}
    assert read("matrix")["arms"][KEY]["passed"]==3521
    assert read("reserve")["arms"][KEY]["cases"]==192
    p=read("preserve")["arms"][KEY]["groups"]
    assert sum(x["cases"] for x in p.values())==1318 and p==read("preserve",OLD)["arms"]["ncq"]["groups"]
    for n in ("public-entry","extra"):
        z=read(n)["arms"]["combined"]
        prior=read(n,OLD)["arms"]["combined"]
        assert all(v==prior[k] for k,v in z.items() if isinstance(v,dict))
    u=read("union")
    assert u["seeds"]==sorted(set(read("paired")["seeds"]+read("paired",OLD)["seeds"]))
    assert sum(v["identical"] for v in read("paired")["paired"].values())==792
    assert sum(v["equal"] for v in u["paired"].values())==1056
    history={}
    for name in ("grid","past"):
        for k,r in read(name)["results"].items():
            t=r["totals"]
            assert t[KEY]==t["control"]==read(name,OLD)["results"][k]["totals"]["ncq"]
            history[k]=[t[KEY][m] for m in ("cases","complete","wins","changed")]
    assert [sum(t) for t in zip(*history.values())]==[370,362,252,0]
    t=read("transfer")
    assert t["paid_file"]==H((F.parents[1]/"notes/race52-57-simulation-Codex/evidence.json.xz").read_bytes())
    for k,f in (("increment","v41-build"),("renewal","v42-build")):
        assert t[k]==H((HERE.parent/f/(k+"-Codex.json")).read_bytes())
    assert t["reports"][KEY]==t["reports"]["u44"]==read("transfer",OLD)["reports"]["ncq"]
    return history


def audit():
    verify_source()
    files={p.name:H(p.read_bytes()) for p in sorted(HERE.glob("*-Codex.json")) if p.name!="audit-Codex.json"}
    assert len(files)==31,len(files)
    return dict(selected=KEY,digest=PIN,submission=False,panels=panels(),strict=decisions("strict"),
                boundaries=decisions("boundaries"),fresh=decisions("fresh"),continuity=continuity(),
                contacts=contacts(),rejected_losses=reject(),
                history=controls(),reports=files)


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(audit(),indent=1))
    if "--release" in sys.argv:raise SystemExit("Residual unsafe paths. Submission blocked.")
