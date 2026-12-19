"""Reconstruct the proposed programs and check the stored per-case comparisons offline."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import ast,json,runpy,subprocess,sys
HERE=Path(__file__).resolve().parent
A=Path("forks/fork_2/analysis")
F=A.parent
PRIOR=A/"v58-plan"
REV="2a199425cd089beda78c175db1629d467b5b1fcd"
PIN="6caf395c653b0ad270fdeaa09749fe174d49d60b18ebf0ed7520901758550c00"
K="gf"
M=runpy.run_path(str(HERE/"components-Codex.py"))
S=M["S"]
R=S["R"]
T=S["T"]
E=M["E"]
read=lambda name,folder=HERE:json.loads((folder/(name+"-Codex.json")).read_bytes())
old=lambda name:read(name,PRIOR)


def sources():
    path=F/"agent_v58.py"
    raw=path.read_bytes()
    assert sha256(raw).hexdigest()==S["PIN"] and len(raw)==899974
    assert raw==subprocess.check_output(["git","show",REV+":"+str(path)])
    if "--working" in sys.argv:assert raw==(F/"agent.py").read_bytes()==(F/"dist/agent.py").read_bytes()
    src=raw.decode()
    flat=T["layout"](src)
    assert read("sources")["layout"]==T["C"]["inspect"](path)==old("capacity")["bct"]
    saved=dict(base=T["B"]["control"](),u58=src,flat=flat)
    for name,keys,fn in [("sources",("flat",*T["ARMS"]),T["build"]),
                         ("recheck-sources",("vd",*R["ARMS"]),R["build"]),
                         ("selection-sources",S["ARMS"],S["build"]),
                         ("components-sources",("g","f","gf"),M["build"])]:
        manifest=read(name)
        assert set(manifest["trials"])=={"base","u58",*keys}
        for key,pin in manifest["trials"].items():
            text=saved[key] if key in ("base","u58","flat") else fn(src,key)
            assert saved.setdefault(key,text)==text
            if name=="sources" and key in T["ARMS"]:assert text==fn(src,key[::-1])
            size=len(text.encode())
            assert pin==dict(bytes=size,room=899999-size,sha256=T["H"](text)) and size<900000
    chosen=read("selection-sources")["trials"][K]
    assert chosen==dict(bytes=899866,sha256=PIN,room=133)
    def clean(body):
        tree=ast.parse(body)
        methods={}
        for node in tree.body[:]:
            if isinstance(node,ast.Assign) and ast.unparse(node.targets[0])=="PAY_VETO":
                tree.body.remove(node)
            if isinstance(node,ast.ClassDef):
                for fn in node.body:
                    if isinstance(fn,ast.FunctionDef) and fn.name in ("reply_holds","note_reply","quiet","turns"):
                        methods[node.name+"."+fn.name]=ast.dump(fn)
                        fn.body=[]
        return ast.dump(tree),methods
    before,a=clean(src)
    after,b=clean(saved[K])
    assert before==after and set(a)==set(b)=={"CartGate.reply_holds","Interview.note_reply","Ending.quiet","Loom.turns"}
    assert all(a[k]!=b[k] for k in a)
    return dict(control=S["PIN"],freeze=REV,trial=chosen,unique_programs=len(set(saved.values())),methods=sorted(a))


def check(entry,base):
    rows=base|entry["changes"]
    assert rows.keys()==base.keys()
    computed=E["compare"](rows,base)
    assert {k:sorted(v) for k,v in computed["flags"].items()}=={k:sorted(v) for k,v in entry["flags"].items()}
    assert dict(json.loads(json.dumps(computed)),flags=entry["flags"])==entry
    return computed["by"]["total"]


def outdoor():
    series=read("outdoor")
    selected=read("selection-outdoor")
    assert selected["u58"]==series["u58"] and series["flat"]["changes"]=={}
    base=series["u58"]["changes"]
    assert len(base)==256 and E["H"](base)==series["u58"]["digest"]
    for arm,result in series.items():
        if arm!="u58":check(result,base)
    now=check(selected[K],base)
    assert (now["correct"],now["gain"],now["charge"],now["miss"],now["purchases"])==(200,24,20,36,28)
    assert set(selected[K]["flags"])=={"gain"}
    assert (now["requests"],now["steps"])==(3990,2156)
    assert all(result["reason"]=="No order placed." and base[label]["errors"]==["charge"] and
               not result["errors"] and not result["bills"] for label,result in selected[K]["changes"].items())
    assert len(selected[K]["changes"])==24
    for label in ("lines1","lines3","fee0","fee117","delta0","delta-1"):assert selected[K]["by"][label]["gain"]==12
    mixed=series["vdpn"]["by"]["total"]
    assert (mixed["loss"],mixed["models"],mixed["false_reason"],mixed["calls"])==(4,10,10,2)
    assert series["z"]["by"]["total"]["new"]==32
    assert series["w"]["by"]["total"]["gain"]==8
    for name,group in [("trace",series),("selection-trace",selected)]:
        for arm,cases in read(name).items():
            rows=base|group[arm]["changes"]
            assert len(cases)==10 and all(v["outcome"]==rows[k] for k,v in cases.items())
    return now


def contacts():
    previous=read("recheck")
    assert read("semantic")["u58"]==previous["u58"]["2"]
    assert read("allowance")["u58"]["by"]["total"]["contact"]==48
    assert read("allowance")["vd"]["reverse"]==read("outdoor")["vd"]["digest"]
    sel=read("selection")
    parts=read("components")
    assert [len(sel[k]["lantern"]) for k in ("u58","vd","vf","gd","gf")]==[0,24,24,0,0]
    assert parts[K]["schemas"]==read("boundaries")["vd"]["output"] and len(parts[K]["schemas"])==2
    assert list(parts[K]["held"])==["1/False/"]
    summary={}
    for slots,gain,extra in (("1",8,8),("2",4,4)):
        base=previous["u58"][slots]["changes"]
        assert len(base)==48
        for group in (sel,parts):
            for entry in group.values():check(entry[slots],base)
        assert parts[K][slots]==sel[K][slots]
        assert parts["f"][slots]["changes"]=={}
        assert parts["g"][slots]["by"]["total"]["models"]==extra
        current=sel[K][slots]["by"]["total"]
        assert current["gain"]==gain and set(sel[K][slots]["flags"])=={"gain"} and not current.get("charge")
        summary[slots]=current
    assert sel["vd"]["2"]["by"]["total"]["models"]==8
    assert sel["vd"]["2"]["by"]["total"]["false_reason"]==4
    for label,valid,gain,prior in (("remaining",8,4,20),("plain",6,6,6)):
        group=read(label)
        base=group["u58"]["changes"]
        assert len(base)==48 and group["u58"]["by"]["total"]["correct"]==prior
        row=check(group[K],base)
        assert row["purchases"]==valid and row["gain"]==gain and not row.get("charge")
        assert set(group[K]["flags"])=={"gain"} and len(group[K]["changes"])==gain
        assert all(len(item["messages"])==(3 if label=="remaining" else 1) for item in group[K]["changes"].values())
        summary[label]=row
    return summary


def adverse():
    carts=read("cart")
    assert len(carts)==8
    for key,pair in carts.items():
        assert pair["full"]["observed_writes"]==pair["delta"]["observed_writes"]
        assert pair["full"]["history"]["calls"]==pair["delta"]["history"]["calls"]
        assert pair["full"]["correct_order"]==pair["delta"]["forbidden"]==(key.startswith("1/") and key.endswith("/standard"))
    results={k:x["summary"] for k,x in read("lifecycle").items()}
    assert results["control"]["unauthorized edit"]==16 and results["control"]["unauthorized payment"]==4
    assert results["sticky"]["losses"]==4 and results["clear"]["unauthorized payment"]==24
    return results

def retained():
    matrix=read("matrix")
    assert matrix["cases"]==4156
    row=old("matrix")["arms"]["bct"]
    assert row["passed"]==3531 and matrix["arms"]["u58"]==row
    assert matrix["arms"][K]==dict(row,sha256=PIN)
    saved=read("preserve")["arms"][K]
    assert saved["groups"]==old("preserve")["arms"]["bct"]["groups"]
    assert sum(x["cases"] for x in saved["groups"].values())==1318
    totals=Counter()
    for k,r in read("replay")["results"].items():
        previous=old("replay")["results"][k]
        assert r["exceptions"]==previous["exceptions"]
        assert r["totals"][K]==previous["totals"]["bct"]
        assert {k:v[K] for k,v in r["groups"].items()}=={k:v["bct"] for k,v in previous["groups"].items()}
        totals.update({k:r["totals"][K][k] for k in ("cases","complete","changed","wins")})
    assert totals==dict(cases=370,complete=362,changed=0,wins=252)
    assert read("recorded")==dict(old("recorded"),sha256=PIN)
    assert read("keep")==old("keep")
    team=(HERE/"team-Codex.txt").read_text().splitlines()
    assert team[0].startswith("artifact "+PIN+" ") and team[-1]=="worst 0"
    assert all(r.endswith(" 0 0") for r in team[1:-1])
    gates=read("gates")
    assert gates==dict(old("gates"),**read("selection-sources")["trials"][K],team=[team[0],team[-1]])
    build=read("build")
    assert build["ok"] and build["artifact_sha256"]==PIN and build["similarity_ok"] and build["compared"]>=89
    return dict(matrix=3531,preservation=1318,replay=totals,checks=gates["current_passed"],peers=build["compared"])


def panels():
    selected=read("selection-experiments")
    original=read("experiments")
    result={}
    for name,panel in selected.items():
        ref=old("reserve") if name=="reserve" else old("bills")[name]
        base=ref["u57"]["changes"]|ref["bct"]["changes"]
        assert panel["u58"]==original[name]["u58"]==original[name]["flat"]
        trial=panel[K]
        rows=base|trial["changes"]
        totals=Counter()
        assert base.keys()==rows.keys()
        for key,row in rows.items():
            prior=base[key]
            old_pub,new_pub=prior["public"],row["public"]
            if key in trial["changes"]:
                assert prior["errors"]==["unauthorized payment"] and not row["errors"]
                assert all(row[field]==prior[field] for field in ("request","due","expected"))
                assert not new_pub["receipt"] and new_pub["models"]<=old_pub["models"]
                assert len(new_pub["calls"])<=len(old_pub["calls"]) and old_pub["messages"]==new_pub["messages"]
            totals.update(cases=1,correct=not row["errors"],valid=bool(new_pub["receipt"]) and not row["errors"],
                          models=new_pub["models"],steps=len(new_pub["calls"]))
            totals.update(row["errors"])
        assert all(trial["by"]["total"][k]==v for k,v in totals.items())
        assert sorted(trial["flags"].get("gain",[]))==sorted(trial["changes"])
        assert len(trial["changes"])==trial["by"]["total"]["gain"]==(16 if name=="reserve" else 0)
        assert not set(trial["flags"])-{"gain"}
        result[name]=trial["by"]["total"]
    assert original["entry"]["w"]["by"]["total"]["gain"]==12
    return result


def continuity():
    assert read("legacy")==old("legacy")
    retained=read("retention")
    fresh=retained["fresh"]
    assert fresh["interleaved"]["cases"]==225
    for name,expected in [("market",226),("priced",88),("approval",44)]:
        row=fresh[name]
        assert not row["changes"] and row["summary"]["correct"]==expected
    for name,item in retained["dialogue"].items():
        prior=old("dialogue")["bct"][name]
        assert item==dict(digest=prior["digest"],summary=prior["by"]["total"])
    authority=retained["dialogue"]["dialogue"]["summary"]
    assert authority["unauthorized payment"]==132 and authority["unauthorized edit"]==24
    current=read("controls")
    earlier=old("controls")
    assert current.keys()==earlier.keys() and len(current)==12
    changed={}
    for group,record in current.items():
        for label,now in record["summary"].items():
            before=earlier[group]["summary"][label]
            if label not in record["changes"]:
                assert before==now
                continue
            flags=record["flags"][label]
            assert all(not flags[k] for k in ("added","lost","protected","more","contacts")),(group,label)
            assert now["clean"]-before["clean"]==len(flags["gained"])
            for pair in record["changes"][label].values():
                a,c=pair["before"],pair["after"]
                if not a["errors"]:assert a["public"]==c["public"]
                assert not set(c["errors"])-set(a["errors"])
            changed[group+"/"+label]=dict(histories=len(record["changes"][label]),gains=len(flags["gained"]))
    assert changed=={"previous/trace":dict(histories=96,gains=0)}
    states=0
    for pair in current["previous"]["changes"]["trace"].values():
        before,after=pair["before"],pair["after"]
        assert dict(before,raw=None)==dict(after,raw=None)
        a,b=before["raw"],after["raw"]
        assert dict(a,changes=[])==dict(b,changes=[])
        for (start,old_state),(finish,new_state) in zip(a["changes"],b["changes"],strict=True):
            assert start+1==finish and old_state==new_state
            states+=1
    count=sum(t["cases"] for entry in current.values() for t in entry["summary"].values())
    assert count==8851 and states==470
    return dict(authority=authority,groups=len(current),cases=count,changed=changed,line_offsets=states)


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    report=dict(outdoor=outdoor(),contacts=contacts(),interventions=adverse(),panels=panels(),
                continuity=continuity(),prior=retained(),sources=sources())
    if "--release" in sys.argv:raise SystemExit("Residual unsafe payments and edits. Submission blocked.")
    print(json.dumps(report,indent=1,sort_keys=True))
