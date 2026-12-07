"""cluster summary: python3 summ.py <substring>"""
import json, sys
from collections import Counter
C = json.load(open('/tmp/claude-1000/s/299790369037/scratchpad/r17-adjudication/single-work/changed.json'))
pat = sys.argv[1]
def orders(w):
    if not w: return None
    o = w.get('orders') if 'orders' in w else w.get('purchases')
    out = []
    for x in o or []:
        if isinstance(x, dict) and 'lines' in x:
            out.append('+'.join(f"{l.get('id')}x{l.get('how_many', l.get('quantity', l.get('q')))}" for l in x['lines']) + f"@{x.get('charged')}")
        else:
            out.append(json.dumps(x)[:80])
    return out
for n, v in sorted(C.items()):
    if pat not in n: continue
    for e in v['episodes']:
        if not e['adjudication_required']: continue
        d = e['differences'] or {}
        r = d.get('resources') or {}
        ra, rb = r.get('a') or {}, r.get('b') or {}
        w = d.get('world') or {}
        wa, wb = w.get('a') or {}, w.get('b') or {}
        sq = d.get('sequence') or {}
        ca = Counter(s[0] for s in sq.get('a') or []); cb = Counter(s[0] for s in sq.get('b') or [])
        plus = dict(cb - ca); minus = dict(ca - cb)
        dl = d.get('dialogue') or {}
        print(n.split('::')[-1][:150], e['index'], e['category'][:8], v['outcomes']['control'][:4] if v['outcomes']['control'] else None,
              'st', ra.get('env_steps'), rb.get('env_steps'), 'inf', ra.get('inference_calls'), rb.get('inference_calls'),
              'ord', orders(wa) if wa else '=', orders(wb) if wb else '=', 'dec', len(wa.get('declines') or []) if wa else '=', len(wb.get('declines') or []) if wb else '=',
              '+', plus, '-', minus, 'msgs', len(dl.get('a') or []) if dl else '=', len(dl.get('b') or []) if dl else '=', 'keys', ','.join(sorted(d)))
