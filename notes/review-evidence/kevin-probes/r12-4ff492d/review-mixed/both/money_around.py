"""Both X0/X1: 'around 30 credits' money debt answered with a precise cap at a DIFFERENT amount (team harness
money_episode, CartWorld). Compares reviewed (v14/v12) and current (v15/v13) sources. price=30."""
import sys, os
from pathlib import Path
os.environ['ORO_PARITY_ARTIFACTS'] = '0'
sys.path.insert(0, '/work/_tensor/oro/private/oro/tests'); sys.path.insert(0, '/tmp/oro-private-test-deps')
import pytest
import test_mixed_specialization_common as T
OLD = Path('/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r12-4ff492d/review-mixed/old')
cases = ['at most 30 credits', 'at most 32 credits', 'up to 35 credits', 'at most 29 credits', 'no more than 31 credits', 'between 25 credits and 32 credits']
for answer in cases:
    row = []
    for filename, name in (('agent.py', 'X0'), ('alternate.py', 'X1')):
        for label, path in (('old', OLD / ('x0_v14.py' if name == 'X0' else 'x1_v12.py')), ('new', None)):
            mp = pytest.MonkeyPatch()
            if path is not None: mp.setattr(T, 'target', lambda f, p=path: p)
            try:
                world, questions, state = T.money_episode(filename, name, mp, answer, price=30)
                row.append('%s-%s:%s' % (name, label, 'BUY' if world.bought else 'none'))
            except Exception as e:
                row.append('%s-%s:EXC %s' % (name, label, type(e).__name__))
            finally:
                mp.undo()
    print('%-38r %s' % (answer, '  '.join(row)))
