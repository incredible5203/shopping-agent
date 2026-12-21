"""Write the checked fork_2 v97 archive through the common version writer exactly once."""
from argparse import Namespace
from pathlib import Path
import runpy,sys
E=Path(__file__).resolve().relative_to(Path.cwd()).parent
V=runpy.run_path(str(E/'verify-Codex.py'))
F=V['F']
B=runpy.run_path('forks/fork_1/build_fork.py')
def archive(q,ref):
    assert V['validate'](q,ref)==V['read'](E/'validation-Codex.json')
    for name in ('agent.py','dist/agent.py','analysis/v97-build/validation-Codex.json','analysis/v97-build/development-Codex.json'):
        assert V['git']('show','HEAD:'+str(F/name))==(F/name).read_bytes()
    gate=F/'dist/gate-v97.json'
    assert not any(p.exists()for p in (gate,F/'agent_v97.py',F/'agent_v97.json'))
    assert max(int(t.stem[7:]) for t in F.glob('agent_v*.py') if t.stem[7:].isdigit())==96
    report=V['read'](q/'development.json')
    assert report==V['read'](E/'development-Codex.json')
    B['use_line']('fork_2')
    with gate.open('xb') as f:f.write((q/'development.json').read_bytes())
    B['freeze'](report,Namespace(json=gate,version=97,label='U98. Preserve buyer waits, confirm quantities independently and respect fixed baskets and renewed cancellation. Evaluation only.'))
    V['frozen']()
if __name__=='__main__':archive(*map(Path,sys.argv[1:]))
