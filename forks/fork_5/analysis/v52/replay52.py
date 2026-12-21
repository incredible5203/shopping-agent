"""Replay the release on each physical program with the frozen v51 and v52 controls."""
from pathlib import Path
from unittest.mock import patch
import csv
import json
import sys
import types
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/"v51")]
import pin52 as b
import replay51 as old
from replay51 import digest

def read(name):return json.loads((b.Q/name).read_bytes())
def rows(name):
    with (b.Q/(name+".csv")).open() as f:
        return [r for r in csv.DictReader(f) if r["arm"]==b.FINAL]

def same(data,name):
    control=rows(name)
    assert len(control)==len(data),(name,len(control),len(data))
    for r,z in zip(data,control,strict=True):
        assert {k:str(v) for k,v in dict(arm=b.FINAL,**r).items()}==z,(name,r,z)
    return dict(count=len(data),digest=digest(control))

def expected():
    data=old.expected()
    for part in ("shared","dialogue","transfer"):
        frozen=data[part].copy()
        if part=="transfer":frozen.pop("challenge")
        assert read("final-"+part+".json")==dict(part=part,records=frozen,bytes=b.SIZE,sha256=b.SHA,control=b.BASE)
    data["states"]={k:dict(count=len(rows(k)),digest=digest(rows(k))) for k in ("wording-overlap","wording","consent")}
    data["visits"]=dict(count=len(rows("final-visits")),digest=digest(rows("final-visits")))
    return data

def states(path):
    p=b.planning()
    import consent52
    import start_jasmine as stub
    proxy=types.ModuleType("src.agent.proxy_client")
    proxy.ProxyClient=stub.Proxy
    m=types.ModuleType("physical"+b.FINAL)
    with patch.dict(sys.modules,{"src.agent.proxy_client":proxy,m.__name__:m}):
        exec(compile(path.read_bytes(),str(path),"exec",dont_inherit=True),m.__dict__)
        data=[]
        for label,sample in (("fixed",p.w.old.revisions(m)),("new",p.w.q.d.examples(m)),("changed",p.w.q.overlap(m))):
            for r in sample:
                data.append(dict(panel=label,key=r["key"],kind=r["kind"],correct=r["correct"],
                        parsed=r.get("parsed",r.get("normalized")),words=r.get("second",r.get("words")),
                        expected=r["expected"],observed=r.get("observed",r.get("actual")),revision=r.get("revision","")))
        return {"wording-overlap":same(data,"wording-overlap"),
                "wording":same(list(p.w.probes(m)),"wording"),"consent":same(list(consent52.probes(m)),"consent")}

def visits(path,lab):
    p=b.planning()
    v=p.visits52
    # Keep the harness's simulated visits, but resolve its temporary path to the physical program.
    load=v.b.planning().load
    drivers=v.b.planning().drivers
    actual=[]
    def physical(t,tmp):
        assert tmp.read_bytes()==path.read_bytes()
        actual.append(str(path))
        return load(t,path)
    def observe(lab):
        t,x,y=drivers(lab)
        original=t.h.run_one
        def call(*args,**kwargs):
            assert Path(kwargs["source"]).read_bytes()==path.read_bytes()
            kwargs["source"]=str(path)
            return original(*args,**kwargs)
        shadow=types.SimpleNamespace(**vars(t))
        shadow.h=types.SimpleNamespace(**vars(t.h))
        shadow.h.run_one=call
        return shadow,x,y
    with patch.multiple(v.b.planning(),load=physical,drivers=observe):
        batch=v.run(lab,(b.FINAL,),lambda arm:path.read_text(),expanded=True)
    assert actual==[str(path)]
    for row in batch:assert row.pop("arm")==b.FINAL
    return same(batch,"final-visits")

def run(name,lab,part):
    assert b.source(name)==b.approved()
    path=b.FORK/name
    if part=="transfer":
        with patch.multiple(old.b,source=b.source,approved=b.approved,SHA=b.SHA):
            result=old.transfer(path,lab)
    elif part=="shared":result=old.shared(path,lab,b.SHA)
    elif part=="dialogue":result=old.dialogue(path,lab)
    elif part=="visits":result=visits(path,lab)
    else:
        assert part=="states"
        result=states(path)
    assert result==expected()[part] and b.source(name)==b.approved()
    return dict(source=name,sha256=b.SHA,records=result)

if __name__=="__main__":
    assert __debug__ and Path.cwd()==b.ROOT
    name,lab,part=sys.argv[1:4]
    data=run(name,Path(lab).resolve(),part)
    out=HERE/(("agent" if name=="agent.py" else "dist")+"-"+part+".json")
    if "--record" in sys.argv:
        assert name in b.SOURCES[:2]
        out.write_text(json.dumps(data,sort_keys=True,indent=1)+"\n")
    if name in b.SOURCES[:2]:assert data==json.loads(out.read_bytes())
    print(name,part,"verified",flush=True)
