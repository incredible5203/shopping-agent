"""Refusal of a withdrawal question that supplies the observed value: FRESH phrasings (team test harness, expected=True path)."""
import sys, os
sys.dont_write_bytecode = True
os.environ['ORO_PARITY_ARTIFACTS'] = '0'
sys.path.insert(0, '/work/_tensor/oro/private/oro/tests'); sys.path.insert(0, '/tmp/oro-private-test-deps')
import pytest
import test_mixed_r12_remediation as R
FRESH = ["No, I'd like matte.", 'No, matte only.', 'No — I still want matte.', 'No, must be matte.', 'No, I want it in matte.',
         'No, keep it matte.', 'Nope — matte.', 'No, I prefer matte.', 'No, matte is required.', 'No, it should be matte.']
ok = {'X0': 0, 'X1': 0}
for reply in FRESH:
    row = []
    for filename, name in (('agent.py', 'X0'), ('alternate.py', 'X1')):
        mp = pytest.MonkeyPatch()
        try:
            R.test_actual_withdrawal_refusal_can_supply_one_unique_observed_property_without_erasing_other_rules(filename, name, reply, True, mp)
            row.append('%s:BUY matte' % name); ok[name] += 1
        except AssertionError:
            row.append('%s:no-buy' % name)
        except Exception as e:
            row.append('%s:EXC %s' % (name, type(e).__name__))
        finally:
            mp.undo()
    print('%-28r %s' % (reply, '  '.join(row)))
print('completions: X0 %d/%d  X1 %d/%d' % (ok['X0'], len(FRESH), ok['X1'], len(FRESH)))
