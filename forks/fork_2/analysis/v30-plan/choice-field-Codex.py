"""One-way property-name interventions at a verified first offer. No continuation."""
from pathlib import Path
import json,runpy,sys

HERE=Path(__file__).resolve().parent
H=runpy.run_path(str(HERE/"choice-history-Codex.py"))
R,A,LIB=H["R"],H["A"],H["LIB"]


class AtOffer(BaseException):
    pass


def branch(ep, disk, rows, expected, target):
    original=LIB["replay"]
    values={}
    def instrument(helper, slot, records, current):
        m=helper["run"].__globals__["module_for"](slot)
        cls=m.Loom
        old=cls.offer_choices
        def observe(a,lines=None):
            pending=list(a.choice_due())
            if not pending:return old(a,lines)
            assert pending==target["due"] and a.step==target["step"] and len(a.full)==target["full"]
            anchor=pending[0]
            direct=[n for n,item in enumerate(a.items,1) if len(a.items)==1 or m._spelled(item.name)<=m._spelled(anchor)]
            values.update(owners=direct,step=a.step,full=len(a.full),before_contacts=a.msg_used)
            index=1 if len(a.items)==1 else 4
            i=a.items[index-1]
            if not direct:
                full=anchor.replace("cola",i.name)
                values["full_subject"]=[n for n,x in enumerate(a.items,1) if m._spelled(x.name)<=m._spelled(full)]
            original_needs=i.musts[:]
            values["needs"]=original_needs
            matching=[k for k,v in enumerate(original_needs) if v in ("closure: slip-on","fastening: slip-on","dietary: sugar free","dietary need: sugar free","sugar: sugar free")]
            assert len(matching)==1
            base=original_needs[matching[0]]
            value=base.split(": ",1)[1]
            labels={"slip-on":("fastening","closure"), "sugar free":("sugar","dietary","dietary need")}[value]
            order=[base]+[k+": "+value for k in labels if k+": "+value!=base]+[base]
            result=[]
            start=a.env.count
            for need in order:
                i.musts[matching[0]]=need
                result.append([need,len(a.proven_candidates(index))])
            assert result[0]==result[-1] and start==a.env.count
            if direct:
                assert target["candidates"]==[[index,result[0][1]]]
            values.update(confirmed=result[0],alternatives=result[1:-1],store_calls_delta=a.env.count-start)
            raise AtOffer()
        cls.offer_choices=observe
        return original(helper,slot,records,current)
    LIB["replay"]=instrument
    try:
        A["trace"]("v29",ep,disk,rows,expected["clock"]=="provider estimate")
    except AtOffer:
        return values
    finally:
        LIB["replay"]=original
    raise AssertionError(("first offer probe incomplete",ep["task"]))


def main(root):
    R["PLAN"]["HISTORY"]=A["read"](H["OLD"]/"results-Codex.json")["cells"]
    pending={(r["cell"],r["task"]):r["histories"][0] for r in A["read"](HERE/"choice-history-Codex.json")["episodes"]
             if r["histories"] and r["task"].startswith(("t-fa3dff6e42","t-56b3551396+"))}
    cases=[]
    for group in A["CELLS"]:
        for path,ep,disk,rows in R["records"]("v29",root,group):
            key = group,ep["task"]
            if key not in pending:continue
            assert A["sha"](path)==H["C"]["PIN"]
            rows.sort(key=lambda r:r["call"])
            data=branch(ep,disk,rows,H["EXPECTED"][key],pending[key])
            assert "confirmed" in data and data["store_calls_delta"]==0
            cases.append(dict(group=group,task=ep["task"],**data))
    assert len(cases)==len(pending)==5
    return dict(control=H["C"]["PIN"],cases=cases)


if __name__=="__main__":
    print(json.dumps(main(Path(sys.argv[1])),indent=1))
