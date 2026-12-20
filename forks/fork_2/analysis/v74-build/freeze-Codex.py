"""Archive only committed bytes whose development and independent technical reports agree."""
from pathlib import Path
from argparse import Namespace
import runpy,subprocess,sys,json
T=Path(__file__).parent
F=Path('forks/fork_2')
V=runpy.run_path(str(T/'verify-Codex.py'))
B=runpy.run_path('forks/fork_1/build_fork.py')
def main(root):
    assert __debug__
    raw=V['gen']['build']().encode()
    for path in ('agent.py','dist/agent.py'):
        assert V['git']('show','HEAD:'+str(F/path))==(F/path).read_bytes()==raw
    assert (root/'validation.json').read_bytes()==(T/'validation-Codex.json').read_bytes()
    assert (root/'changes.json.xz').read_bytes()==(T/'changes-Codex.json.xz').read_bytes()
    report=V['read'](root/'final.json')
    assert report==V['read'](T/'development-Codex.json')
    assert report==dict(V['read'](root/'fix/build.json'),artifact='forks/fork_2/dist/agent.py')
    assert report['ok'] and report['artifact_sha256']==V['PIN'] and report['compared']>=119
    assert (root/'fix/gates.json').read_bytes()==(T/'gates-Codex.json').read_bytes()
    assert (root/'freeze-team.txt').read_bytes()==(T/'team-Codex.txt').read_bytes()
    assert max(int(t.stem[7:]) for t in F.glob('agent_v*.py') if t.stem[7:].isdigit())==73
    assert not any((F/f).exists()for f in ('agent_v74.py','agent_v74.json','dist/gate-v74.json'))
    B['use_line']('fork_2')
    gate=F/'dist/gate-v74.json'
    with gate.open('xb') as f:f.write((root/'final.json').read_bytes())
    B['freeze'](report,Namespace(json=gate,version=74,label='U75. Check omitted payment approval against the request and a direct current quote. Evaluation only.'))
    V['frozen']()
if __name__=='__main__':main(Path(sys.argv[1]))
