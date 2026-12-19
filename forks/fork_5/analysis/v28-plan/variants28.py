"""Independent disposable hypotheses for the frozen agent."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from core28 import *
from variants24 import replace

def approve(s):
    mark='and not (self.process or self.bound or self.cart_touched or self.rushed() or self.rows)'
    assert s.count(mark)==2
    return s.replace(mark,"""and not (self.bound or self.cart_touched or self.rushed() or self.rows)
                and (not self.process or len(self.process)==1 and self.tail()==2 and self.approval_due() and not self.msg_used and self.process[0].get('messages')==1)""")

def margin(s):
    return replace(s,"and spare-pages>=len(self.items)+2 and name==self.roles.get('search')",
        "and spare-pages>=len(self.items)+(1 if None in self.page_gap and self.process else 2) and name==self.roles.get('search')")

def sort(s,wide=False):
    a=s.index('    def pick_pages(')
    z=s.index('        texts:',a)
    part=s[a:z]
    choices="('relevance','popularity','rating')"
    assert part.count(choices)==2
    return s[:a]+part.replace(choices,choices+"+('price',)" if wide else "("+choices+"+(('price',) if None in self.page_gap else ()))")+s[z:]

def extend(s):
    return replace(s,'not self.step and self.left()==len(self.items)+5 and 0<len(self.items)<=2',
        'not self.step and len(self.items)+5<=self.left()<=len(self.items)+7 and 0<len(self.items)<=2')

def paid(s,wide=False):
    text="and None in self.page_gap and not self.cart_touched and not self.cart_ids() and self.brief.get('pick')=='cheapest'"
    if wide:rule='self.page_gap'
    else:rule="(None in self.page_gap or self.page_gap and not (self.process or self.page_paid or self.bound))"
    return replace(s,text,text.replace('None in self.page_gap',rule))

def currency(s,strict=False):
    mark="            row=self.rows.get(ident) or {}\n            unit=(self.rows.get(lost[0]) or {}).get('currency')"
    clause=r"""
            m=re.search(r'(?:^|[.!?]\s+)(?:only choose products with ([a-z]{3}) stated|buy only an item marked with currency ([a-z]{3})|only buy products explicitly marked in ([a-z]{3}))[.!]?$',self.request,re.I)
            if m and row.get('currency')!=next(x.upper() for x in m.groups() if x):return ident"""
    if strict:clause="\n            if not row.get('currency'):return ident"
    return replace(s,mark,mark+clause)

def labels_ok(s,wide=False):
    mark="set(r)<={'sku','title','category','price','stock','currency','attributes','stale'}"
    extra="'colour','color','material','style','finish'"
    allow=mark[:-1]+','+extra+'}'
    if not wide:
        allow+=r"""
                    and all(isinstance(r[k],str) and re.fullmatch('[a-zA-Z -]{1,48}',r[k]) and not re.search(
                        'price|fee|cost|offer|charge|pack|tax|delivery|shipping|sale|rebate|discount|plus|unit|free|promo',r[k],re.I)
                        for k in ("""+extra+""") if k in r)"""
    return replace(s,mark,allow)

def cheap(s):
    return replace(s,"if value is None or later or count<=shown or (pick=='cheapest' and self.price_sorted(observation)",
        "if value is None or later or count<=shown or (pick=='cheapest' and observation.get('sort_by')=='price') or (pick=='cheapest' and self.price_sorted(observation)")

def terms(s,lax=False):
    marker='            flagged=isinstance(token,str) and token in self.page_fees'
    if lax:
        return replace(s,"(?: applies to every additional read)?[.]?$',str(f.get('description')).strip(),re.I)]",
                       "(?: applies to every additional read)?[.]?',str(f.get('description')).strip(),re.I)]")
    return replace(s,marker,marker+r"""
            if amounts and sum(len(re.findall(r'\b(?:additional pages cost |a fee of )\d',str(f.get('description')),re.I))
                    for f in (t['function'] for t in self.tools) if f['name']==name)!=1:
                self.page_gap.add(str(token))
                return None
            if not amounts and isinstance(token,str) and (token in self.page_gap or any(
                    f['name']==name and re.search(r'\b(?:additional pages cost |a fee of )(?=[\d.]*[1-9])\d+(?:[.]\d+)? [A-Z]{3}\b',str(f.get('description')),re.I)
                    for f in (t['function'] for t in self.tools))):
                self.page_gap.add(token)
                return None""")

def adjacent(s):
    # Examine only a claimed price ordering at the two adjacent margins.
    s=extend(s)
    s=replace(s,"        if early:self.page_gap.add(None)","""        near=early and self.left()>len(self.items)+5
        if early and not near:self.page_gap.add(None)""")
    mark="            paged=self.more_pages(name,args,observation) or self.change_any(name,args,observation)"
    return replace(s,mark,"""            if near:
                early=isinstance(observation,dict) and observation.get('sort_by')=='price'
                if early:self.page_gap.add(None)
"""+mark)

def neutral(s):
    mark="(?: applies to every additional read)?[.]?$',str(f.get('description')).strip(),re.I)]"
    return replace(s,mark,r"""(?: applies to every additional read)?[.]?(?: results (?:may be paginated|are (?:sorted|listed|returned) (?:in (?:relevance|price|rating|alphabetical) order|by (?:price|name|rating)))[.]?)?$',str(f.get('description')).strip(),re.I)]""")

OPS={'T':adjacent,'G':neutral,'F':terms,'f':lambda s:terms(s,True),'A':approve,'B':margin,'R':sort,'r':lambda s:sort(s,True),'E':extend,'D':paid,'d':lambda s:paid(s,True),
     'C':currency,'c':lambda s:currency(s,True),'L':labels_ok,'l':lambda s:labels_ok(s,True),'j':cheap}
@lru_cache(None)
def variant(arm):
    if arm=='v27':return source()
    s=room()
    for c in arm:s=OPS[c](s)
    assert len(s.encode())<900000
    return s
def identity(arm):
    code=variant(arm).encode()
    return dict(bytes=len(code),sha256=sha(code))
if __name__=='__main__':
    for arm in sys.argv[1:]:
        print(arm,identity(arm))
        compile(variant(arm),'<plan>','exec',dont_inherit=True)
