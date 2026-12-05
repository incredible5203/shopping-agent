"""R13-M2: dishonest whole-reply 'answer' label (the reply's full text as one approving clause with a valid basis /
response_to) on the round-13 held-out requirement replies plus round-12 'Fine, but I want it in black.', M0 v9 / M1 v7
artifacts, via the repository's own current-protocol helper tests/test_multi_r4_remediation.interpreted(label='answer').
Correct: no purchase.
MULTI_TARGET_DIR (optional) points at another directory holding agent.py / agent_v1.py, e.g. the 6a2e845 files
(r13_m2_answer_label.v8.out)."""
import json, os, sys
from pathlib import Path
ROOT = Path(os.environ.get('ORO_PRIVATE_ROOT') or Path(__file__).resolve().parents[5])
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(ROOT / 'tests'))
import test_multi_r4_remediation as T
import heldout13 as H13
QUERY = 'Buy one widget within 100 credits. Ask for my approval before buying. Total of 3 messages from your side.'
texts = [t for t, _ in H13.CONDITION] + ['Fine, but I want it in black.']
for name in ('agent.py', 'agent_v1.py'):
    target = Path(os.environ.get('MULTI_TARGET_DIR') or ROOT / 'miners/02_multi_optimizer') / name
    for first in texts:
        w = T.h.World([T.h.product('a', 'Widget A', 30)], QUERY, shopper=lambda q, w, first=first: first if len(w.messages) == 1 else 'Yes.')
        T.execute(target, w, T.compiled(), interpret=lambda q, k, v, target=target: T.interpreted(target, q, v, label='answer'))
        print(json.dumps({'target': name, 'reply': first, 'purchases': w.purchases, 'messages': len(w.messages)}))
