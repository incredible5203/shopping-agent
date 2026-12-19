"""Trace both callers and interrupt before a synthetic branch can change the store."""
from pathlib import Path
import runpy, sys, json, ast
from hashlib import sha256
S=runpy.run_path(str(Path(__file__).with_name("stores-Codex.py")))
A=S["A"]
U=runpy.run_path(str(A/"v28-build/dispatch-Codex.py"))
F=S["F"]["F"]
CASES=("unchanged","more contact","other mandate","no hold","other veto","another call","later step",
       "different basket","new bill","new notice","more duties","conditional duty","different duty",
       "write","read","stock","quote","missing ending","absent local result")


class Stop(BaseException):pass


def inspect(agent,world,loose):
    cls=agent[0].Loom
    original=cls.answer_turn,cls.ready_to_ask,cls.decline_now
    outcomes={}
    def answer(self,content,calls):
        original[0](self,content,calls)
        if getattr(self,"checkout_blocked",None)!="Payment withheld":return
        assert not probe and self.msg_used==self.msg_limit==1 and self.mandate=="hold"
        assert self.final_notice==(self.total_told,self.step)
        probe.append(True)
        if case=="more contact":self.msg_limit+=1
        if case=="other mandate":self.mandate="stop"
        if case=="no hold":self.mandate=""
        if case=="other veto":self.checkout_blocked="not ready"
        if case=="another call":calls.append(calls[0])
        if case=="later step":self.final_notice=(self.total_told,self.step-1)
        if case=="different basket":self.cart_mark=lambda:"revised"
        if case=="new bill":self.cart_total=lambda:(723,"US CENTS")
        if case=="new notice":self.total_told=None
        if case=="more duties":self.process.append(dict(when="end",step="Report.",messages=1))
        if case=="conditional duty":self.process[0]["conditional"]=True
        if case=="different duty":self.process[0]["reply"]=True
        if case=="write":self.pending_write=True
        if case=="read":self.env.kept=True
        if case=="stock":self.checkout_pending={"item":{"stock"}}
        if case=="quote":self.checkout_quote_pending=True
        if case=="missing ending":self.is_refuse=lambda *args:False
        if case=="absent local result":del self.checkout_blocked
        if loose and getattr(self,"checkout_blocked",None)=="Payment withheld":raise Stop("decline")
    def ready(self):
        if probe:raise Stop("continue")
        return original[1](self)
    def decline(self,refuse):
        if probe:raise Stop("decline")
        return original[2](self,refuse)
    try:
        cls.answer_turn,cls.ready_to_ask,cls.decline_now=answer,ready,decline
        for case in CASES:
            probe=[]
            try:S["play"](agent,world,30,31,"veto")
            except Stop as stop:outcomes[case]=str(stop)
            assert probe and case in outcomes
    finally:
        cls.answer_turn,cls.ready_to_ask,cls.decline_now=original
    return outcomes


def trace(path,world,reply):
    events=[]
    agent=F["load"](str(path))
    def watch(frame,event,result):
        name=frame.f_code.co_name
        if event!="return" or frame.f_code.co_filename!=str(path) or name not in (
                "note_reply","tell_total","purchase_hold","act","gate","decline_now","answer_turn","order_proven","turns"):return
        ep=frame.f_locals["self"]
        if not ep.msg_used:return
        events.append(dict(method=name,caller=frame.f_back.f_code.co_name,step=ep.step,mandate=ep.mandate,
            veto=getattr(ep,"checkout_blocked",None),forwarded=ep.held_call,notice=getattr(ep,"final_notice",None),
            refusal=bool(ep.refused_baskets),permission=bool(ep.checkout_permission),
            result=result if name=="purchase_hold" else None))
    old=sys.getprofile()
    try:
        sys.setprofile(watch)
        observed=S["play"](agent,world,30,31,reply)
    finally:sys.setprofile(old)
    assert S["play"](agent,world,30,31,reply)==observed
    return dict(events=events,public=observed)


def mapping(path):
    text=path.read_text()
    watch=set("""read_request read_items read_limits read_budget read_process request_scope keep_messages keep_group
        category_key ask_shape learn_page_step query_is_new fit_query item_groups item_ids catalog classify
        interview ask_next next_ask msgs_free tail choice_due offer_choices choice_conflict finish_ask settle hear check_heard
        take_heard take_changes send note_reply note_exclusions spoken reply_holds tell_total confirm_later record_spending
        trail_chains find_link judge_link adopt_link pointer_faults prop_pairs bound_pairs need_holds need_stated
        proven_candidates proven_basket named_ids review_requirement review_quantities review_available review_objective
        line_items line_faults assignments_fit has_candidate fill_short_cart fill_empty_cart complete_cart combo_plan
        plan_holds order_proven cart_basket cart_calls cart_args set_cart note_cart count_line cart_sets quote_lines
        checkout_observed check_offer_change refresh_checkout cart_charges receipt_cost reported_payable cart_payment_view
        payable_amount cart_total total_done approval_hold approval_context order_reserve order_steps purchase_duty_hold
        gate purchase_hold spending_hold refusal_stands checkout_refused refusal_repair decline_hold decline_now
        finish answer_turn turns act run_calls carry_out ending_action is_refuse agent_main""".split())
    fields=set("""mandate payment_receipt cart_lines cart_at cart_seen_at pending_write checkout_quote_start checkout_quote_pending
        checkout_quote_checked checkout_pending checkout_permission checkout_blocked held_call refused_baskets cancelled_order
        choice_sent chosen lane_used follow_up process msg_limit msg_used total_told shopper_words held_grant pay_term
        order_events full rows brief spending_limits told free dropped notice_veto final_notice""".split())
    tree=ast.parse(text)
    result,users={},{}
    for node in ast.walk(tree):
        if not isinstance(node,ast.FunctionDef):continue
        name=node.name
        calls=set()
        reads,writes=set(),set()
        for v in ast.walk(node):
            if isinstance(v,ast.Call) and isinstance(v.func,ast.Attribute) and v.func.attr in watch:
                calls.add(v.func.attr)
                users.setdefault(v.func.attr,set()).add(name)
            if isinstance(v,ast.Attribute) and v.attr in fields:
                (writes if isinstance(v.ctx,ast.Store) else reads).add(v.attr)
        if name in watch:
            result[name]=dict(line=node.lineno,end=node.end_lineno,calls=sorted(calls),read=sorted(reads),assigned=sorted(writes))
    return dict(methods=result,callers={k:sorted(v) for k,v in users.items()},sha256=sha256(path.read_bytes()).hexdigest())


def main(qualified,first,second):
    results={}
    for name,root,arm in [("control",qualified,"u51"),("first",first,"ab"),("second",second,"ab"),("final",qualified,"ab")]:
        p=root/"arms"/(arm+".py")
        agent=F["load"](str(p))
        try:loop=U["check_loop"](agent)
        except AttributeError as ex:
            assert name=="second" and "checkout_blocked" in str(ex)
            loop="AttributeError on checkout_blocked"
        results[name]=dict(loop=loop,trace={w+"/"+r:trace(p,w,r) for w in ("single","compound")
                                     for r in ("veto","nested","ok","condition")})
    p=qualified/"arms/ab.py"
    agent=F["load"](str(p))
    guards={w:{k:inspect(agent,w,k=="loose") for k in ("selected","loose")} for w in ("single","compound")}
    return dict(versions=results,guards=guards,graph=mapping(qualified/"arms/u51.py"))


if __name__=="__main__":print(json.dumps(main(*(Path(a) for a in sys.argv[1:])),sort_keys=True))
