"""Reconcile trial integrity, local comparisons and independently run checks."""
from pathlib import Path
import json,sys,hashlib
J=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_bytes())
def check(d,arm):
    meta=read(J/('scale-Codex.json'if arm=='scale'else'final-Codex.json'if arm=='complete'else'confirm-Codex.json'))['programs'][arm]
    v=read(J.parent/'v108-build/validation-Codex.json')['historical']
    g,b,t=d['gates'],d['builder'],d['peers']
    assert all(g[k]==value for k,value in meta.items())
    assert b['artifact_sha256']==g['sha256'] and b['source_bytes']==b['artifact_bytes']==g['bytes']<900000
    assert b['compared']>=v['compared']and b['artifact']=='scratch/'+arm+'.py'
    assert all(b[k]for k in ('ok','agent_main','similarity_ok','size_ok'))
    assert not any(b[k]for k in ('security_faults','identity_findings','team_identity','explanatory_text'))
    assert g['duties']==67 and g['holds']==56
    assert not g['static_findings']and g['independent_equal']and g['transport_equal']and g['current_passed']==49
    assert g['historical']==v['historical']and g['team']==[t[0],t[-1]]
    assert t[0].startswith('artifact '+g['sha256']+' ')and t[-1]=='worst 0'
    assert len(t)-2>=v['entries'] and all(row.endswith(' 0 0')for row in t[1:-1])
    print(arm,g['current_passed'],b['compared'],len(t)-2,t[-1])
if __name__=='__main__':
    for i,arm in enumerate(('scale',)if '--scale'in sys.argv else ('complete',)if '--complete'in sys.argv else ('ready',),1):
        dst=J/('gates-'+arm+'-Codex.json')
        if len(sys.argv)>1 and not sys.argv[1].startswith('--'):
            q=Path(sys.argv[i])
            assert all((q/x).is_file()for x in ('gates.json','team.txt','build.json'))
            d=dict(gates=read(q/'gates.json'),builder=read(q/'build.json'),peers=(q/'team.txt').read_text().splitlines())
            assert d['gates']['sha256']==hashlib.sha256((q/'arms'/(arm+'.py')).read_bytes()).hexdigest()
            check(d,arm)
            if '--capture'in sys.argv:dst.write_text(json.dumps(d,sort_keys=True,indent=1)+'\n')
            assert d==read(dst)
        check(read(dst),arm)
