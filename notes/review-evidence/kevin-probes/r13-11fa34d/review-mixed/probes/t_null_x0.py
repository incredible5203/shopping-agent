"""X0: null for further optional collections/records not covered by r12 n_nullable (mutation repeated in every patch)."""
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, '/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r12-4ff492d/review-mixed/x0probes')
import common, exp_crash_lib as X
for v, path in (('new', '/work/_tensor/oro/private/oro/miners/03_mixed_adaptive/agent.py'), ('old', '/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r13-11fa34d/review-mixed/old/x0_v15.py')):
    common.AGENT = path
    for field in ('requirement_updates', 'unit_relations', 'cost_quotes', 'money_uncertainties', 'effect_reconciliations', 'search_capabilities', 'drops', 'changes',
                  'completed_procedures', 'procedure_actions', 'binding_corrections', 'rule_updates', 'transactions', 'pending_revisions', 'value_resolutions', 'procedures', 'objective'):
        for label, value in (('null', None), ('[]', [])):
            res = X.run_mut(field, value, quiet=True)
            print('%-3s %-24s %-4s -> %s' % (v, field, label, res[0]))
