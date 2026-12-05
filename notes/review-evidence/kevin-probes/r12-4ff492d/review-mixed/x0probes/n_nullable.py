"""X0 nullable/wrong-type optional plan fields (fresh; tests cover only variant_bindings:null).
Reuses exp_crash's flat world + ideal planner, mutating one field per run. Offline."""
import sys, json, copy, traceback, io, contextlib
from types import SimpleNamespace
import common
import exp_crash_lib as X

FIELDS = ['variant_bindings','cost_policy','cart_projection','voucher','coverage_evidence','decline_evidence','coverage_evidence_by_item',
          'decline_evidence_by_item','decline_scope','labels','work','clarification_candidates','fallbacks','eligibility_by_item','choice_groups',
          'relations','criteria','procedures','evidence_questions','membership_evidence','objective','transactions','changes','drops','rule_updates',
          'completed_procedures','reply_interpretations','clauses','item_intents','requirements','roles','record_bindings','candidate_items',
          'expected_quantities','questions_limit','budget','pareto','same_seller','notes','search_exclusions','binding_corrections','pending_revisions',
          'value_resolutions','opening_claims','procedure_actions','clarification_results']
VALUES = [('null', None), ('[]', []), ('{}', {}), ('""', '')]
version = sys.argv[1] if len(sys.argv) > 1 else 'v15'
common.AGENT = {'v15': '/work/_tensor/oro/private/oro/miners/03_mixed_adaptive/agent.py', 'v14': '/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r12-4ff492d/review-mixed/old/x0_v14.py'}[version]
only = sys.argv[2:] or FIELDS
summary = {}
for field in only:
    for label, value in VALUES:
        res = X.run_mut(field, value, quiet=True)
        summary.setdefault(res[0], []).append('%s=%s' % (field, label))
        print('%-28s %-4s -> %s' % (field, label, res[0] + ('' if res[0] == 'BUY' else ' | ' + res[1][:150])))
print('SUMMARY', {k: len(v) for k, v in summary.items()})
for k, v in summary.items():
    if k.startswith('EXC'): print(k, v)
