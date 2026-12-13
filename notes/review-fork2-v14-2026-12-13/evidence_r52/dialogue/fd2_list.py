"""List the dialogue-stage failures (fd2.py) in one world with the run's dialogue."""
import sys, collections, pickle
sys.dont_write_bytecode = True
runs = pickle.load(open(sys.argv[1], 'rb'))
wp = sys.argv[2]
budget = {w: collections.Counter(len(r['msgs']) for r in runs if r['world'] == w).most_common(1)[0][0] for w in {r['world'] for r in runs}}
by = collections.defaultdict(list)
for r in runs:
    by[r['task']].append(r)
def fmt(r):
    parts = []
    for m in r['msgs']:
        ps = ','.join(('*' if p in r['held2'] else '') + p for p in m['props']) if m['props'] else '<' + m['text'][:30] + '>'
        parts.append(f"[{ps}]({(m['ikey'] or '-')[:8]})->{m['cls2'][:4]}{'/' + ','.join(sorted(m['named2'])) if m['named2'] else ''}")
    return '  '.join(parts)
for name in ('train', 'sasu_v8'):
    print('==', name)
    for r in sorted(runs, key=lambda r: (r['task'], r['validator'])):
        if r['agent'] != name or r['passed'] or not r['world'].startswith(wp):
            continue
        passers = [x for x in by[r['task']] if x['passed'] and x is not r]
        if not passers:
            continue
        usual = {p for p in r['held2'] if sum(p in x['heard2'] for x in passers) * 2 > len(passers)}
        lacking = usual - r['heard2']
        if lacking:
            other = [x for x in by[r['task']] if x['agent'] == ('sasu_v8' if name == 'train' else 'train')]
            print(f"  {r['task']} {r['validator'][:6]} lacking={sorted(lacking)} passers={len(passers)}/{len(by[r['task']])} other agent passed {sum(x['passed'] for x in other)}/2\n      {fmt(r)}")
