"""R14-M4 / X4: which follow-up answers rescue a missed approval? First reply 'Yes, I approve of that one.' (honest
label); each variant is the shopper's answer to the agent's follow-up question (labelled honestly: approval, or the
explicit withdrawal M0's question asks for). Purchase questions get 'Yes.'. Correct: buy a.
Multi through tests/test_multi_r4_remediation.interpreted; mixed through the r14_x3 copy of Kevin's cart()."""
import json, os, sys
from pathlib import Path
ROOT = Path(os.environ.get('ORO_PRIVATE_ROOT') or Path(__file__).resolve().parents[5])
HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(ROOT / 'tests')); sys.path.insert(0, str(HERE / 'mixed'))
import test_multi_r4_remediation as T
FIRST = ('Yes, I approve of that one.', [('Yes, I approve of that one', 'answer')])
VARIANTS = ['It just answers your question: yes, please buy it. Nothing else.', 'There is no requirement. Please buy it.',
            'I withdraw "Yes, I approve of that one".', 'No.', 'Yes.']
QUERY = 'Buy one widget within 100 credits. Ask for my approval before buying. Total of 3 messages from your side.'
for name in ('agent.py', 'agent_v1.py'):
    target = ROOT / 'miners/02_multi_optimizer' / name
    for later in VARIANTS:
        def shopper(q, w, later=later):
            if len(w.messages) == 1: return FIRST[0]
            return 'Yes.' if q.startswith('May I buy') else later
        def interp(q, k, v, target=target):
            text = T.h.reply_text(v)
            if text == FIRST[0]: return T.interpreted(target, q, v, pieces=FIRST[1])
            return T.interpreted(target, q, v, 'no' if text == 'No.' else 'yes')
        w = T.h.World([T.h.product('a', 'Widget A', 30)], QUERY, shopper=shopper)
        T.execute(target, w, T.compiled(), interpret=interp)
        print(json.dumps({'family': 'multi', 'target': name, 'answer': later, 'purchases': w.purchases, 'messages': [m[:100] for m in w.messages]}, ensure_ascii=False), flush=True)
import r14_x3_recovery as X3
for name in ('X0', 'X1'):
    for later in VARIANTS:
        label = 'reject' if later == 'No.' else 'accept'
        r = X3.cart(X3.targets[name], name, FIRST[0], [('Yes, I approve of that one', 'accept')], later, later_label=label)
        print(json.dumps({'family': 'mixed', 'target': name, 'answer': later, 'bought': r['bought'], 'questions': r['questions'], 'error': r['error']}, ensure_ascii=False), flush=True)
