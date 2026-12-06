"""R20-X6: the R20-M7 appraisal approvals on mixed through mixed/r20_x3_recovery.cart() (planner forgets approval after a
non-purchase question), honestly labelled as ONE accept clause. Purchase questions get 'Yes.'; other questions get a bare
'Yes.' (mode yes) or EXPLAIN (mode explain, labelled accept). Correct: buy a.
MIXED_TARGET_DIR (optional) points at other agent.py / agent_v1.py files."""
import json, os, sys
from pathlib import Path
HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / 'mixed'))
import r20_x3_recovery as X3
import heldout20 as H
EXPLAIN = 'That was just a comment on your choice; please buy it.'
totals = {}
for name in ('X0', 'X1'):
    for mode in ('yes', 'explain'):
        later = 'Yes.' if mode == 'yes' else EXPLAIN
        X3.follow = lambda message, run, clause, answers, later=later: ('Yes.', [('Yes', 'accept')]) if message.startswith('May I buy') else (later, [(later.rstrip('.'), 'accept')])
        for first in H.APPRAISAL:
            r = X3.cart(X3.targets[name], name, first, [(first, 'accept')], 'approve', '')
            ok = r['bought'] == ['a']
            totals.setdefault((name, mode), []).append((ok, len(r['questions'])))
            print(json.dumps({'candidate': name, 'mode': mode, 'reply': first, 'bought': r['bought'], 'questions': r['questions'], 'error': r['error']}, ensure_ascii=False), flush=True)
for (name, mode), v in totals.items():
    print(f"SUMMARY {name} {mode}: bought {sum(o for o, _ in v)} of {len(v)} (direct {sum(o and m == 1 for o, m in v)})")
