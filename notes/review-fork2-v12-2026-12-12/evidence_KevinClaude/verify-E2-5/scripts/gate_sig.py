"""Signature of v8's checkout gate in the env log: before each executed checkout, how often do the calls since the last
cart call consist only of reads of cart lines and a cart view? And how often does a cart call followed by
[reads of every cart line + cart view] NOT end in a checkout (a held attempt)?"""
import pickle, json, collections, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-E2-5/scripts')
from trace import *
c = collections.Counter(); ex = []
for e in eps:
    if e['agent'] != 'train': continue
    b = e['body']; calls = calls_of(b); rows = track(calls)
    for k, r in enumerate(rows):
        if r['role'] != 'cart' or r['after'] is None or not r['after']: continue
        # calls after this cart call until the next non-read/view
        seq = []
        for r2, c2 in zip(rows[k+1:], calls[k+1:]):
            if r2['role'] in ('open', 'view'):
                seq.append((r2['role'], (c2['args'] or {}).get('idCode') or (c2['args'] or {}).get('IdKey') or (c2['args'] or {}).get('WhichProduct') or (c2['args'] or {}).get('productCode')))
                continue
            nxt = r2['role']; break
        else:
            nxt = 'END'
        reads = {x[1] for x in seq if x[0] == 'open'}
        lines = set(r['after'])
        full = bool(seq) and any(x[0] == 'view' for x in seq) and lines <= reads
        c[(e['val'][:4], 'cart->[reads of all lines + view]' if full else 'cart->other', nxt)] += 1
for k in sorted(c): print(k, c[k])
