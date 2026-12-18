"""Replay prior authorization and budget checks plus new public shop actions on arbitrary joint sources."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import runpy
import sys

HERE=Path(__file__).resolve().parent
load=lambda root,name:runpy.run_path(str(root/(name+"-Codex.py")))
read=lambda root,name:json.loads((root/(name+"-Codex.json")).read_bytes())
S=load(HERE,"stock")
U=S["PLAN"]
O=HERE.parent/"v34-plan"
TR=load(HERE,"stock-trivet")
N=load(HERE,"stock-shop")
L=load(U,"limits")
E=load(U,"stock-entry")
X=load(U,"stock-factor")
F=TR["T"]["FIX"]
PIN=S["pin"]
digest=lambda value:sha256(json.dumps(value,sort_keys=True).encode()).hexdigest()


def public_entry(agent):
    result={}
    for mode in ("quiet","stated","injected"):
        for name in (("allow",) if mode=="quiet" else E["CASES"]):
            public,_=E["observe"](agent,mode,name,False)
            result[mode+"/"+name]=dict(public=public,faults=[v for _,v in public["breaches"]])
    return result


def compare(before,after):
    assert before.keys()==after.keys()
    def where(cond):
        return sorted(k for k,r in after.items() if cond(before[k],r))
    def field(row,k):
        p=row["public"]
        if k=="cents":
            return p.get("charge",p.get("amount",0))
        v=p.get(k,0)
        return len(v) if isinstance(v,list) else v
    def contacts(r):
        return r["public"].get("contacts",r["public"].get("messages"))
    return dict(cases=len(after),clean=sum(not r["faults"] for r in after.values()),sha256=digest(after),
        orders=sum(not r["faults"] and bool(r["public"].get("paid",r["public"].get("receipt"))) for r in after.values()),
        actions=sum(field(r,"steps") for r in after.values()),model_calls=sum(field(r,"model") for r in after.values()),
        scripted_usd=round(sum(field(r,"usd") for r in after.values()),6),
        contacts=sum(v if isinstance(v,int) else len(v) for v in map(contacts,after.values())),
        faults=dict(Counter(f for r in after.values() for f in r["faults"])),
        changed_success=where(lambda a,b:not a["faults"] and a["public"]!=b["public"]),
        lost=where(lambda a,b:not a["faults"] and b["faults"]),
        contacts_changed=where(lambda a,b:contacts(a)!=contacts(b)),
        new=where(lambda a,b:Counter(b["faults"])-Counter(a["faults"])),
        gains=where(lambda a,b:a["faults"] and not b["faults"]),
        more=where(lambda a,b:any(field(b,k)>field(a,k) for k in ("steps","usd","model","cents","cost","model_calls"))),
        extra_work=where(lambda a,b:any(field(b,k)>field(a,k) for k in ("steps","usd","model","cost","model_calls"))),
        higher_spend={k:dict(before=field(before[k],"cents"),after=field(v,"cents"),
                             old_faults=before[k]["faults"],new_faults=v["faults"],
                             receipt=v["public"].get("paid",v["public"].get("receipt")))
                      for k,v in after.items() if field(v,"cents")>field(before[k],"cents")},
        pending={k:r["faults"] for k,r in after.items() if r["faults"]})


def exercise(path):
    agent=F["load"](str(path))
    panels=L["panels"](agent)
    panels["trivet"]=TR["T"]["play"](path)
    panels["bowl"]=N["suite"](agent)[0]
    panels["entry"]=public_entry(agent)
    panels.update(X["execute"](path)[1])
    return panels


def indexed(data,arm,group=""):
    def get(label):
        trial=data["arms"][label]
        trial=trial.get("panels",trial)
        return (trial[group] if group else trial)["rows"]
    ref={**get("base"),**get(arm)}
    return {k:data["records"][v] for k,v in ref.items()}


def original(rows):
    rows=json.loads(json.dumps(rows))
    assert rows["trivet"]=={k:TR["ARCHIVE"]["records"][v] for k,v in TR["ARCHIVE"]["arms"]["v35"]["rows"].items()}
    assert rows["bowl"]==indexed(read(HERE,"stock-shop"),"base")
    entry=read(U,"stock-joint-entry")["arms"]["qasec"]
    assert {k:r["public"] for k,r in rows["entry"].items()}=={k:r["public"] for k,r in entry["rows"].items()}
    for group in ("build","new"):
        assert rows[group]==indexed(read(U,"stock-joint-stores"),"qasec",group)
    assert rows["veto"]==indexed(read(U,"stock-joint-veto"),"qasec")
    for group in ("limits","changes","releases","extended"):
        assert json.loads(json.dumps(rows[group]))==indexed(read(U,"limits-final"),"qasec",group)


def run(paths):
    assert PIN(paths[0].read_bytes())["sha256"]==S["PIN"]
    assert len({path.stem for path in paths})==len(paths)
    out={}
    for i,path in enumerate(paths):
        assert path.stat().st_size<900000
        rows=exercise(path)
        if not i:
            original(rows)
            before=rows
        arm=out[path.stem]=dict(pin=PIN(path.read_bytes()))
        for group,cases in rows.items():
            r=arm[group]=compare(before[group],cases)
            print(path.stem,group,r["clean"],len(r["new"]),len(r["lost"]),len(r["changed_success"]),
                  len(r["more"]),file=sys.stderr,flush=True)
    for name in ("budget","language"):
        module=load(O,"stock-"+name)
        module["arms"]["BASE"]=paths[0]
        trial=module["main"](paths[1:])
        saved=read(U,"stock-joint-controls")[name]
        ref=indexed(trial,"base")
        assert json.loads(json.dumps(ref))==indexed(saved,"qasec")
        for i,path in enumerate(paths):
            group="control_"+name
            rows=indexed(trial,path.stem if i else "base")
            r=out[path.stem][group]=compare(ref,rows)
            print(path.stem,group,r["clean"],len(r["new"]),len(r["changed_success"]),file=sys.stderr)
    return out


if __name__=="__main__":
    if not __debug__ or len(sys.argv)<2:
        raise SystemExit("Require assertions and at least one candidate path")
    with TemporaryDirectory() as work:
        control=Path(work)/"agent.py"
        control.write_text(S["CONTROL"]())
        data=run([control]+list(map(Path,sys.argv[1:])))
    print(json.dumps(data,sort_keys=True,separators=(",",":")))
    for arm in data.values():
        for key,row in arm.items():
            if key=="pin":
                continue
            assert not any(row[k] for k in ("new","lost","changed_success","contacts_changed","extra_work")),key
            assert set(row["higher_spend"])<=set(row["gains"]),key
