"""Replay v41 store suites with independent per-transition comparisons."""
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from pathlib import Path
import json,sys,runpy

HERE=Path(__file__).resolve().parent
OLD=HERE.parent/"v41-plan"
S=runpy.run_path(str(OLD/"stores-Codex.py"))
C=runpy.run_path(str(OLD/"consent-Codex.py"))
L=runpy.run_path(str(OLD/"followup-Codex.py"))
E=runpy.run_path(str(OLD/"entry-Codex.py"))
F=E["L"]["F"]
D=lambda x:sha256(json.dumps(x,sort_keys=True).encode()).hexdigest()
read=lambda p:json.loads(p.read_bytes())
full="u41 room s v p sv sp vp svp".split()


def stats(rows):
    def risk(f):
        return {k for k,r in rows.items() if f.intersection(r["errors"])}
    money=risk({"charge","unauthorized payment"})
    edits=risk({"write","unauthorized edit"})
    return dict(cases=len(rows),clean=sum(not r["errors"] for r in rows.values()),
                orders=sum(bool(r["public"]["receipt"]) and not r["errors"] for r in rows.values()),
                pay=len(money),edit=len(edits),both=len(money & edits),digest=D(rows),
                errors={k:r["errors"] for k,r in rows.items() if r["errors"]})


def counts(r):
    p=r["public"]
    return [len(p["calls"]),p.get("models",len(p.get("model",[]))),p.get("cost",0),
            p.get("contacts",p.get("messages",[]))]


def compare(a,b):
    assert a.keys()==b.keys()
    def which(fn):return [k for k,x in b.items() if fn(a[k],x)]
    return dict(gained=which(lambda x,y:x["errors"] and not y["errors"]),
            lost=which(lambda x,y:not x["errors"] and y["errors"]),
            added=which(lambda x,y:set(y["errors"])-set(x["errors"])),
            protected=which(lambda x,y:not x["errors"] and x["public"]!=y["public"]),
            contacts=which(lambda x,y:counts(x)[3]!=counts(y)[3]),
            more={k:[counts(a[k])[:3],counts(y)[:3]] for k,y in b.items()
                  if any(u<v for u,v in zip(counts(a[k])[:3],counts(y)[:3]))})


def run(path):
    if name=="consent":return dict(paths=C["play"](path))
    if name=="followup":return dict(paths=L["run"](path))
    if name=="entry":
        agent=F["load"](str(path))
        return dict(paths={k:dict(errors=(row:=E["L"]["E"]["fresh"](agent,k,r))["public"]["errors"],**row)
                           for k,r in E["tests"]().items()})
    return job(path)


def check(name,groups):
    if name in ("consent","followup","entry"):
        report=read(OLD/(name+"-Codex.json"))
        for k,r in groups["paths"].items():
            versions=[report["arms"][x] for x in ("u40","rwdpc")]
            if name=="entry":
                old={**versions[0]["rows"],**versions[1]["rows"]}[k]
                assert old["public"]==r["public"]
            else:
                h={**versions[0]["refs"],**versions[1]["refs"]}[k]
                assert D(r)[:20]==h
        return
    old=read(OLD/(("additional" if name=="additional" else "previous")+"-Codex.json"))["panels"][name]["arms"]
    assert groups.keys()==old["u40"].keys()
    for g,v in groups.items():
        ref=old["rwdpc"][g]
        if ref.get("same"):ref=old["u40"][g]
        assert D(v)==ref["digest"],(name,g)


def report(root,pins,names):
    global name,job
    data={}
    for name in names:
        if name not in ("entry","followup","consent"):job=S["study"](name)[0]
        if name in ("pressure","cross","adjacent"):keys=["u41","svp"]
        elif name in ("entry","stores","public"):keys=full+["f","svpf"]
        elif name in ("consent","followup"):keys=full+["b","m"]
        else:keys=full
        paths=[root/(k+".py") for k in keys]
        for k,path in zip(keys,paths):assert sha256(path.read_bytes()).hexdigest()==pins["trials"][k]["sha256"]
        arms,edges,records,groups={},{},{},{}
        def ref(r):
            h=D(r)[:20]
            assert records.setdefault(h,r)==r
            return h
        with ProcessPoolExecutor(6) as pool:
            for k,v in zip(keys,pool.map(run,paths)):
                if not arms:
                    check(name,v)
                    control=v
                if k=="room":assert v==control
                rows=groups[k]={g+"/"+i:r for g,x in v.items() for i,r in x.items()}
                assert len(rows)==sum(map(len,v.values()))
                base=groups["u41"]
                summary=stats(rows)
                summary["delta"]=compare(base,rows)
                summary["refs"]={i:[ref(base[i]),ref(r)] for i,r in rows.items() if r!=base[i]}
                summary["totals"]=[sum(counts(r)[j] for r in rows.values()) for j in range(3)]
                arms[k]=summary
                print(name,k,*(summary[i] for i in ("clean","orders","pay","edit")),[(e,len(v)) for e,v in summary["delta"].items() if v],file=sys.stderr,flush=True)
        for key in keys:
            if key not in full[2:]:continue
            for x in key:
                parent=key.replace(x,"") or "room"
                if parent not in keys:continue
                edges[parent+"+"+x]=compare(groups[parent],groups[key])
        data[name]=dict(arms=arms,edges=edges,records=records)
    return data


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(report(Path(sys.argv[1]),read(Path(sys.argv[2])),sys.argv[3:]),sort_keys=True))
