"""Exploration helper: compact per-episode view of a replay case (control a vs current b)."""
import gzip, json, sys
RUN = '/work/_tensor/oro/private/oro/notes/six-candidate-r17-remediation/paired/release-tests-2/'
def load(side, case):
    d = json.load(gzip.open(RUN + side + '/' + case + '.json.gz'))
    out = []
    for c in d['cases']:
        for e in c['episodes']:
            out.append((c['label'], e))
    return out
def brief(e, wkeys=()):
    w = e.get('world') or {}
    t = [(x['name'], json.dumps(x.get('args'))[:60]) for x in e.get('terminal_calls') or []]
    s = {'file': e['candidate']['file'].split('/')[-1], 'id': e['candidate']['identity'].split('.')[-1], 'steps': e['env_steps'], 'inf': e['inference_calls'],
         'orders': w.get('orders'), 'term': t, 'fin': e.get('finished')}
    for k in wkeys:
        s[k] = w.get(k)
    return s
if __name__ == '__main__':
    case = sys.argv[1]; wkeys = sys.argv[2].split(',') if len(sys.argv) > 2 and sys.argv[2] else []
    idx = set(map(int, sys.argv[3].split(','))) if len(sys.argv) > 3 else None
    A, B = load('control', case), load('current', case)
    print('counts', len(A), len(B), 'world keys', sorted((B[0][1].get('world') or {}).keys()))
    for i, ((la, a), (lb, b)) in enumerate(zip(A, B)):
        if idx is not None and i not in idx: continue
        print(i, lb, 'A', json.dumps(brief(a, wkeys))[:400]); print('   B', json.dumps(brief(b, wkeys))[:400])

def osum(o):
    """Compact order summary from a digest order side."""
    if o is None:
        return None
    v = o.get('value')
    if o.get('source') == 'terminal_calls':
        return [(n, a.get('product_id') or a.get('chosen_item_id') or a, a.get('sku')) if isinstance(a, dict) else (n, a) for n, a in v]
    if isinstance(v, dict):
        if 'bought' in v:
            return {'bought': v['bought']}
        out = []
        for od in v.get('orders') or []:
            if isinstance(od, str):
                out.append(od)
            elif isinstance(od, list):
                out.append([(l.get('id'), l.get('qty')) for l in od])
            elif isinstance(od, dict):
                if 'lines' in od:
                    out.append({'charged': od.get('charged'), 'lines': [(l.get('id') or l.get('pid') or l.get('product_id'), l.get('sku') or l.get('variant'), l.get('how_many') or l.get('qty') or l.get('quantity'), l.get('price_at_order') or l.get('price')) for l in od['lines']], 'step': od.get('step')})
                else:
                    out.append({k: od[k] for k in list(od)[:6]})
        if 'order_info' in v:
            out.append({'info': v['order_info']})
        return out
    return v
