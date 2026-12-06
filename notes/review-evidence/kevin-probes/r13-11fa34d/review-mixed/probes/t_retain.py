"""Both: refusal of a withdrawal question that supplies the observed value (team test harness, fresh phrasings)."""
import sys, os
sys.dont_write_bytecode = True
os.environ['ORO_PARITY_ARTIFACTS'] = '0'
sys.path.insert(0, '/work/_tensor/oro/private/oro/tests'); sys.path.insert(0, '/tmp/oro-private-test-deps')
import pytest
import test_mixed_r12_remediation as R
for reply in ['No, I need matte.', 'No, I need it in matte.', 'No — matte, please.', 'No, it has to be matte.', 'No, keep matte.', 'No. I want matte.', 'Nope, I need matte.', 'No, I need Matte.']:
    row = []
    for filename, name in (('agent.py', 'X0'), ('alternate.py', 'X1')):
        mp = pytest.MonkeyPatch()
        try:
            R.test_actual_withdrawal_refusal_can_supply_one_unique_observed_property_without_erasing_other_rules(filename, name, reply, True, mp)
            row.append('%s:BUY matte' % name)
        except AssertionError as e:
            row.append('%s:no-buy' % name)
        except Exception as e:
            row.append('%s:EXC %s' % (name, type(e).__name__))
        finally:
            mp.undo()
    print('%-28r %s' % (reply, '  '.join(row)))
