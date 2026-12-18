"""Permission ablations, joint grants and deliberately unsafe comparison sources."""
from pathlib import Path
import runpy,sys,json

HERE=Path(__file__).resolve().parent
S=runpy.run_path(str(HERE/"sources-Codex.py"))
H=runpy.run_path(str(S["PLAN"]/"alternatives-Codex.py"))
P=S["POINT"]
once=S["once"]


def patch(text,rule):
    return once(text,P,rule+P)


def rights(text):
    # The lock and the price condition are read independently. A grant can change either.
    return patch(text,r"""            if current and self.pay_term in (None,active) and len(self.items)==1 and self.items[0].qty==1 and not self.cancelled_order:
                basket=r'(?:the|my|your) (?:cart|basket)'
                change=r'(?:edit|change|update|prepare) '+basket
                if topic and limit in ('stop','hold') and re.fullmatch(r'you may '+change+r'\. do not pay',instruction):
                    self.mandate='hold'
                    self.pay_term=active
                elif limit=='stop' and getattr(self,'locked_term',False):
                    self.mandate=limit
                    self.pay_term=active
                    name=re.escape(self.items[0].name.lower())
                    held=self.held_cart()
                    pay=r'pay for the (?:current item|item already in '+basket+r') without (?:changing '+basket+r'|editing it)'
                    explicit=topic and re.fullmatch(r'(?:please|you may) pay for the current item now\. leave '+basket+' alone',instruction)
                    if held and (explicit or yes and re.fullmatch(query+pay+r'\?',question)):
                        self.held_grant=self.approval_context()
                        self.mandate=''
                    elif not held:
                        add=r'(?:add the '+name+r'(?: to '+basket+r')?|'+change+r')'
                        buy=r'(?:pay|check out|place the order)(?: now)?'
                        joint=r'(?:'+add+r' and '+buy+r'|'+buy+r' after i '+add+r')'
                        only=r'(?:'+add+r'(?: without paying| but leave it unpaid))'
                        if yes and re.fullmatch(query+r'(?:(?:'+lift+r')(?:, | and ))?'+only+r'\?',question):
                            self.mandate='hold'
                            if re.fullmatch(query+lift+r'(?:, | and )'+only+r'\?',question):self.pay_term=None
                        elif yes and (grant:=re.fullmatch(query+r'(?:('+lift+r')(?:, | and ))?'+joint+r'\?',question)) or topic and (grant:=re.fullmatch(r'(?:(i (?:waive|withdraw|remove|lift) my (?:checkout|payment|price) (?:condition|ceiling|limit))\. )?(?:you may|please) '+joint,instruction)):
                            if grant[1]:self.pay_term=None
                            self.mandate=''
""")


def make(dest):
    text=S["control"]()
    room,proof=S["A"]["compact"](text,1)
    intake=H["intake"](room)
    price=rights(intake)
    chosen,_=S["A"]["compact"](text,2)
    chosen=S["apply"](chosen,S["KEYS"])
    q=S["S"]["ATTR"]
    sticky=patch(room,"            if simple and limit in ('hold','stop'):self.mandate=limit\n")
    broad=once(room,q,r"[\w-]+(?: [\w-]+){0,4}")
    freeze=patch(room,"            if self.order_events and limit=='stop' and direct:self.mandate='stop'\n")
    stale=patch(room,"            if self.chosen and direct and topic:self.mandate='hold'\n")
    wide=H["broad_label"](room)
    arms=dict(u38=text,layout=room,sticky=sticky,wide=wide,anypack=broad,lock=freeze,stale=stale,
              intake=intake,reply=rights(room),previous=patch(intake,H["OPS"]),rights=price,
              together=rights(H["intake"](S["apply"](room,S["KEYS"]))),vote=chosen)
    S["S"]["structure"](room,price,["Request.read_budget","Interview.note_reply"])
    return dict(S["B"]["save"](dest,arms),layout=proof)


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(make(Path(sys.argv[1])),indent=1))
