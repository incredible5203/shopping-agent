"""Verify the frozen baseline, planned stages and actual file identities."""
import ast
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
PLAN = HERE.parent/'v6-plan'
sys.path[:0]=[str(HERE),str(PLAN)]
import experiments as exp

FORK = exp.layout.FORK
FILES = (FORK/'agent.py', FORK/'dist/agent.py')
APPROVAL = '1365f6d67c36245b2eac6d2fe75ab86c9d10d309'
FREEZE = '6f59d3ada1fa65214882063718fafd5d7230d484'
INTERIM='ca2c4b89fb6faaaaa4861272a981192bcb58f501'
LITERAL='1a2ff93ad40138b0ddfa52dde27b690114cf2aa2'
ARM = 'currency'
PIN = '4e791a119249fb4639e288301a94d08210e7aecd0a89ca0511669b97400a3906'
read = exp.read


def committed(commit, path):
    return subprocess.check_output(['git', 'show', commit + ':' + str(path.relative_to(exp.layout.ROOT))],
                                   cwd=exp.layout.ROOT)


def actual(path):
    assert __debug__ and path in FILES
    raw = path.read_bytes()
    assert len(raw) == 899982 and len(raw) < 900000 and sha256(raw).hexdigest() == PIN
    return raw.decode('utf-8', errors='strict')


def methods(text):
    return {f'{c.name}.{f.name}': ast.dump(f) for c in ast.parse(text).body if isinstance(c,ast.ClassDef)
            for f in c.body if isinstance(f,ast.FunctionDef)}


def qualified(key):
    from authority import qualify,quoted
    if key in ('currency','unformatted'):
        import direct
        return direct.require_currency(qualified('Fx' if key=='currency' else 'x'))
    if key.endswith('x'):
        import direct
        return direct.trial() if key=='Fx' else direct.literal(direct.restrict(quoted(exp.trial('s'))))
    if key.endswith('u'):
        return quoted(exp.trial(key.replace('u','s')))
    return qualify(exp.trial(key.replace('q2','s').replace('q','s')),key.endswith('2'))


def identity(src):
    raw=src.encode()
    return dict(bytes=len(raw),usable=899999-len(raw),sha256=sha256(raw).hexdigest())


def reconstruct():
    assert __debug__
    for path in [*PLAN.rglob('*.py'), PLAN/'stages.json', FORK/'update-plan-agent-v6-2026-12-17.md']:
        assert committed(APPROVAL,path)==path.read_bytes(),path
    frozen=FORK/'agent_v5.py'
    assert frozen.read_bytes()==committed(FREEZE,frozen)==exp.trial('v5').encode()
    for path in FILES:
        assert committed(APPROVAL,path)==frozen.read_bytes()
    sizes=read(PLAN/'cross.json')['arms']
    stages={}
    for key in ('v5','F','Fs'):
        src=exp.trial(key)
        stages[key]=exp.describe(key)
        assert all(sizes[key][k]==v for k,v in stages[key].items()) and stages[key]['usable']>=0
        compile(src,'agent.py','exec')
    assert committed(INTERIM,FILES[0])==src.encode()
    assert committed(LITERAL,FILES[0])==qualified('Fx').encode()
    src=qualified(ARM)
    for key in ('Fq','Fq2','Fu','Fx',ARM):
        stages[key]=identity(qualified(key))
        assert stages[key]['usable']>=0
    compile(src,'agent.py','exec')
    assert exp.layout.equivalent(exp.trial('v5'),exp.trial('F'))
    assert exp.layout.equivalent(qualified('unformatted'),src)
    assert src==actual(FILES[0])
    before,after=methods(exp.trial('v5')),methods(src)
    assert after.keys()-before.keys()=={'CartGate.unit_question','CartGate.direct_order'} and not before.keys()-after.keys()
    changes=sorted(k for k in before if before[k]!=after[k])
    assert changes==['CartGate.grants','CartGate.message_evidence','Ending.quiet']
    return dict(plan=APPROVAL,freeze=FREEZE,interim=INTERIM,stages=stages,changed_methods=changes,added=['CartGate.unit_question','CartGate.direct_order'],
                layout_equivalent=True,unfactored_bytes=len(qualified('unformatted').encode()))


if __name__=='__main__':
    print(json.dumps(reconstruct(),indent=2,sort_keys=True))
