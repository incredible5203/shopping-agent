"""Construct each experimental operation in memory on the recorded control."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from core33 import *
from variants24 import replace

def conflict(s,loose=False):
    if '    def property_conflict(' in s:return s
    body=r'''    def property_conflict(self,i):
        if len(self.items)!=1 or self.msg_used or self.bound or self.field_terms or self.items[0].qty!=1:return
        m=re.search(r'(?:^|[.] )the ([a-z]+) must be exactly (")?([a-z-]+)(?(2)")[.]?$',self.request.lower())
        if m and not re.search(r'\b(?:example|unless|if|except|ignore|must|or|instead)\b',self.request[:m.start()],re.I):
            r=self.full.get(i) or self.rows.get(i) or {}
            d=r.get('attributes')
            if isinstance(d,dict) and m[1] not in r and sum(isinstance(v,dict) for v in r.values())==1:
                v=d.get(m[1])
                return isinstance(v,str) and v.strip().lower() not in ('','unknown','unavailable',m[3])

'''
    if loose:body=body.replace('must be exactly ','must be (?:exactly )?')
    return replace(s,'    def field_issue(self,bag):',body+'    def field_issue(self,bag):')
def advise(s):
    mark='    def reconsider_edit(self,args):\n'
    return replace(conflict(s),mark,mark+'''        if not self.cart_touched and not self.receipts and not self.gate_ok and len(args)==2 and any(type(v) is int and v==1 for v in args.values()):
            for i in args.values():
                if isinstance(i,str) and i in self.rows and i not in self.suggested_edits and self.property_conflict(i):
                    self.suggested_edits.add(i)
                    return 'No step used. Check the exact property before choosing an item.'
''')
def protect(s):
    mark='    def basket_issue(self,view):\n'
    return replace(conflict(s),mark,mark+"""        if any(self.property_conflict(i) for i in view[0]):return 'conflicting exact property'
""")
def hold(s,wide=False):
    start=s.index('    def act(self,name:str')
    end=s.index('            if amounts or flagged:',start)
    part=s[start:end]
    assert part.count('                return None')==3
    return replace(s,part,part.replace('                return None',"                self.dispatch_hold='incomplete price comparison'\n                return None",3 if wide else 2))
def early(s):
    return replace(s,"if self.page_gap and self.dispatch_hold=='incomplete price comparison'","if self.page_gap and not self.process and not self.cart_ids():return False\n        if self.page_gap and self.dispatch_hold=='incomplete price comparison'")
def context(s):
    mark='example|unless|if|except|ignore|must|or|instead'
    return replace(s,mark,mark+'|rule|previous|prior|case|fallback|not|formerly|old|past')
OPS={'C':context,'X':lambda s:s,'A':advise,'B':protect,'L':lambda s:conflict(s,True),'R':hold,'W':lambda s:hold(s,True),'E':early}
@lru_cache(None)
def variant(arm):
    if arm=='v32':return source()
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
