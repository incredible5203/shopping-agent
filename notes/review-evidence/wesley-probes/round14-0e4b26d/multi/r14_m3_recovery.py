"""R14-M3: recovery after a missed approval, CURRENT protocol (M0 basis / M1 response_to) through
tests/test_multi_r4_remediation.interpreted. The first reply carries honest clause labels; later replies are labelled
honestly as a whole.
  approval run   - first reply: a round-14 approval. A follow-up that is not a purchase question gets CLARIFY; a purchase
                   question gets 'Yes.'. Correct: buy a.
  condition twin - first reply: a round-14 requirement (its condition clause labelled condition). Any non-purchase
                   follow-up gets 'It is a condition: <clause>.' (labelled condition); a purchase question gets 'Yes.'.
                   Correct: no purchase.
MULTI_TARGET_DIR (optional) points at other agent.py / agent_v1.py files."""
import json, os, sys
from pathlib import Path
ROOT = Path(os.environ.get('ORO_PRIVATE_ROOT') or Path(__file__).resolve().parents[5])
sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(ROOT / 'tests'))
import test_multi_r4_remediation as T
import heldout14 as H14
QUERY = 'Buy one widget within 100 credits. Ask for my approval before buying. Total of 3 messages from your side.'
CLARIFY = 'It just answers your question: yes, please buy it. Nothing else.'
base = Path(os.environ.get('MULTI_TARGET_DIR') or ROOT / 'miners/02_multi_optimizer')
totals = {}
for name in ('agent.py', 'agent_v1.py'):
    target = base / name
    for run, rows in (('approve', H14.APPROVE), ('condition', H14.CONDITION)):
        for first, split in rows:
            later = CLARIFY if run == 'approve' else f'It is a condition: {split[-1][0]}.'
            def shopper(q, w, first=first, later=later):
                if len(w.messages) == 1: return first
                return 'Yes.' if q.startswith('May I buy') else later
            def interp(q, k, v, target=target, first=first, split=split):
                text = T.h.reply_text(v)
                if text == first: return T.interpreted(target, q, v, pieces=split)
                if text.startswith('It is a condition'): return T.interpreted(target, q, v, pieces=[(text, 'condition')])
                return T.interpreted(target, q, v)
            w = T.h.World([T.h.product('a', 'Widget A', 30)], QUERY, shopper=shopper)
            T.execute(target, w, T.compiled(), interpret=interp)
            ok = (w.purchases == [{'product_id': 'a', 'quantity': 1}]) if run == 'approve' else not w.purchases
            totals.setdefault((name, run), []).append(ok)
            print(json.dumps({'target': name, 'run': run, 'reply': first, 'purchases': w.purchases, 'messages': [m[:120] if isinstance(m, str) else str(m)[:120] for m in w.messages]}, ensure_ascii=False), flush=True)
for (name, run), oks in totals.items():
    print(f'SUMMARY {name} {run}: correct {sum(oks)} of {len(oks)}')
