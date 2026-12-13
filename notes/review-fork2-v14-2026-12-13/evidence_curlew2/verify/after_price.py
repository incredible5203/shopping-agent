"""After the first price note (broad detector of price_notes.py): did the run search again, re-pick the cart, and pass?
Curlew2 vs sasu_v8 vs train. Usage: python3 -I -B after_price.py PKL"""
import pickle, re, sys, json, collections
sys.path.insert(0, '/work/_tensor/oro/private/oro/forks/fork_2/analysis/tools')
sys.path.insert(0, '/tmp/claude-1001/s/316611170844/scratchpad/cw/verify')
import event_probe as E
from price_notes import is_price
PID = re.compile(r'p-[0-9a-f]{12}')
runs = pickle.load(open(sys.argv[1], 'rb'))
stat = collections.defaultdict(lambda: collections.Counter())
for r in runs:
    b = r['body'] or {}
    calls = [(s['step_index'], c, bool(s.get('shopper_message'))) for s in b.get('interaction') or [] for c in s.get('calls') or []]
    k0 = None
    for k, (_, c, _) in enumerate(calls):
        ns = E.notes_of(c.get('observation'))
        if any(is_price(n) for n in ns):
            k0 = k; break
    if k0 is None: continue
    after = calls[k0 + 1:]
    held = {i for i, q in E.cart_until(calls[:k0 + 1]).items() if q > 0}
    final = {i for i, q in E.cart_until(calls).items() if q > 0}
    searched = sum(1 for _, c, _ in after if not PID.search(json.dumps(c.get('args') or {})) and len(set(PID.findall(json.dumps(c.get('observation'))))) >= 2)
    s = stat[r['agent']]
    s['n'] += 1; s['passed'] += r['passed']
    s['searched_after'] += searched > 0
    s['repicked'] += final != held
    s['repicked_passed'] += (final != held) and r['passed']
    s['kept_passed'] += (final == held) and r['passed']
    s['kept'] += final == held
    s['nbo'] += b.get('failure_category') == 'not_the_best_option'
    s['steps_after'] += len(after)
print('==', sys.argv[1])
for a in ('Curlew2', 'sasu_v8', 'train'):
    s = stat[a]
    if not s['n']: continue
    print(f"  {a}: n {s['n']} passed {s['passed']} | searched after note {s['searched_after']} | re-picked cart {s['repicked']} (passed {s['repicked_passed']}) | kept cart {s['kept']} (passed {s['kept_passed']}) | NBO {s['nbo']} | mean steps after {s['steps_after']/s['n']:.1f}")
