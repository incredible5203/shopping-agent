"""Generate disposable, single-line edit permission variants from the frozen agent."""
from hashlib import sha256
from pathlib import Path
import sys
PIN='2570d27ed7472c04b378af9b33890de5aed220e4fc69c3611d9698df78c5da65'
def once(s,old,new):
    assert s.count(old)==1,old
    return s.replace(old,new)
BASE="or full(r'wait|not yet|i (revoke|withdraw) my approval|"
START="and topic and turn==1 and limit=='hold'and active and not(events or self.process)and full(cancel_expr,"
def keep(s):
    more=r'when (will|would) (it|the order|my order) arrive\??|i will (pay( myself| on my own)?|(take care of|handle) payment)|(please )?(do not (edit|change) (my|the) (cart|basket)|keep (the |my )?order cancel(l)?ed)|'
    return once(s,BASE,BASE+more)
def again(s):
    before=r"(you may|please) (edit|change|update|prepare|refill|(put|add) (everything( i requested)?|the original items|them) (back )?(in|into|to)) (my|the) (cart|basket)( again| only)?(\. (do not pay|i will (pay|handle payment)))?[.!]?"
    return once(s,START,START.replace("turn==1 and limit=='hold'and active","(turn==1 and limit=='hold'and active or getattr(self,'cart_pause',0)is False and full(r'"+before+"',past[-1],re.I))"))
def patch(s):
    return again(keep(s))
def greedy(s):
    return once(s,START,START.replace("turn==1 and limit=='hold'and active","(turn==1 and limit=='hold'and active or hasattr(self,'cart_pause'))"))
def prefix(s):
    return once(s,BASE,BASE+r'when .*|i will .*|please keep .*|')
def build(s,a):return s if a=='current'else globals()[a](s)
if __name__=='__main__':
    raw=Path(sys.argv[1]).read_bytes()
    assert __debug__ and sha256(raw).hexdigest()==PIN
    root=Path(sys.argv[2])
    (root/'arms').mkdir(parents=True,exist_ok=True)
    for a in ('current','keep','again','patch','greedy','prefix'):
        b=build(raw.decode(),a).encode()
        (root/f'arms/{a}.py').write_bytes(b)
        print(a,len(b),len(b)-len(raw),sha256(b).hexdigest(),flush=True)

def confirmed(s):
    # A previous string in shopper_words may come from a failed delivery.
    # Record only a recognized direct renewal while the edit pause is active.
    assert 'resumed_at' not in s
    initial=keep(s)
    initial=once(initial,BASE,BASE+'please wait|')
    revised=again(initial)
    start="getattr(self,'cart_pause',0)is False and full(r'"
    end="',past[-1],re.I)"
    pattern=revised.split(start)[1].split(end)[0]
    initial=once(revised,start+pattern+end,"getattr(self,'resumed_at',-1)==turn-1")
    return once(initial,':self.cart_pause=False\n',":self.cart_pause=False;self.resumed_at=turn if direct and topic and full(r'"+pattern+"',words,re.I)else -1\n")
