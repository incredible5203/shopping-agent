"""Map the frozen checkout, order and item paths. Check the first divergence on live local actions."""
from pathlib import Path
import runpy, json, sys, ast
from collections import Counter
import itertools
from hashlib import sha256
A=Path("forks/fork_2/analysis")
P=A/"v52-plan"
R=runpy.run_path(str(P/"routes-Codex.py"))
Q=runpy.run_path(str(P/"rebind-Codex.py"))
T=runpy.run_path(str(Path(__file__).with_name("terms-Codex.py")))
S=Q["S"]
F=S["F"]


def profile(agent,arm,world,key):
    events=[]
    before=sys.getprofile()
    def observer(frame,event,output):
        name=frame.f_code.co_name
        if event!="return" or name not in ("note_reply","tell_total","reply_holds","purchase_hold","act","answer_turn","decline_now","approval_hold","gate","order_proven","turns"):return
        ep=frame.f_locals.get("self")
        if type(ep) is not agent[0].Loom or not ep.msg_used:return
        events.append(dict(method=name,caller=frame.f_back.f_code.co_name,step=ep.step,mandate=ep.mandate,
          spent=ep.msg_used,refusal=bool(ep.refused_baskets),pay_term=getattr(ep,"pay_term",None),
          mark=getattr(ep,"notice_limit",None),own=getattr(ep,"notice_veto",None),
          current=getattr(ep,"final_notice",None),held=getattr(ep,"checkout_blocked",None),
          forwarded=getattr(ep,"held_call",""),answer=output if name in ("reply_holds","purchase_hold") else None))
    v=T["cases"](world,39)[key]
    try:
        sys.setprofile(observer)
        z=T["play"](agent,world,39,key,v)
    finally:sys.setprofile(before)
    assert z==T["play"](agent,world,39,key,v)
    return dict(events=events,public=z)


def initial(agent):
    ep,store=S["setup"](agent,["Do not pay if the total is at least 163 US cents."],[S["TELL"]])
    S["write"](ep,S["ONE"],1)
    assert not hasattr(ep,"pay_term")
    sent=ep.tell_total(ep.order_steps())
    faults=[e for e in ep.trace if "crash" in e["kind"]]
    return dict(delivered=bool(sent),faults=faults,mandate=ep.mandate)


def history(agent,request,cap):
    reply="Do not pay if the total exceeds "+str(cap)+" US cents."
    ep,store=S["setup"](agent,[reply],[S["TELL"]])
    ep.request=request+" "+S["TELL"]["step"]
    ep.mandate=ep.request_scope()
    state=ep.mandate
    S["write"](ep,S["ONE"],1)
    ep.tell_total(ep.order_steps())
    allowed=request=="Buy a basin." and cap>=163
    return dict(S["end"](ep,store,allowed),scope=state)


def main(root):
    paths={}
    guards={}
    result={}
    for arm in ("u52","ar","ab","ap","as"):
        file=root/"arms"/(arm+".py")
        agent=F["load"](str(file))
        row=initial(agent)
        result[arm]=row
        if arm in ("ar","ab"):
            assert row["faults"] and not row["delivered"]
            continue
        assert not row["faults"] and row["delivered"]
        paths[arm]={w+"/"+key:profile(agent,arm,w,key) for w,key in
                    itertools.product(("single","compound"),("self","exceeds0","least0","least1","seller"))}
        requests=("Buy a basin.","Please prepare a basin. I'll take care of payment.",
                  "Buy a basin. Don't send payment.","Buy a basin. Leave payment to me.",
                  "Buy a basin. I will complete the purchase myself.")
        row["opening"]={f"{i}/{cap}":history(agent,req,cap) for i,req in enumerate(requests) for cap in (162,163,164)}
        if arm=="as":
            for key,reply in (("self","I will pay for it myself."),("limit","Do not pay if it is at least 1 US cents.")):
                R["S"]["ANSWERS"]["veto"]=(reply,False)
                for w in ("single","compound"):
                    guards[w+"/"+key]=R["inspect"](agent,w,False)
    graph=R["mapping"](root/"arms/u52.py")
    tree=ast.parse((root/"arms/u52.py").read_text())
    more={}
    wanted=set("record_spending order_question total_steps total_agrees total_label cart_mark basket_sig money_reading convert_money is_refuse order_approval_steps approval_due approval_context payment_block request_scope held_cart choices_hold ask_text fit_ask add_ref add_read_value value_words open_refs recheck_links walk_kept bound_key _near_holds _near_within review_requirement ruled_out review_available".split())
    for method in ast.walk(tree):
        if isinstance(method,ast.FunctionDef) and method.name in wanted:
            more[method.name]=[method.lineno,method.end_lineno]
    return dict(graph=graph,additional=more,paths=paths,guard=guards,early=result,requests=requests)


if __name__=="__main__":print(json.dumps(main(Path(sys.argv[1])),sort_keys=True))
