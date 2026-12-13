"""Race tasks where train sent a non-question shopper message before its first cart write (a choose-gate message),
and how train and sasu_v8 ended on those tasks. Race 51 = train v2 (fork_2 v8); race 52 = train v3 (fork_2 v13).

Run: python3 -I choose_gate_tasks.py /work/_tensor/oro/harvest
A gate message is any shopper message before the first cart write that is not a property question ("What/Which ...
would you like"). Limit: without the agent's own trace this is a proxy; it may include a few non-gate messages.
"""
import collections
import re
import gzip
import json
import os
import sys

ROOT = sys.argv[1] if len(sys.argv) > 1 else '/work/_tensor/oro/harvest'
SASU = '06b18422-cab0-7988-8000-c61201e76116'
RACES = {'race51-2026-12-12': ('06b1c18e-4993-77b8-8000-9f3b3fb20d6a', 'raw'),
         'race52-2026-12-13': ('06b1d546-b2a6-7e6d-8000-5092ead76fef', 'raw2')}
MSG_WORDS = ('message', 'ask', 'buyer', 'shopper', 'say')
PROPERTY_Q = re.compile(r'^\s*(what|which)\b.*\b(would you like|do you want|do you prefer|should)\b', re.I | re.S)
CART_WORDS = ('cart', 'basket', 'stash', 'hold_item', 'holdto', 'settocart')


def runs(race, aid, base):
    rd = os.path.join(ROOT, race, base, 'race')
    rid = os.listdir(rd)[0]
    body = json.load(gzip.open(os.path.join(rd, rid, aid, 'problems.json.gz')))['body']
    out = []
    for g in body['generated_results']:
        for r in g['items']['items']:
            eid = r['episode_result_id']
            f = os.path.join(ROOT, race, base, 'feedback', eid[:2], eid + '.json.gz')
            if os.path.exists(f):
                out.append((r['item_id'], json.load(gzip.open(f))['body']))
    return out


def pre_cart_statement(fb):
    for s in fb.get('interaction') or []:
        for c in s.get('calls') or []:
            tn = c.get('tool_name') or ''
            low = tn.lower()
            if any(w in low for w in CART_WORDS) and 'summary' not in low and 'view' not in low:
                return None
            if any(w in low for w in MSG_WORDS) and not any(w in low for w in ('wrap', 'end', 'order', 'pass')):
                text = ' '.join(str(v) for v in (c.get('args') or {}).values() if isinstance(v, str)).strip()
                if text and not PROPERTY_Q.match(text):
                    return text
    return None


for race, (tid, base) in RACES.items():
    T, S = runs(race, tid, base), runs(race, SASU, base)
    tasks = {task for task, fb in T if pre_cart_statement(fb)}

    def score(R):
        c = collections.Counter()
        for task, fb in R:
            if task in tasks:
                c['runs'] += 1
                c['passed'] += fb.get('passed') is True
                c[fb.get('failure_category') or 'passed'] += 0 if fb.get('passed') else 1
        return dict(c)

    print(race, 'tasks:', len(tasks), sorted(tasks))
    print('  train:', score(T))
    print('  sasu :', score(S))
