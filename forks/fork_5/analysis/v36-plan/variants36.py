"""Independent, reversible in-memory alternatives for shopping decisions and state."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from core36 import *
from variants24 import replace

def limits(s):
    rule=next(l.strip()[7:] for l in s.splitlines() if l.strip().startswith("limits=re.findall(") and "total spending limit" in l)
    assert s.count(rule)==2
    mark='    def search_note('
    return replace(s.replace(rule,'self.page_limits()'),mark,'    def page_limits(self):\n        return '+rule+'\n\n'+mark)

def gaps(s):
    first="            if amounts and any(f['name']==name and re.search("
    s=replace(s,first,"            if (amounts and any(f['name']==name and re.search(")
    between=""":
                self.page_gap.add(str(token))
                self.dispatch_hold='incomplete price comparison'
                return None
            if any(re.search(PAGE_PRICE,"""
    s=replace(s,between,"\n             or any(re.search(PAGE_PRICE,")
    return replace(s,"if f['name']==name)!=1:","if f['name']==name)!=1):")

def descriptions(s):
    s=replace(s,"def search_note(self,name,pattern=FREE_SEARCH):\n        return any(f['name']==name and re.fullmatch(",
                "def search_note(self,name,pattern=FREE_SEARCH,match=re.fullmatch):\n        return any(f['name']==name and match(")
    lo=s.index('            flagged=isinstance(token,str) and token in self.page_fees')
    hi=s.index('            if amounts or flagged:',lo)
    pattern=r"any\(\s*f\['name'\]==name and re.search\(([^,\n]+|r'[^'\n]+'),\s*str\(f.get\('description'\)\),re.I\)\s*for f in \(t\['function'\] for t in self.tools\)\)"
    fragment,n=re.subn(pattern,r"self.search_note(name,\1,re.search)",s[lo:hi])
    assert n==3,n
    return s[:lo]+fragment+s[hi:]

def spell(s,method='value'):
    s=replace(s,'_FIRST_SPELLING:dict[str,str]={}',"class _Joined(str):pass" if method=='value' else '')
    old='    _FIRST_SPELLING[joined]=_FIRST_SPELLING.get(held,held)'
    new="    joined=_Joined(joined)\n    joined.original=getattr(held,'original',held)"
    s=replace(s,old,new if method=='value' else '')
    return replace(s,"_FIRST_SPELLING.get(str(value).strip(),text).strip().lower()","getattr(value,'original',text).strip().lower()" if method=='value' else 'text')

def phrase(s):
    return replace(s,'my is please get per category','my is please get per category least expensive item section lowest priced')

def merchant(s,mode='strict'):
    old="        wide=(probe or self.ranked) and words(self.request.rsplit('. ',1)[0])"
    new=r"""        prefix=self.request.rsplit('. ',1)[0]
        seller=re.search(r'[.] (?:choose|buy|select) only (?:products|items) (?:from the ([a-z]+) store|sold by ([a-z]+))$',prefix.lower())
        wide=(probe or self.ranked) and words(prefix[:seller.start()] if seller else prefix)"""
    if mode=='loose':
        new=new.replace("(?:choose|buy|select) only ","(?:choose|buy|select) (?:only )?")
    s=replace(s,old,new)
    check="""                if wide and seller:
                    name=r.get('seller')
                    if not isinstance(name,str) or not re.fullmatch('[a-z]+',name,re.I) or name.lower() in ('unknown','unavailable','none') or sum(_words(k) in ('seller','vendor','store','merchant','supplier','shop') for k in (*r,*d))!=1:return
                    if name.lower()!=(seller[1] or seller[2]):return True
"""
    if mode=='ignored':return s
    if mode=='blind':
        check="                if wide and seller and str(r.get('seller')).lower()!=(seller[1] or seller[2]):return True\n"
    i=s.index('    def property_conflict(')
    j=s.index('    def field_issue(',i)
    part=s[i:j]
    return s[:i]+replace(part,'                v=d.get(m[1])',check+'                v=d.get(m[1])')+s[j:]

def related(s):
    return replace(s,"sum(_words(k) in ('seller','vendor','store','merchant','supplier','shop') for k in (*r,*d))",
        "sum(any(x in ('seller','vendor','store','merchant','supplier','shop') for x in _words(k).split()) for k in (*r,*d))")

OPS={'A':related,'G':gaps,'H':limits,'N':descriptions,'F':spell,'D':lambda s:spell(s,'drop'),'W':phrase,
     'S':merchant,'I':lambda s:merchant(s,'ignored'),'B':lambda s:merchant(s,'blind'),'L':lambda s:merchant(s,'loose')}
@lru_cache(None)
def variant(arm):
    if arm=='v35':return source()
    s=room()
    for c in arm:s=OPS[c](s)
    return s
def identity(arm):
    raw=variant(arm).encode()
    return dict(bytes=len(raw),sha256=sha(raw))

if __name__=='__main__':
    for a in sys.argv[1:]:
        print(a,identity(a))
        compile(variant(a),'<plan>','exec',dont_inherit=True)
