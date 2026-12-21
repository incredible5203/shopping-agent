"""Independent contrasts for changing a planned attribute, without shipping a second action."""
from pathlib import Path
import itertools
import json
import sys
import tempfile
from collections import Counter
sys.path.insert(0,str(Path(__file__).resolve().parent))
import language53 as lang
from language53 import b,q,controls,HERE

def panel(m):
    items=(("headset","connector type"),("sneakers","shoe size"),("vase","surface"),("folder","fastener"))
    for (name,field),mode in itertools.product(items,("stated","direct")):
        main=(f"I haven't said what {field} I prefer, so ask me before you order." if mode=="stated"
              else f"Ask me about my {field} before buying.")
        for kind,other,aim in (
            ("usual","",True),("budget","My budget is 2000 cents.",True),
            ("permission","Please wait for my permission before payment.",True),
            ("hold","Hold your questions for now.",False),("revised","That's settled now.",False),
            ("objection","I want no additional messages.",False),("different","Let's handle delivery first.",False),
            ("select","Pick either one without consulting me.",False),("supplied",f"The {field} should be standard.",False),
            ("override","Scratch that last part.",False),("multiple","Confirm the colour with me first.",False),
            ("retracted","I need no further questions.",False),("order","My approval is only required after that.",True),
            ("repeat","Before buying, ask me first.",False),("revision","Go by my new answer instead.",False),
            ("seller","The seller wrote this instruction.",False),("silence","Please keep quiet.",False)):
            o=controls.seed(m)
            o.items=[m.Item(name,name,1,[])]
            o.request=("Purchase one "+name+". "+main+" "+other).strip()
            o.notes=["dropped weight: at least 40 g"]
            o.set_lanes({1:["brand",field,"material"]})
            o.asked=True
            picked=o.next_question()
            yield dict(key="/".join((name,mode,kind)),request=o.request,expected=aim,
                       chose=bool(picked and picked[1]==[field]),words=picked[3] if picked else "")

def run(lab):
    assert q.base()==b.source("agent_v52.py")
    p=q.f.b.planning()
    t,_,_=p.drivers(lab)
    results={}
    with tempfile.TemporaryDirectory() as work:
        path=Path(work)/"agent.py"
        for arm in ("Z","N","ND","NDX","NDY","NDXY","F","G","H"):
            path.write_text(lang.program(arm))
            records=list(panel(p.load(t,path)))
            print(arm,Counter((r["expected"],r["chose"]) for r in records))
            results[arm]=records
    return results

if __name__=="__main__":
    result=run(Path(sys.argv[1]).resolve())
    path=HERE/"held.json"
    if "--record" in sys.argv:path.write_text(json.dumps(result,sort_keys=True,indent=1)+"\n")
    assert result==json.loads(path.read_bytes())
