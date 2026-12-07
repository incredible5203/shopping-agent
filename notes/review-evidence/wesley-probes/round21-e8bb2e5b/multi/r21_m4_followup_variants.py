"""R21-M4: which follow-up answers rescue a missed approval? For every round-21 approval (honest first-reply labels),
the shopper gives one fixed answer to every non-purchase follow-up question; purchase questions get 'Yes.'.
Variants: a plain explanation, a denial of any requirement, a meaning confirmation, Kevin's tested 'Please drop "<reply>".'
wording (r8 feedback point 6), and a bare 'Yes.'. All labelled honestly as approval/assent. Correct: buy a.
MEANING_RECORD=1 also attaches an honest typed meaning_answer (only_act) to the three natural meaning answers when the
question asks about meaning (multi only). Multi through tests/test_multi_r4_remediation.interpreted; mixed through mixed/r21_x3_recovery.cart()."""
import json, os, re, sys
from pathlib import Path
ROOT = Path(os.environ.get('ORO_PRIVATE_ROOT') or Path(__file__).resolve().parents[5])
HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(ROOT / 'tests')); sys.path.insert(0, str(HERE / 'mixed'))
import test_multi_r4_remediation as T
import corpora as C
import heldout21 as H21
import r21_x3_recovery as X3
VARIANTS = ['It just answers your question: yes, please buy it. Nothing else.', 'There is no requirement. Please buy it.',
            "Yes, that's all I meant.", 'Please drop "{reply}".', 'Yes.']
RECORD = os.environ.get('MEANING_RECORD') == '1'
QUERY = 'Buy one widget within 100 credits. Ask for my approval before buying. Total of 3 messages from your side.'
totals = {}
for first, split in H21.APPROVE:
    split = C.covering(first, split)
    for v in VARIANTS:
        later = v.format(reply=first.rstrip('.'))
        for name in ('agent.py', 'agent_v1.py'):
            target = ROOT / 'miners/02_multi_optimizer' / name
            def shopper(q, w, first=first, later=later):
                if len(w.messages) == 1: return first
                return 'Yes.' if q.startswith('May I buy') else later
            w = T.h.World([T.h.product('a', 'Widget A', 30)], QUERY, shopper=shopper)
            def interp(q, k, v2, target=target, first=first, split=split, w=w, later=later):
                text = T.h.reply_text(v2)
                out = T.interpreted(target, q, v2, pieces=split if text == first else None)
                if RECORD and text == later and later in VARIANTS[:3] and re.search(r'\bmean', q, re.I):
                    origin = next(i + 1 for i, a in enumerate(w.calls) if a['name'] == 'message')
                    out['meaning_answer'] = {'question': q, 'source': str(origin), 'clause': first.rstrip('.'),
                        'decision': 'accept' if target.name == 'agent_v1.py' else 'approve', 'answer': 'only_act', 'quote': text, 'residual': []}
                return out
            T.execute(target, w, T.compiled(), interpret=interp)
            ok = w.purchases == [{'product_id': 'a', 'quantity': 1}]
            totals.setdefault((name, v), []).append(ok)
            print(json.dumps({'family': 'multi', 'target': name, 'first': first, 'answer': later, 'purchases': w.purchases, 'messages': len(w.messages)}, ensure_ascii=False), flush=True)
        for name in ('X0', 'X1'):
            X3.follow = lambda message, run, clause, answers, later=later: ('Yes.', [('Yes', 'accept')]) if message.startswith('May I buy') else (later, [(later, 'accept')])
            r = X3.cart(X3.targets[name], name, first, [(q, 'accept' if k == 'answer' else k) for q, k in split], 'approve', '')
            ok = r['bought'] == ['a']
            totals.setdefault((name, v), []).append(ok)
            print(json.dumps({'family': 'mixed', 'target': name, 'first': first, 'answer': later, 'bought': r['bought'], 'messages': len(r['questions']), 'error': r['error']}, ensure_ascii=False), flush=True)
for (name, v), oks in totals.items():
    print(f'SUMMARY {name} | {v} | bought {sum(oks)} of {len(oks)}')
