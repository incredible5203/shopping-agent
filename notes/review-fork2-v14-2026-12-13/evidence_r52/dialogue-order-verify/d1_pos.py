"""D1 extension: position of the first known point among listed labels, per question index; and reply when known at pos 0/1/2.
Usage: python3 -I -B d1_pos.py PKL [world-prefix]"""
import sys, pickle, collections
sys.dont_write_bytecode = True
sys.path.insert(0, '/tmp/claude-1001/s/316611170844/scratchpad/r52wf/dialogue-order-verify')
import vcls
runs = [r for r in pickle.load(open(sys.argv[1], 'rb')) if not r.get('missing')]
wp = sys.argv[2] if len(sys.argv) > 2 else ''
sp, by, vocab, cnt = vcls.annotate(runs)
for ag in ('train', 'sasu_v8', 'Curlew2'):
    pos = collections.Counter(); rep = collections.defaultdict(collections.Counter); widths = collections.Counter()
    for r in runs:
        if r['agent'] != ag or not r['world'].startswith(wp): continue
        qs = [m for m in r['msgs'] if m['q']]
        for i, m in enumerate(qs):
            labs = m['q'][0]
            k = next((j for j, p in enumerate(labs) if p in r['known']), None)
            pos[(min(i, 2) + 1, 'none' if k is None else k)] += 1
            if k is not None:
                ok = m['cls'] == 'req' and m['subj'].lstrip('~') == labs[k]
                rep[k]['heard known' if ok else m['cls']] += 1
    print(f'== {ag} {wp or "all worlds"}')
    for qi in (1, 2, 3):
        row = {k[1]: v for k, v in pos.items() if k[0] == qi}
        n = sum(row.values())
        if n: print(f'   q{qi}: n={n} first-known position: ' + ', '.join(f'{p}:{row[p]}' for p in sorted(row, key=str)))
    for k in sorted(rep): print(f'   known at pos {k}: {dict(rep[k])}')
