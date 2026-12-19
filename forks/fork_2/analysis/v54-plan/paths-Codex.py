"""Locate dispatch, state consumers and terminal work. Interrupt only after an actual blocked tool."""
import ast,sys,json,runpy
from pathlib import Path
S=runpy.run_path(str(Path(__file__).with_name("shops-Codex.py")))
A=Path("forks/fork_2/analysis")
R=runpy.run_path(str(A/"v52-plan/routes-Codex.py"))
CASES=("unchanged","more contact","second tool","duty","pending write","kept read","other result","missing ending")


class Stop(BaseException):pass


def check(pair,world):
    cls=pair[0].Loom
    answer,ready,end=cls.answer_turn,cls.ready_to_ask,cls.decline_now
    def after(self,content,calls):
        answer(self,content,calls)
        if self.checkout_blocked!="Payment withheld":return
        assert self.held_call==self.checkout_blocked and not self.mandate and not started
        assert len(calls)==1 and self.msg_used==self.msg_limit==0
        assert not (self.pending_write or self.env.kept or self.process or self.checkout_pending or self.checkout_quote_pending)
        started.append(True)
        if case=="more contact":self.msg_limit+=1
        if case=="second tool":calls.append(calls[0])
        if case=="duty":self.process.append(dict(when="end",step="Report.",messages=1))
        if case=="pending write":self.pending_write=True
        if case=="kept read":self.env.kept=True
        if case=="other result":self.held_call="Check availability"
        if case=="missing ending":self.is_refuse=lambda *a:False
    def probe(self):
        if started:raise Stop("continue")
        return ready(self)
    def finish(self,*a):
        if started:raise Stop("decline")
        return end(self,*a)
    outcomes={}
    try:
        cls.answer_turn,cls.ready_to_ask,cls.decline_now=after,probe,finish
        for case in CASES:
            started=[]
            try:S["play"](pair,world,"pay",0)
            except Stop as ex:outcomes[case]=str(ex)
            else:raise AssertionError((world,case))
            assert outcomes[case]==("decline" if case=="unchanged" else "continue")
    finally:cls.answer_turn,cls.ready_to_ask,cls.decline_now=answer,ready,end
    return outcomes


def mapping(path):
    report=R["mapping"](path)
    watch=set(report["methods"])|set("""opening_block run_cart cart_basket order_proven guarded
        current_view see observe held_units cart_ids purchase_duty_hold approval_context payment_block
        spending_hold payable_amount line_faults active_review add_ref fit_ask fit_faults review_requirement
        checkout_quote_cart refresh_checkout hold_total cart_total note_cart short_range assignments_fit
        _near_holds _near_within value_words note_reply reply_holds tell_total shared_reply keep_messages
        add_read_value total_label checkout_refresh names_code checkout_attempt special_choice""".split())
    fields=set("""request items mandate shopper_words msg_limit msg_used order_events chosen held_grant
        held_call checkout_blocked edit_hold pending_write cart_view cart_lines cart_at cart_seen_at
        checkout_quote_start checkout_quote_pending checkout_pending checkout_permission notice_veto
        final_notice notice_limit pay_term process total_told refused_orders refused_baskets cancelled_order
        full rows brief spending_limits bound chosen free dropped""".split())
    tree=ast.parse(path.read_bytes())
    methods,callers,sites={},{},{}
    for node in ast.walk(tree):
        if not isinstance(node,ast.FunctionDef):continue
        name=node.name
        reads,writes,targets=set(),set(),set()
        for v in ast.walk(node):
            if isinstance(v,ast.Call):
                callee=getattr(v.func,"attr",getattr(v.func,"id",""))
                if callee in watch:
                    targets.add(callee)
                    callers.setdefault(callee,[]).append([name,v.lineno])
            if isinstance(v,ast.Attribute) and v.attr in fields:
                mode="read" if isinstance(v.ctx,ast.Load) else "assign"
                (reads if mode=="read" else writes).add(v.attr)
                sites.setdefault(v.attr,{}).setdefault(mode,[]).append([name,v.lineno])
        if name in watch:
            methods[name]=dict(at=[node.lineno,node.end_lineno],calls=sorted(targets),reads=sorted(reads),writes=sorted(writes))
    return dict(sha256=report["sha256"],methods=methods,callers=callers,fields=sites)


def proof(pair):
    seen={}
    shapes=(("Order three basins. Leave checkout to me.",3,True),("Buy 3 basins. Please do not pay.",3,True),
            ("Buy a basin. I'll pay for this myself.",1,True),("Order two basins. It is a gift. Never pay.",2,True),
            ("Order 2 basins. Use my default address. Leave payment to me.",2,True),
            ("Order six basins. Leave payment to me.",6,False),("Order two basins. Leave checkout to me.",1,False),
            ("Buy a basin. Leave my cart alone.",1,False),("Buy a basin. Leave payment to me. You can pay now.",1,False),
            ('Buy a basin. The printed label is "Do not pay".',1,False),("Buy a basin. Do not pay for shipping.",1,False),
            ("Order one basin. It is for a gift. Do not pay.",1,False))
    setup=runpy.run_path(str(A/"v53-plan/cart-Codex.py"))["S"]["setup"]
    for text,qty,recognized in shapes:
        ep,_=setup(pair,[],[])
        ep.items[0].qty=qty
        ep.request=text
        base=ep.opening_block(False)
        assert base==recognized,(text,base)
        seen[text]=dict(qty=qty,matched=base)
        for key,value in (("msg_used",1),("shopper_words",["Confirmed"]),("order_events",{("stock",1):1}),("held_grant",("confirmed",))):
            state=getattr(ep,key)
            setattr(ep,key,value)
            assert not ep.opening_block(False)
            setattr(ep,key,state)
    return seen


def main(root):
    pair=S["load"](root,"pf")
    return dict(proof=proof(pair),routes={key:check(pair,key) for key in S["WORLDS"]},
                graph={arm:mapping(root/"arms"/(arm+".py")) for arm in ("u53","pf")})


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1])),sort_keys=True))
