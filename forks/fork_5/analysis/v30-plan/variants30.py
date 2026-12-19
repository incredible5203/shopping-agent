"""Disposable operations and deliberately broader alternatives on a pinned release."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from core30 import *
from variants24 import replace

def menu(s):
    s=replace(s,"        if left<=self.tail()+3:\n            return (ends,ends|cart)",
        """        short=left<=self.tail()+3
        if short and (self.step or left!=len(self.items)+self.tail()+2):
            return (ends,ends|cart)""")
    s=replace(s,"        keep=ends|cart|{self.roles.get('offer')}","        keep=ends|cart if short else ends|cart|{self.roles.get('offer')}")
    s=replace(s,"left==len(self.items)+5 or not self.process and left==len(self.items)+4",
        "left==len(self.items)+5 or left==len(self.items)+4 or not self.process and left==len(self.items)+3")
    s=replace(s,"            keep.add(search)\n        if self.roles.get('offer')","            keep.add(search)\n        if short:return (ends,keep)\n        if self.roles.get('offer')")
    return replace(s,"len(self.items)+(5 if self.process else 4)<=self.left()","len(self.items)+(4 if self.process else 3)<=self.left()")
def reserve(s):
    return replace(s,'1 if None in self.page_gap else 2','0 if None in self.page_gap else 2')
def restart(s,wide=False):
    return replace(s,'near and not self.process and not self.rushed()',
        ('early' if wide else 'early and (not near or not self.process)')+' and not self.rushed()')
def cursor(s):
    s=replace(s,"set(observation)=={'results','total','sort_by','next_cursor'} and isinstance(observation['next_cursor'],str)",
        "set(observation)|{'next_cursor'}=={'results','total','sort_by','next_cursor'} and (observation.get('next_cursor') is None or isinstance(observation['next_cursor'],str))")
    s=replace(s,"and not observation['next_cursor'].strip() and isinstance(observation['results'],list)",
        "and not (observation.get('next_cursor') or '').strip() and isinstance(observation['results'],list)")
    return replace(s,"{**fresh,'next_cursor':observation['next_cursor']}==observation","{**fresh,'next_cursor':None}=={**observation,'next_cursor':None}")

def budget(s,wide=False):
    s=replace(s,"m and brief.get('budget_scope')=='total' and budget==float(m[1]) and not re.search(",
        "m and math.isfinite(float(m[1])) and float(m[1])>0 and "+(
        "not re.search(" if wide else "(brief.get('budget_scope')=='total' and budget==float(m[1]) or len(self.items)==1 and self.items[0].qty==1 and not re.search(r'[0-9]|\\b(?:maximum|at most|under|below|less|more|total|each|per|was|note|sample|never)\\b',self.request[:m.start()],re.I)) and not re.search("))
    if wide:s=replace(s,r'\b(?:budget|spend|limit|cap|example|earlier|except|unless|instead|previous|old|if|ignore|correction)\b|[$£€]',r'[$£€]')
    return replace(s,"                brief['budget_unit']=m[2].upper()","""                self.budget=brief['budget']=float(m[1])
                brief['budget_scope']='total'
                brief['budget_unit']=m[2].upper()""")

def extra(s,wide=False):
    old=r'\b(?:other fees apply|(?:service charge|processing fee|surcharge|additional read costs) (?:of )?(?=[\d.]*[1-9])\d+(?:[.]\d+)?|(?=[\d.]*[1-9])\d+(?:[.]\d+)? [a-z]{3} service charge)\b'
    types=r'(?:handling|service|processing|access) (?:fee|charge)'
    return replace(s,old,r'\b(?:fees?|charge|price)\b' if wide else
        rf'\b(?:other (?:fees|charges) apply|(?:{types}|surcharge|additional read costs):? (?:of )?(?=[\d.]*[1-9])\d+(?:[.]\d+)?|(?=[\d.]*[1-9])\d+(?:[.]\d+)? [a-z]{{3}} {types})\b')
def unquoted(s):
    return replace(s,r'(?:further page costs|service charge of) (?=[\d.]*[1-9])\d|fee applies per additional page',
        r'(?:(?:further|additional|extra) page costs|(?:handling|service|processing|access) (?:charge|fee) of) (?=[\d.]*[1-9])\d|fee applies per (?:additional|extra) page')
def zero(s):
    known=r"""any(f['name']==name and re.fullmatch(r'(?:search|find|list) (?:products|items|listings)[.] additional pages cost 0(?:[.]0+)? [A-Z]{3}[.]?',str(f.get('description')),re.I) for f in (t['function'] for t in self.tools))"""
    s=replace(s,"(token in self.page_gap or any(","(token in self.page_gap and not "+known+" or any(")
    return replace(s,"if (self.page_paid and isinstance(args.get(arg),str)","if ((self.page_paid or "+known+") and isinstance(args.get(arg),str)")
def stall(s,wide=False):
    key=r"re.search(r'\bnever read paid pages[.]?$',self.request,re.I)"
    return replace(s,key,"True" if wide else r"""("""+key+r""" or self.loop_calls>=6 and any(f['name']==self.roles.get('search') and re.search(r'\bother (?:fees|charges) apply\b|\b(?:handling|service|processing|access) (?:fee|charge):? (?:of )?(?=[\d.]*[1-9])\d',str(f.get('description')),re.I) for f in (t['function'] for t in self.tools)))""")

def scope(s):
    # A separate optional service is explicitly outside the page quote.
    filter_=r'(?![^.]* applies only to (?:[a-z]+ ){0,2}(?:wrapping|membership|assembly|returns|shipping|delivery)[.])'
    s=replace(s,r'\b(?:other (?:fees|charges) apply|',r'\b'+filter_+r'(?:other (?:fees|charges) apply|')
    return replace(s,"self.loop_calls>=6 and any(f['name']==self.roles.get('search') and re.search(",
        """self.loop_calls>=6 and any(f['name']==self.roles.get('search') and 'applies only to' not in str(f.get('description')).lower() and re.search(""")

OPS=dict(H=scope,A=menu,B=reserve,R=restart,r=lambda s:restart(s,True),N=cursor,U=budget,u=lambda s:budget(s,True),
         F=extra,f=lambda s:extra(s,True),G=unquoted,Z=zero,S=stall,s=lambda s:stall(s,True))
@lru_cache(None)
def variant(arm):
    if arm=='v29':return source()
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
