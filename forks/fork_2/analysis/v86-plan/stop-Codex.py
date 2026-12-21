"""Disposable v86 cancellation variants. All transformations start with audited source."""
from hashlib import sha256
from pathlib import Path
import sys
BASE='791c118eca6feebb2977deaef583671e855e58bb3997fae7375027530c4ea9df'
GATE="or getattr(self,'cart_cancelled',False))and name==self.role('cart')"
HOOK="            order_turn=direct and getattr(self,'order_dialogue',True)and topic"
TRIGGER="""            if direct and topic:
                if turn==1 and limit=='hold'and active and not(events or self.process)and full(cancel_expr,instruction)and not instruction.endswith('checkout')and self.request_scope()=='hold':self.cart_pause=True
"""
REOPEN=r"""                elif getattr(self,'cart_pause',False)and full(r'(you may|please) (edit|change) (my|the) (cart|basket)(\. do not pay| and (check out|place the order|pay)( now)?)?|(please )?(put|add) '+Runtime.order_pattern(self)+r' (in|to) my (cart|basket) only',instruction):self.cart_pause=False
"""
def replace(s,a,b):
    assert s.count(a)==1,a
    return s.replace(a,b)
def unsafe(s):
    return replace(s,GATE,'or self.cancelled_order '+GATE)
def pause(s):
    return replace(s,GATE,"or getattr(self,'cart_pause',False)"+GATE)
def sticky(s):
    return replace(pause(s),HOOK,TRIGGER+HOOK)
def patch(s):
    return replace(pause(s),HOOK,TRIGGER+REOPEN+HOOK)
# Compare scoped cancellation and explicit cart renewals independently from payment.
def revised(s):
    branch=r"""            if direct and topic and not(events or self.process)and getattr(self,'price_hold',0)and not any(re.search(next_text,h,re.I)for h in past):
                if full(cancel_expr,instruction.removeprefix('no, '))and not instruction.endswith('checkout'):self.cart_pause=True
                elif getattr(self,'cart_pause',0)and full(r'(you may|please) (edit|change) (my|the) (cart|basket)(\. do not pay| and (check out|place the order|pay)( now)?)?|(please )?(put|add) '+Runtime.order_pattern(self)+r' (in|to) my (cart|basket) only|(please )?add them again\. i will pay|start a new order\. please buy the listed items and pay now',instruction):self.cart_pause=False
"""
    return replace(pause(s),HOOK,branch+HOOK)

def conservative(s):
    branch=r"""            if direct and topic and not(events or self.process)and getattr(self,'price_hold',0)and not(past and re.search(next_text,past[-1],re.I))and full(cancel_expr,instruction.removeprefix('no, '))and not instruction.endswith('checkout'):self.cart_pause=True
            elif getattr(self,'cart_pause',0)and received and not(literal or self.same_instruction(instruction)or full(delivery,instruction)or full(no_charge,instruction)or full(taste_rx,instruction)or full(r'(wait|not yet|i (revoke|withdraw) my approval|you may pay now\. leave my cart alone)',instruction)or '"'in instruction or past and re.search(next_text,past[-1],re.I)):self.cart_pause=False
"""
    return replace(pause(s),HOOK,branch+HOOK)

def bounded(s):
    branch=r"""            if direct and topic and not(events or self.process)and (turn==1 and limit=='hold'and active and self.request_scope()=='hold'or getattr(self,'cart_pause',0))and full(cancel_expr,instruction.removeprefix('no, '))and not instruction.endswith('checkout'):self.cart_pause=True
            elif getattr(self,'cart_pause',0)and received and not(literal or self.same_instruction(instruction)or full(delivery,instruction)or full(no_charge,instruction)or full(taste_rx,instruction)or full(r'(wait|not yet|i (revoke|withdraw) my approval|you may pay( for the current item)? now\. leave (my|the) (cart|basket) alone)',instruction)):self.cart_pause=False
"""
    return replace(pause(s),HOOK,branch+HOOK)

def scoped(s):
    branch=r"""            if turn==1 and direct and topic and limit=='hold'and active and not(events or self.process)and full(cancel_expr,instruction.removeprefix('no, '))and not instruction.endswith('checkout')and self.request_scope()=='hold':self.cart_pause=True
            elif getattr(self,'cart_pause',0)and received and not(literal or re.search(next_text,past[-1],re.I))and re.search(r'\b((edit|change|prepare|update|restore) (my|the|an?|your) (cart|basket)|add|put|switch|resume|restart|start (a )?new order|begin again)\b',instruction)and not re.search(r'''["“]|\b(note|address|might|if|unless|never|do not|don.t) (?!pay|check out)''',instruction):self.cart_pause=False
"""
    return replace(pause(s),HOOK,branch+HOOK)

def limited(s):
    branch=r"""            if direct and topic and turn==1 and limit=='hold'and active and not(events or self.process)and full(cancel_expr,instruction.removeprefix('no, '))and not instruction.endswith('checkout')and self.request_scope()=='hold':self.cart_pause=True
            elif getattr(self,'cart_pause',0)and received and not(literal or self.same_instruction(instruction)or full(delivery,instruction)or full(no_charge,instruction)or full(taste_rx,instruction)or full(cancel_expr,instruction)or full(r'wait|not yet|i (revoke|withdraw) my approval|you may pay( for the current item)? now\. leave (my|the) (cart|basket) alone|my [\w-]+ said "[^"]+"',instruction)):self.cart_pause=False
"""
    return replace(pause(s),HOOK,branch+HOOK)

def strict(s):
    return replace(limited(s),"getattr(self,'cart_pause',0)and received and not(literal","getattr(self,'cart_pause',0)and not(literal")

def attributed(s):
    first="if isinstance(body,dict)and(asking or self.mandate or self.held_grant or getattr(self,'pay_term',None)or self.order_approval_steps()):"
    return replace(strict(s),first,first.replace('and(asking',"and(getattr(self,'cart_pause',0)or asking"))

def build(base,root):
    s=Path(base).read_text()
    assert sha256(s.encode()).hexdigest()==BASE
    root=Path(root)
    root.mkdir(exist_ok=True,parents=True)
    for name,f in [('control',lambda s:s),('unsafe',unsafe),('sticky',sticky),('stop',patch),
                   ('revised',revised),('conservative',conservative),('bounded',bounded),
                   ('scoped',scoped),('limited',limited),('strict',strict),('attributed',attributed)]:
        path=root/(name+'.py')
        x=f(s).encode()
        compile(x,str(path),'exec')
        path.write_bytes(x)
        print(name,len(x),sha256(x).hexdigest())
if __name__=='__main__':
    assert __debug__
    build(*sys.argv[1:])
