"""Split field_divergence.py's first stages (rows file) by task shape, races 49-51 (FD.load works for those races'
tool names). Also passes by shape for train / sasu_v8. Usage: python3 -I -B fd_by_shape.py RAW ROWS.jsonl"""
import sys, json, collections
sys.dont_write_bytecode = True
sys.path.insert(0, '/work/_tensor/oro/private/oro/forks/fork_2/analysis/tools')
import field_divergence as FD
raw, rows = sys.argv[1], sys.argv[2]
runs = FD.load(raw)
by = collections.defaultdict(list)
for r in runs:
    by[r['task']].append(r)
shape = {}
for t, g in by.items():
    sizes = collections.Counter(len(r['order']) for r in g if r['passed'] and r['placed'] and r['order'])
    shape[t] = ('several' if sizes.most_common(1)[0][0] > 1 else 'one') if sizes else 'none-passed'
for ag in ('train', 'sasu_v8'):
    c = collections.Counter((shape[r['task']], r['passed']) for r in runs if r['agent'] == ag)
    print(ag, {s: f"{c[(s, True)]}/{c[(s, True)] + c[(s, False)]}" for s in ('one', 'several', 'none-passed')})
st = collections.Counter()
for l in open(rows):
    x = json.loads(l)
    st[(shape[x['task']], x['agent'], x['stage'], x['detail'] if x['stage'] in ('choice', 'ending') else '')] += 1
for k in sorted(st):
    if k[0] != 'none-passed':
        print(k, st[k])
