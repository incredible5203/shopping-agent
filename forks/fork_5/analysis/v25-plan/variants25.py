"""Independent disposable treatments. Each starts from the same frozen release."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from core25 import *
from variants24 import replace

def payment(code,mode='scoped'):
    mark='                self.page_paid=True'
    code=replace(code,mark,"                self.page_paid=amounts[0]")
    mark="        if self.page_gap and self.brief.get('pick')=='cheapest':"
    check=r"""        if self.page_paid and (bounds:=re.findall(r'(?:^|[.!?]\s+)my total budget is (\d+(?:\.\d+)?) ([A-Z]{3})[.]',self.request,re.I)):
            amount,unit=self.page_paid.split()
            if (len(bounds)!=1 or bounds[0][1].upper()!=unit.upper() or view[2] is None or
                view[2]+float(amount)>float(bounds[0][0])+1e-9):
                return 'unverified budget or limit exceeded'
"""
    if mode=='parsed':check="""        if self.page_paid and self.money_cap() and (view[2] is None or view[2]+float(self.page_paid.split()[0])>self.money_cap()):
            return 'unverified budget or limit exceeded'
"""
    if mode=='scoped':
        code=replace(code,"                if not allowed:\n                    self.page_gap",r"""                limits=re.findall(r'(?:^|[.!?]\s+)my total budget is (\d+(?:\.\d+)?) ([A-Z]{3})[.]',self.request,re.I)
                if allowed and limits:
                    x,u=amounts[0].split()
                    allowed=len(limits)==1 and u.upper()==limits[0][1].upper() and float(x)<=float(limits[0][0])
                if not allowed:
                    self.page_gap""")
    return replace(code,mark,check+mark)

def request(code,mode='scoped'):
    mark='        self.brief=brief\n'
    text=r"""        if (brief.get('pick') in (None,'any') and re.search(
            r'^(?:please )?(?:get|order|buy|choose|select) (?:one of )?the cheapest (?:in|from|suitable|eligible|matching)\b',self.request,re.I)
            and not re.search(r'\b(?:unless|if|instead|except|prefer|rather|otherwise|but)\b',self.request,re.I)):
            brief['pick']='cheapest'
"""
    if mode=='any':text="        if 'cheapest' in self.request.lower():brief['pick']='cheapest'\n"
    return replace(code,mark,mark+text)

def literal(code,mode='scoped'):
    mark="        if (self.field_questions and name==self.roles.get('search') and not _failed(observation)"
    if mode=='broad':return replace(code,mark,mark.replace('self.field_questions','self.field_terms'))
    text=r"""        if ((self.field_questions or self.field_terms and all(v and
                re.search(r'\bwith "'+re.escape(k)+r'" (?:is )?exactly "'+re.escape(v)+r'"',self.request,re.I)
                for (_,k),v in self.field_terms.items())) and name==self.roles.get('search') and not _failed(observation)"""
    return replace(code,mark,text)

def mapping(code,mode='scoped'):
    mark='        got=self.ask_shape(lists,observation,name)\n'
    text=r"""        if (name==self.roles.get('search') and lists==['results'] and
            set(observation)=={'results','total','next_cursor','sort_by'} and observation['sort_by'] in ('relevance','popularity','rating')
            and type(observation['total']) is int and len(observation['results'])<observation['total']<=2*len(observation['results'])
            and isinstance(observation['next_cursor'],str) and observation['next_cursor'].strip()
            and ((self.schemas.get(name) or {}).get('properties',{}).get('cursor') or {}).get('type')=='string'
            and all(self.ident(r,True) and type(r.get('price')) in (int,float) and type(r.get('stock')) is int
                and not self.unreliable_cart(r) for r in observation['results'])
            and any(f['name']==name and re.fullmatch(r'(?:search|find|list) (?:products|items|listings)[.] (?:reading (?:each|every) page is free|all pages are free)[.]?',str(f.get('description')),re.I) for f in (t['function'] for t in self.tools))):
            got=dict(rows='results',count='total',next='next_cursor',next_arg='cursor',price='price',stock='stock')
"""
    if mode=='broad':
        text="""        if 'results' in lists:
            got=dict(rows='results',count='total',next='next_cursor',next_arg='cursor',price='price',stock='stock')
"""
    return replace(code,mark,mark+text)

ARMS={'F':payment,'P':request,'L':literal,'S':mapping,
      'f':lambda code:payment(code,'parsed'),'p':lambda code:request(code,'any'),
      'l':lambda code:literal(code,'broad'),'s':lambda code:mapping(code,'broad')}

@lru_cache(None)
def variant(arm):
    if arm=='v24':return source()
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
