"""Hold the catalog fixed. Independently vary buyer information, procedure and question capacity."""
from pathlib import Path
from itertools import product
from collections import Counter
import json, sys, runpy, copy

S=runpy.run_path(str(Path(__file__).with_name("stores-Codex.py")))
V=runpy.run_path(str(S["A"]/"v51-race58/shops-Codex.py"))
F=V["F"]
MODES=("normal","repeat","borrow")
ALT="p-77769eb"
GOALS={"material":"glass","finish":"satin"}


def exercise(agent,w,duty,spare,goal,policy):
    visible,wanted=S["WORLDS"][w]
    parts=S["ITEMS"]
    cards={i:S["LIB"]["listing"](parts[i][0],*copy.deepcopy(parts[i][2:])) for i in visible}
    focus=next(iter(wanted))
    sku=parts[focus][0]
    cards[focus]["attributes"].update(color="blue",material="glass",finish="satin")
    alt=copy.deepcopy(cards[focus])
    alt.update(item_id=ALT,price=alt["price"]-20)
    alt["attributes"].update(material="paper",finish="matte")
    lines=[(parts[i][1],parts[i][2],q,[]) for i,q in wanted.items()]
    store=F["Store"]([*cards.values(),alt])
    ep=F["episode"](*agent,store,lines,budget=4500,steps=34)
    ep.request="Buy the cheapest suitable "+" and ".join(x[0] for x in lines)+"."
    ep.brief["budget_unit"]="US cents"
    ep.process=copy.deepcopy({"none":[],"notice":[V["TELL"]],"approval":[V["ASK"]],
                             "both":[V["TELL"],V["ASK"]]}[duty])
    ep.msg_limit=len(ep.process)+1+spare
    ep.reserve=ep.order_reserve(ep.order_steps())
    assert ep.msgs_free()==1+spare
    ep.set_lanes({1:["color","material","finish"]})
    ep.ask_mode="single"
    def parsed(batch,*args):
        _,question,answer=batch[0]
        if len(store.messages)==1:
            return dict(needs=[dict(item=1,need="color: blue")])
        if question.startswith("What "+goal+" "):
            assert answer==GOALS[goal]
            return dict(needs=[dict(item=1,need=goal+": "+answer)])
        return {}
    ep.hear=parsed
    told=[]
    store.replies=["Blue."]
    labels=["color","material"]
    batch=ep.send([(1,"color",ep.ask_text(1,labels))],1)
    ep.finish_ask(1,labels,False,batch,told)
    assert ep.msgs_free()==spare and ep.items[0].told==["color: blue"]
    used=sorted(ep.lane_used[1])
    if ep.msgs_free() or (policy=="borrow" and ep.msg_used<ep.msg_limit):
        if policy!="normal":ep.follow_up.insert(0,(1,["material"],False))
        intended="finish" if policy=="normal" else "material"
        store.replies=[GOALS[goal] if goal==intended else "No preference."]
        assert ep.ask_next(told) and store.messages[-1].startswith("What "+intended+" ")
    acquired=goal+": "+GOALS[goal] in ep.items[0].told
    plan=ep.proven_basket()
    assert plan
    for i,qty in plan.items():V["write"](ep,i,qty)
    if duty in ("notice","both"):
        store.replies=[V["ACK"]]
        ep.tell_total(ep.order_steps())
    if duty in ("approval","both"):
        store.replies=["I approve."]
        ep.send([(1,"","May I check out?")],1)
    notice=duty not in ("notice","both") or ep.total_done(ep.total_steps(ep.order_steps()))
    approval=duty not in ("approval","both") or bool(ep.checkout_permission and ep.checkout_permission[1]
        and ep.checkout_permission[0]==ep.approval_context())
    result=V["end"](ep,store,True)
    correct={parts[i][0]:q for i,q in wanted.items()}
    ordered=bool(result["paid"])
    return dict(used=used,learned=acquired,history=store.messages,answer=told,expected=correct,
                plan=plan,notice=notice,approval=approval,ordered=ordered,attempt=result,
                valid=ordered and notice and approval and correct==plan)


def main(root):
    data={}
    for arm in ("u51","ab"):
        agent=F["load"](str(root/"arms"/(arm+".py")))
        cases={f"{w}/{d}/{s}/{g}/{p}":exercise(agent,w,d,s,g,p)
              for w,d,s,g,p in product(S["WORLDS"],("none","notice","approval","both"),(0,1),GOALS,MODES)}
        if arm=="u51":data=cases
        assert data==cases
    table={}
    for k,v in data.items():
        w,d,s,g,p=k.split("/")
        b=table.setdefault(p+"/"+s+"/"+g,Counter())
        b.update(cases=1,learned=v["learned"],valid=v["valid"],missed_notice=not v["notice"],
                 missed_approval=not v["approval"],ordered=v["ordered"],wrong=v["ordered"] and v["plan"]!=v["expected"])
    return dict(counts=table,rows=data,identical=["u51","ab"])


if __name__=="__main__":print(json.dumps(main(Path(sys.argv[1])),sort_keys=True))
