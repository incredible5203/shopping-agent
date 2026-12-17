"""Swap the reply reader's mandate alone after each answer in the local test fixture."""
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import json,sys,runpy

HERE=Path(__file__).resolve().parent
M=runpy.run_path(str(HERE/"reply-check-Codex.py"))
X=M["M"]
D=M["D"]
F,L,R=D["F"],M["L"],D["R"]
sha=lambda data:sha256(data).hexdigest()


def observe(agent,run,states=None):
    cls=agent[0].Loom
    events=[]
    decisions=[]
    sent=[]
    old={key:cls.__dict__.get(key) for key in ("note_reply","purchase_hold","act")}
    answer,hold,write=cls.note_reply,cls.purchase_hold,cls.act
    def track(self,reply,done,number,text):
        before=self.mandate
        result=answer(self,reply,done,number,text)
        event=dict(before=before,natural=self.mandate,question=text,words=self.shopper_words[-1],
                   failed=self.reply_failed,order_question=bool(self.order_question(text)),
                   duties=len(self.order_approval_steps()),permission=bool(getattr(self,"checkout_permission",None)),
                   pay_term=getattr(self,"pay_term",None))
        if states is not None:
            self.mandate=states[len(events)]
        events.append(dict(**event,after=self.mandate))
        return result
    def check(self):
        result=hold(self)
        decisions.append(dict(mandate=self.mandate,why=result))
        return result
    def act(self,name,args,preview=False):
        is_cart=name==self.role("cart")
        result=write(self,name,args,preview)
        if is_cart:
            sent.append(dict(mandate=self.mandate,held=self.edit_hold))
        return result
    cls.note_reply,cls.purchase_hold,cls.act=track,check,act
    try:
        behavior=run(agent)
    finally:
        for key,value in old.items():
            if value is None:delattr(cls,key)
            else:setattr(cls,key,value)
    if states is not None:assert [e["after"] for e in events]==states
    return dict(answer=events,checks=decisions,cart=sent,store=behavior)


def branches():
    for key in ("unrelated","generic","renewedHold","release","failedRelease"):
        spec=D["I"]["cases"]()[key]
        for multi in (False,True):
            for route in ("direct","finish"):
                def run(agent,s=spec,m=multi,r=route):
                    return D["M"]["normalize"](D["I"]["exercise"](agent,s,m,r),True)
                yield f"original/{key}/{int(multi)}/{route}",run
    for key in ("cancelunrelated","cartunrelated","signColor","waitunrelated","cartexplicit","cancelexplicit","cancelcheap"):
        spec=R["cases"]()[key]
        for multi in (False,True):
            for route in ("direct","finish"):
                def run(agent,s=spec,m=multi,r=route):
                    return D["M"]["normalize"](R["exercise"](D["D"],agent,s,m,r),False)
                yield f"revision/{key}/{int(multi)}/{route}",run
    for key,query,reply,buy in L["examples"]():
        def run(agent,q=query,r=reply,b=buy):
            row=L["episode"](agent,q,r)
            return dict(correct=row["paid"]==b,**row)
        yield "live/"+key,run


def main(source):
    raw=source.read_bytes()
    assert sha(raw)==X["PIN"]
    rows={};changed=[];missed=[]
    with TemporaryDirectory() as work:
        candidate=Path(work)/"trial.py"
        candidate.write_text(X["change"](raw.decode()))
        a,b=[F["load"](str(p)) for p in (source,candidate)]
        for name,run in branches():
            left=observe(a,run)
            right=observe(b,run)
            assert left["store"]==run(a)
            assert right["store"]==run(b)
            if not right["store"]["correct"]:missed.append(name)
            if left["store"]!=right["store"]:
                assert right["store"]["correct"] and not left["store"]["correct"]
                changed.append(name)
            def inject(agent,other):
                row=observe(agent,run,[event["after"] for event in other["answer"]])
                for field in ("checks","cart","store"):
                    assert row[field]==other[field],(name,field)
            inject(a,right)
            inject(b,left)
            if "/0/direct" in name or name.startswith("live/"):
                rows[name]=dict(before=left,after=right)
        return dict(control=sha(raw),candidate=sha(candidate.read_bytes()),cases=len(list(branches())),
                    changed=changed,remaining=missed,two_way_match=True,unobserved_equal=True,examples=rows)


if __name__=="__main__":
    print(json.dumps(main(Path(sys.argv[1])),indent=2))
