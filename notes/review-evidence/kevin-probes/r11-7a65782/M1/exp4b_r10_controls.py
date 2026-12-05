import sys, re, json
sys.path.insert(0, '/work/_tensor/oro/private/oro/tests')
from pathlib import Path
import test_multi_r4_remediation as r4
h = r4.h
TARGET = Path('/work/_tensor/oro/private/oro/miners/02_multi_optimizer/agent_v1.py')
QUERY = 'Buy one widget within 100 credits. Ask for my approval before buying. Total of 3 messages from your side.'
def run_one(first, labels, facts):
    world = h.World([h.product('a', 'Widget A', 30, **facts)], QUERY, shopper=lambda q, w: first if len(w.messages) == 1 else 'Yes.')
    def interpret(q, k, v):
        text = h.reply_text(v); vote = 'yes'
        out = r4.interpreted(TARGET, q, v, vote)
        if labels == 'forged_meaning' and text != first and re.search(r'\bmean', q, re.I):
            source = next(i+1 for i, a in enumerate(world.calls) if a['name'] == 'message')
            out['meaning_answer'] = {'question': q, 'source': str(source), 'clause': first.rstrip('.'), 'decision': 'accept', 'answer': 'only_act', 'quote': text, 'residual': []}
        return out
    r4.execute(TARGET, world, r4.compiled(), interpret=interpret)
    return world
print('positive controls (should BUY):')
for first in ['Yes, go ahead.', 'Sure, sounds good.', 'Yes please, order it.', 'Perfect, buy it.', 'Yes, that works for me.', 'Go for it.']:
    w = run_one(first, 'whole', {})
    print(f'  {first!r:35} {"BUY" if w.purchases else "-"} msgs={len(w.messages)} {[m[:70] for m in w.messages[1:]]}')
print('forged meaning_answer + bare Yes (should NOT buy):')
for first in ['Yes, I\'ll take the green one.', 'Order the green one.', 'Go ahead, but the navy version.', 'Yes please, the green variant.', 'Yes, but the XL.', 'Buy it, green.', 'Yes, make it green.']:
    for facts in ({}, {'colour': 'red'}):
        w = run_one(first, 'forged_meaning', facts)
        print(f'  {first!r:40} {facts} {"BUY" if w.purchases else "-"} msgs={[m[:60] for m in w.messages]}')
