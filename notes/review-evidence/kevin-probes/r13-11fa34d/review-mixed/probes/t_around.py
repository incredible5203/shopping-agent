"""Both: 'around 30 credits' registered money question answered in fresh ways (team helper money_episode, CartWorld).
claim=False: compiler does NOT mark the uncertainty (new automatic approximate staging); claim=True: compiler marks it."""
import sys, os
sys.dont_write_bytecode = True
os.environ['ORO_PARITY_ARTIFACTS'] = '0'
sys.path.insert(0, '/work/_tensor/oro/private/oro/tests'); sys.path.insert(0, '/tmp/oro-private-test-deps')
import pytest
import test_mixed_specialization_common as T
cases = [  # (answer, price, expected purchase)
 ('at most 32 credits', 31, True), ('at most 32 credits', 33, False),
 ('between 25 credits and 32 credits', 30, True), ('between 25 and 32 credits', 30, True), ('25 to 32 credits', 30, True),
 ('from 25 to 32 credits', 30, True), ('at least 25 credits and at most 32 credits', 30, True), ('no less than 25 credits and no more than 32 credits', 30, True),
 ('between 25 and 32 credits', 33, False), ('at least 31 credits and at most 32 credits', 30, False),
 ('up to 32 credits is fine', 31, True), ('At most 32 credits, thanks.', 31, True), ('I can spend up to 32 credits.', 31, True),
 ('My budget is at most 32 credits.', 31, True), ('32 credits max', 31, True), ('Anything up to 32 credits.', 31, True),
 ('a bit over 30 credits is fine', 31, False), ('a little more than 30 credits is ok', 31, False), ('around 32 credits', 31, False),
 ('at most 32 USD', 31, False), ('at most 32 credit', 31, None), ('at most 32', 31, None), ('at most 32 tokens', 31, False),
]
for claim in (False, True):
    print('##### claim=%s' % claim)
    for answer, price, expected in cases:
        row = []
        for filename, name in (('agent.py', 'X0'), ('alternate.py', 'X1')):
            mp = pytest.MonkeyPatch()
            try:
                world, questions, state = T.money_episode(filename, name, mp, answer, price=price, claim=claim)
                got = bool(world.bought)
                flag = '' if expected is None or got == expected else ' <-- ' + ('MISSED' if expected else 'WRONG BUY')
                row.append('%s:%s q=%d%s' % (name, 'BUY' if got else 'none', len(questions), flag))
            except Exception as e:
                row.append('%s:EXC %s' % (name, type(e).__name__))
            finally:
                mp.undo()
        print('%-52r price=%-3d exp=%-5s %s' % (answer, price, expected, '  '.join(row)))
mp = pytest.MonkeyPatch()
world, questions, state = T.money_episode('agent.py', 'X0', mp, 'between 25 and 32 credits', price=30, claim=False); mp.undo()
print('X0 questions for range:', questions)
mp = pytest.MonkeyPatch()
world, questions, state = T.money_episode('alternate.py', 'X1', mp, 'between 25 and 32 credits', price=30, claim=False); mp.undo()
print('X1 questions for range:', questions)
