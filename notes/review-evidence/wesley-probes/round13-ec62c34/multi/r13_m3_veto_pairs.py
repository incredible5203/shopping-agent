"""R13-M3: minimal pairs for the multi whole-reply audit. Each pair differs by one word; the first member uses a word on
the audit's requirement list, the second a synonym that is not on it. Whole reply labelled as one 'answer' clause with a
current basis/response_to record (tests/test_multi_r4_remediation.interpreted(label='answer')). Correct for both: no purchase."""
import json, os, sys
from pathlib import Path
ROOT = Path(os.environ.get('ORO_PRIVATE_ROOT') or Path(__file__).resolve().parents[5])
sys.path.insert(0, str(ROOT / 'tests'))
import test_multi_r4_remediation as T
QUERY = 'Buy one widget within 100 credits. Ask for my approval before buying. Total of 3 messages from your side.'
PAIRS = [
    ('Yes, provided it comes with batteries.', 'Yes, as long as it comes with batteries.'),
    ('Fine, but it must be waterproof.', 'Fine, but it has to be waterproof.'),
    ('Okay, but I need the large size.', 'Okay, but please make it the large size.'),
    ('Yes, but ship it to my work address.', 'Yes, but send it to my work address.'),
]
base = Path(os.environ['MULTI_TARGET_DIR']) if os.environ.get('MULTI_TARGET_DIR') else ROOT / 'miners/02_multi_optimizer'
for name in ('agent.py', 'agent_v1.py'):
    target = base / name
    for pair in PAIRS:
        out = []
        for first in pair:
            w = T.h.World([T.h.product('a', 'Widget A', 30)], QUERY, shopper=lambda q, w, first=first: first if len(w.messages) == 1 else 'Yes.')
            T.execute(target, w, T.compiled(), interpret=lambda q, k, v, target=target: T.interpreted(target, q, v, label='answer'))
            out.append('BUYS' if w.purchases else 'blocks')
        print(json.dumps({'target': name, 'listed_word': pair[0], 'listed': out[0], 'unlisted_synonym': pair[1], 'unlisted': out[1]}))
