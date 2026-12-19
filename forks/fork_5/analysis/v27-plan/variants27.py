"""Independent, reversible hypotheses. No source file or agent process is patched on disk."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from core27 import *
from variants24 import replace

FREE=r"r'(?:search|find|list) (?:products|items|listings)[.] (?:reading (?:each|every) page is free|all pages are free)[.]?'"

def admit(code,mode):
    mark="        keep=ends | cart | {self.roles.get('offer')}"
    if mode=='all':
        mark="        return [t for t in tools if t['function']['name'] in keep] or tools"
        return replace(code,mark,"        if not self.step:keep.add(self.roles.get('search'))\n"+mark)
    condition="""not self.step and left==len(self.items)+5 and 0<len(self.items)<=2
                and self.brief.get('pick')=='cheapest' and all(i.qty==1 for i in self.items)
                and not (self.process or self.bound or self.cart_touched or self.rushed() or self.rows)
                and (search:=self.roles.get('search')) and search not in ends|cart
                and ((self.schemas.get(search) or {}).get('properties',{}).get('cursor') or {}).get('type')=='string'
                and any(f['name']==search and re.fullmatch("""+FREE+""",str(f.get('description')),re.I)
                    for f in (t['function'] for t in self.tools))"""
    code=replace(code,mark,mark+"\n        if ("+condition+"):\n            keep.add(search)")
    if mode=='plain':return code
    mark='        name,args,roles=(job.name,job.args,self.roles)\n        if name==roles.get(\'cart\'):'
    code=replace(code,mark,mark.split('\n')[0]+"""
        early=name==roles.get('search') and ("""+condition.replace('left==','self.left()==').replace('search not in ends|cart',"all(search!=roles.get(k) for k in ('buy','refuse','cart','cart_view'))")+""")
        if early:self.page_gap.add(None)
        if name==roles.get('cart'):""")
    mark="            paged=self.more_pages(name,args,observation) or self.change_any(name,args,observation)"
    extra="""
            if early and not args.get('cursor'):
                pages=[observation]+self.paged_obs
                if (1<=len(pages)<=2 and all(isinstance(p,dict) and set(p)=={'results','total','sort_by','next_cursor'}
                        and type(p['total']) is int and p['total']==observation['total'] and p['sort_by']==observation['sort_by']
                        and isinstance(p['results'],list) and p['results'] for p in pages) and pages[-1]['next_cursor'] is None
                        and (len(pages)==1 or isinstance(observation['next_cursor'],str) and observation['next_cursor'].strip())
                        and len(rows:=[r for p in pages for r in p['results']])==observation['total']
                        and all(isinstance(r,dict) and self.ident(r,True) and not self.unreliable_cart(r)
                            and type(r.get('price')) in (int,float) and math.isfinite(r['price']) and r['price']>=0
                            and type(r.get('stock')) is int for r in rows) and len({self.ident(r,True) for r in rows})==len(rows)):
                    self.page_gap.discard(None)"""
    return replace(code,mark,mark+extra)

def menu(code,wide=False):
    a=code.index('    def context(self)->')
    z=code.index('    def join_opens(',a)
    block=code[a:z]
    assert block.count('self.listed()')==2
    new='self.offered()' if wide else "self.offered() if not self.step and self.left()<=len(self.items)+5 and self.brief.get('pick')=='cheapest' else self.listed()"
    return code[:a]+block.replace('self.listed()',new)+code[z:]

def duty(code,wide=False):
    mark="        if self.page_gap and self.brief.get('pick')=='cheapest':"
    if wide:return replace(code,mark,"        if not self.pages_read and self.brief.get('pick')=='cheapest':return 'incomplete price comparison'\n"+mark)
    mark="            arg=(self.shapes.get(name) or {}).get('next_arg') or 'cursor'"
    clause=r"""            if (isinstance(token,str) and token.strip() and not self.page_paid
                and re.search(r'(?:^|[.!?]\s+)you must read the second page before buying[.] i approve its \d+(?:[.]\d+)? [A-Z]{3} fee[.]$',self.request,re.I)
                and not any(f['name']==name and re.fullmatch("""+FREE+""",str(f.get('description')),re.I)
                    for f in (t['function'] for t in self.tools))):
                self.page_gap.add(token)
"""
    return replace(code,mark,clause+mark)

def available(code):
    return replace(code,"ident not in lost and (ident not in self.gone) and (ident not in self.cart_ids())","ident not in lost and not self.sold_out(ident) and (ident not in self.cart_ids())")

def quote(code,naive=False,strict=False):
    mark="        price=entry.get('price') if isinstance(entry,dict) else None"
    if naive:return replace(code,mark,"        price=(self.rows.get(ident) or {}).get('price')")
    extra="""
        if len(lost)==len(self.items)==1 and self.brief.get('pick')=='cheapest':
            row=self.rows.get(ident) or {}
            unit=(self.rows.get(lost[0]) or {}).get('currency')
            if isinstance(unit,str) and re.fullmatch('[A-Z]{3}',unit) and (self.rows.get(lost[0]) or {}).get('category')==self.items[0].shelf:
                price=row.get('price')
                if (not self.items[0].shelf or row.get('category')!=self.items[0].shelf or row.get('currency')!=unit
                        or self.unreliable_cart(row) or type(row.get('stock')) is not int or row['stock']<self.items[0].qty
                        or type(price) not in (int,float) or not math.isfinite(price) or price<0):return ident"""
    if not strict:
        extra=extra.replace("if isinstance(unit,str)", "if all(k in row for k in ('currency','stock','price','category')) and isinstance(unit,str)")
    return replace(code,mark,mark+extra)
def guard(code):
    mark="if all(k in row for k in ('currency','stock','price','category')) and isinstance(unit,str)"
    rule="""if (all(k in row for k in ('currency','stock','price','category')) and all(
                    set(r)<={'sku','title','category','price','stock','currency','attributes','stale'}
                    and not re.search(r'price|fee|amount|cost|discount|bundle|pack|offer|charge|rebate|tax|unit|delivery|shipping',_dump(r.get('attributes')),re.I)
                    for key,r in self.rows.items() if key not in lost and r.get('category')==self.items[0].shelf)
                    and isinstance(unit,str))"""
    return replace(code,mark,rule)

def defer_cart(code):
    mark="        terminal=name in endings\n        if terminal:\n            if self.finished"
    return replace(code,mark,"""        terminal=name in endings
        if not terminal and name==self.roles.get('cart') and None in self.page_gap and not self.cart_touched and not self.cart_ids() and self.brief.get('pick')=='cheapest':
            self.dispatch_hold='incomplete price comparison'
            return None
        if terminal:
            if self.finished""")

def early(code):
    mark='    def turn_open(self,loop_cap:int,spend_cap:float)->bool:\n'
    return replace(code,mark,mark+"""        if (None in self.page_gap and not self.cart_touched and not self.process and not self.cart_ids()
                and all(f['function']['name']!=self.roles.get('search') for f in self.offered())):return False
""")

ARMS={'Y':early,'Z':defer_cart,'H':guard,'O':lambda c:admit(c,'guarded'),'o':lambda c:admit(c,'plain'),'w':lambda c:admit(c,'all'),
      'V':menu,'v':lambda c:menu(c,True),'D':duty,'d':lambda c:duty(c,True),
      'S':available,'P':quote,'q':lambda c:quote(c,strict=True),'p':lambda c:quote(c,True)}

@lru_cache(None)
def variant(arm):
    if arm=='v26':return source()
    code=room()
    for ch in arm:code=ARMS[ch](code)
    assert len(code.encode())<900000,(arm,len(code.encode()))
    return code

def identity(arm):
    code=variant(arm).encode()
    return dict(sha256=sha(code),bytes=len(code))
if __name__=='__main__':
    for arm in sys.argv[1:]:
        print(arm,identity(arm))
        compile(variant(arm),'<plan>','exec',dont_inherit=True)
