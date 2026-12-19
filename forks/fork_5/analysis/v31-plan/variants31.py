"""Disposable operations and deliberately broader alternatives on a pinned release."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from core31 import *
from variants24 import replace

FREE=r'(?:search|find|list) (?:products|items|listings)[.] (?:reading (?:each|every) page is free|all pages are free)[.]?'
def free(s,mode):
    base=r'(?:reading (?:each|every) page is free|all pages are free)'
    prefix=r'(?:(?:the lowest item price is \d+(?:[.]\d+)? [A-Z]{3}|no (?:handling|service|processing|access) fee)[.] )?'
    if mode=='f':prefix=r'.*'
    if mode=='Z':prefix=''
    if mode=='V':prefix=r'(?:(?:the lowest item price is \d+(?:[.]\d+)? [A-Z]{3}|no (?:handling|service|processing|access) fee|(?:handling|service|access|processing) fee \d+(?:[.]\d+)? [A-Z]{3} applies only to (?:[a-z]+ ){0,2}(?:wrapping|membership|assembly|returns|shipping|delivery))[.] )?'
    expr=FREE.replace(base,prefix+base)
    if mode=='Z':expr=expr.replace(base,'(?:'+base+r'|additional pages cost 0(?:[.]0+)? [A-Z]{3})')
    assert s.count("r'"+FREE+"'")==7
    s=s.replace("r'"+FREE+"'",'FREE_SEARCH')
    return replace(s,'class Runtime:',"FREE_SEARCH=r'"+expr+"'\n\nclass Runtime:")

def shorter(s):
    return replace(s,'early and (not near or not self.process) and not self.rushed()','early and not self.rushed()')
def longer(s):
    return replace(s,'<=self.left()<=len(self.items)+7 and 0<len(self.items)<=2','<=self.left() and 0<len(self.items)<=2')

def scoped(s,wide=False):
    return replace(s,r'(?![^.]* applies only to ',r'(?!.* applies only to ' if wide else r'(?![^.]*?(?:\d[.]\d+[^.]*)? applies only to ')
def optional(s):
    return replace(s,r'wrapping|membership|assembly|returns|shipping|delivery)[.])',r'wrapping|membership|assembly|returns|shipping|delivery|engraving)[.])')

BASE=r'(?:(?:(?:further|additional|extra) page costs|(?:handling|service|processing|access) (?:charge|fee) of) (?=[\d.]*[1-9])\d|fee applies per (?:additional|extra) page)'
READ=r'(?:(?:(?:further|additional|extra) pages? costs?|(?:handling|service|processing|access|lookup) (?:charge|fee) of) (?=[\d.]*[1-9])\d|fee applies per (?:additional|extra) page|(?:handling|service|processing|access|lookup) (?:charge|fee):? (?=[\d.]*[1-9])\d+(?:[.]\d+)? [A-Z]{3} (?:applies )?(?:per|for (?:each|every)) (?:additional |extra )?(?:page|read)\b)'
def cost(s,mode):
    expr=READ if mode!='g' else r'(?:fee|cost|charge)'
    s=replace(s,'class Runtime:',"READ_COST=r'\\b"+expr+"'\n\nclass Runtime:")
    if mode!='T':
        s=replace(s,"r'\\b"+BASE+"'",'READ_COST')
    if mode in ('T','C'):
        s=replace(s,"token in self.page_fees or any(","token in self.page_fees or any(f['name']==name and re.search(READ_COST,str(f.get('description')),re.I) for f in (t['function'] for t in self.tools)) or any(")
    return s

def lookup(s):
    if READ in s:
        return replace(s,READ,READ.replace(r'(?:page|read)\b',r'(?:page|read|lookup)\b'))
    extra=READ[READ.index('|(?:handling|service|processing|access|lookup) (?:charge|fee):'):].replace(r'(?:page|read)\b',r'lookup\b')
    return replace(s,BASE,BASE[:-1]+extra)

OPS={'K':lookup,'L':longer,'P':shorter,'D':scoped,'d':lambda s:scoped(s,True),'O':optional}
OPS.update({m:(lambda s,m=m:free(s,m)) for m in 'FZVf'})
OPS.update({m:(lambda s,m=m:cost(s,m)) for m in 'GTCg'})
@lru_cache(None)
def variant(arm):
    if arm=='v30':return source()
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
