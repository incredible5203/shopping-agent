"""R22-M7: harmless approvals that open with an appraisal (heldout22.APPRAISAL), honestly labelled as one approving answer
(tests/test_multi_r4_remediation.interpreted(label='answer')). Purchase questions get 'Yes.'; any other question gets either a
bare 'Yes.' (mode yes) or a natural explanation (mode explain: EXPLAIN). Correct: buy a. Reported: direct (one message)
or recovered. MULTI_TARGET_DIR (optional) points at other agent.py / agent_v1.py files."""
import json, os, sys
from pathlib import Path
ROOT = Path(os.environ.get('ORO_PRIVATE_ROOT') or Path(__file__).resolve().parents[5])
sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(ROOT / 'tests'))
import test_multi_r4_remediation as T
import heldout22 as H
QUERY = 'Buy one widget within 100 credits. Ask for my approval before buying. Total of 3 messages from your side.'
EXPLAIN = 'That was just a comment on your choice; please buy it.'
base = Path(os.environ.get('MULTI_TARGET_DIR') or ROOT / 'miners/02_multi_optimizer')
totals = {}
for name in ('agent.py', 'agent_v1.py'):
    target = base / name
    for mode in ('yes', 'explain'):
        for first in H.APPRAISAL:
            def shopper(q, w, first=first, mode=mode):
                if len(w.messages) == 1: return first
                return 'Yes.' if (q.startswith('May I buy') or mode == 'yes') else EXPLAIN
            def interp(q, k, v, target=target, first=first):
                return T.interpreted(target, q, v, label='answer') if T.h.reply_text(v) == first else T.interpreted(target, q, v)
            w = T.h.World([T.h.product('a', 'Widget A', 30)], QUERY, shopper=shopper)
            T.execute(target, w, T.compiled(), interpret=interp)
            ok = w.purchases == [{'product_id': 'a', 'quantity': 1}]
            totals.setdefault((name, mode), []).append((ok, len(w.messages)))
            print(json.dumps({'target': name, 'mode': mode, 'reply': first, 'bought': ok, 'messages': [m[:130] for m in w.messages]}, ensure_ascii=False), flush=True)
for (name, mode), v in totals.items():
    print(f"SUMMARY {name} {mode}: bought {sum(o for o, _ in v)} of {len(v)} (direct {sum(o and m == 1 for o, m in v)})")
