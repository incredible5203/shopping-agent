"""Construct each experimental operation in memory on the recorded control."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from core32 import *
from variants24 import replace

PRICE=r'\b(?:further|additional|extra|subsequent) (?:page|read|lookup)s? costs? (?=[\d.]*[1-9])\d'
def price(s):
    if '\nPAGE_PRICE=' in s:return s
    return replace(s,'\nREAD_COST=',"\nPAGE_PRICE=r'"+PRICE+"'\nREAD_COST=")

def units(s):
    s=price(s)
    old=r"READ_COST=r'\b(?:(?:(?:further|additional|extra) pages? costs?|(?:handling"
    return replace(s,old,r"READ_COST=PAGE_PRICE+r'|\b(?:(?:(?:handling")
def extra(s):
    s=price(s)
    s=replace(s,"amounts=[m[1] for t in self.tools","quotes=[m for t in self.tools")
    s=replace(s,"            flagged=isinstance(token,str)","            amounts=[m[1] for m in quotes]\n            flagged=isinstance(token,str)")
    return replace(s,"if amounts and sum(len(re.findall(","if any(re.search(PAGE_PRICE,m.string[:m.start()],re.I) for m in quotes) or amounts and sum(len(re.findall(")
def service(s):
    i=s.index('            if amounts and any(')
    j=s.index('                self.page_gap.',i)
    body=s[i:j]
    assert body.count('processing|access)')==2
    return replace(s,body,body.replace('processing|access)','processing|access|lookup)'))
def reversed_fee(s):
    target=r"(?:page|read|lookup)\b)'"
    left=r'(?=[\d.]*[1-9])\d+(?:[.]\d+)? [A-Z]{3} (?:handling|service|processing|access|lookup) (?:fee|charge) '
    follow=r'(?:applies )?(?:per|for (?:each|every)) (?:additional |extra )?(?:page|read|lookup)\b'
    return replace(s,target,target[:-2]+'|'+left+follow+")'")
def broad(s):
    return replace(s,"if amounts and any(f['name']==name and re.search(r'\\b(?!",r"""if amounts and any(f['name']==name and re.search('fee|charge|extra',str(f.get('description')),re.I) or f['name']==name and re.search(r'\b(?!""")

def common(s):
    start=s.index('        early=name==roles.get(')
    end=s.index('        near=early',start)
    part=s[start:end]
    tail=part[part.index(' and 0<len(self.items)<=2'):]
    only=tail.replace("search!=roles.get(k)","search!=self.roles.get(k)")
    helper="    def opening_search(self):\n        return (not self.step"+only[:-2]+" and search)\n\n"
    s=replace(s,part,"        early=name==roles.get('search') and len(self.items)+(4 if self.process else 3)<=self.left()<=len(self.items)+7 and self.opening_search()\n")
    i=s.index('        if (not self.step and (left==len(self.items)+5')
    j=s.index('            keep.add(search)',i)
    s=replace(s,s[i:j],"        if left>=len(self.items)+(4 if self.process else 3) and (search:=self.opening_search()):\n")
    return replace(s,'    def tools_kept(self,left):',helper+'    def tools_kept(self,left):')

def width(s,wide=False):
    assert 'def opening_search(' in s
    test=r"""        schema=self.schemas[name]
        props=schema.get('properties') or {}
        if (job.fresh and len(calls)==1 and set(job.args)=={'query'} and self.opening_search()
         and set(schema)=={'type','properties','additionalProperties','required'} and schema.get('required')==['query'] and schema.get('type')=='object' and schema.get('additionalProperties') is False
         and not re.search(r'page|result|first|search|show|listing|limit|only',self.request,re.I)):
            for key in ('page_size','per_page'):
                spec=props.get(key)
                if (set(props)=={'cursor','query',key} and isinstance(spec,dict) and type(n:=spec.get('maximum')) is int
                 and 1<n<=12 and type(spec.get('minimum')) is int and spec=={'type':'integer','minimum':1,'maximum':n}):
                    job.args={**job.args,key:n}
"""
    if wide:
        test="""        if self.opening_search():
            for key,spec in self.schemas[name]['properties'].items():
                if isinstance(spec,dict) and type(n:=spec.get('maximum')) is int and n>0:
                    job.args={**job.args,key:n}
"""
    lead='        stripped=self.strip_dead(name,job.args)'
    return replace(s,lead,test+lead)

def item(s):
    return replace(s,'(?:the lowest item price is ',r'(?:the (?:lowest item|product) price is ')
def optional(s):
    return replace(s,r'|(?:handling|service|access|processing) fee \d+(?:[.]\d+)? [A-Z]{3} applies only to ',
        r'|(?:(?:handling|service|access|processing) fee \d+(?:[.]\d+)? [A-Z]{3}|a \d+(?:[.]\d+)? [A-Z]{3} (?:handling|service|access|processing|lookup) fee) applies only to ')

FREE_ROW=r'(?:search|find|list) (?:products|items|listings)[.] (?:the product price is \d+(?:[.]\d+)? [A-Z]{3}|a \d+(?:[.]\d+)? [A-Z]{3} (?:handling|service|access|processing|lookup) fee applies only to (?:assembly|returns|shipping|delivery))[.] (?:reading (?:each|every) page is free|all pages are free)[.]?'
def observed(s,mark):
    if '\nFREE_ROW=' not in s:s=replace(s,'\nFREE_SEARCH=',"\nFREE_ROW=r'"+FREE_ROW+"'\nFREE_SEARCH=")
    begin=s.index('    def read_shape(' if mark=='S' else '    def pick_pages(')
    i=s.index('FREE_SEARCH',s.index('got=self.ask_shape(',begin) if mark=='S' else begin)
    return s[:i]+"FREE_SEARCH+'|'+FREE_ROW"+s[i+len('FREE_SEARCH'):]

@lru_cache(None)
def tuples(s):
    lines=s.splitlines(keepends=True)
    for node in ast.walk(ast.parse(s)):
        if not (isinstance(node,ast.Return) and isinstance(node.value,ast.Tuple) and node.lineno==node.end_lineno):continue
        row=lines[node.lineno-1]
        if re.fullmatch(r' +return \([^()\n]+\)\n',row):
            lines[node.lineno-1]=row[:-2].replace('return (','return ',1)+'\n'
    return ''.join(lines)

def exhaustion(s,wide=False):
    a=s.index('    def turn_open(')
    b=s.index('\n',s.index('self.loop_calls>=6',a))
    original=s[a:b]
    old=r"re.search(r'\bother (?:fees|charges) apply\b|\b(?:handling|service|processing|access) (?:fee|charge):? (?:of )?(?=[\d.]*[1-9])\d'"
    new=old.replace("processing|access","processing|access|lookup")
    new=new[:-1]+r"|\b(?=[\d.]*[1-9])\d+(?:[.]\d+)? [A-Z]{3} lookup (?:fee|charge)\b|(?!additional pages cost )'+PAGE_PRICE"
    if wide:new="re.search(READ_COST"
    return price(replace(s,original,replace(original,old,new)))

OPS={'N':exhaustion,'n':lambda s:exhaustion(s,True),'T':tuples,'S':lambda s:observed(s,'S'),'D':lambda s:observed(s,'D'),'F':item,'O':optional,'H':common,'W':width,'w':lambda s:width(s,True),'P':units,'Q':extra,'L':service,'R':reversed_fee,'B':broad}
@lru_cache(None)
def variant(arm):
    if arm=='v31':return source()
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
