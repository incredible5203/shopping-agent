"""Trace whether the shared terminal was sent as an ordinary tool when the reader omitted both roles."""
import csv
import io
import json
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import combined51 as c
from transfer51 import b, trial


def run(lab):
    s,_=c.d.bootstrap(lab)
    h=s.shop.f.t.h
    result=[]
    with (HERE/"combined.csv").open() as f:
        reference={(r["arm"],r["key"]):r for r in csv.DictReader(f) if r["store"]=="omitted"}
    for arm in ("B","M","MEF"):
        with tempfile.TemporaryDirectory() as work:
            path=Path(work)/"temporary.py"
            path.write_text(trial(arm))
            m=h.load_agent(path,h.Clock(),None)
            base=m.Loom.split_ends
            issue=m.Loom.dispatch_issue
            call=m._EnvLane.call
            act=m.Loom.act
            def omitted(o,brief):
                o.roles.pop("refuse",None)
                o.roles.pop("buy",None)
                brief["roles"]=dict(o.roles)
                base(o,brief)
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
            def change(sc):
                c.final.s.transplant(sc,"new")
            with patch.object(m.Loom,"split_ends",omitted), patch.object(m.Loom,"dispatch_issue",proof), \
                    patch.object(m._EnvLane,"call",capture),patch.object(m.Loom,"act",proposal):
                for key,z in c.select(s):
                    proposed,verified,sent=[],[],[]
                    row=c.d.replay(s,m,arm,"base",key,z,change)
                    ref=reference[arm,key]
                    for field in ("actions","steps","amount","end","grade","micro","contacts"):
                        assert str(row[field])==ref[field], (field,row[field],ref[field])
                    assert proposed and not verified
                    assert sent==([[{"outcome":"purchase"},False]] if arm=="B" else [])
                    assert all(block==(arm!="B") for step,block in proposed)
                    result.append(dict(arm=arm,key=key,proposals=len(proposed),first_at=proposed[0][0],
                                       checks=len(verified),sent=len(sent),terminal_flag=int(sent[0][1]) if sent else "",
                                       grade=row["grade"],end=row["end"],micro=row["micro"],steps=row["steps"]))
        print(arm,len(result),flush=True)
    buf=io.StringIO()
    out=csv.DictWriter(buf,fieldnames=list(result[0]),lineterminator="\n")
    out.writeheader()
    out.writerows(result)
    return buf.getvalue()


if __name__=="__main__":
    data=run(Path(sys.argv[1]).resolve())
    path=HERE/"dispatch.csv"
    if "--record" in sys.argv:
        path.write_text(data)
    assert data==path.read_text()
