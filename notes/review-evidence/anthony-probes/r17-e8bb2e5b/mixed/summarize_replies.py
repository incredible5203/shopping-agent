"""Per-reply indifference table from p11_heldout.results.json: only runs in which the engine actually asked an optional
property question and received that reply ('exercised'). Also counts follow-up questions about the reply."""
import json, collections, re, sys
sys.path.insert(0, '.')
import corpus as C, livefx
R = json.load(open('p11_heldout.results.json'))
rows = collections.OrderedDict()
for d in R:
    m = re.fullmatch(r'(fresh|live)-indiff(\d)(-unlab)?', d['arm'])
    if d['axis'] != 'R' or not m:
        continue
    src, k, unlab = m.group(1), int(m.group(2)), bool(m.group(3))
    text = (C.INDIFF_FRESH if src == 'fresh' else livefx.LIVE_INDIFFERENT)[k]
    ex = any(a == text for q, a in d['replies'])
    follow = sum(1 for q, a in d['replies'] if text[:25] in q)
    key = (d['engine'] + ('-unlabelled' if unlab else ''), src, k, text)
    r = rows.setdefault(key, collections.Counter())
    r['runs'] += 1
    if ex:
        r['exercised'] += 1; r['pass'] += d['cls'] == 'pass'; r['WRONG'] += d['cls'] == 'WRONG'; r['followup_q'] += follow
for (eng, src, k, text), r in rows.items():
    print('%-15s %-5s %d exercised %2d/%2d  pass %2d  WRONG %d  follow-up questions about the reply %2d | %s' % (eng, src, k, r['exercised'], r['runs'], r['pass'], r['WRONG'], r['followup_q'], text))
tot = collections.defaultdict(collections.Counter)
for (eng, src, k, text), r in rows.items():
    for f in ('exercised', 'pass', 'WRONG', 'followup_q'):
        tot[(eng, src)][f] += r[f]
print()
for (eng, src), r in sorted(tot.items()):
    print('TOTAL %-15s %-5s exercised %3d pass %3d (%.0f%%) WRONG %d follow-ups %d' % (eng, src, r['exercised'], r['pass'], 100.0 * r['pass'] / max(1, r['exercised']), r['WRONG'], r['followup_q']))
