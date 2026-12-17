"""Inspect successful and missed single-item decisions at the same transport boundaries."""
from pathlib import Path
import json,runpy,sys
HERE=Path(__file__).resolve().parent
B=runpy.run_path(str(HERE/"basket-history-Codex.py"))
G,I,R=B["G"],B["I"],B["R"]
pins=json.loads((HERE/"sources-Codex.json").read_bytes())["trials"]


def observe(path,ep,disk,rows,clock,states):
    lib=I["LIB"]
    replay=lib["replay"]
    events=[]
    actions=disk["canonical_calls"]
    def wrap(helper,version,records,episode):
        cls=helper["run"].__globals__["module_for"](version).Loom
        old=cls.act
        def act(self,name,args,preview=False):
            if (not preview and self.step<len(actions) and disk["calls"][self.step]==dict(name=name,args=args)
                    and actions[self.step]["name"] in ("put_quantity","submit_purchase")):
                c=actions[self.step]
                a=G["shadow"](self)
                stack=[]
                frame=sys._getframe(1)
                while frame and len(stack)<9:
                    if frame.f_locals.get("self") is self:stack.append(frame.f_code.co_name)
                    if frame.f_code.co_name=="agent_main":break
                    frame=frame.f_back
                held=a.held_cart()
                involved=set(held)
                if c["name"]=="put_quantity":involved.add(c["args"]["article"])
                candidates=a.proven_candidates(1)
                needs=[s for owner,s in a.needs_now() if owner==1]
                tested=[dict(line=i,price=a.price_of(i),held=i in held,opened=i in a.full,
                         available=a.review_available(i,1),proof=a.line_proven(i,1),
                         failed=[s for s in needs if not a.need_holds(i,s,True)]) for i in sorted(involved)]
                events.append(dict(step=a.step+1,action=c["name"],remaining=a.left(),stack=stack,
                    objective=a.item_pick(1),active=needs,lines=tested,pool=len(candidates),
                    lowest=a.price_of(candidates[0]) if candidates else None))
            return old(self,name,args,preview)
        cls.act=act
        try:return replay(helper,version,records,episode)
        finally:cls.act=old
    lib["replay"]=wrap
    try:out=I["trace"](path,ep,disk,rows,clock,states)
    finally:lib["replay"]=replay
    out.pop("states",None)
    assert out["exact"] and [t["step"] for t in events]==[n for n,c in enumerate(actions,1) if c["name"] in ("put_quantity","submit_purchase")]
    return out,events


def main(archive,root):
    sources=[root/(k+".py") for k in ("base","dtos")]
    for p in sources:assert I["sha"](p)==pins[p.stem]["sha256"]
    singles=json.loads((HERE/"singles-Codex.json").read_bytes())["episodes"]
    tasks={r["task"] for r in singles if r["ordered"] and not r["correct"]}
    assert len(tasks)==6
    out=[]
    for cell in ("smoke-single","AE"):
        for native,ep,disk,rows in R["records"]("v29",archive,cell):
            if ep["task"] not in tasks:continue
            key=cell,ep["task"]
            gold=G["GOLD"][key]
            clock=gold["clock"]=="provider estimate"
            rows.sort(key=lambda c:c["call"])
            expected={k:v for k,v in gold["v29"].items() if k!="observed"}
            original=I["trace"](native,ep,disk,rows,clock)
            states=original.pop("states")
            assert original==expected and original["exact"] and I["sha"](native)==G["C"]["PIN"]
            for p in sources:
                plain=I["trace"](p,ep,disk,rows,clock,states)
                plain.pop("states",None)
                assert plain==original
                measured,events=observe(p,ep,disk,rows,clock,states)
                assert {k for k in original if measured.get(k)!=original[k]}<={"events","previews"}
                if p.stem=="base":control=events
                else:assert events==control
            out.append(dict(cell=cell,task=ep["task"],credit=gold["credited"],decisions=control))
    assert len(out)==12
    return dict(control=pins["base"]["sha256"],dtos=pins["dtos"]["sha256"],episodes=out)


if __name__=="__main__":
    assert __debug__
    print(json.dumps(main(Path(sys.argv[1]),Path(sys.argv[2])),indent=1))
