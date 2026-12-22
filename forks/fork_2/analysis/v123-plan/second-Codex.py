"""Restore an outstanding decision on a specific replacement. Test the scope against new grants and non-grants."""
from pathlib import Path
import runpy,sys,json
K=Path(__file__).resolve().parent
S=runpy.run_path(str(K/'scopes-Codex.py'))
T,R,once=S['T'],S['R'],S['once']
def economy(s):
    head='    def refusal_stands('
    f=lambda x:"self.log({'kind':'refusal_stands',REPLY:"+x+"[:160]})"
    method='    def log_refusal(self,r):'+f('r')+'\n'
    v=s
    for x,n in [('stood',2),('self.refusal_stands()',3)]:
        assert s.count(f(x))==n
        v=v.replace(f(x),'self.log_refusal('+x+')')
    v=once(v,head,method+head)
    pattern='am (?:still )?deciding|decline|object|disagree|need (?:a moment|time) to think'
    assert s.count(pattern)==2
    pos="        if ban=='hold'and eligible and not self.mandate and (fm(reported,msg)"
    insert="        doubt=r'"+pattern+"'\n"
    v=once(v.replace(pattern,"'+doubt+r'"),pos,insert+pos)
    back=once(once(v,method,''),insert,'').replace("'+doubt+r'",pattern)
    for x in ('stood','self.refusal_stands()'):back=back.replace('self.log_refusal('+x+')',f(x))
    assert back==s
    return v
def build(q):
    m=json.loads((q/'meta.json').read_text())
    def get(x):
        b=(q/'arms'/(x+'.py')).read_bytes()
        assert R['sha'](b)==m[x]['sha256']
        return b.decode()
    new=economy(get('defer'))
    new=once(new,"or (msg.endswith('?')or fm(r'i (will approve .+|do not authorize payment|approve but (please )?wait)',msg))","or msg.endswith('?')or fm(r'i (will approve .+|do not authorize payment|approve but (please )?wait)',msg)")
    for name,b in [('economy',economy(get('share'))),('careful',new)]:
        b=b.encode()
        compile(b,name,'exec')
        (q/'arms'/(name+'.py')).write_bytes(b)
        m[name]=dict(bytes=len(b),room=899999-len(b),sha256=R['sha'](b))
        print(name,m[name])
    (q/'meta.json').write_text(json.dumps(m,indent=1,sort_keys=True)+'\n')
if __name__=='__main__':build(Path(sys.argv[1]))
