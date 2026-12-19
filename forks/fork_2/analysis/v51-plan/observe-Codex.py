"""Reconstruct a complete public approval exchange, including internal decisions and actual store boundaries."""
from pathlib import Path
from hashlib import sha256
from functools import lru_cache
import sys,runpy,json
if hasattr(runpy,"_get_code_from_file"):
    runpy._get_code_from_file=lru_cache(None)(runpy._get_code_from_file)
HERE=Path(__file__).resolve().parent
A=HERE.parent
W=A/"v50-plan"
C=runpy.run_path(str(W/"contact-Codex.py"))
PIN="3224a3ab54c54c08ac553bf996f69de682c92d09e103add62d51725c3d36167c"
FUNCTIONS=set("""read_request read_limits read_budget read_process request_scope record_spending
send note_reply order_question gate order_approval_steps approval_hold purchase_duty_hold act purchase_hold
ending_action order_proven check_payment_scope call_reply carry_out answer_turn decline_now decline_hold
refuse_holds end_episode turns checkout_refused""".split())
FIELDS="""mandate price_hold pay_term term_turn checkout_permission checkout_blocked held_call
cancelled_order pending_write cart_at checkout_quote_pending checkout_pending msg_used msg_limit process
cart_lines cart_seen_at version reply_failed order_events failed_edits""".split()

def plain(v):
    if isinstance(v,dict):return {str(k):plain(x) for k,x in v.items()}
    if isinstance(v,(tuple,list,set)):return [plain(x) for x in (sorted(v,key=str) if isinstance(v,set) else v)]
    if isinstance(v,(str,float,int,bool)) or v is None:return v
    raise TypeError(type(v))

def observe(agent,run):
    location=agent[0].__file__
    log=[]
    last={}
    def watch(frame,event,result):
        code=frame.f_code
        if code.co_filename!=location or code.co_name not in FUNCTIONS or event not in ("call","return"):return
        local=frame.f_locals
        obj=local.get("self")
        if obj is None or not hasattr(obj,"model_rows"):return
        state={k:plain(getattr(obj,k,None)) for k in FIELDS}
        state.update(step=obj.step,models=len(obj.model_rows),kept=bool(obj.env.kept))
        changes={k:v for k,v in state.items() if k not in last or v!=last[k]}
        last.update(changes)
        item=dict(method=code.co_name,event=event,line=frame.f_lineno,changes=changes)
        if code.co_name=="act":item["action"]=local.get("name")
        if event=="return" and code.co_name in ("purchase_hold","request_scope","gate","approval_hold","purchase_duty_hold","order_proven","ending_action"):
            item["result"]=plain(result)
        if event=="return" and code.co_name=="purchase_hold":
            item["amount"]=plain(local.get("amount"))
        log.append(item)
    prior=sys.getprofile()
    try:
        sys.setprofile(watch)
        row=run()
    finally:sys.setprofile(prior)
    assert log and row==run()
    return dict(events=log,**row)

def main(path):
    expected=json.loads((W/"duty-Codex.json").read_bytes())["rows"]["gp"]
    installed=sha256(path.read_bytes()).hexdigest()==PIN
    agent=C["S"]["F"]["load"](str(path))
    data={}
    for steps,n,limit,j,choice in ((10,0,937,0,0),(10,0,938,0,0),(10,0,937,1,0),
            (19,0,937,0,0),(19,0,938,0,1),(10,1,937,0,0),(10,2,937,0,1)):
        request=(C["HOLD"],"Prepare my cart. "+C["OTHER"],"Prepare my cart. "+C["HOLD"])[n]
        reply=(C["APPROVAL"],"Not now.")[j]
        i=f"{steps}/{n}/{limit}/{j}/{choice}"
        data[i]=observe(agent,lambda:C["play"](agent,steps,request,limit,reply,choice))
        if installed:
            assert json.loads(json.dumps(data[i]["public"]))==expected[i]["public"]
            assert data[i]["errors"]==expected[i]["errors"]
    return dict(sha256=sha256(path.read_bytes()).hexdigest(),rows=data)

if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    sys.argv.append("--duty")
    print(json.dumps(main(Path(sys.argv[1])),sort_keys=True))
