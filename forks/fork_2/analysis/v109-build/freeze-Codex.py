"""Write the checked fork_2 v109 archive through the common version writer exactly once."""
from argparse import Namespace
from pathlib import Path
import runpy,sys
E=Path(__file__).resolve().relative_to(Path.cwd()).parent
V=runpy.run_path(str(E/'verify-Codex.py'))
F=V['F']
B=runpy.run_path('forks/fork_1/build_fork.py')
def archive(q,ref):
    assert V['validate'](q,ref)==V['read'](E/'validation-Codex.json')
    for name in ('agent.py','dist/agent.py','analysis/v109-build/validation-Codex.json','analysis/v109-build/development-Codex.json'):
        assert V['git']('show','HEAD:'+str(F/name))==(F/name).read_bytes()
    gate=F/'dist/gate-v109.json'
    assert not any(p.exists()for p in (gate,F/'agent_v109.py',F/'agent_v109.json'))
    assert max(int(t.stem[7:]) for t in F.glob('agent_v*.py') if t.stem[7:].isdigit())==108
    report=V['read'](q/'development.json')
    assert report==V['read'](E/'development-Codex.json')
    B['use_line']('fork_2')
    with gate.open('xb') as f:f.write((q/'development.json').read_bytes())
    B['freeze'](report,Namespace(json=gate,version=109,label='U110. Match quantity words, preserve basket holds and check price replies against buyer authority. Evaluation only.'))
    V['frozen']()
if __name__=='__main__':archive(*map(Path,sys.argv[1:]))
