"""Separate experiments on seller evidence and ambiguous cart descriptions."""
from pathlib import Path
import runpy,sys
K=Path(__file__).resolve().parent
T=runpy.run_path(str(K/'trials-Codex.py'))
once=T['once']
def stock(s):
    s=once(s,'        self.observed_attrs={}', '        self.observed_attrs={}\n        self.stock_seen={}')
    m="                    self.observed_attrs[ident]=node.get('attributes')"
    s=once(s,m,m+"\n                    self.stock_seen[ident]=self.stock_key,node.get(self.stock_key)")
    m="                if not off and (a:=self.observed_attrs.get(i))"
    line=next(v for v in s.splitlines()if v.startswith(m))
    assert line.endswith('):')
    action="((self.stock_key and (x:=self.stock_seen.get(i))and x[0]==self.stock_key and x[1]is False)or "
    return once(s,line,line.replace("not off and ","not off and "+action)[:-1]+"):")
def unique(s):
    m="        for t in self.tools:\n            f=t[FUNC]\n            if f['name']==name:return _f(r'set "
    return once(s,m,"        if sum(t[FUNC]['name']==name for t in self.tools)!=1:return\n"+m)
def build(path,q):
    b=path.read_bytes()
    assert T['V']['sha'](b)==T['PIN']
    s=b.decode()
    return T['T']['T']['write'](q,dict(base=s,unique=unique(s),stock=stock(s),both=unique(stock(s))))
if __name__=='__main__':build(*map(Path,sys.argv[1:]))
