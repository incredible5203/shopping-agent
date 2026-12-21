"""Disposable retry alternatives based on the exact v51 program. No live requests."""
from pathlib import Path
from functools import lru_cache
import sys
import hashlib
import tempfile
import json
import csv
import io
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
S = HERE.parent/"v51-plan"
FORK = S.parents[1]
sys.path.insert(0,str(S))
import combined51 as c
from transfer51 import trial as variant

SHA = "1b421fc45aa15f6e573baecb15a74a84614dc8f204d5203ad82919f9bda417b3"
ARMS = ("B","H","R","HR","G","HG","C","HC")


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


@lru_cache(None)
def starting():
    base = variant("MEF")
    assert len(base.encode()) == 898792 and digest(base.encode()) == SHA
    return base


def sub(text, old, new):
    assert text.count(old) == 1,old
    return text.replace(old,new)


def trial(arm, base=None):
    assert arm in ARMS
    src = starting() if base is None else base
    if arm == "B":
        return src
    mark = """          self.dispatch_hold='ambiguous terminal alias' if name else 'unresolved terminal tool'
"""
    src = sub(src,mark,mark+"""          if name:self.denied_tool=self.loop_calls,name,_dump(args)
""")
    if "H" in arm:
        mark = """          messages,tools=self.context()
"""
        src = sub(src,mark,mark+"""          if (p:=getattr(self,'denied_tool',None)) and p[0]+1==self.loop_calls:
              tools=[t for t in tools if t['function']['name']!=p[1]] or tools
""")
    if "R" in arm or "G" in arm:
        mark = """      idle=0
      while self.turn_open(loop_cap,spend_cap):
"""
        src = sub(src,mark,"      denied=None\n"+mark)
        mark = """                  self.answer_turn(content,calls)
"""
        condition = ""
        if "G" in arm:
            condition = """ and self.recent_cart and not (
                       self.roles.get('buy') or self.roles.get('refuse') or self.process or self.msgs_free()
                       or self.cart_uncertain or self.page_gap or self.rows.keys()-self.full.keys()
                       or self.schemas.keys()-self.roles.values()-{p[1]})"""
        src = sub(src,mark,mark+"""                  if len(calls)==1 and (p:=getattr(self,'denied_tool',None)) and p[0]==self.loop_calls"""+condition+""":
                      key=p[1:],self.step,self.version,self.msg_used,self.cart_at
                      hits=hits+1 if denied==(p[0]-1,key) else 1
                      denied=p[0],key
                      if hits>=3:break
""")
    if "C" in arm:
        mark = """                  self.answer_turn(content,calls)
"""
        src = sub(src,mark,mark+"""                  if len(calls)==1 and (p:=getattr(self,'denied_tool',None)) and p[0]==self.loop_calls:
                      key=p[1:],self.step,self.version,self.msg_used,self.cart_at
                      a=self.chat[-4] if len(self.chat)>=4 else {}
                      if (getattr(self,'last_denial',None)==(p[0]-1,key) and len(a.get('tool_calls') or [])==1
                       and a['tool_calls'][0]['function']==calls[0]['function'] and a.get('content')==(content or None)
                       and self.chat[-3].get('tool_call_id')==a['tool_calls'][0]['id']):
                          del self.chat[-4:-2]
                          self.status_at=-1
                      self.last_denial=p[0],key
""")
    return src


def static():
    out = {}
    for a in ARMS:
        code = trial(a).encode()
        assert len(code)+89<900000,(a,len(code))
        compile(code,"<trial>","exec",dont_inherit=True)
        out[a]=[len(code),digest(code)]
    return out


def simulate(arm, lab, settings=("omitted",)):
    s,_=c.d.bootstrap(lab)
    h=s.shop.f.t.h
    result=[]
    with (S/"combined.csv").open() as f:
        reference={(r["store"],r["key"]):r for r in csv.DictReader(f) if r["arm"]=="MEF"}
    with tempfile.TemporaryDirectory() as work:
        path=Path(work)/"temporary.py"
        path.write_text(trial(arm))
        m=h.load_agent(path,h.Clock(),None)
        base=m.Loom.split_ends
        call=m._EnvLane.call
        act=m.Loom.act
        answer=m.Loom.answer_turn
        context=m.Loom.think
        def omitted(o,brief):
            if form=="omitted":
                o.roles.pop("refuse",None)
                o.roles.pop("buy",None)
                brief["roles"]=dict(o.roles)
            base(o,brief)
            states.append(o)
        def capture(o,name,args,terminal=False):
            if states and name in states[0].unassigned_end:
                sent.append([args,terminal])
            return call(o,name,args,terminal)
        def proposal(o,name,args):
            if name in o.unassigned_end:
                proposed.append([o.loop_calls,o.step,o.version,o.msg_used,o.cart_at])
            return act(o,name,args)
        def count(o,content,calls):
            requests.extend(o.loop_calls for item in calls if item["function"]["name"] in o.unassigned_end)
            answer(o,content,calls)
        def notice(o,kind,*a,**kwargs):
            if kind=="loop":
                exposed.append([o.loop_calls,any(t['function']['name'] in o.unassigned_end for t in kwargs["tools"])])
            return context(o,kind,*a,**kwargs)
        def change(sc):
            if form=="split":
                c.b.planning().store.contracts(sc,"A","paraphrase")
            else:
                c.final.s.transplant(sc, "new" if form=="omitted" else "legacy")
        with patch.object(m.Loom,"split_ends",omitted), patch.object(m.Loom,"answer_turn",count), \
                patch.object(m._EnvLane,"call",capture),patch.object(m.Loom,"act",proposal), \
                patch.object(m.Loom,"think",notice):
            for form in settings:
                for key,z in c.select(s):
                    proposed,states,sent,requests,exposed=[],[],[],[],[]
                    row=c.d.replay(s,m,arm,"base",key,z,change)
                    ref=reference[form,key]
                    for field in ("actions","steps","amount","end","grade","contacts"):
                        assert str(row[field])==ref[field], (arm,form,key,field,row[field],ref[field])
                    if arm=="B" or form!="omitted":
                        assert str(row["micro"])==ref["micro"]
                    assert len(states)==1 and not sent
                    assert (form=="omitted")==bool(proposed)
                    assert len(proposed)==len(requests)
                    assert row["micro"]<=48855
                    result.append(dict(store=form,arm=arm,key=key,proposals=len(proposed),sends=len(sent),
                                       loops=len(exposed),shown=sum(int(q) for _,q in exposed),
                                       calls=states[0].calls,grade=row["grade"],end=row["end"],micro=row["micro"],
                                       steps=row["steps"],contacts=row["contacts"],amount=row["amount"],
                                       actions=row["actions"],timeline=json.dumps(proposed,separators=(",",":"))))
                tests=[r for r in result if r["store"]==form]
                print(arm,form,len(tests),sum(r["proposals"] for r in tests),sum(r["micro"] for r in tests),flush=True)
    return result


def chart(rows):
    out=io.StringIO()
    w=csv.DictWriter(out,fieldnames=list(rows[0]),lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    return out.getvalue()


if __name__=="__main__":
    print(static(),flush=True)
    if len(sys.argv)>1:
        lab,out = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
        out.mkdir(exist_ok=True,parents=True)
        for arm in sys.argv[3:]:
            expand = arm.endswith("+")
            if expand:
                arm = arm[:-1]
            settings=("omitted","legacy","split") if expand else ("omitted",)
            data=simulate(arm,lab,settings)
            (out/(arm+".json")).write_text(json.dumps(data))
