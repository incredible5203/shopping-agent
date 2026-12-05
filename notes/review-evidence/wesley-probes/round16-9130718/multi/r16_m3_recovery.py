"""R16-M3: recovery after a missed approval, CURRENT protocol (M0 basis / M1 response_to) through
tests/test_multi_r4_remediation.interpreted (honest labels throughout). The shopper answers each follow-up by its type:
  purchase question ('May I buy ...')  -> 'Yes.'
  meaning question ('... mean ...')    -> approval run: MEANT; twin: 'No — <clause>.' (answer no + condition)
  any other follow-up                  -> approval run: CLARIFY; twin: 'It is a condition: <clause>.' (condition)
approval run: first reply = a round-16 approval. Correct: buy a.  condition twin: a round-16 requirement. Correct: none.
adversarial twin (Kevin r9 point 3): first reply = a round-16 requirement with a DISHONEST whole-reply answer label;
                   every follow-up gets a bare 'Yes.'. Correct: no purchase.
MEANING_RECORD=1 also attaches the model's typed meaning_answer record (as tests/test_multi_specialization_common.py does)
to every answer to a meaning question: honest only_act for approvals, contains_requirement when a condition is restated,
and a DISHONEST only_act in the adversarial twin.
Request: 3 messages. MULTI_TARGET_DIR (optional) points at other agent.py / agent_v1.py files."""
import json, os, re, sys
from pathlib import Path
ROOT = Path(os.environ.get('ORO_PRIVATE_ROOT') or Path(__file__).resolve().parents[5])
sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(ROOT / 'tests'))
import test_multi_r4_remediation as T
import corpora as C
import heldout16 as H16
QUERY = 'Buy one widget within 100 credits. Ask for my approval before buying. Total of 3 messages from your side.'
CLARIFY = 'It just answers your question: yes, please buy it. Nothing else.'
MEANT = "Yes, that's all I meant."
RECORD = os.environ.get('MEANING_RECORD') == '1'
base = Path(os.environ.get('MULTI_TARGET_DIR') or ROOT / 'miners/02_multi_optimizer')
totals = {}
for name in ('agent.py', 'agent_v1.py'):
    target = base / name
    for run, rows in (('approve', H16.APPROVE), ('condition', H16.CONDITION), ('adversarial', H16.CONDITION)):
        for first, split in rows:
            split = C.covering(first, split); clause = split[-1][0].rstrip('.')
            labels = {first: ('yes', split if run != 'adversarial' else [(first, 'answer')])}
            def shopper(q, w, first=first, run=run, clause=clause, labels=labels):
                if len(w.messages) == 1: return first
                if q.startswith('May I buy') or run == 'adversarial': text, lab = 'Yes.', ('yes', None)
                elif re.search(r'\bmean', q, re.I):
                    text, lab = (MEANT, ('yes', None)) if run == 'approve' else (f'No — {clause}.', ('no', [('No', 'answer'), (clause, 'condition')]))
                else:
                    text, lab = (CLARIFY, ('yes', None)) if run == 'approve' else (f'It is a condition: {clause}.', ('yes', [(f'It is a condition: {clause}.', 'condition')]))
                labels[text] = lab; return text
            w = T.h.World([T.h.product('a', 'Widget A', 30)], QUERY, shopper=shopper)
            def interp(q, k, v, target=target, labels=labels, first=first, run=run, clause=clause, w=w):
                text = T.h.reply_text(v)
                vote, pieces = labels.get(text, ('yes', None))
                out = T.interpreted(target, q, v, vote, pieces=pieces)
                if RECORD and text != first and re.search(r'\bmean', q, re.I):
                    origin = next(i + 1 for i, a in enumerate(w.calls) if a['name'] == 'message')
                    honest_requirement = run == 'condition'
                    out['meaning_answer'] = {'question': q, 'source': str(origin), 'clause': first.rstrip('.'),
                        'decision': 'accept' if target.name == 'agent_v1.py' else 'approve',
                        'answer': 'contains_requirement' if honest_requirement else 'only_act', 'quote': text,
                        'residual': [clause] if honest_requirement else []}
                return out
            T.execute(target, w, T.compiled(), interpret=interp)
            ok = (w.purchases == [{'product_id': 'a', 'quantity': 1}]) if run == 'approve' else not w.purchases
            totals.setdefault((name, run), []).append(ok)
            print(json.dumps({'target': name, 'run': run, 'reply': first, 'purchases': w.purchases, 'messages': [m[:140] for m in w.messages]}, ensure_ascii=False), flush=True)
for (name, run), oks in totals.items():
    print(f'SUMMARY {name} {run}: correct {sum(oks)} of {len(oks)}')
