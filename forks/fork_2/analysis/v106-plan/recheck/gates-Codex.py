"""Bind local independent gates and peer comparisons to the chosen scratch file."""
from pathlib import Path
import json,sys,hashlib
J=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_bytes())
def check(d):
    choice=read(J/'verified-Codex.json')
    arm=choice['selected']
    meta=choice['program']
    v=read(J.parent.parent/'v105-build/validation-Codex.json')['historical']
    g,b,t=d['gates'],d['builder'],d['peers']
    assert all(g[k]==value for k,value in meta.items())
    assert b['artifact_sha256']==g['sha256'] and b['source_bytes']==b['artifact_bytes']==g['bytes']
    assert b['compared']>=v['compared']and b['artifact']=='scratch/'+arm+'.py'
    assert all(b[k]for k in ('ok','agent_main','similarity_ok','size_ok'))
    assert not any(b[k]for k in ('security_faults','identity_findings','team_identity','explanatory_text'))
    assert g['duties']==67 and g['holds']==56
    assert not g['static_findings']and g['independent_equal']and g['transport_equal']and g['current_passed']==49
    assert g['historical']==v['historical']and g['team']==[t[0],t[-1]]
    assert t[0].startswith('artifact '+g['sha256']+' ')and t[-1]=='worst 0'
    assert len(t)-2>=v['entries'] and all(row.endswith(' 0 0')for row in t[1:-1])
    print('Scratch checks',g['current_passed'],b['compared'],len(t)-2,t[-1])
if __name__=='__main__':
    dst=J/'gates-Codex.json'
    if len(sys.argv)>1:
        q=Path(sys.argv[1])
        assert {'gates','team','build'}<=set((q/'ok').read_text().split())
        d=dict(gates=read(q/'gates.json'),builder=read(q/'build.json'),peers=(q/'team.txt').read_text().splitlines())
        assert d['gates']['sha256']==hashlib.sha256((q/'arms'/(read(J/'verified-Codex.json')['selected']+'.py')).read_bytes()).hexdigest()
        check(d)
        if '--capture'in sys.argv:dst.write_text(json.dumps(d,sort_keys=True,indent=1)+'\n')
        assert d==read(dst)
    check(read(dst))
