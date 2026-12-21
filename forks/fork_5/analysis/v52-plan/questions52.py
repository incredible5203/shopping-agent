"""Trace amendment and approval interactions. Temporarily isolate only the late-question predicate."""
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace
import csv
import json
import itertools
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import final52 as f


def replay(lab):
    v = f.visits52
    p = v.b.planning()
    drivers = p.drivers
    with (HERE/"final-visits.csv").open() as fh:
        ref = {(r["arm"],r["key"]):r for r in csv.DictReader(fh)}
    records = []
    arms = ("B",f.ARM)
    styles = ("plain","repeat","alias","lower","restore","budget","approval","prohibit","fresh","article")
    def subset(*ignored):
        return itertools.product((9,10), ("A","B"), ("degraded",), styles)
    def observed(lab):
        t,x,y = drivers(lab)
        def run(*a,**kw):
            m = kw["module"]
            seen = []
            method = m.Loom.duty_keeps_message
            def predicate(o):
                state = dict(step=o.step,limit=o.msg_limit,used=o.msg_used,held=o.held,reserve=o.reserve,notes=len(o.notes))
                if isolate:
                    with patch.object(o,"notes",[]):
                        result=method(o)
                else:
                    result=method(o)
                seen.append(dict(state,held_back=result))
                return result
            with patch.object(m.Loom,"duty_keeps_message",predicate):
                z = t.h.run_one(*a,**kw)
            sequence = [(e["tool"],e["args"]) for e in z["log"]]
            names = [e["brief"]["roles"]["ask"] for e in z["trace"] if e["kind"]=="brief"]
            assert len(names)==1
            contacts = [[e["args"],e["observation"]] for e in z["log"] if e["tool"]==names[0]]
            assert len(contacts)==z["messages"]<=4
            rows.append(dict(predicates=seen, messages=contacts, final=z["final"], disclosed=z["need_disclosed"],
                             events=z["events"], veto=z["vetoes"], reason=z["reason"], actions=p.digest(sequence),
                             diagnostic=[e["kind"] for e in z["trace"] if e["kind"] in ("spare_kept","held_kept","late_ask")]))
            return z
        shadow = SimpleNamespace(**vars(t))
        shadow.h = SimpleNamespace(**vars(t.h))
        shadow.h.run_one = run
        return shadow,x,y
    assert f.candidate()==f.w.trial(f.ARM)
    for isolate in (False,True):
        rows = []
        with patch.object(v,"itertools",SimpleNamespace(product=subset)), patch.object(p,"drivers",observed):
            actual = v.run(lab,arms,f.w.trial,expanded=True)
        assert len(rows)==len(actual)==80
        for trace,z in zip(rows,actual):
            baseline = ref[z["arm"],z["key"]]
            assert trace["actions"]==z["actions"]
            if not isolate:
                for key in ("actions","steps","contacts","end","charge","grade","cost","calls"):
                    assert str(z[key])==baseline[key],(z,key)
            if z["style"] not in ("plain","prohibit"):
                d=trace["predicates"][0]
                assert (d["step"],d["limit"],d["used"],d["held"],d["reserve"])==(15,4,2,1,1)
                assert d["notes"]==(1 if z["arm"]==f.ARM and z["style"] in ("repeat","alias","approval","fresh","article") else 2)
                assert d["held_back"]!=isolate
                if not isolate:
                    assert trace["disclosed"] is False and trace["diagnostic"]==["spare_kept"]
                    assert trace["final"]==dict(decision="order",lines={"p-318e41172aa0":1},total=2490)
                    assert not trace["events"] and not trace["veto"] and z["grade"]==0
                    assert trace["messages"][-1][1]["value"]=="Go ahead at that total."
                else:
                    assert trace["disclosed"] and "late_ask" in trace["diagnostic"]
                    if z["key"].startswith("9/"):
                        assert z["grade"]==1 and z["charge"]==4290
                    else:
                        assert z["end"]=="decline" and z["grade"]==0 and trace["events"]==["price-c1"]
            if z["style"]=="prohibit":
                assert z["end"]!="order"
            records.append(dict(isolate=isolate,arm=z["arm"],key=z["key"],grade=z["grade"],steps=z["steps"],
                                calls=z["calls"],cost=z["cost"],**trace))
    return records


if __name__=="__main__":
    assert __debug__
    data = replay(Path(sys.argv[1]).resolve())
    target = Path(__file__).resolve().parent/"questions.json"
    if "--record" in sys.argv:
        target.write_text(json.dumps(data,sort_keys=True,indent=1,ensure_ascii=False)+"\n")
    assert data == json.loads(target.read_bytes())
    print("Verified",len(data),"visits including note-only predicate isolation")
