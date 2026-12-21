"""Replay the chosen intervention on one physical file, comparing complete per-case records."""
from pathlib import Path
from unittest.mock import patch
import csv
import json
import lzma
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import pin51 as b
sys.path[:0] = [str(b.Q),str(HERE.parent/"v50")]
import transfer50 as inherited
from transfer50 import digest


def read(name):
    return json.loads((b.Q/name).read_bytes())


def rows(table, arm="MEF"):
    with (b.Q/(table+".csv")).open() as f:
        return [r for r in csv.DictReader(f) if r["arm"] == arm]


def compare(actual, prior, label):
    assert len(actual)==len(prior), (label,len(actual),len(prior))
    for a,z in zip(actual,prior):
        assert a==z, (label,a,z)
    print(label,len(prior),flush=True)
    return dict(count=len(prior),digest=digest(prior))


def references():
    data=json.loads(lzma.decompress((b.Q/"shared_final.json.xz").read_bytes()))
    return {k:v["M"] for k,v in data.items() if k != "controls"}


def expected():
    t = read("transfer.json")
    assert t["sha256"] == b.SHA
    assert inherited.summary(inherited.expected()) == t["identical"]
    results={"transfer":dict(identical=t["identical"],extra=t["extra_clauses"],clauses=t["clauses"],
                             challenge=digest(read("../v50/challenge.json")))}
    assert results["transfer"]["challenge"]=="3308c03043f4f095ec1964b4ec02dac5a829eb12d8e77d14b4cf2f31f1b9213b"
    results["shared"] = {k:dict(count=len(v),digest=digest(v)) for k,v in references().items()}
    results["dialogue"] = {k:dict(count=len(v),digest=digest(v)) for k in ("factor","pressure","combined","dispatch")
                           for v in [rows(k)]}
    return results


def transfer(path,lab):
    import challenge50 as ch
    from duties50 import replay
    name = str(path.relative_to(b.FORK))
    # Supply the v51 source verifier and release label. The frozen v50 assertions,
    # full episode records, model schedules and simulator remain unchanged.
    with patch.object(inherited.b,"source",b.source),patch.object(inherited.b,"approved",b.approved), \
            patch.object(inherited.b,"SHA",b.SHA):
        r = inherited.exercise(name,lab)
        assert r.pop("source")==name and r.pop("sha256")==b.SHA
        other=ch.evaluate(name,lab)
        assert other==read("../v50/challenge.json")
        t,_,_=inherited.drivers(lab)
        clauses=list(replay(t,path,"test"))
    return dict(identical=r,extra=len(clauses),clauses=digest(clauses),challenge=digest(other))


def shared(path,lab,expected_sha=b.SHA):
    import shared_final as final
    s=final.s
    s.init(lab)
    old=s.h.load_agent
    loaded=[]
    def physical(tmp,*args,**kwargs):
        assert Path(tmp).read_bytes()==path.read_bytes()
        loaded.append(str(path))
        return old(path,*args,**kwargs)
    ref=references()
    result={}
    with tempfile.TemporaryDirectory() as work, patch.object(final,"trial",lambda arm:path.read_text()), \
         patch.object(s.h,"load_agent",physical):
        dest=Path(work)
        final.collect(lab,dest,[k+"-M" for k in ref])
        for k,r in ref.items():
            obj=json.loads((dest/(k+"-M.json")).read_bytes())
            assert obj["sha256"]==expected_sha==b.digest(path.read_bytes()),k
            assert obj["data"]==r,k
            result[k]=dict(count=len(r),digest=digest(r))
    assert loaded
    return result


def dialogue(path,lab):
    import dialogue51 as d, combined51 as c, pressure51 as p
    s,_=d.bootstrap(lab)
    h=s.shop.f.t.h
    def load():
        return h.load_agent(path,h.Clock(),None)
    def as_csv(r):
        return {k:str(v) for k,v in r.items()}
    m=load()
    first=[as_csv(d.replay(s,m,b.FINAL,"base",key,z)) for key,z in d.cases(s)]
    results=dict(factor=compare(first,rows("factor"),"factor"))
    m=load()
    def forms(field,good,bad):
        return [v.format(field=field,good=good,bad=bad) for v in p.PHRASES]
    boundary=[]
    with patch.object(s,"patterns",forms):
        for i,(pattern,z) in enumerate(p.cases()):
            rec=d.replay(s,m,b.FINAL,"base","boundary/"+str(i),z)
            boundary.append(as_csv(dict(pattern=pattern,**rec)))
    results["pressure"]=compare(boundary,rows("pressure"),"pressure")
    m=load()
    base=m.Loom.split_ends
    issue,act,call=m.Loom.dispatch_issue,m.Loom.act,m._EnvLane.call
    combined,dispatch=[],[]
    def resolve(o,brief):
        if form=="omitted":
            o.roles.pop("refuse",None)
            o.roles.pop("buy",None)
            brief["roles"]=dict(o.roles)
        base(o,brief)
        states.append(sorted(o.unassigned_end))
    def edit(sc):
        if form=="split":
            d.b.planning().store.contracts(sc,"A","paraphrase")
        else:
            c.final.s.transplant(sc, "legacy" if form=="legacy" else "new")
    def capture(o,name,args,terminal=False):
        if name=="CloseVisit":
            sent.append([args,terminal])
        return call(o,name,args,terminal)
    def proof(o,name,args):
        if name=="CloseVisit":
            verified.append(args)
        return issue(o,name,args)
    def proposal(o,name,args):
        if name=="CloseVisit":
            proposed.append([o.step,name in o.unassigned_end])
        return act(o,name,args)
    with patch.object(m.Loom,"split_ends",resolve), patch.object(m.Loom,"dispatch_issue",proof), \
         patch.object(m._EnvLane,"call",capture),patch.object(m.Loom,"act",proposal):
        for form in ("legacy","omitted","split"):
            for key,z in c.select(s):
                states,proposed,verified,sent=[],[],[],[]
                r=d.replay(s,m,b.FINAL,"base",key,z,edit)
                assert len(states)==1
                combined.append(as_csv(dict(store=form,blocked=" ".join(states[0]),**r)))
                if form=="omitted":
                    assert not sent and not verified and proposed and all(v for _,v in proposed)
                    dispatch.append(as_csv(dict(arm=b.FINAL,key=key,proposals=len(proposed),first_at=proposed[0][0],
                          checks=len(verified),sent=len(sent),terminal_flag="",grade=r["grade"],end=r["end"],
                          micro=r["micro"],steps=r["steps"])))
    results["combined"]=compare(combined,rows("combined"),"combined")
    results["dispatch"]=compare(dispatch,rows("dispatch"),"dispatch")
    return results


def run(name,lab,part):
    assert b.source(name)==b.approved()
    result=dict(shared=shared,dialogue=dialogue,transfer=transfer)[part](b.FORK/name,lab)
    assert result==expected()[part] and b.source(name)==b.approved()
    return dict(source=name,sha256=b.SHA,records=result)


if __name__=="__main__":
    assert __debug__
    name,lab,part=sys.argv[1:4]
    data=run(name,Path(lab).resolve(),part)
    out=HERE/(("agent" if name=="agent.py" else "dist")+"-"+part+".json")
    if "--record" in sys.argv:
        assert name in b.SOURCES[:2]
        out.write_text(json.dumps(data,sort_keys=True,indent=1)+"\n")
    if name in b.SOURCES[:2]:
        assert data==json.loads(out.read_bytes())
    print(name,part,"verified",flush=True)
