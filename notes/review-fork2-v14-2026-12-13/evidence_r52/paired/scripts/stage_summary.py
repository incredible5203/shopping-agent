"""Cross-race summary of paired_stage rows: won/lost/net per stage, shared vs all pairs, by world x shape, pooled sign
tests. Usage: stage_summary.py ROWS50.jsonl ROWS51.jsonl ROWS52.jsonl"""
import collections, json, math, sys
STAGES = ('dialogue', 'search', 'choice', 'ending', 'same order')


def sign_p(w, l):
    n = w + l
    return 1.0 if n == 0 else min(1.0, 2 * sum(math.comb(n, i) for i in range(min(w, l) + 1)) / 2 ** n)


def line(rows):
    c = collections.Counter((r['stage'], r['winner'] == 'train') for r in rows)
    return '  '.join(f'{s[:8]} {c[(s, True)]}/{c[(s, False)]} ({c[(s, True)] - c[(s, False)]:+d})' for s in STAGES if c[(s, True)] + c[(s, False)]) + \
        f"  | total {sum(v for (s, w), v in c.items() if w)}/{sum(v for (s, w), v in c.items() if not w)}"


allrows = {}
for path, name in zip(sys.argv[1:], ('race50 (train v0)', 'race51 (train v8)', 'race52 (train v13)')):
    rows = [json.loads(l) for l in open(path)]
    allrows[name] = rows
    print(f'== {name}   (won/lost (net) for train against sasu_v8)')
    sh = [r for r in rows if r['pair'] == 'shared']
    if sh:
        print('   shared validator: ' + line(sh))
    print('   all pairs:        ' + line(rows))
    for fam in sorted({r['family'] for r in rows}):
        for shp in ('one', 'several'):
            sel = [r for r in rows if r['family'] == fam and r['shape'] == shp]
            if sel:
                print(f'      {fam} {shp:7s} ' + line(sel))
print('\n== pooled over races 50-52, all pairs')
pool = [r for v in allrows.values() for r in v]
c = collections.Counter((r['stage'], r['winner'] == 'train') for r in pool)
for s in STAGES:
    w, l = c[(s, True)], c[(s, False)]
    if w + l:
        print(f'   {s:10s} won {w:3d} lost {l:3d} net {w - l:+3d} sign-p {sign_p(w, l):.3f}')
w = sum(v for (s, x), v in c.items() if x); l = sum(v for (s, x), v in c.items() if not x)
print(f'   {"total":10s} won {w:3d} lost {l:3d} net {w - l:+3d} sign-p {sign_p(w, l):.3f}')
nd = [r for r in pool if r['stage'] != 'dialogue']
w = sum(r['winner'] == 'train' for r in nd); l = len(nd) - w
print(f'   {"non-dialogue":10s} won {w:3d} lost {l:3d} net {w - l:+3d} sign-p {sign_p(w, l):.3f}')
print('\n== race 52 dialogue-stage pairs by world (all pairs)')
for fam in sorted({r['family'] for r in allrows['race52 (train v13)']}):
    sel = [r for r in allrows['race52 (train v13)'] if r['family'] == fam and r['stage'] == 'dialogue']
    w = sum(r['winner'] == 'train' for r in sel)
    print(f'   {fam} won {w} lost {len(sel) - w} sign-p {sign_p(w, len(sel) - w):.3f}  budget {sorted({r["budget"] for r in sel})}')
