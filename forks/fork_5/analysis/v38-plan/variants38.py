"""Compare seller forms, absent detail on zero stock, and necessary price witnesses."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from core38 import *
from variants24 import replace

def change(code,mode):
    if mode in ('J','H'):
        now="room=max(2,self.max_steps//5-len(self.items)-self.tail())"
        when='self.ranked' if mode=='J' else 'self.ranked and self.suggested_edits and not self.cart_touched'
        return replace(code,now,'room=left if '+when+' else '+now[5:])
    a=code.index('    def property_conflict(')
    b=code.index('    def field_issue(',a)
    block=code[a:b]
    if mode in 'WZ':
        check="                if wide and seller and type(r.get('stock')) is int and r['stock']==0:return True\n"
        block=replace(block,check,'')
        pos=block.index('            d=next(')
        moved=check[4:]
        if mode=='Z':moved=moved.replace("type(r.get('stock')) is int and r['stock']==0","r.get('stock') in (0,1)")
        block=block[:pos]+moved+block[pos:]
    if mode in 'PM':
        block=replace(block,'([a-z]+) is the sole acceptable seller','([a-z ]+) is the sole acceptable seller')
        if mode=='P':
            block=replace(block,"name.lower() in ('unknown','unavailable','none')","name.lower().split()[0] in ('unknown','unavailable','none','not','no')")
    if mode in 'GBD':
        a1=block.index('                    if not isinstance(name')
        stop=block.index(':return\n',a1)
        test="probe!=2 and (n:=self.item_number(i)) and any(j in self.full and self.item_number(j)==n and self.buyable(j) and self.states_needs(j,n) and (p:=self.price_of(j)) is not None and p<(self.price_of(i) or 0) and self.property_conflict(j,2) is False for j in self.named_ids(n))"
        if mode=='D':test="any((self.price_of(j) or 0)<(self.price_of(i) or 0) for j in self.rows)"
        if mode=='B':test='True'
        block=block[:stop]+':return True if '+test+' else None'+block[stop+len(':return'):]
    assert code[a:b]!=block
    return code[:a]+block+code[b:]

@lru_cache(None)
def variant(arm):
    if arm=='v37':return source()
    s=room()
    for c in arm:
        if c!='X':s=change(s,c)
    return s
def identity(arm):
    raw=variant(arm).encode()
    return dict(bytes=len(raw),sha256=sha(raw))

if __name__=='__main__':
    for a in sys.argv[1:]:
        print(a,identity(a))
        compile(variant(a),'<plan>','exec',dont_inherit=True)
