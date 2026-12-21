"""Archive the exact evaluated build once through the common version writer."""
from argparse import Namespace
from pathlib import Path
import runpy,sys
E=Path(__file__).parent
V=runpy.run_path(str(E/'verify-Codex.py'))
F=V['F']
B=runpy.run_path('forks/fork_1/build_fork.py')
def archive(o):
    raw=V['G']['build']()
    for name in ('agent.py','dist/agent.py'):
        assert V['git']('show','HEAD:'+str(F/name))==(F/name).read_bytes()==raw
    for name in ('development','validation'):
        assert (o/(name+'.json')).read_bytes()==(E/(name+'-Codex.json')).read_bytes()
    x=o/'broad/retained-psthda'
    assert (x/'gates.json').read_bytes()==(E/'gates-Codex.json').read_bytes()
    assert (x/'team.txt').read_bytes()==(o/'team.txt').read_bytes()==(E/'team-Codex.txt').read_bytes()
    gate=F/'dist/gate-v84.json'
    assert not any(p.exists()for p in (gate,F/'agent_v84.py',F/'agent_v84.json'))
    assert max(int(t.stem[7:]) for t in F.glob('agent_v*.py') if t.stem[7:].isdigit())==83
    report=V['read'](o/'development.json')
    V['pinned'](report)
    assert report==dict(V['read'](x/'build.json'),artifact=str(F/'dist/agent.py'))
    assert V['read'](o/'validation.json')['source']['sha256']==report['artifact_sha256']
    B['use_line']('fork_2')
    with gate.open('xb') as f:f.write((o/'development.json').read_bytes())
    B['freeze'](report,Namespace(json=gate,version=84,label='U85. Distinguish inscriptions from cancellations and retain waits through weekday questions and acknowledgements. Evaluation only.'))
    V['frozen']()
if __name__=='__main__':
    if not __debug__:raise SystemExit('Require assertions')
    archive(Path(sys.argv[1]))
