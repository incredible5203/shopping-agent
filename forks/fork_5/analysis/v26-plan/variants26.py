"""In-memory experiments derived only from the verified release."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from core26 import *
from variants24 import replace,shorten

def clauses(code,broad=False):
    mark="        if brief.get('pick') in ('most','least') and re.search(FALLBACK_MEASURE"
    text=r"""        if brief.get('pick') in (None,'any') and re.fullmatch(
                r'(?:get one item from category "[^"\n]+"(?: with "[^"\n]+" exactly "[^"\n]+")?[.] ){1,2}'
                r'(?:(my total budget is \d+(?:[.]\d+)? [A-Z]{3}[.] ))?(?:please )?(?:select|choose) the cheapest (?:suitable|eligible) (?:products|items)[.]'
                r'(?(1)|(?: my total budget is \d+(?:[.]\d+)? [A-Z]{3}[.])?)',self.request,re.I):
            brief['pick']='cheapest'
"""
    if broad:text="""        if 'the cheapest' in self.request.lower():brief['pick']='cheapest'
"""
    return replace(code,mark,text+mark)

def ceilings(code,broad=False):
    mark=r"my total budget is (\d+(?:\.\d+)?) ([A-Z]{3})[.]"
    assert code.count(mark)==2
    if broad:return code.replace(mark,r"my [\w ]{1,40} is (\d+(?:\.\d+)?) ([A-Z]{3})[.]")
    for start in ('if self.page_paid and (bounds:=','limits='):
        find=start+"re.findall(r'(?:^|[.!?]\\s+)"+mark+"',self.request,re.I)"
        part=r"(?:^|(?<=[.!?])\s+)my (?:overall budget|total spending limit) is (\d+(?:\.\d+)?) ([A-Z]{3})[.](?= (?:(?:you must |please )?(?:read|check) the (?:next|second) page\b|my (?:overall budget|total spending limit) is ))"
        code=replace(code,find,find.replace('[.!?]', '(?<=[.!?])')+"+re.findall(r'"+part+"',self.request,re.I)")
    return code

def mapping(code,broad=False):
    mark="""            and any(f['name']==name and re.fullmatch(r'(?:search|find|list) (?:products|items|listings)[.] (?:reading (?:each|every) page is free|all pages are free)[.]?',str(f.get('description')),re.I) for f in (t['function'] for t in self.tools))):
            got=dict(rows='results'"""
    alt=r""" or
                f['name']==name and (m:=re.fullmatch(r'(?:search|find|list) (?:products|items|listings)[.] additional pages cost ((?=[\d.]*[1-9])\d+(?:[.]\d+)? [A-Z]{3})[.]',str(f.get('description')),re.I))
                and re.search(r'[.] my (?:total budget|overall budget|total spending limit) is \d+(?:[.]\d+)? [A-Z]{3}[.] you must read the second page before buying[.] i approve its '+re.escape(m[1])+r' fee[.]$',self.request,re.I)"""
    if broad:alt=" or f['name']==name"
    return replace(code,mark,mark.replace('and any(f[','and any((f[').replace('re.I) for f','re.I)'+alt+') for f'))

def reserve(code,broad=False):
    mark='or spare - pages<self.limits.auto_keep):'
    alt=r"""or spare - pages < self.limits.auto_keep and not (
                pick=='cheapest' and pages==1 and not self.pages_read and not self.rushed() and not self.process
                and not self.cart_touched and 0<len(self.items)<=2 and all(x.qty==1 for x in self.items)
                and spare-pages>=len(self.items)+2 and name==self.roles.get('search') and param=='cursor'
                and ((self.schemas.get(name) or {}).get('properties',{}).get(param) or {}).get('type')=='string'
                and isinstance(value,str) and value.strip() and isinstance(observation,dict)
                and set(observation)=={'results','total','next_cursor','sort_by'} and observation['sort_by'] in ('relevance','popularity','rating')
                and isinstance(observation['results'],list) and observation['results']
                and all(isinstance(r,dict) and self.ident(r,True) and not self.unreliable_cart(r)
                    and type(r.get('price')) in (int,float) and type(r.get('stock')) is int for r in observation['results'])
                and any(f['name']==name and re.fullmatch(r'(?:search|find|list) (?:products|items|listings)[.] (?:reading (?:each|every) page is free|all pages are free)[.]?',str(f.get('description')),re.I) for f in (t['function'] for t in self.tools)))):
"""
    if broad:alt='or spare - pages < 1):'
    return replace(code,mark,alt.rstrip())

def consent(code):
    mark='and not self.rushed() and not self.process\n                and not self.cart_touched'
    guard='(len(self.process)==1 and self.tail()==2 and self.approval_due() and self.msg_used==0 and self.process[0].get(\'messages\')==1)'
    if mark not in code:
        code=reserve(code)
    else:
        guard='(not self.process or '+guard+')'
    return replace(code,mark,mark.replace('not self.process',guard))

ARMS={'T':consent,'A':clauses,'B':ceilings,'M':mapping,'R':reserve,'K':shorten,
      'a':lambda c:clauses(c,True),'b':lambda c:ceilings(c,True),
      'm':lambda c:mapping(c,True),'r':lambda c:reserve(c,True)}
@lru_cache(None)
def variant(arm):
    if arm=='v25':return source()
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
