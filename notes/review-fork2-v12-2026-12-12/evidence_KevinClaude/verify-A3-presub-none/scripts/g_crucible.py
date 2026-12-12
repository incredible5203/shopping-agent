import collections, json, pickle, re, sys
D = pickle.load(open('/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-A3-presub-none/out/eps_mine.pkl', 'rb'))
exec(open('/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-A3-presub-none/scripts/finalcart.py').read())
app = json.load(open('/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-A3-presub-none/out/approval_msgs.json'))
appset = {(a[0], a[3]) for a in app}
rows = [e for e in D['rows'] if e['race'] == '51']
feat = collections.defaultdict(set)
NOTECLS = [('stockout', re.compile(r'none left|gone|taken|unavailable|bare|cleared|run dry|run aground|no more to be had|grabbed the lot|sold out|beaten us', re.I)),
           ('reprice', re.compile(r'price|dearer|higher|crept|climbed|swung|costs different|more money|dollar amount|sticker|marked differently|upward', re.I)),
           ('budget', re.compile(r'cents', re.I)),
           ('relax', re.compile(r"loosened|drop|don't trouble|daft to fuss|no need to worry|can be bent|leave .* off|scrap|let .* go|set .* aside|leave .* out", re.I))]
for e in rows:
    t = e['task']
    for s in e['steps']:
        for n in s['notes']:
            for c, rx in NOTECLS:
                if rx.search(n):
                    feat[t].add('note'); feat[t].add('note_' + c); break
    if (e['race'], t) in appset:
        feat[t].add('approval_like_msg_in_field')
    if e['passed'] and e['term'] == 'placed_order':
        c, u, b = track(e)
        if c:
            if any(q > 1 for q in c.values()): feat[t].add('pass_qty_gt1')
            if len(c) >= 2: feat[t].add('pass_multi_line')
VAL = '5CAQAgXx'
T = collections.defaultdict(dict)
for e in rows:
    if e['grp'] in ('train_v2', 'sasu_v8') and (e['val'] or '').startswith(VAL):
        T[e['task']][e['grp']] = e
res = collections.defaultdict(lambda: [0, 0, 0, 0, 0]); only = []
for t, d in T.items():
    if len(d) != 2: continue
    a, b = d['train_v2'], d['sasu_v8']
    for f in ['all'] + sorted(feat[t]):
        x = res[f]; x[0] += 1; x[1] += a['passed']; x[2] += b['passed']; x[3] += a['passed'] and not b['passed']; x[4] += b['passed'] and not a['passed']
    if a['passed'] != b['passed']:
        only.append((t, 'sasu' if b['passed'] else 'train', sorted(feat[t]), a['cat'], a['term'], a['nsteps'], b['cat']))
for f, x in sorted(res.items(), key=lambda kv: -kv[1][0]):
    print(f'{f:28s} tasks {x[0]:3d} train {x[1]:3d} sasu {x[2]:3d} train-only {x[3]:2d} sasu-only {x[4]:2d}')
for o in only: print(o)
