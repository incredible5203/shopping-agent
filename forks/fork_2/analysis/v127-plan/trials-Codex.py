"""Disposable proposals for evidence-based quantities. Never install a trial or contact a service."""
from pathlib import Path
import runpy,sys
K=Path(__file__).resolve().parent
A=K.parent
N=A/'v126-plan'
V=runpy.run_path(str(N/'evidence-Codex.py'))
T=runpy.run_path(str(N/'trials-Codex.py'))
PIN=V['chosen']
once=T['once']
shared={}
def units(s):
    # Find the two fixed unit enumerations by ownership. No registry is copied into a candidate.
    start=s.index('(?-i:',s.index('    def read_items('))
    end=s.index(')',start)+1
    old=s[start:end]
    assert old[5:-1].count('|')==11
    return old
def demand(s):
    return once(s,units(s),r'[A-Za-zµμ%]{1,16}')
def change(s,arm):
    if arm in ('parse','typed','combined','proof'):s=demand(s)
    if arm=='parse':return s
    start=s.index("                u=r'",s.index('    def need_stated('))
    end=s.index('            return any(_near_within',start)
    if arm=='drop':return s[:start]+"                pass\n"+s[end:]
    body=r"""                u=r'(\d{1,12})(\.\d{1,12})? ?([A-Za-zµμ%]{1,16})'
                a=_f('((?i:at least|at most|under|over)) '+u,value)
                z=pairs[0][1].strip()
                if a:
                    b=_f(u,z)
                    def v(i,f,k):
                        f=(f or'')[1:]
                        return k,int(i+f)*10**(12-_n(f))
                    if not b:return False
                    (p,x),(q,y)=v(*a.groups()[1:]),v(*b.groups())
                    if p!=q:return False
                    return {'at least':y>=x,'at most':y<=x,'under':y<x,'over':y>x}[a[1].lower()]
"""
    if arm in ('combined','proof'):
        body=once(body,'                    b=_f(u,z)',r"""                    b=_f(u,z)
                    if not b and (dual:=_f('('+u+r')\s*=\s*('+u+')',z))and dual[4]!=dual[8]:
                        b=_f(u,dual[1]if dual[4]==a[4]else dual[5])""")
    s=s[:start]+body+s[end:]
    if arm=='proof':
        mark="        elif state==UNCLEAR and known and not self.need_holds(ident,need):"
        s=once(s,mark,r"""        elif state==UNCLEAR and _limits(value)and _n(known)==1:
            bound=_f(r'(?i:at least|at most|under|over) \d+(?:\.\d+)? ?([a-zA-Zµμ%]+)',value.strip())
            seen=_f(r'\d+(?:\.\d+)? ?([a-zA-Zµμ%]+)',known[0][1].strip())
            state=CONFIRMED if bound and seen and bound[1]==seen[1]else PROOF
"""+mark)
    return s
def build(path,q):
    b=path.read_bytes()
    assert V['sha'](b)==PIN
    base=b.decode()
    arms=dict(base=base,**{k:change(base,k)for k in ('drop','parse','scalar','typed','combined','proof')})
    for k in ('typed','combined','proof'):
        assert units(base)[5:-1]not in arms[k]and "k in('mb','ml','mm')"not in arms[k]
    return T['T']['write'](q,arms)
if __name__=='__main__':build(*map(Path,sys.argv[1:]))
