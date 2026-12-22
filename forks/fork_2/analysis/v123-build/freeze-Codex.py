"""Write the checked fork_2 v123 archive through the common version writer exactly once."""
from argparse import Namespace
from pathlib import Path
import runpy,sys
E=Path(__file__).resolve().relative_to(Path.cwd()).parent
V=runpy.run_path(str(E/'verify-Codex.py'))
F=V['F']
B=runpy.run_path('forks/fork_1/build_fork.py')
def archive(q):
    assert V['validate'](q)==V['read'](E/'validation-Codex.json')
    for name in ('agent.py','dist/agent.py','analysis/v123-build/validation-Codex.json','analysis/v123-build/development-Codex.json'):
        assert V['git']('show','HEAD:'+str(F/name))==(F/name).read_bytes()
    gate=F/'dist/gate-v123.json'
    assert not any(p.exists()for p in (gate,F/'agent_v123.py',F/'agent_v123.json'))
    assert max(int(t.stem[7:]) for t in F.glob('agent_v*.py') if t.stem[7:].isdigit())==122
    report=V['read'](q/'history/development.json')
    assert report==V['read'](E/'development-Codex.json')
    B['use_line']('fork_2')
    with gate.open('xb') as f:f.write((q/'history/development.json').read_bytes())
    B['freeze'](report,Namespace(json=gate,version=123,label='U124. Preserve applicable payment terms and distinguish pending decisions and explicit refusals. Evaluation only.'))
    V['frozen']()
if __name__=='__main__':archive(*map(Path,sys.argv[1:]))
