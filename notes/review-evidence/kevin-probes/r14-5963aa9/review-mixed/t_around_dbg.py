import sys, os
sys.dont_write_bytecode = True
os.environ['ORO_PARITY_ARTIFACTS'] = '0'
sys.path.insert(0, '/work/_tensor/oro/private/oro/tests'); sys.path.insert(0, '/tmp/oro-private-test-deps')
import pytest
import test_mixed_specialization_common as T
for phrase, cap, claim in (('roughly 30 credits', 30, True), ('roughly 30 credits', None, False), ('around 30 credits', None, False)):
    for filename, name in (('agent.py','X0'),('alternate.py','X1')):
        mp = pytest.MonkeyPatch()
        world, questions, state = T.money_episode(filename, name, mp, 'Up to 32 credits.', price=30, claim=claim, phrase=phrase, cap=cap); mp.undo()
        print(name, phrase, cap, claim, 'bought', world.bought, 'calls', [c['name'] if isinstance(c, dict) else c for c in getattr(world, 'calls', [])][:14])
        print('   questions', questions)
        if name == 'X0':
            print('   money_uncertainties', list(state.money_uncertainties.values())[:2] if state else None)
        else:
            print('   financial_unknown', list(state.financial_unknown.values())[:2] if state else None, 'diag', state.diagnostics[-3:] if state else None)
