"""Pass-rate tables from p11_heldout.results.json (pass = correct buy on fit worlds, correct decline on no-fit worlds)."""
import json, collections, sys
R = json.load(open(sys.argv[1] if len(sys.argv) > 1 else 'p11_heldout.results.json'))
tab = collections.defaultdict(collections.Counter); res = collections.defaultdict(lambda: collections.defaultdict(list))
for d in R:
    k = (d['axis'], d['arm'], d['engine'], 'nofit' if d['nofit'] else ('cheap' if d['cheapest'] else 'plain'))
    tab[k][d['cls']] += 1; tab[k]['n'] += 1; tab[k]['limit'] += d['limit_hit']; tab[k]['over'] += d['over_steps']; tab[k]['exc'] += bool(d['exc'])
    for f in ('steps', 'msgs', 'calls', 'sonnet', 'bytes'):
        res[k][f].append(d[f])
    tab[k]['zero_steps'] += d['steps'] == 0
print('%-4s %-30s %-2s %-6s %7s %5s %5s %6s %6s %6s %7s %9s %s' % ('axis', 'arm', 'en', 'class', 'pass', 'stop', 'WRONG', 'steps', 'msgs', 'calls', 'sonnet', 'kB/ep', 'flags'))
for k in sorted(tab):
    c = tab[k]; r = res[k]; m = lambda f: sum(r[f]) / len(r[f])
    fl = ' '.join('%s=%d' % (x, c[x]) for x in ('limit', 'over', 'exc', 'zero_steps') if c[x])
    print('%-4s %-30s %-2s %-6s %3d/%-3d %5d %5d %6.1f %6.1f %6.1f %7.1f %9.0f %s' % (k + (c['pass'], c['n'], c['stop'], c['WRONG'], m('steps'), m('msgs'), m('calls'), m('sonnet'), m('bytes') / 1000, fl)))
