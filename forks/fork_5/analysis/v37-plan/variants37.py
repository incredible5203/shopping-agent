"""Reversible alternatives for uncertainty, explicit seller wording and repeated edits."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from core37 import *
from variants24 import replace

def merchant(s,mode):
    a=s.index('    def property_conflict(')
    b=s.index('    def field_issue(',a)
    block=s[a:b]
    if mode=='O':
        block=replace(block,'                if wide and seller:',"                if wide and seller and type(r.get('stock')) is int and r['stock']==0:return True\n                if wide and seller:")
    if mode=='B':
        start=block.index('                    if not isinstance(name')
        end=block.index('                v=d.get',start)
        block=block[:start]+"                    if str(name).lower()!=(seller[1] or seller[2]):return True\n"+block[end:]
    if mode=='S':
        block=replace(block,'([a-z]+) store|sold by ([a-z]+)','([a-z ]+) store|sold by ([a-z ]+)')
        target='seller[1] or seller[2]'+(' or seller[3]' if 'sole acceptable' in block else '')
        block=replace(block,'                    name=r.get',f'                    target={target}\n                    name=r.get')
        block=replace(block,"re.fullmatch('[a-z]+',name,re.I)","re.fullmatch(re.sub('^[a-z]+','[a-z]+',target),name,re.I)")
        block=replace(block,'!=('+target+')','!=target')
    if mode=='M':
        block=block.replace('([a-z]+) store|sold by ([a-z]+)',r'([a-z]+(?: [a-z]+)?) store|sold by ([a-z]+(?: [a-z]+)?)')
        block=replace(block,"re.fullmatch('[a-z]+',name,re.I)","re.fullmatch('[a-z]+(?: [a-z]+)?',name,re.I)")
    if mode in ('P','D'):
        block=replace(block,"[.] (?:choose|buy|select)","[.] (?:(?:choose|buy|select)")
        noun='seller' if mode=='P' else '(?:seller|supplier)'
        block=replace(block,")$',prefix.lower())",")|([a-z]+) is the sole acceptable "+noun+")$',prefix.lower())")
        block=replace(block,'(seller[1] or seller[2])','(seller[1] or seller[2] or seller[3])')
    if mode in ('E','C','F','V'):
        start=block.index('                if wide and seller:')
        end=block.index('                v=d.get(m[1])')
        seller=block[start:end]
        value=block[end:]
        value=replace(value,'                if isinstance(v,str)',"                conflict=v.strip().lower()!=m[3] if isinstance(v,str)")
        value=replace(value,':return v.strip().lower()!=m[3]',' else None')
        guard=" and not conflict" if mode=='E' else " and not (conflict and re.fullmatch('[a-z-]+',v,re.I) and v.lower() not in ('none','unspecified','missing','na'))"
        if mode in ('F','V'):
            value=value.replace('conflict=v.strip().lower()!=m[3]', 'diff=text!=m[3]').replace("and v.strip().lower() not in", "and (text:=v.strip().lower()) not in")
            guard=" and not (diff and v.isalpha() and text not in ('none','unspecified','missing','na','tbd'))"
        if mode=='V':guard=" and not (diff and v.isalpha() and sum(d==_fact_block(x) for x in self.rows.values())>1)"
        seller=replace(seller,'if wide and seller:','if wide and seller'+guard+':')
        block=block[:start]+value.rstrip()+'\n'+seller+"                return "+("diff" if mode in ('F','V') else "conflict")+"\n\n"
    assert block!=s[a:b]
    return s[:a]+block+s[b:]

def retry(s,limit):
    mark='    def turn_open(self,loop_cap:int,spend_cap:float)->bool:\n'
    s=replace(s,'        self.ranked=False\n        self.page_paid','        self.ranked=False\n        self.vetoes=0\n        self.page_paid')
    s=replace(s,"                    self.suggested_edits.add(i)\n","                    self.suggested_edits.add(i)\n                    if self.ranked:self.vetoes+=1\n")
    return replace(s,mark,mark+f"        if self.ranked and self.vetoes>={limit} and not self.cart_touched and self.proven_basket('due finish'):return False\n")

@lru_cache(None)
def variant(arm):
    if arm=='v36':return source()
    s=room()
    for c in arm:
        if c=='X':continue
        s=retry(s,4 if c=='R' else 17) if c in 'RT' else merchant(s,c)
    return s
def identity(arm):
    raw=variant(arm).encode()
    return dict(bytes=len(raw),sha256=sha(raw))

if __name__=='__main__':
    for a in sys.argv[1:]:
        print(a,identity(a))
        compile(variant(a),'<plan>','exec',dont_inherit=True)
