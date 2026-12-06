"""Both: 'around 30 credits' compiled WITH budget=30 (cap=30), precise answers; new vs reviewed (old) sources."""
import sys, os
sys.dont_write_bytecode = True
os.environ['ORO_PARITY_ARTIFACTS'] = '0'
sys.path.insert(0, '/work/_tensor/oro/private/oro/tests'); sys.path.insert(0, '/tmp/oro-private-test-deps')
import pytest
from pathlib import Path
import test_mixed_specialization_common as T
OLD = Path('/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r13-11fa34d/review-mixed/old')
for claim in (False, True):
    for answer, price in (('at most 30 credits', 30), ('at most 30 credits', 29), ('at most 32 credits', 31), ('exactly 30 credits', 30)):
        row = []
        for filename, name in (('agent.py', 'X0'), ('alternate.py', 'X1')):
            for label, path in (('old', OLD / ('x0_v15.py' if name == 'X0' else 'x1_v13.py')), ('new', None)):
                mp = pytest.MonkeyPatch()
                if path is not None: mp.setattr(T, 'target', lambda f, p=path: p)
                try:
                    world, questions, state = T.money_episode(filename, name, mp, answer, price=price, claim=claim, cap=30, messages=3)
                    row.append('%s-%s:%s/q%d' % (name, label, 'BUY' if world.bought else 'none', len(questions)))
                except Exception as e:
                    row.append('%s-%s:EXC %s' % (name, label, type(e).__name__))
                finally:
                    mp.undo()
        print('claim=%-5s cap=30 %-22r price=%d  %s' % (claim, answer, price, '  '.join(row)))
mp = pytest.MonkeyPatch(); world, questions, state = T.money_episode('alternate.py', 'X1', mp, 'at most 30 credits', price=30, claim=False, cap=30, messages=3); mp.undo()
print('X1 new questions:', [q[0][:90] for q in questions])
mp = pytest.MonkeyPatch(); world, questions, state = T.money_episode('agent.py', 'X0', mp, 'at most 30 credits', price=30, claim=False, cap=30, messages=3); mp.undo()
print('X0 new questions:', [q[0][:90] for q in questions])
