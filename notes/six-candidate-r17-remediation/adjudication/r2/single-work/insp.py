"""Scratch inspector for single-family rows: python3 insp.py <substring> [full]"""
import json, sys
C = json.load(open('/tmp/claude-1000/s/299790369037/scratchpad/r17-adjudication/single-work/changed.json'))
pat = sys.argv[1]; full = len(sys.argv) > 2
def W(w):
    if not w: return None
    o = {k: w.get(k) for k in ('outcome', 'orders', 'purchases', 'declines', 'finished', 'cart', 'cart_lines', 'bought', 'placed') if k in w}
    return o
for n, v in sorted(C.items()):
    if pat not in n: continue
    print('##', n, v['outcomes'], v['episode_counts'], 'sorted' if v.get('concurrent_episodes_sorted') else '')
    for e in v['episodes']:
        if not e['adjudication_required']: continue
        d = e['differences'] or {}
        res = d.get('resources') or {}
        ra, rb = res.get('a') or {}, res.get('b') or {}
        wo = d.get('world') or {}
        line = [e['index'], e['category'][:14], (e.get('candidate') or {}).get('identity', '').split('.')[-1] if e.get('candidate') else '-',
                'steps', ra.get('env_steps'), rb.get('env_steps'), 'inf', ra.get('inference_calls'), rb.get('inference_calls')]
        print(' ', *line)
        if 'order' in d: print('    order a:', json.dumps(d['order']['a'])[:300], '\n    order b:', json.dumps(d['order']['b'])[:300])
        if wo: print('    world a:', json.dumps(W(wo.get('a')))[:300], '\n    world b:', json.dumps(W(wo.get('b')))[:300])
        if 'terminal_calls' in d: print('    term:', json.dumps(d['terminal_calls'])[:400])
        if full:
            for k in d:
                if k not in ('order', 'world', 'terminal_calls', 'resources'):
                    print('    ', k, json.dumps(d[k])[:1500])
            if res: print('     counts', json.dumps(ra.get('env_counts')), json.dumps(rb.get('env_counts')))
