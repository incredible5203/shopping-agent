"""Trace verified item and quoted basket prices around an actual simulated refusal."""
from pathlib import Path
import itertools
import json
import lzma
import sys
import tempfile
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
import questions53_pressure as pr
from questions53_pressure import q

def trace(o):
    lines,prices,total,unit,issues=o.order_view()
    return dict(step=o.step,read=o.roles.get("cart_view"),lines=lines,quoted=prices,total=total,unit=unit,issues=issues,
                listed={i:o.listed_price(i) for i in lines},free=o.msg_limit-o.msg_used,
                gate=o.gate_due("order"),calls=o.calls)

def check(lab):
    data=[]
    prior=json.loads(lzma.decompress((q.HERE/"questions53-pressure-N.json.xz").read_bytes()))["N"]
    p=q.f.b.planning()
    t,_,_=p.drivers(lab)
    with tempfile.TemporaryDirectory() as work:
        path=Path(work)/"agent.py"
        path.write_text(q.program("N"))
        m=p.load(t,path)
        reread=m.Loom.reread_lines
        gate=m.Loom.gate
        def see(o,lines):
            states.append(dict(where="before item read",**trace(o)))
            result=reread(o,lines)
            states.append(dict(where="after item read",**trace(o)))
            return result
        def verify(o,stage):
            if stage=="order":states.append(dict(where="order gate",**trace(o)))
            return gate(o,stage)
        with patch.object(m.Loom,"reread_lines",see),patch.object(m.Loom,"gate",verify):
            for i,shop,reader in itertools.product((9,10),("A","B"),("good","degraded")):
                states=[]
                z=pr.single(m,path,t,p,(i,shop,reader,"cap",4))
                assert z==next(r for r in prior if r["key"]==z["key"])
                data.append(dict(key=z["key"],final=z["final"],states=states))
                if i==10 and reader=="degraded":
                    assert states[-1]["free"]==1 and "offer and cart disagree" in states[-1]["issues"]
                    assert list(states[-1]["quoted"].values())==[4290] and list(states[-1]["listed"].values())==[4690]
    return data

if __name__=="__main__":
    assert __debug__
    evidence=check(Path(sys.argv[1]).resolve())
    path=q.HERE/"questions53-stale.json"
    if "--record" in sys.argv:path.write_text(json.dumps(evidence,sort_keys=True,indent=2)+"\n")
    assert evidence==json.loads(path.read_bytes())
    print("verified",len(evidence),"basket histories")
