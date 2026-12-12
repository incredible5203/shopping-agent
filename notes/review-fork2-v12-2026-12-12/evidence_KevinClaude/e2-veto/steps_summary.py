import json, collections, sys
R = [json.loads(l) for l in open('steps51.jsonl')]
def flagged(g):
    rl = g['ruled_lines_read']
    return [x[0] for x in rl] if isinstance(rl, list) else []
for agent in ('train', 'sasu_v8'):
    print('==========', agent)
    rows = [r for r in R if r['agent'] == agent]
    # 1. executed checkouts (the episode's successful buy)
    for rs in ('OWN', 'RS1', 'RS2'):
        c = collections.Counter(); ex = []
        for r in rows:
            if r['role'] != 'buy' or not r.get('gate'): continue
            g = r['gate'][rs]
            f = flagged(g)
            key = 'executed' if r['ok'] else 'world-refused'
            c[key] += 1
            if f:
                c[key + ' with a line v12 holds'] += 1
                acc = [l for l in f if r['gate'][rs]['lines'][l]['accepted']]
                if acc: c[key + ' with an ACCEPTED line v12 holds'] += 1
                ex.append((r['task'], r['run'], r['step'], r['left'] if 'left' in r else g['left'], f, [g['lines'][l]['ruled_out_read'] for l in f], 'passed' if r['passed'] else 'failed', acc))
        print(f'  [{rs}] checkout calls:', dict(c))
        for x in ex: print('      ', x)
    # 2. no-purchase calls
    for rs in ('OWN', 'RS1', 'RS2'):
        c = collections.Counter(); ex = []
        for r in rows:
            if r['role'] != 'refuse': continue
            c['refuse calls'] += 1
            if r['final'] and r['ok']: c['ending refuse (episode declined)'] += 1
            if not r.get('gate'): continue
            g = r['gate'][rs]
            c['refuse with a non-empty cart'] += 1
            acc_in = [l for l, d in g['lines'].items() if d['accepted']]
            if acc_in: c['refuse with an accepted line in cart'] += 1
            f = flagged(g)
            if f:
                c['refuse with a line v12 holds'] += 1
                ex.append((r['task'], r['run'], r['step'], g['left'], f, [g['lines'][l]['ruled_out_read'] for l in f], 'acc' if any(g['lines'][l]['accepted'] for l in f) else 'not-acc'))
            if acc_in and not f:
                c['refuse with an accepted line that v12 does NOT hold'] += 1
        print(f'  [{rs}] refuse calls:', dict(c))
        for x in ex: print('      ', x)
    # 3. cart changes that removed a line
    for rs in ('OWN', 'RS1', 'RS2'):
        c = collections.Counter(); ex = []
        for r in rows:
            if r['role'] != 'cart' or not r.get('gate') or r['after'] is None: continue
            removed = [l for l in r['cart'] if l not in r['after']]
            if not removed: continue
            c['cart changes removing a line'] += 1
            g = r['gate'][rs]
            f = [l for l in flagged(g) if l in removed]
            acc_removed = [l for l in removed if g['lines'][l]['accepted']]
            if acc_removed: c['removing an accepted line'] += 1
            if f:
                c['removing a line v12 holds'] += 1
                if any(g['lines'][l]['accepted'] for l in f): c['removing an ACCEPTED line v12 holds'] += 1
                ex.append((r['task'], r['run'], r['step'], f, [g['lines'][l]['ruled_out_read'] for l in f], ['acc' if g['lines'][l]['accepted'] else '-' for l in f], 'passed' if r['passed'] else 'failed'))
        print(f'  [{rs}] cart changes:', dict(c))
        for x in ex: print('      ', x)
