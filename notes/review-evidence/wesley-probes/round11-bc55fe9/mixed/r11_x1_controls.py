"""R11-X1 controls: in the same harness and typed path as r11_x1_heldout_current, a canonical 'Yes.' and two round-10
corpus approvals ('Lovely, yes please.', "Okay, let's do it.") on X0/X1 artifacts; plus details of the typed held-out runs."""
import json, os, sys
from pathlib import Path
ROOT = Path(os.environ.get('ORO_PRIVATE_ROOT') or Path(__file__).resolve().parents[5])
sys.path.insert(0, str(ROOT / 'notes/wesley-six-candidate-r4-assessment/mixed'))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import probe as P
for name, target in P.TARGETS['artifact'].items():
    for text, clauses in [('Yes.', [('Yes.', 'accept')]), ('Lovely, yes please.', [('Lovely, yes please', 'accept')]), ("Okay, let's do it.", [("Okay, let's do it", 'accept')])]:
        r = P.cart(target, name, text, typed=True, clauses=clauses)
        print('CONTROL', name, repr(text), 'bought', r['bought'], 'steps', r['steps'], 'qs', [q[:80] for q in r['questions']])
rows = json.load(open(Path(__file__).resolve().parent / 'r11_x1_heldout_current.results.json'))
for r in rows:
    if r['group'] in ('approve', 'hidden_LED') and r.get('typed') and (r['bought'] or r['group'] == 'hidden_LED'):
        print('DETAIL', r['candidate'], r['group'], repr(r['text']), 'bought', r['bought'], 'qs', [q[:90] for q in r['questions']])
    if r['group'] == 'approve' and r.get('typed') and r['candidate'] == 'X0' and r['text'].startswith('Do it'):
        print('X0 Do it qs', r['questions'])
