import json, collections
STATE = 'not read, not priced or not on the shelf'
R = [json.loads(l) for l in open('replay.jsonl')]
by = {(r['eid'], r['rs'], r['v']): r for r in R}
# v8 vs v11 identity
diff811 = sum(1 for (eid, rs, v), r in by.items() if v == 'v8' and (r['lines'] != {l: d for l, d in by[(eid, rs, 'v11')]['lines'].items()} or r['rl'] != by[(eid, rs, 'v11')]['rl'] or r['sound'] != by[(eid, rs, 'v11')]['sound']))
print('v8 vs v11 differing evaluations', diff811, 'of', sum(1 for k in by if k[2] == 'v8'))
for rs in ('RS1', 'RS2'):
    d08 = collections.Counter()
    for (eid, r_, v), r in by.items():
        if r_ != rs or v != 'v0': continue
        r8 = by[(eid, rs, 'v8')]
        for l, d in r['lines'].items():
            a, b = d['ro'], r8['lines'][l]['ro']
            if a != b: d08[(r['race'], r['task'], l, a, b)] += 1
    print(rs, 'v0 vs v8 line differences', sum(d08.values()), dict(d08))
    # ruled listings detail (v0 and v8)
    for v in ('v0', 'v8'):
        cnt = collections.Counter(); gate = collections.Counter(); prov = collections.Counter()
        acc = collections.defaultdict(set)
        for (eid, r_, vv), r in by.items():
            if r_ != rs or vv != v: continue
            gl = {x[0] for x in r['rl']}
            for l, d in r['lines'].items():
                acc[(r['race'], r['task'])].add(l)
                if d['ro'] and d['ro'] != STATE:
                    cnt[(r['race'], r['task'], l, d['ro'])] += 1
                    if l in gl: gate[(r['race'], r['task'], l, d['ro'])] += 1
                    if v == 'v8': prov[d.get('proven')] += 1
        if rs == 'RS1':
            print(' ', rs, v, 'ruled listings:')
            for k, n in sorted(cnt.items()): print('     ', k, 'instances', n, 'gate', gate[k])
        ruled_l = {(k[0], k[1], k[2]) for k in cnt}
        allruled = [t for t, ls in acc.items() if all((t[0], t[1], l) in ruled_l for l in ls)]
        print(' ', rs, v, 'tasks with every accepted listing ruled out:', len(allruled), sorted(allruled) if rs == 'RS1' else '')
        if v == 'v8': print('   line_proven on ruled lines (v8):', dict(prov))
