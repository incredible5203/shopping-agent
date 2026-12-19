"""Independent changes built only in memory on the recorded control."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from core35 import *
from variants24 import replace

def shared(s):
    mark="    def act(self,name:str,args:dict[str,Any])->dict[str,Any]|None:\n"
    zero="r'(?:search|find|list) (?:products|items|listings)[.] additional pages cost 0(?:[.]0+)? [A-Z]{3}[.]?'"
    s=replace(s,"FREE_SEARCH=r'",'ZERO_SEARCH='+zero+"\nFREE_SEARCH=r'")
    n=0
    for name in ('name','search'):
        for rule in ('FREE_SEARCH',zero):
            a="any(f['name']=="+name+" and re.fullmatch("+rule+",str(f.get('description')),re.I)"
            b="for f in (t['function'] for t in self.tools))"
            sub="self.search_note("+name+("" if rule=='FREE_SEARCH' else ",ZERO_SEARCH")+")"
            s,count=re.subn(re.escape(a)+r'\s+'+re.escape(b),sub,s)
            n+=count
    assert n==6,n
    return replace(s,mark,"""    def search_note(self,name,pattern=FREE_SEARCH):
        return any(f['name']==name and re.fullmatch(pattern,str(f.get('description')),re.I) for f in (t['function'] for t in self.tools))

"""+mark)

def fields(s,broad=False):
    found="d=r.get('attributes')"
    a=s.index('    def property_conflict(')
    b=s.index('    def field_issue(',a)
    block=s[a:b]
    new="d=_fact_block(r)" if broad else "d=next((v for k,v in r.items() if isinstance(v,dict) and _words(k) in (*FIELD_GROUPS,'detail')),None)"
    return replace(s,block,replace(block,found,new))

def ignore_owner(s):
    return replace(s,"and m[1] not in r and sum(isinstance(v,dict) for v in r.values())==1:"," :")

OLD=r'be exactly (")?([a-z-]+)(?(2)")'
EXACT=r'(?:be exactly|equal) (")? *([a-z-]+(?(2)(?: [a-z-]+){0,2}))(?(2) *")'
def wording(s,kind=EXACT):
    return replace(s,'must '+OLD+'[.]?$','must '+kind+'[.]?$')

def proof(s):
    if 'and _words(k) in (*FIELD_GROUPS,' in s:
        s=replace(s,"d=next((v for k,v in r.items() if isinstance(v,dict) and _words(k) in (*FIELD_GROUPS,'detail')),None)",
            "d=next((v for k,v in r.items() if isinstance(v,dict) and _words(k) in (*FIELD_GROUPS,'detail')),None) if probe or self.ranked else r.get('attributes')")
    if EXACT in s:
        s=wording_guard(s)
    return s
def wording_guard(s):
    return replace(s,"must "+EXACT+"[.]?$","must '+(r'"+EXACT+"' if probe or self.ranked else r'"+OLD+"')+r'[.]?$")

def stop(s,guard=True):
    label="    def turn_open(self,loop_cap:int,spend_cap:float)->bool:\n"
    if not guard:return replace(s,label,label+"        if self.suggested_edits and not self.cart_touched:return False\n")
    s=replace(s,'        self.ranked=False\n        self.page_paid','        self.ranked=False\n        self.vetoes=0\n        self.page_paid')
    s=replace(s,"                    self.suggested_edits.add(i)\n","                    self.suggested_edits.add(i)\n                    if self.ranked:self.vetoes+=1\n")
    return replace(s,label,label+"        if self.ranked and self.vetoes>=4 and not self.cart_touched and self.proven_basket('due finish'):return False\n")

def veto(s):
    label='    def basket_issue(self,view):\n'
    return replace(s,label,label+"        if not self.ranked and any(self.property_conflict(i) is not None for i in view[0]):return 'unproven price'\n")

def unique(s):
    return replace(s,"if isinstance(d,dict) and m[1] not in r and sum(isinstance(v,dict) for v in r.values())==1:",
                   "if isinstance(d,dict) and sum(_words(k)==m[1] for k in (*r,*d))==1 and sum(isinstance(v,dict) for v in r.values())==1:")

def combined(s):
    return replace(s,"if isinstance(v,str) and v.strip().lower() not in ('','unknown','unavailable'):","if isinstance(v,str) and ',' not in v and v.strip().lower() not in ('','unknown','unavailable'):")

def context(s):
    i=s.index('    def property_conflict(')
    j=s.index('    def field_issue(',i)
    block=s[i:j]
    new=block.replace("if probe or self.ranked else","if wide else")
    assert new!=block
    pos=new.index("        m=re.search")
    new=new[:pos]+r"""        wide=(probe or self.ranked) and not re.search(r'\b(?:only|with|from|want|need|require|choose|select|prefer|also|ensure|avoid|should|exclusively|include|without)\b',self.request,re.I)
"""+new[pos:]
    return replace(s,block,new)

def covered(s):
    out=context(s)
    i=out.index('        wide=(probe or self.ranked)')
    j=out.index('        m=re.search',i)
    return out[:i]+r"""        words=lambda s:set(re.findall(r'\w+',s.lower()))
        wide=(probe or self.ranked) and words(self.request.rsplit('. ',1)[0])<=words(str(self.brief)+' a an buy one of the in each and these sections my is please get per category')
"""+out[j:]

OPS={'P':covered,'Q':context,'D':combined,'C':unique,'H':shared,'S':fields,'B':lambda s:fields(s,True),'I':ignore_owner,'W':wording,'X':lambda s:wording(s,r'be (?:exactly )?(")?([a-z-]+)(?(2)")'),
     'Y':lambda s:wording(s,r'be exactly (")? *([a-z-]+)(?(2) *")'),'G':proof,'R':stop,'E':lambda s:stop(s,False),'V':veto}

@lru_cache(None)
def variant(arm):
    if arm=='v34':return source()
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
