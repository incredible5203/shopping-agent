"""Cross the two independent interventions on known, incomplete and new tool assignments."""
import csv
import io
import json
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import dialogue51 as d
from dialogue51 import b
import shared_final as final


def select(s):
    for k,z in d.cases(s):
        if k.startswith("normal/") and z[0] in (0,1) and z[3]==("high" if z[2] else "low"):
            yield k,z
        elif k.startswith("short/") and z[5] in (10,13,20) and z[6]==4 and z[2]==0:
            yield k,z
        elif k.startswith("new/") and z[0] in (0,1) and z[2]==1:
            yield k,z


def run(lab, path):
    control=b.source(path)
    assert control==b.approved()==final.trial("B")
    s,t=d.bootstrap(lab)
    h=s.shop.f.t.h
    result=[]
    info={}
    for arm in ("B","M","EF","MEF"):
        code=final.trial("M" if "M" in arm else "B")
        if "EF" in arm:
            with patch.object(t,"BASE",code):
                code=t.trial.__wrapped__("EF")
        info[arm]=dict(bytes=len(code.encode()),sha256=b.digest(code.encode()))
        assert info[arm]["bytes"]+89<900000
        print(arm,info[arm],flush=True)
        with tempfile.TemporaryDirectory() as work:
            f=Path(work)/"candidate.py"
            if arm!="B":
                f.write_text(code)
            else:
                f=b.FORK/path
            module=h.load_agent(f,h.Clock(),None)
            for form in ("legacy","omitted","split"):
                base=module.Loom.split_ends
                for key,z in select(s):
                    states=[]
                    def edit(sc):
                        if form=="split":
                            b.planning().store.contracts(sc,"A","paraphrase")
                        else:
                            final.s.transplant(sc, "legacy" if form=="legacy" else "new")
                    def resolve(o,brief):
                        if form=="omitted":
                            o.roles.pop("refuse",None)
                            o.roles.pop("buy",None)
                            brief["roles"]=dict(o.roles)
                        base(o,brief)
                        states.append(sorted(o.unassigned_end))
                    with patch.object(module.Loom,"split_ends",resolve):
                        row=d.replay(s,module,arm,"base",key,z,edit)
                    assert len(states)==1 and (form!="omitted" or ("CloseVisit" in states[0])==("M" in arm))
                    result.append(dict(store=form,blocked=" ".join(states[0]),**row))
                print(form,len(result),flush=True)
    fields=list(result[0])
    text=io.StringIO()
    w=csv.DictWriter(text,fields,lineterminator="\n")
    w.writeheader()
    w.writerows(result)
    return {"combined.csv":text.getvalue(), "combined.json":json.dumps(info,indent=2,sort_keys=True)+"\n"}


if __name__=="__main__":
    path="agent.py" if "--working" in sys.argv else "agent_v50.py"
    for filename,content in run(Path(sys.argv[1]).resolve(),path).items():
        target=HERE/filename
        if "--record" in sys.argv:
            target.write_text(content)
        assert content==target.read_text()
