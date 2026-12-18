"""Observe mandate and eligibility changes without changing the scripted store or planner."""
from pathlib import Path
import json
import runpy
import sys

HERE = Path(__file__).resolve().parent
X = runpy.run_path(str(HERE/"stock-veto-Codex.py"))
T,B = X["T"],X["B"]
HISTORIES = ("after_prepare","after_pay","after_prepare_cancel","pay_to_edit","clear_partial",
             "label_after_release","label_no_history","failed_bridge","refusal_after_unchanged")
VETO = ("current_no","edit_no","current_delay","delivered_delay","veto_then_repeat")


def call(agent, group, name):
    if group=="new":
        answers,edit,pay,*extra = T["CASES"][name]
        prompts = extra[0] if extra else [T["ASK"] if i%2==0 else T["TOPIC"] for i in range(len(answers))]
        request = extra[1] if len(extra)>1 else T["BASE"]
    else:
        answers,edit,pay,*extra = X["VETO"][name]
        prompts = [X["MORE"]]*(len(answers)-1) + [extra[0] if extra else X["CONFIRM"]]
        request = T["BASE"]
    return B["play"](agent,"both","replace",(answers,edit,pay),prompts,request)


def observe(agent,group,name):
    clean = call(agent,group,name)
    output=[]
    def watch(frame,event,arg):
        if frame.f_code.co_qualname!="Interview.note_reply":
            return None
        if event=="return":
            val=frame.f_locals
            ep=val["self"]
            output.append(dict(turn=ep.msg_used, failed=ep.reply_failed, question=val["text"],
                instruction=val.get("instruction"), direct=val.get("direct"), topic=bool(val.get("topic")),
                scoped=bool(val.get("scoped")), order_turn=bool(val.get("order_turn")), prior=val.get("limit"),
                linked=bool(val.get("linked")), last_joint=getattr(ep,"joint_at",None), current=ep.mandate,
                cancelled=bool(ep.cancelled_order)))
        return watch
    old=sys.gettrace()
    try:
        sys.settrace(watch)
        traced=call(agent,group,name)
    finally:
        sys.settrace(old)
    assert traced==clean and len(output)==clean["public"]["contacts"]
    return dict(observed=output,public=clean["public"],faults=clean["faults"])


def run(paths):
    assert paths[0].stem=="base" and B["pin"](paths[0])["sha256"]==B["PIN"]
    out={}
    for path in paths:
        agent=T["F"]["load"](str(path))
        entries={name:observe(agent,group,name) for group,keys in (("new",HISTORIES),("veto",VETO)) for name in keys}
        out[path.stem]=dict(pin=B["pin"](path),rows=entries)
    return out


if __name__=="__main__":
    if not __debug__:
        raise SystemExit("Require assertions")
    print(json.dumps(run(list(map(Path,sys.argv[1:]))),sort_keys=True,separators=(",",":")))
