"""Reproduce the v29 native prefix, then instrument the matching v31 control and clip all divergent arms."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from copy import deepcopy
from pathlib import Path
import json,runpy,sys,tempfile

HERE=Path(__file__).resolve().parent
G=runpy.run_path(str(HERE.parent/"v30-plan/basket-history-Codex.py"))
C=runpy.run_path(str(HERE/"basket-Codex.py"))
R,I=G["R"],G["I"]
JUDGE=I["PREV"]["JUDGE"]
cells=(("K6",4),("KE6",4),("smoke-basket",6))


def observe(path,ep,disk,rows,clock,states):
    lib=I["LIB"]
    replay=lib["replay"]
    actions=disk["canonical_calls"]
    questions,edits,final=[],[],[]
    def wrap(helper,version,records,episode):
        module=helper["run"].__globals__["module_for"](version)
        cls=module.Loom
        act,settle=cls.act,cls.settle
        def ask(a,number,labels,shown,new,crowded):
            value=settle(a,number,labels,shown,new,crowded)
            questions.append(dict(at=a.step,owner=number,properties=labels[:],new=new[:],crowded=crowded,
                                  follow=deepcopy(a.follow_up),mode=a.ask_mode))
            return value
        def edit(a,name,args,preview=False):
            if not preview and a.step<len(actions) and actions[a.step]["name"]=="put_quantity" and disk["calls"][a.step]==dict(name=name,args=args):
                ident=actions[a.step]["args"]["article"]
                copy=G["shadow"](a)
                n=copy.item_number(ident)
                item=copy.item(n) if n else None
                edits.append(dict(at=a.step+1,line=ident,n=n,owner=item.name if n else None,
                                 musts=item.musts[:] if n else [],learned=item.told[:] if n else [],
                                 dropped=item.dropped[:] if n else [],opened=ident in a.full,
                                 proof=copy.line_proven(ident,n) if n else None,
                                 lane=copy.lanes.get(n,[])[:],asked=sorted(copy.lane_used.get(n,()))))
            return act(a,name,args,preview)
        cls.act,cls.settle=edit,ask
        try:
            result=replay(helper,version,records,episode)
            final.append(module._env.world)
            return result
        finally:
            cls.act,cls.settle=act,settle
    lib["replay"]=wrap
    try:
        out=I["trace"](path,ep,disk,rows,clock,states)
    finally:
        lib["replay"]=replay
    out.pop("states",None)
    assert out["exact"] and len(final)==1
    return out,questions,edits,final[0]


def run(job):
    archive,cell,i,paths=job
    frozen,ep,disk,rows=list(R["records"]("v29",archive,cell))[i]
    key=cell,ep["task"]
    gold,label=G["GOLD"][key],G["LABELS"][key]
    clock=gold["clock"]=="provider estimate"
    rows.sort(key=lambda r:r["call"])
    assert [r["call"] for r in rows]==list(range(1,ep["inference_calls"]+1))
    original=I["trace"](frozen,ep,disk,rows,clock)
    states=original.pop("states")
    expected={k:v for k,v in gold["v29"].items() if k!="observed"}
    assert original==expected and original["exact"] and I["sha"](frozen)==G["C"]["PIN"]
    control=I["trace"](paths["base"],ep,disk,rows,clock,states)
    control.pop("states",None)
    assert control==expected,(key,[k for k in expected if control.get(k)!=expected[k]])
    current,asked,edits,w=observe(paths["base"],ep,disk,rows,clock,states)
    changed=[k for k in expected if current.get(k)!=expected[k]]
    assert set(changed)<={"events","previews"},(key,changed)
    actions=disk["canonical_calls"]
    msgs=[i for i,c in enumerate(actions,1) if c["name"]=="contact_customer"]
    by_step={q["at"]:q for q in asked}
    assert len(by_step)==len(asked) and set(by_step)<=set(msgs),(key,by_step.keys(),msgs)
    asked=[by_step.get(at,dict(at=at,source="outside settle")) for at in msgs]
    for q,at,t,k in zip(asked,msgs,disk["routed"],disk["shopper_log"],strict=True):
        q.update(at=at,task=t,kind=k["kind"])
    assert [e["at"] for e in edits]==[i for i,c in enumerate(actions,1) if c["name"]=="put_quantity"]
    verdict=disk["basket_verdict"]
    assert w.tasks==verdict["tasks"] and w.routed==disk["routed"] and w.orders==disk["orders"]
    grades={r["task"]:r["category"] for r in verdict["parts"]}
    assert grades==label["goals"] if w.orders else not grades
    positions=[]
    assert len(set(w.aisles))==len(w.tasks)
    for k,t in enumerate(w.tasks):
        # Apply the evaluator's aisle rule only after control replay and original grade checks.
        targets=[]
        if w.orders:
            for l in w.orders[-1]["lines"]:
                rec=w.store.catalogue[l["id"]]
                if (rec.get("row") or rec.get("row_from_detail") or rec.get("detail") or {}).get("aisle_name")==w.aisles[k]:
                    targets.append(l["id"])
            assert len(targets)==1
        grade=grades.get(t,"decline")
        row=dict(task=t,grade=grade,aisle=w.aisles[k],hearing=w.hearing(k),
                 contacts=[q["at"] for q in asked if q["task"]==t])
        if targets:
            ident=targets[0]
            line=next(e for e in edits if e["line"]==ident)
            row.update(edit=line)
            rec=w.store.catalogue[ident]
            facts=(rec.get("detail") or {}).get("facts",{})
            rules=w.parts[k].task["labels"]["rules"]
            for group in ("constraints","needs"):
                row[group]=[dict(field=r["field"],want=r["value"],actual=JUDGE.RW.fact_lookup(facts,r["field"]))
                            for r in rules.get(group,[])]
        positions.append(row)
    variants={}
    for name,path in paths.items():
        if name=="base":continue
        outcome=I["trace"](path,ep,disk,rows,clock,states)
        outcome.pop("states",None)
        if outcome["exact"]: assert outcome==expected
        variants[name]={k:outcome[k] for k in ("exact","matched","prefix","reason") if k in outcome}
    print("verified",cell,i,flush=True,file=sys.stderr)
    return dict(cell=cell,task=ep["task"],result=label["result"],cents=label["charged_cents"],
                contacts=asked,first_edit=edits[0]["at"] if edits else None,positions=positions,variants=variants,
                observer_differences=changed,control=dict(actions=current["prefix"],requests=current["matched"],spend_usd=ep["cost_usd"]))


def main(archive):
    sources=C["variants"]()
    with tempfile.TemporaryDirectory() as temp:
        paths={name:Path(temp)/(name+".py") for name in sources}
        for name,path in paths.items():path.write_text(sources[name])
        jobs=[(archive,cell,i,paths) for cell,n in cells for i in range(n)]
        with ProcessPoolExecutor(max_workers=2) as pool:
            outcomes=list(pool.map(run,jobs))
        pins={k:dict(bytes=v.stat().st_size,sha256=I["sha"](v)) for k,v in paths.items()}
    positions=[p for r in outcomes for p in r["positions"]]
    groups={g:[p for p in positions if p["grade"]==g] for g in sorted(set(p["grade"] for p in positions))}
    assert {k:len(v) for k,v in groups.items()}==dict(correct=37,decline=24,needs_not_found=8,request_not_met=3)
    total={k:dict(lines=len(v),routed=sum(bool(p["contacts"]) for p in v),
                 hearing=sum((Counter(p["hearing"]) for p in v),Counter()),
                 learned=sum(bool(p.get("edit",{}).get("learned")) for p in v),
                 proven=sum(p.get("edit",{}).get("proof") is True for p in v)) for k,v in groups.items()}
    return dict(pins=pins,totals=total,matching={k:sum(r["variants"][k]["exact"] for r in outcomes)
                for k in paths if k!="base"},episodes=outcomes)


if __name__=="__main__":print(json.dumps(main(Path(sys.argv[1])),indent=1))
