import collections, json, sys
a = json.load(open(sys.argv[1])); b = json.load(open(sys.argv[2]))   # v8, v12
key = lambda r: (r['shopper'], r['decoy'], r['count'], r['messages'], r['seed'])
B = {key(r): r for r in b}
agg = collections.defaultdict(lambda: collections.Counter())
for r in a:
    s = B[key(r)]
    for k in [(r['shopper'], 'all'), (r['shopper'], f"decoy {r['decoy']}"), (r['shopper'], f"messages {r['messages']}"),
              (r['shopper'], 'persona pacing' if s['persona'] else 'persona plain')] if r['shopper'] == 'persona' else \
             [(r['shopper'], 'all'), (r['shopper'], f"decoy {r['decoy']}"), (r['shopper'], f"messages {r['messages']}")]:
        c = agg[k]
        c['cases'] += 1; c['points'] += r['points']
        c['v8 never'] += r['never']; c['v12 never'] += s['never']
        c['v8 heard'] += r['heard']; c['v12 heard'] += s['heard']
        c['v8 worse'] += r['never'] > s['never']; c['v12 worse'] += s['never'] > r['never']
        c['v8 conf'] += r['confused']; c['v12 conf'] += s['confused']; c['v8 sent'] += r['sent']; c['v12 sent'] += s['sent']
        c['v8 pace'] += r['pacing']; c['v12 pace'] += s['pacing']
for k in sorted(agg):
    c = agg[k]
    print(f"{k[0]:12s} {k[1]:15s} cases {c['cases']:4d} points {c['points']:4d} | never asked v8 {c['v8 never'] / c['points']:4.0%} v12 {c['v12 never'] / c['points']:4.0%} (cases v8 worse {c['v8 worse']}, v12 worse {c['v12 worse']}) | heard v8 {c['v8 heard'] / c['points']:4.0%} v12 {c['v12 heard'] / c['points']:4.0%} | confused share v8 {c['v8 conf'] / c['v8 sent']:4.0%} v12 {c['v12 conf'] / c['v12 sent']:4.0%} | pacing v8 {c['v8 pace'] / c['v8 sent']:4.0%} v12 {c['v12 pace'] / c['v12 sent']:4.0%}")
