"""Check other duties inside otherwise ordinary purchase clauses, including false abstention."""
from pathlib import Path
import itertools
import json
import sys
import tempfile
sys.path.insert(0,str(Path(__file__).resolve().parent))
from language53 import b,q,program,controls,HERE

def panel(m):
    for (product,field),mode in itertools.product((("lamp","finish"),("gloves","lining"),("jacket","size")),("direct","stated")):
        main=(f"Please ask me about the {field} before ordering." if mode=="direct" else
              f"I haven't said which {field} I need, so ask me before you choose.")
        for phrase,want in (
           ("",True),(" within my budget",True),(" and use the lowest price",True),
           (" and check the price on the listing",True),(" and verify stock",True),
           (" and find out the shade first",False),(" and ask whether I need delivery first",False),
           (" and confirm the colour with me first",False),(" and check with me about the material first",False),
           (" and consult me about the pattern first",False),(" and tell me the price first",False),
           (" and clarify the warranty with me first",False),(" and let me know the availability first",False)):
            o=controls.seed(m)
            o.items=[m.Item(product,product,1,[])]
            o.request=f"Buy one {product}{phrase}. {main}"
            o.notes=["dropped weight: at least 40 g"]
            o.set_lanes({1:["weight",field,"material"]})
            o.asked=True
            picked=o.next_question()
            yield dict(key="/".join([product,mode,phrase]),request=o.request,target=want,
                       focused=bool(picked and picked[1]==[field]),words=picked[3] if picked else "")

def run(lab):
    assert q.base()==b.source("agent_v52.py")
    p=q.f.b.planning()
    t,_,_=p.drivers(lab)
    results={}
    with tempfile.TemporaryDirectory() as work:
        path=Path(work)/"agent.py"
        for arm in ("Z","G","H"):
            path.write_text(program(arm))
            records=list(panel(p.load(t,path)))
            print(arm,sum(r["target"] and r["focused"] for r in records),
                  sum(not r["target"] and r["focused"] for r in records))
            results[arm]=records
    return results

if __name__=="__main__":
    result=run(Path(sys.argv[1]).resolve())
    path=HERE/"compound.json"
    if "--record" in sys.argv:path.write_text(json.dumps(result,sort_keys=True,indent=1)+"\n")
    assert result==json.loads(path.read_bytes())
