"""Write the checked fork_2 v94 archive through the common version writer exactly once."""
from argparse import Namespace
from pathlib import Path
import runpy,sys
E=Path(__file__).resolve().relative_to(Path.cwd()).parent
V=runpy.run_path(str(E/'verify-Codex.py'))
F=V['F']
B=runpy.run_path('forks/fork_1/build_fork.py')
def archive(q,ref):
    assert V['validate'](q,ref)==V['read'](E/'validation-Codex.json')
    for name in ('agent.py','dist/agent.py','analysis/v94-build/validation-Codex.json','analysis/v94-build/development-Codex.json'):
        assert V['git']('show','HEAD:'+str(F/name))==(F/name).read_bytes()
    gate=F/'dist/gate-v94.json'
    assert not any(p.exists()for p in (gate,F/'agent_v94.py',F/'agent_v94.json'))
    assert max(int(t.stem[7:]) for t in F.glob('agent_v*.py') if t.stem[7:].isdigit())==93
    report=V['read'](q/'development.json')
    assert report==V['read'](E/'development-Codex.json')
    B['use_line']('fork_2')
    with gate.open('xb') as f:f.write((q/'development.json').read_bytes())
    B['freeze'](report,Namespace(json=gate,version=94,label='U95. Preserve supported edit, payment, wait and price instructions through follow-up replies. Evaluation only.'))
    V['frozen']()
if __name__=='__main__':archive(*map(Path,sys.argv[1:]))
