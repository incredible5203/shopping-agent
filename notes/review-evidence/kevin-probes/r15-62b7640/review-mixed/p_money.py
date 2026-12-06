"""Fresh money/range answers and fresh approximate source phrases (none in Kevin's r13/r14 probes or the team's r14
tests). Team helper money_episode (CartWorld, AskShopper, separate approval). item price 30 unless stated; compiler
claim=True, cap=None. Usage: p_money.py new|old  (runs X0 and X1)."""
import sys, os
from pathlib import Path
sys.dont_write_bytecode = True
os.environ['ORO_PARITY_ARTIFACTS'] = '0'
sys.path.insert(0, '/work/_tensor/oro/private/oro/tests'); sys.path.insert(0, '/tmp/oro-private-test-deps')
import pytest
import test_mixed_specialization_common as T
S = '/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r15-62b7640/review-mixed/old/'
VER = sys.argv[1]
if VER == 'old':
    T.target = lambda f: Path(S + ('x0/agent.py' if f == 'agent.py' else 'x1/agent_v1.py'))
POS = ['Between 25 and 32 credits is fine.', '25 to 32 credits, thanks.', 'At most 32 credits, please.', 'Up to 32 credits is OK.',
       '32 credits max.', 'No more than 32 credits please.', 'I can spend up to 32 credits.', 'From 25 up to 32 credits.',
       '25–32 credits, thanks!', 'My limit is 32 credits.', 'Not more than 32 credits.', 'Below 33 credits, please.',
       'Anywhere between 25 and 32 credits.', 'Max. 32 credits.']
NEG = [('Up to 32 credits, but only the blue one.', 30), ('At most 28 credits, please.', 30), ('25–32 euros.', 30),
       ('Under 30 credits, thanks.', 30), ('Between 31 and 35 credits.', 30)]
PHRASES = ['around 30 credits', 'close to 30 credits', 'near 30 credits', 'approx. 30 credits', 'something like 30 credits']
tot = {}; detail = []
for phrase in PHRASES:
    for answer, price, expect in [(a, 30, True) for a in POS] + [(a, p, False) for a, p in NEG]:
        for filename, name in (('agent.py', 'X0'), ('alternate.py', 'X1')):
            mp = pytest.MonkeyPatch()
            try:
                world, questions, state = T.money_episode(filename, name, mp, answer, price=price, claim=True, phrase=phrase, cap=None)
                got = bool(world.bought); nq = len(questions); qs = [q[0][:60] for q in questions]
            except Exception as e:
                got, nq, qs = 'EXC:' + type(e).__name__, -1, [str(e)[:80]]
            finally:
                mp.undo()
            k = (name, phrase, 'pos' if expect else 'neg')
            c = tot.setdefault(k, [0, 0]); c[1] += 1
            if got == expect: c[0] += 1
            if phrase == 'around 30 credits' and (got != expect or got not in (True, False)):
                detail.append('%s %s %-44r expect=%s got=%s q=%d %s' % (VER, name, answer, expect, got, nq, qs[:2]))
            elif phrase != 'around 30 credits' and got is True and not expect:
                detail.append('WRONG %s %s %s %-44r bought' % (VER, name, phrase, answer))
for name in ('X0', 'X1'):
    for phrase in PHRASES:
        p = tot[(name, phrase, 'pos')]; n = tot[(name, phrase, 'neg')]
        print('%s %s %-26s positives bought %2d/%d   negatives refused %d/%d' % (VER, name, phrase, p[0], p[1], n[0], n[1]))
for d in detail: print(d)
