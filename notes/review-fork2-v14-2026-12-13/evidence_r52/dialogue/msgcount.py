import sys, collections, pickle
sys.dont_write_bytecode = True
runs = pickle.load(open(sys.argv[1], 'rb'))
for w in sorted({r['world'] for r in runs}):
    for a in ('train', 'sasu_v8', 'Curlew2'):
        g = [r for r in runs if r['agent'] == a and r['world'] == w]
        c = collections.Counter((len(r['msgs']), sum(1 for m in r['msgs'] if m['props'])) for r in g)
        print(f'{w[:6]} {a:8s} (messages, property questions): {sorted(c.items())}')
    # field max
    c = collections.Counter(len(r['msgs']) for r in runs if r['world'] == w)
    print(f'{w[:6]} FIELD messages per run: {sorted(c.items())}')
print()
print('train non-property messages, with their position and whether the run passed:')
for r in runs:
    if r['agent'] in ('train', 'sasu_v8'):
        for i, m in enumerate(r['msgs']):
            if not m['props']:
                print(f"  {r['agent']:8s} {r['world'][:6]} {r['task']} m{i + 1}/{len(r['msgs'])} {'P' if r['passed'] else '.'} {m['cls2'][:8]:8s} {m['text'][:110]}")
