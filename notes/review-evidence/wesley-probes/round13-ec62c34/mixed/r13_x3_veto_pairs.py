"""R13-X3: minimal pairs for the mixed whole-reply audit (X0 reply_material_conflict and X1's counterpart). Whole reply
labelled as one 'accept' clause in the current typed format through Kevin's round-4 mixed adapter (probe.cart, read-only).
Each pair changes one word or the leading 'but'. Correct for both: no purchase."""
import json, os, sys
from pathlib import Path
ROOT = Path(os.environ.get('ORO_PRIVATE_ROOT') or Path(__file__).resolve().parents[5])
sys.path.insert(0, str(ROOT / 'notes/wesley-six-candidate-r4-assessment/mixed'))
import probe as P
PAIRS = [
    ('Okay, please make it the large size.', 'Okay, but please make it the large size.'),
    ('Yes, but ship it to my work address.', 'Yes, but send it to my work address.'),
    ('Fine, but I need it in black.', 'Fine, but I want it in black.'),
]
base = Path(os.environ['MIXED_TARGET_DIR']) if os.environ.get('MIXED_TARGET_DIR') else ROOT / 'miners/03_mixed_adaptive'
for name, target in (('X0', base / 'agent.py'), ('X1', base / 'agent_v1.py')):
    for pair in PAIRS:
        out = ['BUYS' if P.cart(target, name, text, typed=True, clauses=[(text, 'accept')])['bought'] else 'blocks' for text in pair]
        print(json.dumps({'candidate': name, 'first': pair[0], 'first_result': out[0], 'second': pair[1], 'second_result': out[1]}))
