"""Side-by-side dialogue of train vs sasu_v8 per task (w-8e8a by default), with LOO known points marked *."""
import sys, pickle, collections
sys.dont_write_bytecode = True
sys.path.insert(0, '/tmp/claude-1001/s/316611170844/scratchpad/r52wf/dialogue')
import core
runs = pickle.load(open(sys.argv[1], 'rb'))
world = sys.argv[2]
ctx = core.annotate(runs)
for t, g in sorted(ctx['by'].items()):
    if not g[0]['world'].startswith(world):
        continue
    print(f"== {t} shape={g[0]['shape']} held={sorted(ctx['held'][t])} field pass {sum(r['passed'] for r in g)}/{len(g)}")
    for a in ('train', 'sasu_v8'):
        for r in sorted([r for r in g if r['agent'] == a], key=lambda r: r['validator']):
            parts = []
            for m in r['msgs']:
                ps = ','.join(('*' if p in r['known'] else '') + p for p in m['props']) if m['props'] else '<' + m['text'][:50] + '>'
                parts.append(f"[{ps}]({m['item'] or '-'})->{m['cls'][:4]}{'/' + ','.join(sorted(m['named'])) if m['named'] else ''}")
            print(f"   {a[:5]:5s} {r['validator'][:6]} {'P' if r['passed'] else '.'} {len(r['cart'])}L  " + '  '.join(parts))
