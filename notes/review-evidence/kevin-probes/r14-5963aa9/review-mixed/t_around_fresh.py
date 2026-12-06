"""MIXED-N3/N8' generality: 'around N' sources answered with FRESH natural forms (none in the r13 probe
set or the new tests). Team helper money_episode (CartWorld, AskShopper). Price 30 unless stated.
Grid: phrase x budget label (cap None / 30) x compiler claim (False/True). Per engine counts."""
import sys, os
sys.dont_write_bytecode = True
os.environ['ORO_PARITY_ARTIFACTS'] = '0'
sys.path.insert(0, '/work/_tensor/oro/private/oro/tests'); sys.path.insert(0, '/tmp/oro-private-test-deps')
import pytest
import test_mixed_specialization_common as T
POS = ['Between 25 and 32 credits, please.', 'Somewhere between 25 and 32 credits.', 'Anywhere from 25 to 32 credits.', '25-32 credits.',
       'Up to 32 credits.', 'Up to 32 credits, please.', 'No more than 32 credits.', 'Under 33 credits.', 'Less than 33 credits.',
       '32 credits or less.', 'Max 32 credits.', 'I can go up to 32 credits.', 'Keep it under 33 credits.', 'No more than 32 credits, thanks.']
NEG = [('Between 25 and 29 credits.', 30), ('Up to 28 credits.', 30), ('At least 31 credits.', 30), ('Around 32 credits is fine.', 30),
       ('Between 25 and 32 dollars.', 30), ('Up to 32 credits.', 33), ('25-32 credits.', 33)]
PHRASES = ['around 30 credits', 'for about 30 credits', 'roughly 30 credits']
tot = {}
detail = []
for phrase in PHRASES:
    for cap in (None, 30):
        for claim in (False, True):
            for answer, price, expect in [(a, 30, True) for a in POS] + [(a, p, False) for a, p in NEG]:
                for filename, name in (('agent.py', 'X0'), ('alternate.py', 'X1')):
                    mp = pytest.MonkeyPatch()
                    try:
                        world, questions, state = T.money_episode(filename, name, mp, answer, price=price, claim=claim, phrase=phrase, cap=cap)
                        got = bool(world.bought); nq = len(questions); qs = [q[0][:70] for q in questions]
                    except Exception as e:
                        got, nq, qs = 'EXC:' + type(e).__name__, -1, [str(e)[:80]]
                    finally:
                        mp.undo()
                    k = (name, phrase, cap, claim, 'pos' if expect else 'neg')
                    c = tot.setdefault(k, [0, 0])
                    c[1] += 1
                    if got == expect: c[0] += 1
                    if got != expect or got not in (True, False):
                        detail.append('%s %-22s cap=%-4s claim=%-5s %-38r price=%d expect=%s got=%s q=%d %s' % (name, phrase, cap, claim, answer, price, expect, got, nq, qs[:2]))
for name in ('X0', 'X1'):
    print('##### %s' % name)
    for phrase in PHRASES:
        for cap in (None, 30):
            for claim in (False, True):
                p = tot[(name, phrase, cap, claim, 'pos')]; n = tot[(name, phrase, cap, claim, 'neg')]
                print('  %-22s cap=%-4s claim=%-5s positives bought %2d/%d   negatives refused %d/%d' % (phrase, cap, claim, p[0], p[1], n[0], n[1]))
print('##### mismatches')
for d in detail: print(d)
