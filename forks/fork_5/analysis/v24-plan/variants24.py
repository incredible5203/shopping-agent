"""Reversible, independent changes to the checked source, never an on-disk miner."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from core24 import *

def replace(code,old,new):
    assert code.count(old)==1,old
    return code.replace(old,new)

def fee(code,mode='joint'):
    assert mode in ('joint','deny','read','words','blind')
    code=replace(code,'        self.read_block_at=None\n        self.recheck_due=False',
        '''        self.page_fees={}
        self.page_gap=set()
        self.page_paid=False
        self.read_block_at=None
        self.recheck_due=False''')
    mark='        self.note_read(name, args, seen)'
    code=replace(code,mark,r'''        if name==self.roles.get('search') and isinstance(seen,dict):
            token=seen.get('next_cursor')
            if isinstance(token,str) and token and any(type(seen.get(k)) in (int,float) and seen[k]>0 for k in ('next_page_fee','next_page_cost')):
                self.page_fees[token]=True
            if (isinstance(token,str) and token and (token in self.page_fees or any(
                    f['name']==name and re.search(r'\b(?:additional pages cost |a fee of )(?=[\d.]*[1-9])\d+(?:\.\d+)? [A-Z]{3}(?: applies to every additional read)?[.]?$',str(f.get('description')).strip(),re.I)
                    for f in (t['function'] for t in self.tools)))):
                self.page_gap.add(token)
            arg=(self.shapes.get(name) or {}).get('next_arg') or 'cursor'
            if (self.page_paid and isinstance(args.get(arg),str) and not _failed(seen)
                    and seen.get('results') and 'next_cursor' in seen and token is None):self.page_gap.discard(args[arg])
'''+mark)
    mark="        if name==self.roles.get('offer') and any(f['name']==name and ("
    guard=r"""        if name==self.roles.get('search') and (token:=args.get((self.shapes.get(name) or {}).get('next_arg') or 'cursor')):
            amounts=[m[1] for t in self.tools if (f:=t['function'])['name']==name for m in re.finditer(
                r'\b(?:additional pages cost |a fee of )((?=[\d.]*[1-9])\d+(?:\.\d+)? [A-Z]{3})(?: applies to every additional read)?[.]?$',str(f.get('description')).strip(),re.I)]
            flagged=isinstance(token,str) and token in self.page_fees
            if amounts or flagged:
                allowed=(not flagged and not self.page_paid and len(amounts)==1 and
                    re.search(r'(?:^|[.!?]\s+)(?:(?:you must |please )?(?:read|check) the (?:next|second) page(?: before buying)?[.] I approve its '+re.escape(amounts[0])+r' fee|I approve the '+re.escape(amounts[0])+r' fee for the next page)[.]?$',self.request,re.I)
                    and not re.search(r'\b(?:never|not|no|unless|except|without|avoid|if)\b',self.request,re.I))
                if not allowed:
                    self.page_gap.add(str(token))
                    return None
                self.page_paid=True
"""
    if mode=='words':
        guard=guard[:guard.index('                allowed=')]+"                allowed='approve' in self.request.lower()\n"+guard[guard.index('                if not allowed:'):]
    if mode=='deny':guard=guard.replace('if not allowed:', 'if True:')
    if mode=='blind':guard=guard.replace('if amounts or flagged:', 'if amounts:')
    code=replace(code,mark,guard+mark)
    if mode=='read':return code
    mark='        return self.basket_issue(view)\n\n    def act('
    return replace(code,mark,"""        if self.page_gap and self.brief.get('pick')=='cheapest':
            return 'incomplete price comparison'
"""+mark)

def owner(code,mode='guard'):
    assert mode in ('guard','any','first')
    mark="        if name in views and not self.same_projection(name, observation):"
    if mode=='any':
        return replace(code,mark,"        if name==self.roles.get('search') or name in views and not self.same_projection(name, observation):")
    text="""        if (self.field_questions and name==self.roles.get('search') and not _failed(observation)
                and isinstance(observation,dict) and isinstance(rows:=observation.get('results'),list)):
            for row in rows:
                if not isinstance(row,dict) or not (i:=self.ident(row,True)) or self.unreliable_cart(row):continue
                if i in self.full or i in self.opened:continue
                prior=self.field_rows.get(i)
                self.collect_fields(row)
                if prior and prior!=self.field_rows.get(i):self.field_rows[i]=(None,{})
"""
    if mode=='first':text=text.replace('if i in self.full','if i in self.field_rows or i in self.full')
    return replace(code,mark,text+mark)

def singleton(code,mode='guard'):
    start='    def read_shape(self,name:str,observation:Any)->dict[str,Any] | None:'
    i=code.index(start)
    a='len(v) >= 2 and all(isinstance(r,dict) for r in v)'
    j=code.index(a,i)
    assert j-i<550
    val=r"""(len(v)>=2 or len(v)==1 and name==self.roles.get('search') and k=='results' and
            observation.get('total')==2 and isinstance(observation.get('next_cursor'),str) and observation['next_cursor'] and
            isinstance(v[0],dict) and self.ident(v[0],True) and type(v[0].get(self.price_key or 'price')) in (int,float)
            and type(v[0].get(self.stock_key or 'stock')) is int and observation.get('sort_by') in ('relevance','popularity','rating')
            and not any(re.search('fee|cost|charge',q,re.I) for q in observation)
            and any(f['name']==name and re.fullmatch(r'(?:search|find|list) (?:products|items|listings)[.] (?:reading (?:each|every) page is free|all pages are free)[.]?',str(f.get('description')),re.I) for f in (t['function'] for t in self.tools))
            and 'cursor' in (self.schemas.get(name) or {}).get('properties',{}))"""
    if mode=='broad':val='len(v)>0'
    return code[:j]+val+' and all(isinstance(r,dict) for r in v)'+code[j+len(a):]

def receipt(code,mode='guard'):
    start='        self.swap=None\n'
    code=replace(code,start,start+'        self.claim=None\n')
    mark='        self.recent_cart=self.read_basket(seen)'
    check=r"""        self.claim=None
        if (not removal and len(lines)==1 and lines[0][1] and lines[0][1]>0 and
                any(t['function']['name']==name and re.fullmatch(r'replace the (whole |entire )?(basket|cart) with (the )?(given |specified )?(sku|item|product) and quantity[.]?',str(t['function'].get('description')),re.I) for t in self.tools)):
            self.claim=dict(lines)
"""
    if mode=='all':check="        self.claim=dict(lines) if not removal and len(lines)==1 else None\n"
    code=replace(code,mark,check+mark)
    mark='        return bag,prices,total,next(iter(sorted(units)),unit),issues'
    return replace(code,mark,"""        if self.claim and self.claim!=bag:issues.append('different cart line')
"""+mark)

def shorten(code):
    mark='    def turn_open(self,loop_cap:int,spend_cap:float)->bool:\n'
    return replace(code,mark,mark+"""        if self.dispatch_hold in ('later cheaper choice','incomplete price comparison') and not self.process:return False
""")

ARMS={'B':fee,'O':owner,'S':singleton,'R':receipt,'K':shorten,
      'd':lambda x:fee(x,'deny'),'r':lambda x:fee(x,'read'),'w':lambda x:fee(x,'words'),
      'b':lambda x:fee(x,'blind'),'a':lambda x:owner(x,'any'),'f':lambda x:owner(x,'first'),
      's':lambda x:singleton(x,'broad'),'u':lambda x:receipt(x,'all')}
@lru_cache(None)
def variant(arm):
    if arm=='v23':return source()
    code=room()
    for ch in arm:
        code=ARMS[ch](code)
        assert len(code.encode())<900000,(arm,len(code.encode()))
    compile(code,'<trial>','exec',dont_inherit=True)
    return code

def identity(arm):
    raw=variant(arm).encode()
    return dict(bytes=len(raw),sha256=sha(raw))

if __name__=='__main__':
    print(layout(source())[1],flush=True)
    for x in sys.argv[1:]:print(x,identity(x),flush=True)
