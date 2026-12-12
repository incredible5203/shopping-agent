import collections, json, pickle, re, sys
D = pickle.load(open('/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-A3-presub-none/out/eps_mine.pkl', 'rb'))
NUMREQ = re.compile(r'\b(at (most|least)|no (more|less|lower|higher) than|under|over|up to|minimum|maximum)\b[^.]{0,30}?\d+(\.\d+)?\s*(cm|mm|m|in|inch|inches|gb|tb|mb|w|watts?|v|volts?|mah|kg|g|lb|lbs|oz|ml|l|size|megapixels|mp|hz|ghz|mhz|%|pieces|pack|count)?\b', re.I)
res = collections.Counter(); per_task = collections.defaultdict(dict)
for e in D['rows']:
    if e['race'] != '51' or e['grp'] == 'field':
        continue
    heard = [s['reply'] for s in e['steps'] if s['role'] == 'message' and s.get('reply') and NUMREQ.search(s['reply'])]
    if not heard:
        continue
    v = (e['val'] or '')[:8]
    res[(e['grp'], v, 'runs_heard_numeric_bound')] += 1
    res[(e['grp'], v, 'cat:' + str(e['cat']))] += 1
    per_task[e['task']][(e['grp'], v)] = (e['passed'], e['cat'])
for k, v in sorted(res.items()): print(k, v)
# tasks where both train (Crucible) and sasu (Crucible) heard a numeric bound
both = [(t, d) for t, d in per_task.items() if ('train_v2', '5CAQAgXx') in d and ('sasu_v8', '5CAQAgXx') in d]
print('Crucible tasks where both heard a numeric bound:', len(both))
for t, d in both:
    a, b = d[('train_v2', '5CAQAgXx')], d[('sasu_v8', '5CAQAgXx')]
    if a != b: print('   ', t, 'train', a, 'sasu', b)
