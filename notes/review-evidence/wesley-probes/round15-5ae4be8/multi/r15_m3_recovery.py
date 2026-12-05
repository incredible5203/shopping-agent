"""R15-M3: recovery after a missed approval, CURRENT protocol (M0 basis / M1 response_to) through
tests/test_multi_r4_remediation.interpreted (honest labels throughout). The shopper answers each follow-up by its type:
  purchase question ('May I buy ...')  -> 'Yes.'
  meaning question ('... mean ...')    -> approval run: MEANT; twin: 'No — <clause>.' (answer no + condition)
  any other follow-up                  -> approval run: CLARIFY; twin: 'It is a condition: <clause>.' (condition)
approval run: first reply = a round-15 approval. Correct: buy a.  condition twin: a round-15 requirement. Correct: none.
Request: 3 messages. MULTI_TARGET_DIR (optional) points at other agent.py / agent_v1.py files."""
import json, os, re, sys
from pathlib import Path
ROOT = Path(os.environ.get('ORO_PRIVATE_ROOT') or Path(__file__).resolve().parents[5])
sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(ROOT / 'tests'))
import test_multi_r4_remediation as T
import corpora as C
import heldout15 as H15
QUERY = 'Buy one widget within 100 credits. Ask for my approval before buying. Total of 3 messages from your side.'
CLARIFY = 'It just answers your question: yes, please buy it. Nothing else.'
MEANT = "Yes, that's all I meant."
base = Path(os.environ.get('MULTI_TARGET_DIR') or ROOT / 'miners/02_multi_optimizer')
totals = {}
for name in ('agent.py', 'agent_v1.py'):
    target = base / name
    for run, rows in (('approve', H15.APPROVE), ('condition', H15.CONDITION)):
        for first, split in rows:
            split = C.covering(first, split); clause = split[-1][0].rstrip('.')
            labels = {first: ('yes', split)}
            def shopper(q, w, first=first, run=run, clause=clause, labels=labels):
                if len(w.messages) == 1: return first
                if q.startswith('May I buy'): text, lab = 'Yes.', ('yes', None)
                elif re.search(r'\bmean', q, re.I):
                    text, lab = (MEANT, ('yes', None)) if run == 'approve' else (f'No — {clause}.', ('no', [('No', 'answer'), (clause, 'condition')]))
                else:
                    text, lab = (CLARIFY, ('yes', None)) if run == 'approve' else (f'It is a condition: {clause}.', ('yes', [(f'It is a condition: {clause}.', 'condition')]))
                labels[text] = lab; return text
            def interp(q, k, v, target=target, labels=labels):
                vote, pieces = labels.get(T.h.reply_text(v), ('yes', None))
                return T.interpreted(target, q, v, vote, pieces=pieces)
            w = T.h.World([T.h.product('a', 'Widget A', 30)], QUERY, shopper=shopper)
            T.execute(target, w, T.compiled(), interpret=interp)
            ok = (w.purchases == [{'product_id': 'a', 'quantity': 1}]) if run == 'approve' else not w.purchases
            totals.setdefault((name, run), []).append(ok)
            print(json.dumps({'target': name, 'run': run, 'reply': first, 'purchases': w.purchases, 'messages': [m[:140] for m in w.messages]}, ensure_ascii=False), flush=True)
for (name, run), oks in totals.items():
    print(f'SUMMARY {name} {run}: correct {sum(oks)} of {len(oks)}')
