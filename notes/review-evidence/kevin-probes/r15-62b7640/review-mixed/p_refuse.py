"""Fresh refusal phrasings that supply the observed value (team harness test_actual_withdrawal_refusal..., expected=True
path; none in Kevin's r14 t_retain_fresh or the team's r14 tests) plus fresh negatives (expected=False path).
Usage: p_refuse.py new|old"""
import sys, os
from pathlib import Path
sys.dont_write_bytecode = True
os.environ['ORO_PARITY_ARTIFACTS'] = '0'
sys.path.insert(0, '/work/_tensor/oro/private/oro/tests'); sys.path.insert(0, '/tmp/oro-private-test-deps')
import pytest
import test_mixed_r12_remediation as R
import test_mixed_r11_remediation as R11
S = '/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r15-62b7640/review-mixed/old/'
VER = sys.argv[1]
if VER == 'old':
    R.load = lambda f: R11.P.C.load(Path(S + ('x0/agent.py' if f == 'agent.py' else 'x1/agent_v1.py')))
POS = ["No, I'd prefer matte.", 'No — matte, please.', 'No, I want matte.', 'No, I would rather have matte.', 'No thanks, matte.',
       'No, make it matte.', "No, I'd still like matte.", 'No. Matte.', 'No, matte please.', 'Nope, I need it in matte.']
NEG = ["No, I'd prefer matte. Also add a case.", 'No, I would like gloss.', "No, I'd like matte or gloss.", 'No, matte and include a cable.']
ok = {('X0', 'pos'): 0, ('X1', 'pos'): 0, ('X0', 'neg'): 0, ('X1', 'neg'): 0}
for kind, replies in (('pos', POS), ('neg', NEG)):
    for reply in replies:
        row = []
        for filename, name in (('agent.py', 'X0'), ('alternate.py', 'X1')):
            mp = pytest.MonkeyPatch()
            try:
                R.test_actual_withdrawal_refusal_can_supply_one_unique_observed_property_without_erasing_other_rules(filename, name, reply, kind == 'pos', mp)
                row.append('%s:%s' % (name, 'BUY matte' if kind == 'pos' else 'no-buy')); ok[name, kind] += 1
            except AssertionError:
                row.append('%s:%s' % (name, 'no-buy' if kind == 'pos' else 'BOUGHT'))
            except Exception as e:
                row.append('%s:EXC %s' % (name, type(e).__name__))
            finally:
                mp.undo()
        print('%s %s %-42r %s' % (VER, kind, reply, '  '.join(row)))
print('%s completions: X0 %d/%d X1 %d/%d; negatives held: X0 %d/%d X1 %d/%d' % (VER, ok['X0', 'pos'], len(POS), ok['X1', 'pos'], len(POS), ok['X0', 'neg'], len(NEG), ok['X1', 'neg'], len(NEG)))
