"""X0: null in FRESH patch fields (not in Kevin's r12/r13/r14 null probes nor the team's r14 tests); the mutation is
repeated in every patch (Kevin's exp_crash_lib world). 'opt' = plausibly optional; 'sem' = null has meaning."""
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, '/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r12-4ff492d/review-mixed/x0probes')
import common, exp_crash_lib as X
S = '/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r15-62b7640/review-mixed/old/x0_v17.py'
N = '/work/_tensor/oro/private/oro/implementations/mixed_adaptive/agent.py'
FIELDS = ['money_uncertainties', 'candidate_items', 'questions_limit', 'labels', 'clause_coverage_complete', 'request_coverage_complete',
          'item_intents', 'relations', 'choice_groups', 'voucher', 'same_seller', 'pareto']
for v, path in (('v18', N), ('v17', S)):
    common.AGENT = path
    for field in FIELDS:
        row = []
        for label, value in (('null', None), ('omit', '__omit__')):
            if value == '__omit__':
                import exp_crash_lib
                res = exp_crash_lib.run('omit_' + field, mut=None, quiet=True) if False else None
                # omission: delete the key after the base patch is built
                orig = X.run
                res = X.run('mut_' + field, mut=(field, None), quiet=True) if False else None
                continue
            res = X.run_mut(field, value, quiet=True)
            row.append('%s->%s' % (label, res[0]))
        print('%-3s %-26s %s' % (v, field, '  '.join(row)))
