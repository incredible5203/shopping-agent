"""Trace pre-line state changes. Assert that instrumentation leaves the actions unchanged."""
from pathlib import Path
from hashlib import sha256
from functools import lru_cache
import runpy,sys,json
if hasattr(runpy,"_get_code_from_file"):
    runpy._get_code_from_file=lru_cache(None)(runpy._get_code_from_file)
HERE=Path(__file__).resolve().parent
A=HERE.parent
Z=runpy.run_path(str(HERE/"compare-Codex.py"))
I=Z["I"]
S=Z["S"]
FOCUS="record_spending approval_context read_budget request_scope read_request note_reply spoken send act run_cart purchase_hold finish refusal_stands order_proven approval_hold offer_choices gate check_payment_scope".split()
FIELDS="msg_used reply_failed mandate pay_term failed_scope term_turn cancelled_order held_grant checkout_permission version cart_at".split()

def links():
    L=Z["load"](A/"v48-plan/links-Codex.py")
    index=L["index"]
    index.__globals__.update(PATH=A.parent/"agent_v48.py",PIN=pins["control48"])
    L["L"]["FOCUS"].update(FOCUS+"hold_text set_cart ask_next finish_ask interview order_question checkout_refused check_heard take_heard hear_again same_instruction compare_gap charge_limit lead_time affordable candidate_valid checkout_quote_start pending_repair line_items basket_sig cancel_cart proof_for cart_quote cart_mark cart_total note_cart checkout_quote_cart is_refuse purchase_duty_hold approval_hold cart_calls choose_loop due_steps approve_request bounded_ask".split())
    L["L"]["STATE"].update(FIELDS+"payable quote_checked order_events order_observed chosen price_hold failed_scope price_term term_turn pending_write price_key assumptions edit_failed".split())
    return index()

def inspect(agent,spec,filled,route,items):
    events=[]
    previous={}
    def watch(frame,event,value):
        f=frame.f_code.co_name
        if f not in FOCUS:return None
        obj=frame.f_locals.get("self")
        if obj is None or obj.__class__.__module__!=agent[0].__name__:return None
        if event in ("call","line","return"):
            state={k:str(getattr(obj,k,None))[:128] for k in FIELDS}
            delta={k:v for k,v in state.items() if previous.get(k)!=v}
            if delta or event=="return" and f in ("request_scope","purchase_hold","refusal_stands","spoken","approval_hold"):
                events.append([f,frame.f_lineno,event,delta,str(value)[:100] if event=="return" else None])
                previous.update(delta)
        return watch
    env=I["exercise"].__globals__
    env.update(CASES={"probe":spec},PRICE=items)
    def run():return I["exercise"](agent,"probe",1,filled,route,0)
    original=run()
    sys.settrace(watch)
    try:observed=run()
    finally:sys.settrace(None)
    assert original==observed and events
    return dict(events=events,**original)

def main(root):
    cases={i:S["CASES"][i] for i in ("delay without a grant","named","wrong speaker","late approval limit","failed and locked","delivery then deferral","reverse","prep","amended","post cancellation","replace","mirror","successful delivery","pause and renew","fee exact","order changed","literal delay")}
    cases.update({i:I["CASES"][i] for i in ("failure and delay","other contingency","unknown actor","other withdrawal","restart","failure after preference","delay","preference after failure")})
    prices={i:I["PRICE"] if i in I["CASES"] else S["PRICE"] for i in cases}
    for file,names in (
        ("cases",["unrelated after cancellation","generic yes","print permission","no price waiver","decline then release"]),
        ("challenge",["first mirrored","first plain","first attributed","price interaction","equal restart","limit restart"]),
        ("amounts",["bare","equal","prepare first","after cancellation","over fee on retry","renew after cancellation"]),
        ("limits",["separate ceiling","actual approval","known approval and limit","known approval and exact","approval before","approval after","choice above","choice at"])
    ):
        panel=Z["load"](HERE/(file+"-Codex.py"))
        for name in names:
            assert name not in cases
            cases[name]=panel["CASES"][name]
            prices[name]=panel["ITEMS"] if file=="limits" else panel["PRICE"]
    data={}
    for k in ("u48",pins["selected"]):
        file=root/(k+".py")
        assert Z["H"](file)==pins["trials"][k]["sha256"]
        agent=I["SHOP"]["load"](str(file))
        data[k]={f"{i}/{full}/{route}":inspect(agent,case,full,route,prices[i]) for i,case in cases.items() for full,route in ((0,"direct"),(1,"finish")) if not(full and I["LOCK"] in case[0])}
    return dict(inputs=cases,prices=prices,rows=data)

if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    pins=Z["read"](Path(sys.argv[2]))
    print(json.dumps(links() if "--map" in sys.argv else main(Path(sys.argv[1])),sort_keys=True))
