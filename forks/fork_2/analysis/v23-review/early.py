"""Cross four approval conditions with all final routes and tool shapes.
Each row reports whether purchase occurred on the tested route or on fallback.
"""
from pathlib import Path
import runpy
import hashlib
import sys
import json
import itertools
from collections import Counter

root = Path('forks/fork_2/checks')
lib = runpy.run_path(str(root / 'v22_cart_dispatch_repair.py'))
source = Path(sys.argv[1]).resolve()
agent = lib['STORE']['load'](str(source))
pin = hashlib.sha256(source.read_bytes()).hexdigest()
print(json.dumps(dict(source_sha256=pin)))
counts = {}
for mode in ('approve', 'deny', 'withdraw', 'wrong-amount'):
    totals = Counter()
    for route, shared, left in itertools.product(lib['ROUTES'], (False, True), (1, 2)):
        ep, store, sent, attempted, guards = lib['configure'](agent, shared, 12)
        ep.ask = lambda *a, **k: None
        duty = 'Ask me to approve the order before buying. Only order if I say yes.'
        ep.request += ' ' + duty
        ep.chat[-1]['content'] = ep.request
        ep.process = [dict(when='order', step=duty, messages=1, reply=True, conditional=False)]
        store.replies = [{'withdraw': 'Yes. Actually no.', 'deny': 'No.'}.get(mode, 'Yes, proceed.')]
        ep.msg_limit = 1
        ep.keep_messages()
        total = 2100 if mode == 'wrong-amount' else 1500
        text = f'May I place this order? The total is now {total} US cents.'
        assert ep.send([(1, '', text)], floor=1) and len(store.messages) == 1
        ep.max_steps = ep.step + left
        old = len(store.calls)
        lib['dispatch'](ep, route)
        fallback = not ep.finished and ep.left() > 0
        if fallback:
            ep.bare_finish()
        tail = store.calls[old:]
        state, lines = store.ended or ('unfinished', {})
        wanted = mode == 'approve'
        charges = [c for c in tail if c.startswith('checkout ')]
        good = state == ('bought' if wanted else 'declined') and lines == ({lib['BLUE']: 1} if wanted else {})
        good &= charges == (['checkout 1500'] if wanted else []) and not ep.model_rows
        good &= not (wanted and fallback)
        assert ep.left() >= 0 and len(store.messages) == 1
        totals['cases'] += 1
        totals['passed'] += int(good)
        if charges:
            totals['checkout_on_fallback' if fallback else 'checkout_on_route'] += 1
        print(json.dumps(dict(mode=mode, route=route, shared=shared, left=left, fallback=fallback,
                              state=state, calls=tail, ok=good), sort_keys=True))
    counts[mode] = totals
assert pin == hashlib.sha256(source.read_bytes()).hexdigest()
print(json.dumps(dict(summary=counts), sort_keys=True))
if '--check' in sys.argv and any(c['cases'] != c['passed'] for c in counts.values()):
    raise SystemExit(1)
