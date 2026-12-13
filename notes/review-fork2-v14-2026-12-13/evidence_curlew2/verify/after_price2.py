"""After the first price note: tool sequence summary, re-read of a held listing, shopper message; by agent and outcome.
Usage: python3 -I -B after_price2.py PKL"""
import pickle, re, sys, json, collections
sys.path.insert(0, '/work/_tensor/oro/private/oro/forks/fork_2/analysis/tools')
sys.path.insert(0, '/tmp/claude-1001/s/316611170844/scratchpad/cw/verify')
import event_probe as E
from price_notes import is_price
PID = re.compile(r'p-[0-9a-f]{12}')
runs = pickle.load(open(sys.argv[1], 'rb'))
tab = collections.defaultdict(collections.Counter)
seqs = collections.defaultdict(collections.Counter)
for r in runs:
    if r['agent'] not in ('Curlew2', 'sasu_v8'): continue
    b = r['body'] or {}
    calls = [(s['step_index'], c, bool(s.get('shopper_message'))) for s in b.get('interaction') or [] for c in s.get('calls') or []]
    k0 = next((k for k, (_, c, _) in enumerate(calls) if any(is_price(n) for n in E.notes_of(c.get('observation')))), None)
    if k0 is None: continue
    held = {i for i, q in E.cart_until(calls[:k0 + 1]).items() if q > 0}
    after = calls[k0 + 1:]
    reread = any(set(PID.findall(json.dumps(c.get('args') or {}))) & held and not re.search(r'cart|bag|basket|set|add|order|buy', c.get('tool_name') or '', re.I) for _, c, _ in after)
    msg = any(m for _, _, m in after)
    note_tool = calls[k0][1].get('tool_name')
    key = (r['agent'], 'pass' if r['passed'] else (b.get('failure_category') or 'fail'))
    tab[key]['n'] += 1; tab[key]['reread'] += reread; tab[key]['msg'] += msg; tab[key]['note_on_' + str(note_tool)] += 1
    seqs[r['agent']][' > '.join([str(c.get('tool_name')) for _, c, _ in after][:6])] += 1
for k in sorted(tab): print(k, dict(tab[k]))
for a in seqs:
    print(a)
    for s, n in seqs[a].most_common(8): print('   ', n, s)
