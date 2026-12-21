"""Validate the final revised candidate independently from the rejected 899822-byte trial."""
from pathlib import Path
from hashlib import sha256
import sys,json,runpy
J=Path(__file__).parent
N=J.parent/'v86-plan'
I=J.parent/'v86-build'
T=runpy.run_path(str(J/'trials-Codex.py'))
digest=lambda d:sha256(json.dumps(d,sort_keys=True).encode()).hexdigest()
read=lambda p:json.loads(p.read_bytes())
def match(h,b,g,team):
    src=T['meta'](T['build']('verified'))
    assert src==dict(bytes=899880,room=119,sha256='c0a0f8989db45b16b2c41e10cc4dc7a1fb60cabb9ba41bc1a2ba1bd4e442b927')
    assert h['program']==src
    ref=read(I/'validation-Codex.json')['historical']
    assert h['cases']==ref['replay']and h['recorded']==ref['reconciled']['recorded']
    assert b['artifact_sha256']==src['sha256']and b['artifact']== 'scratch/verified.py'
    assert b['source_bytes']==b['artifact_bytes']==src['bytes']and b['compared']>=ref['compared']
    assert all(b[t]for t in ('ok','agent_main','similarity_ok','size_ok'))
    assert all(not b[t]for t in ('security_faults','identity_findings','team_identity','explanatory_text'))
    assert team[0].startswith('artifact '+src['sha256']+' ')and team[-1]=='worst 0'
    assert all(t.endswith(' 0 0')for t in team[1:-1])and len(team)-2>=ref['entries']
    assert g==dict(read(N/'gates-Codex.json'),**src,team=[team[0],team[-1]])
    assert h['entries']==len(team)-2 and h['compared']==b['compared']
    assert h['checked']==g['current_passed']==49 and h['team']==team[0]and h['worst']==team[-1]
    assert h['panels']==dict(read(N/'panels-Codex.json'),arm='verified')
    assert h['edits'].keys()=={'confirmed','verified'}
    prior=read(J/'integrated-edits-Codex.json')['edit']
    for name,evidence in h['edits'].items():
        meta=T['meta'](T['build'](name))
        assert evidence==dict(prior,bytes=meta['bytes'],sha256=meta['sha256'])
def finish(q):
    r=q/'retained-verified'
    b,g=read(r/'build.json'),read(r/'gates.json')
    team=(r/'team.txt').read_text().splitlines()
    assert sorted((r/'ok').read_text().split())in (['gates','team'],['build','gates','team'])
    src=T['meta'](T['build']('verified'))
    assert (r/'arms/verified.py').read_text()==T['build']('verified')
    replay=read(r/'recorded.json')
    assert replay['sha256']==src['sha256']
    replay['sha256']=read(I/'validation-Codex.json')['historical']['control']['sha256']
    edits=runpy.run_path(str(J/'recheck-edits-Codex.py'))['compare'](q,['confirmed','verified'])
    h=dict(program=src,cases=replay['totals'],recorded=digest(replay),entries=len(team)-2,compared=b['compared'],
           checked=g['current_passed'],team=team[0],worst=team[-1],panels=read(q/'panels-Codex.json'),edits=edits)
    match(h,b,g,team)
    (q/'selected-Codex.json').write_text(json.dumps(h,indent=1,sort_keys=True)+'\n')
def verify():
    match(read(J/'selected-Codex.json'),read(J/'selected-build-Codex.json'),read(J/'selected-gates-Codex.json'),
          (J/'selected-team-Codex.txt').read_text().splitlines())
if __name__=='__main__':
    if sys.argv[1]=='--archive':verify()
    else:finish(Path(sys.argv[1]))
