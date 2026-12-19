"""Construct each experimental operation in memory on the recorded control."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from core34 import *
from variants24 import replace

from variants32 import common
def shared(s):
    mark='    def states_needs(self,ident:str,number:int,anykey:bool=False)->bool:\n'
    return replace(s,mark,mark+'        if self.property_conflict(ident):return False\n')
def priced(s):
    first=s.index('    def stated_fit(')
    stop=s.index('    def states_needs(',first)
    part=s[first:stop]
    old='        return min(fits,key=lambda i:self.price_of(i) or 0.0) if fits else None'
    assert part.count(old)==2
    new=part.replace(old,'        return self.eligible_price(fits)')+'''    def eligible_price(self,fits):
        states=[self.property_conflict(i) for i in fits]
        if None not in states:
            fits=[i for i,v in zip(fits,states) if not v]
'''+old+'\n\n'
    return replace(s,part,new)
def unknown(s):
    return replace(s,"return isinstance(v,str) and v.strip().lower() not in ('','unknown','unavailable',m[3])",
        "if isinstance(v,str) and v.strip().lower() not in ('','unknown','unavailable'):return v.strip().lower()!=m[3]")
def keep(s):
    s=replace(s,"i in self.rows and i not in self.suggested_edits and self.property_conflict(i):",
                "i in self.rows and self.property_conflict(i):")
    return replace(s,"                    self.suggested_edits.add(i)\n","")
def early(s):
    return replace(s,"    def turn_open(self,loop_cap:int,spend_cap:float)->bool:\n",
        "    def turn_open(self,loop_cap:int,spend_cap:float)->bool:\n        if self.suggested_edits and not self.cart_touched:return False\n")
def pair(s,ambiguous=False):
    first=s.index('    def property_conflict(')
    stop=s.index('    def field_issue(',first)
    part=s[first:stop]
    new=replace(part,'len(self.items)!=1','not 1<=len(self.items)<=2')
    new=replace(new,'self.items[0].qty!=1','any(item.qty!=1 for item in self.items)')
    wording="'for both items, '" if not ambiguous else "'(?:for both items, )?'"
    new=replace(new,"(?:^|[.] )the (","(?:^|[.] )'+("+wording+" if len(self.items)==2 else '')+r'the (")
    return replace(s,part,new)
def second(s):
    old='if not self.cart_touched and not self.receipts and not self.gate_ok and len(args)==2'
    s=replace(s,old,'if (not self.cart_touched or len(self.items)==2) and not self.receipts and not self.gate_ok and len(args)==2')
    mark='                if isinstance(i,str) and i in self.rows and '
    start=s.index('    def reconsider_edit(')
    end=s.index('        if (not self.field_terms',start)
    return replace(s,s[start:end],replace(s[start:end],mark,mark+'i not in self.cart_ids() and '))
def guarded(s):
    mark='        if None not in states:'
    return replace(s,mark,'        if None not in states and not self.page_gap and not any(self.unreliable_cart(r) for r in (*self.paged_obs,*self.rows.values())):')
def complete(s):
    s=replace(s,"        self.page_gap=set()","        self.page_gap=set()\n        self.ranked=False")
    s=replace(s,'        data=self.env.call(name,args,terminal)',"""        if name not in (self.roles.get('cart'),self.roles.get('cart_view')):self.ranked=False
        data=self.env.call(name,args,terminal)""")
    s=replace(s,"        early=name==roles.get('search') and len(self.items)+(4 if self.process else 3)<=self.left()<=len(self.items)+7 and self.opening_search()","""        opening=name==roles.get('search') and self.opening_search()
        early=opening and len(self.items)+(4 if self.process else 3)<=self.left()<=len(self.items)+7""")
    s=replace(s,"            if early and not args.get('cursor'):\n                pages=","            if opening and not args.get('cursor'):\n                pages=")
    s=replace(s,"                    self.page_gap.discard(None)","""                    if early:self.page_gap.discard(None)
                    self.ranked=not self.page_gap and len(self.rows)==len(rows) and all(self.property_conflict(i) is not None for i in self.rows)""")
    if '    def eligible_price(' in s:
        i=s.index('        states=[self.property_conflict(i) for i in fits]')
        j=s.index('        return min(fits',i)
        s=replace(s,s[i:j],"        if self.ranked:fits=[i for i in fits if not self.property_conflict(i)]\n")
    if 'not 1<=len(self.items)<=2 or self.msg_used' in s:
        s=replace(s,"    def property_conflict(self,i):","    def property_conflict(self,i,probe=False):\n        if len(self.items)==2 and not (probe or self.ranked):return")
        s=replace(s,"self.property_conflict(i) is not None","self.property_conflict(i,True) is not None")
    return s
def repeated(s):
    assert 'self.ranked=False' in s
    return replace(s,"i not in self.suggested_edits and self.property_conflict(i):","(self.ranked or i not in self.suggested_edits) and self.property_conflict(i):")
OPS={'T':complete,'D':repeated,'G':guarded,'H':common,'S':shared,'F':priced,'U':unknown,'K':keep,'E':early,'M':pair,'A':lambda s:pair(s,True),'J':second}
@lru_cache(None)
def variant(arm):
    if arm=='v33':return source()
    s=room()
    for c in arm:s=OPS[c](s)
    assert len(s.encode())<900000,len(s.encode())
    return s
def identity(arm):
    raw=variant(arm).encode()
    return dict(bytes=len(raw),sha256=sha(raw))
if __name__=='__main__':
    for a in sys.argv[1:]:
        print(a,identity(a))
        compile(variant(a),'<plan>','exec',dont_inherit=True)
