"""Inject a matched pair of amendments into simulated visits, then let each run finish normally."""
from pathlib import Path
from unittest.mock import patch
from collections import Counter
import itertools
import json
import sys
import tempfile

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import transfer52 as chosen
from overlap52 import b,c,trial


def run(lab,arms,make=trial,expanded=False):
    p=b.planning()
    t,_,_=p.drivers(lab)
    rows=[]
    for arm in arms:
        with tempfile.TemporaryDirectory() as work:
            path=Path(work)/"agent.py"
            if arm=="B":
                path=b.FORK/("agent_v51.py" if (b.FORK/"agent_v51.py").exists() else "agent.py")
                assert path.read_text()==b.approved()
            else:
                path.write_text(make(arm))
            m=p.load(t,path)
            start=m.Loom.first_moves
            for i,shop,reader,style in itertools.product((0,3,7,9,10,15),("A","B"),("good","degraded"),
                    ("plain","repeat","alias","lower","restore","budget","approval","prohibit")+(("fresh","article") if expanded else ())):
                def edit(sc):
                    t.store.contracts(sc,shop,"paraphrase")
                    if style=="approval":
                        sc["query"]+=" Please wait for my OK before checkout."
                    if style=="prohibit":
                        sc["query"]+=" Do not buy anything."
                # These are forced branch inputs. The simulator still scores the original design.
                # No reader, checkout or receipt is modified after the two delivered notices.
                history=[]
                def activate(o):
                    if style=="plain":
                        return start(o)
                    item=o.items[0]
                    upper,lower="length: at most 18 m","length: at least 1 m"
                    item.musts=list(item.musts)+[lower,upper]
                    def announce(words,need,other):
                        notice=dict(kind="change",drop=[dict(item=1,need=need)],**other)
                        ask=o.ask
                        def infer(name,*a,**kw):
                            return notice if name=="note" else ask(name,*a,**kw)
                        with patch.object(o,"ask",infer):
                            o.take_note([words])
                    first=o.version
                    announce("Forget the upper length limit for item 1.",upper,{})
                    assert upper in item.dropped and lower not in item.dropped
                    if style=="restore":
                        o.add_need(dict(item=1,need=upper))
                    old=o.version
                    direction="lower" if style=="lower" else "upper"
                    target="length: maximum 18 m" if style=="alias" else upper
                    amount=11500 if style=="budget" else None
                    words=f"I no longer need the {direction} length bound for item 1."
                    if style=="fresh":words="You can forget the upper length limit for item 1 now."
                    if style=="article":words="I no longer need a maximum length for item 1."
                    announce(words,target,
                             {"budget":amount} if amount is not None else {})
                    if amount: assert o.budget==amount
                    good=(upper in item.dropped and (lower in item.dropped)==(style=="lower"))
                    history.append([int(good),o.version-old,list(item.dropped),o.version-first])
                    return start(o)
                with patch.object(m.Loom,"first_moves",activate):
                    r=t.h.run_one(t.scenarios[i]["id"],stub=reader,source=str(path),module=m,edit=edit,keep=True)
                assert not r["crashes"] and r["steps"]<=r["max_steps"] and r["stub_cost"]<=.048855,(i,style,r["crashes"])
                assert len(history)==int(style!="plain"),(i,style,history)
                end=r["final"] or {}
                sent=[(z["tool"],z["args"]) for z in r["log"]]
                state=history[0] if history else ["","",[],""]
                rows.append(dict(arm=arm,key="/".join([str(i),shop,reader,style]),design=t.scenarios[i]["id"],
                     shop=shop,mode=reader,style=style,correct=state[0],revision=state[1],dropped=state[2],
                     grade=r["grade"],end=end.get("decision","open"),charge=end.get("total",0),contacts=r["messages"],
                     steps=r["steps"],cost=r["stub_cost"],calls=r["model_calls"],actions=p.digest(sent)))
        print(arm,Counter((r["correct"],r["grade"]) for r in rows if r["arm"]==arm),flush=True)
    return rows

if __name__=="__main__":
    assert chosen.trial()==trial("JLK")
    c.save("visits.csv",run(Path(sys.argv[1]).resolve(),("B","JLK")),"--record" in sys.argv)
