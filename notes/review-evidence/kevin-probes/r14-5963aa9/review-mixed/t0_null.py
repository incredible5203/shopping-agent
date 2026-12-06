"""X0: null in FRESH optional patch collections (not in r12/r13 probes or new tests); mutation repeated in every patch (r12 exp_crash_lib)."""
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, '/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r12-4ff492d/review-mixed/x0probes')
import common, exp_crash_lib as X
R = '/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r14-5963aa9/review-mixed/'
for v, path in (('new', '/work/_tensor/oro/private/oro/miners/03_mixed_adaptive/agent.py'), ('v16', R + 'old/x0_v16.py')):
    common.AGENT = path
    for field in ('semantic_updates', 'rule_corrections', 'reply_interpretations', 'procedure_updates', 'procedure_drops', 'binding_questions',
                  'eligibility', 'eligibility_by_item', 'labels', 'work', 'clarification_results', 'membership_evidence'):
        row = []
        for label, value in (('null', None), ('[]', [])):
            res = X.run_mut(field, value, quiet=True)
            row.append('%s->%s' % (label, res[0]))
        print('%-3s %-24s %s' % (v, field, '  '.join(row)))
