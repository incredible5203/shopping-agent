import json, glob, collections, sys
CAL_CALL, CAL_MB = 0.0116, 0.263
rows = [json.loads(l) for f in sorted(glob.glob('*.jsonl')) for l in open(f) if l.strip()]
by = collections.defaultdict(list)
for r in rows: by[(r['engine'], r['regime'])].append(r)
print('%-7s %-3s %4s | %-60s | %-22s | %-24s | %s' % ('engine', 'reg', 'n', 'categories', 'correct ch/non', 'calls succ / blocked (mean)', 'KB/call  $/ep(calls) $/ep(bytes) succ|blk'))
for (e, g), rs in sorted(by.items(), key=lambda kv: (kv[0][1], kv[0][0])):
    cats = collections.Counter(r['category'] for r in rs)
    ch = [r for r in rs if r['cheapest']]; nch = [r for r in rs if not r['cheapest']]
    succ = [r for r in rs if r['correct']]; blk = [r for r in rs if not r['correct']]
    m = lambda xs, k: sum(x[k] for x in xs) / len(xs) if xs else float('nan')
    kb = sum(r['bytes_total'] for r in rs) / max(1, sum(r['infer'] for r in rs)) / 1000
    dc = lambda xs: m(xs, 'infer') * CAL_CALL
    db = lambda xs: m(xs, 'bytes_total') / 1e6 * CAL_MB
    print('%-7s %-3s %4d | %-60s | %2d/%-2d + %2d/%-2d       | %5.1f / %5.1f  steps %4.1f/%4.1f | %5.1f  %.3f|%.3f  %.3f|%.3f' % (
        e, g, len(rs), dict(cats), sum(r['correct'] for r in ch), len(ch), sum(r['correct'] for r in nch), len(nch),
        m(succ, 'infer'), m(blk, 'infer'), m(succ, 'steps'), m(blk, 'steps'), kb, dc(succ), dc(blk), db(succ), db(blk)))
