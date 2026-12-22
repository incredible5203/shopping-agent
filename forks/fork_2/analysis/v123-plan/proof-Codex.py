"""Independent follow-up to the unsafe restart trial. Require a live literal proof before charging."""
from pathlib import Path
import runpy,sys,json
K=Path(__file__).resolve().parent
T=runpy.run_path(str(K/'trials-Codex.py'))
R=T['R']
def build(q):
    m=json.loads((q/'meta.json').read_text())
    s=(q/'arms/renew.py').read_text()
    assert R['sha'](s.encode())==m['renew']['sha256']
    s=T['once'](s,"if pay and msg!='go ahead':self.renewed=tn","if pay and msg!='go ahead' and(':'not in req or self.needs_now()):self.renewed=tn")
    line="        reason=self.spending_hold(lines,payable=True)"
    check="""        if _ga(self,'renewed',-1)==self.msg_used and self.needs_now():
            if _n(self.items)!=1 or _n(lines)!=1 or not all(n==1 and need in self.request and (a:=self.observed_attrs.get(i))and a==_g(self.record(i))and a.get(need.partition(': ')[0])==need.partition(': ')[2]for i in lines for n,need in self.needs_now()):return UNPROVEN
"""
    data=T['once'](s,line,check+line).encode()
    compile(data,'proof','exec')
    (q/'arms/proved.py').write_bytes(data)
    m['proved']=dict(bytes=len(data),room=899999-len(data),sha256=R['sha'](data))
    (q/'meta.json').write_text(json.dumps(m,indent=1,sort_keys=True)+'\n')
    print(m['proved'])
if __name__=='__main__':build(Path(sys.argv[1]))
