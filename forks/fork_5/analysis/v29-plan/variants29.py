"""Independent disposable proposals on v28, with explicit unsafe comparators."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from core29 import *
from variants24 import replace

def opening(s):
    s=replace(s,"not self.step and left==len(self.items)+5 and 0<len(self.items)<=2",
        "not self.step and (left==len(self.items)+5 or not self.process and left==len(self.items)+4) and 0<len(self.items)<=2")
    return replace(s,"not self.step and len(self.items)+5<=self.left()<=len(self.items)+7",
        "not self.step and len(self.items)+(5 if self.process else 4)<=self.left()<=len(self.items)+7")

def margin(s):
    return replace(s,'1 if None in self.page_gap and self.process else 2','1 if None in self.page_gap else 2')

def budget(s,wide=False):
    key="            self.budget=budget\n        for item in self.items:"
    extra=r"""
            m=re.search(r'(?:^|[.!?]\s+)my total budget is (\d+(?:[.]\d+)?) ([A-Z]{3})[.] (?:only choose products with \2 stated|buy only an item marked with currency \2|only buy products explicitly marked in \2)[.!]?$',self.request,re.I)
            if m and brief.get('budget_scope')=='total' and budget==float(m[1]) and not re.search(
                r'\b(?:budget|spend|limit|cap|example|earlier|except|unless|instead|previous|old|if|ignore|correction)\b|[$£€]',self.request[:m.start()],re.I):
                brief['budget_unit']=m[2].upper()"""
    if wide:extra=r"""
            m=re.search(r'my total budget is [\d.]+ ([A-Z]{3})',self.request,re.I)
            if m:brief['budget_unit']=m[1].upper()"""
    return replace(s,key,key.replace('=budget\n','=budget'+extra+'\n'))

def quote(s):
    return replace(s,r"""(?:^|[.!?]\s+)(?:only choose products with""",
        r"""(?:^|[.!?]"?\s+)(?:only choose products with""")

def charges(s,wide=False):
    key="            flagged=isinstance(token,str) and token in self.page_fees"
    rule=(r"r'\b(?:fees?|charge|costs?|surcharge|price)\b'" if wide else
          r"r'\b(?:other fees apply|(?:service charge|processing fee|surcharge|additional read costs) (?:of )?(?=[\d.]*[1-9])\d+(?:[.]\d+)?|(?=[\d.]*[1-9])\d+(?:[.]\d+)? [a-z]{3} service charge)\b'")
    return replace(s,key,key+"""
            if amounts and any(f['name']==name and re.search("""+rule+""",
                str(f.get('description')),re.I) for f in (t['function'] for t in self.tools)):
                self.page_gap.add(str(token))
                return None""")

def refuse(s):
    key="if not amounts and isinstance(token,str) and (token in self.page_gap or any("
    return replace(s,key,key+"""
                    f['name']==name and re.search(r'\\b(?:(?:further page costs|service charge of) (?=[\\d.]*[1-9])\\d|fee applies per additional page)',str(f.get('description')),re.I)
                    for f in (t['function'] for t in self.tools)) or any(""")

def block(s,wide=False):
    key="early=isinstance(observation,dict) and observation.get('sort_by')=='price'"
    return replace(s,key,'early=True' if wide else """early=isinstance(observation,dict) and (observation.get('sort_by')=='price' or
                    type(observation.get('total')) is int and isinstance(observation.get('results'),list)
                    and observation['total']>len(observation['results']) and not str(observation.get('next_cursor') or '').strip())""")

def retry(s):
    key='        trimmed=job.trimmed+self.batch_learned(job,observation)'
    return replace(s,key,"""        if (near and not self.process and not self.rushed() and not args.get('cursor') and isinstance(observation,dict)
            and set(observation)=={'results','total','sort_by','next_cursor'} and isinstance(observation['next_cursor'],str)
            and not observation['next_cursor'].strip() and isinstance(observation['results'],list)
            and type(observation['total']) is int and 0<len(observation['results'])<observation['total']<=2*len(observation['results'])):
            fresh=(self.act(name,args) or {}).get('observation')
            if isinstance(fresh,dict) and isinstance(v:=fresh.get('next_cursor'),str) and v.strip() and {**fresh,'next_cursor':observation['next_cursor']}==observation:
                observation=fresh
            if fresh!=reply.get('observation'):
                near=False
                self.page_gap.add(None)
"""+key)

def stop(s,wide=False):
    key="        if (None in self.page_gap and not self.cart_touched and not self.process and not self.cart_ids()"
    clause="self.page_gap" if wide else "self.page_gap and self.dispatch_hold=='incomplete price comparison' and not self.bound and not self.page_paid and re.search(r'\\bnever read paid pages[.]?$',self.request,re.I)"
    return replace(s,key,"        if "+clause+" and not self.process and not self.cart_touched and not self.cart_ids():return False\n"+key)

OPS={'A':opening,'B':margin,'U':budget,'u':lambda s:budget(s,True),'Q':quote,
     'F':charges,'f':lambda s:charges(s,True),'G':refuse,'R':retry,
     'E':block,'e':lambda s:block(s,True),'S':stop,'s':lambda s:stop(s,True)}

@lru_cache(None)
def variant(arm):
    if arm=='v28':return source()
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
