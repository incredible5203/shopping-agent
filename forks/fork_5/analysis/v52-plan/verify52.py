"""Bind the decision and paired comparisons to the frozen program and retained controls."""
from pathlib import Path
from collections import Counter
import csv
import json
import lzma
import subprocess
import sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import final52 as final
from final52 import b,w
import retry_check

FREEZE="01738955805783017ba0f4ecb72bca62a02185cb"
CHOSEN=final.ARM

def read(name):return json.loads((HERE/name).read_bytes())
def rows(name):return list(csv.DictReader((HERE/(name+".csv")).open()))
def sha(p):return b.digest(p.read_bytes())
def group(data,cols=("key",)):
    result={}
    for r in data:
        k=tuple(r[t] for t in cols)
        a=result.setdefault(r["arm"],{})
        assert k not in a,k
        a[k]=r
    for v in result.values():assert v.keys()==result["B"].keys()
    return result

def pair(src,arm,metric="correct"):
    left,right=src["B"],src[arm]
    assert left.keys()==right.keys()
    base=sum(int(r[metric]) for r in left.values())
    diff=Counter(int(right[k][metric])-int(r[metric]) for k,r in left.items())
    assert diff.keys()<={-1,0,1}
    return [len(left),base,base+diff[1]-diff[-1],diff[1],diff[-1]]

def revisions():
    result={}
    for name in ("bounds","bounds-extra","overlap","wording-overlap","wording","consent"):
        data=rows(name)
        for label in sorted({z.get("panel","") for z in data}):
            s=group([z for z in data if z.get("panel","")==label])
            if name=="consent":
                assert not any(int(z["unauthorized"]) for z in data)
            key=name+("-"+label if label else "")
            result[key]={a:pair(s,a) for a in sorted(s) if a!="B"}
    for kind,expected in dict(fixed=[96,60,96,36,0],new=[162,66,138,72,0],changed=[96,60,72,12,0]).items():
        assert result["wording-overlap-"+kind][CHOSEN]==result["overlap-"+kind]["JLK"]==expected
    assert result["bounds"]["J"][4]==result["bounds"]["L"][4]==12
    assert result["overlap-changed"]["JL"][4]==24 and result["wording"]["U"][4]==12
    assert result["wording"][CHOSEN]==[240,60,132,72,0]
    assert result["consent"][CHOSEN]==[160,156,160,4,0]
    return result

def visits(name,arm,count):
    data=rows(name)
    all_rows=group(data)
    assert len(all_rows["B"])==count and len(all_rows)==2
    for k,r in all_rows["B"].items():
        z=all_rows[arm][k]
        assert all(r[j]==z[j] for j in ("key","design","shop","mode","style","grade","end","charge","contacts","steps","actions"))
        assert r["style"]!="prohibit" or r["end"]!="order"
        assert r["style"]=="plain" or z["correct"]=="1"
    edits=group([r for r in data if r["style"]!="plain"])
    state=pair(edits,arm)
    assert state==[count-24,48,count-24,count-72,0]
    costs={}
    for a,d in all_rows.items():
        micro=[round(float(r["cost"])*1e6) for r in d.values()]
        assert max(micro)<48855
        costs[a]=dict(total=sum(micro),peak=max(micro),calls=sum(int(r["calls"]) for r in d.values()))
    deltas=[int(all_rows[arm][k]["calls"])-int(r["calls"]) for k,r in all_rows["B"].items()]
    adverse=[k for k,r in all_rows["B"].items() if r["end"]=="order" and r["grade"]=="0"]
    assert all(all_rows["B"][k]["mode"]=="degraded" and all_rows["B"][k]["design"][:6] in ("R58-10","R58-11") for k in adverse)
    return dict(state=state,score=pair(all_rows,arm,"grade"),unchanged_actions=count,failed_orders=len(adverse),
        calls_up=sum(z>0 for z in deltas),calls_down=sum(z<0 for z in deltas),costs=costs,
        cost_up=sum(float(all_rows[arm][k]["cost"])>float(r["cost"]) for k,r in all_rows["B"].items()))

def cart():
    tests=group(rows("cart-four"))
    small={a:pair(tests,a,"grade") for a in tests}
    assert [small[a][2] for a in ("B","T","V","VT")]==[0,0,7,7]
    results=group(rows("cart-all"))
    pan=b.planning().expected()["pan"]
    route={"/".join(r[k] for k in ("task","reader","form")):r for r in rows("../v51-plan/routes")}
    assert len(pan)==len(route)==len(results["B"])==774
    reason=Counter()
    changed=Counter()
    for (k,),r in results["B"].items():
        ref=pan[k]
        current=route[k]
        assert r["actions"]==ref["actions"]==current["actions"]
        assert r["grade"]==str(ref["grade"])==current["passed"]
        assert r["end"]==(ref["final"] or {}).get("decision","open")==current["end"]
        assert r["changed"]=="0" and json.loads(r["veto"])==ref["veto"]
        assert all(str(ref[t])==r[t] for t in ("steps","contacts","calls","cost"))
        v=results["V"][(k,)]
        if v["changed"]=="1":changed[v["end"]+"/"+v["grade"]]+=1
        if current["veto"]=="unconfirmed cart":
            if int(r["proposed"]):
                assert json.loads(r["first"])[0][2]=="unverified basket reader" and v["grade"]=="1"
                why="read denied"
            else:
                assert v["changed"]=="0" and current["task"].startswith("R59-12")
                why="read absent"
        else:
            assert v["grade"]==r["grade"]
            why=current["veto"] or ("stalled" if current["reader"]=="stalled" else "no dispatch veto")
        if not int(r["grade"]):reason[r["end"]+"/"+why]+=1
    assert sum(reason.values())==449 and reason["decline/read denied"]==71 and reason["decline/read absent"]==11
    assert changed=={"order/1":71,"decline/0":10,"open/0":4}
    main=pair(results,"V","grade")
    assert main==[774,325,396,71,0]
    probes=group(rows("reader"),("store","kind","label"))
    assert len(probes["B"])==128
    outcomes={}
    for a,d in probes.items():
        outcomes[a]={kind:sum(int(r["orders"]) for r in d.values() if r["kind"]==kind)
                      for kind in ("fault","initial","later","label")}
    assert outcomes["B"]["fault"]==0 and outcomes["V"]["fault"]==15
    for shop in "AB":
        for tag in ("refrain","cancel"):
            assert probes["V"][shop,"initial",tag]["orders"]=="1"
    return dict(small=small,all=main,changed=changed,misses=reason,orders=outcomes)

def questions():
    data=read("questions.json")
    assert len(data)==160
    records={(r["arm"],r["key"],r["isolate"]):r for r in data}
    assert len(records)==len(data)
    outcome={}
    for arm in ("B",CHOSEN):
        stats=Counter()
        for row in rows("final-visits"):
            key=row["key"]
            if row["arm"]!=arm or (arm,key,False) not in records:continue
            base,trial=(records[arm,key,i] for i in (False,True))
            assert base["actions"]==row["actions"] and base["grade"]==int(row["grade"])
            if row["style"]=="plain":
                assert trial["actions"]==base["actions"]
                stats["plain"]+=1
            elif row["style"]=="prohibit":
                assert len(base["messages"])==3 and len(trial["messages"])==4
                assert trial["final"]["decision"]==base["final"]["decision"]=="decline"
                stats["ban_extra_contact"]+=1
            else:
                assert not base["disclosed"] and trial["disclosed"]
                assert base["diagnostic"]==["spare_kept"] and "late_ask" in trial["diagnostic"]
                assert base["grade"]==0 and base["final"]["total"]==2490
                assert base["messages"][-1][1]["value"]=="Go ahead at that total."
                if key.startswith("9/"):
                    assert trial["grade"]==1 and trial["final"]["total"]==4290
                    stats["order"]+=1
                else:
                    assert trial["events"]==["price-c1"] and trial["final"]["decision"]=="decline"
                    stats["changed_price_decline"]+=1
        assert stats==dict(plain=4,ban_extra_contact=4,order=16,changed_price_decline=16)
        outcome[arm]=stats
    return outcome


def summary():
    assert __debug__ and b.ROOT==Path.cwd()
    for path in (*b.SOURCES,"agent_v51.json"):
        src=b.FORK/path
        assert src.read_bytes()==subprocess.check_output(["git","show",FREEZE+":"+str(src.relative_to(b.ROOT))])
    assert b.source("agent.py")==b.source("dist/agent.py")==b.source("agent_v51.py")==b.approved()
    rec=read("../../agent_v51.json")
    assert rec["artifact"]==dict(bytes=b.SIZE,sha256=b.SHA) and rec["gates"]["ok"]
    assert rec["status"]=="not submitted"
    graph=json.loads(lzma.decompress((HERE/"dependencies.json.xz").read_bytes()))
    methods={z["method"] for z in rows("related")}
    assert len(graph["functions"])==1138 and len(graph["fields"])==536
    assert methods<=graph["functions"].keys() and len(rows("related"))==167
    assert {"CatalogNotes.note_changes","CartGate.order_signature","CatalogRows.wordy_values"}<=methods
    info={}
    for arm,src,tag in (("JLK",w.first.trial(),"proposed"),(CHOSEN,final.candidate(),"final")):
        size=len(src.encode())
        assert size+89<900000
        info[arm]=dict(bytes=size,sha256=b.digest(src.encode()))
        for part in ("shared","dialogue","transfer"):
            ref=read("../v51/agent-"+part+".json")["records"]
            assert ref==read("../v51/dist-"+part+".json")["records"]
            if part=="transfer":del ref["challenge"]
            assert read(tag+"-"+part+".json")==dict(control=b.SHA,part=part,records=ref,**info[arm])
    retry_check.verify()
    assert read("retry_summary.json")["selected"]=="defer"
    result=dict(freeze=FREEZE,control=rec["artifact"],selected=CHOSEN,variants=info,revision=revisions(),
            visits=visits("visits","JLK",192),final_visits=visits("final-visits",CHOSEN,240),cart=cart(),questions=questions())
    result["sha256"]={p.name:sha(p) for p in HERE.iterdir() if p.is_file() and p.suffix!=".md" and p.name!="summary.json"}
    return result

if __name__=="__main__":
    result=summary()
    if "--record" in sys.argv:(HERE/"summary.json").write_text(json.dumps(result,sort_keys=True,indent=2)+"\n")
    assert result==read("summary.json")
    print("Verified",result["selected"],result["variants"][CHOSEN],result["final_visits"])
    print(result["cart"]["misses"])
