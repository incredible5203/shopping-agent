"""Task-paired first-divergence stage, train vs sasu_v8 (own definition for this review; not a frozen tool).

Pairs: on each validator both agents ran, the two runs of a task (shared validator); the agents' other runs of the same
task are paired with each other ("other-validator pair"). A pair is discordant when one run passed and the other failed.
The winner W passed, the loser L failed. First stage where L parts from W, tested in time order:
  dialogue  W heard a held-back property L did not (sub: how L asked it: never / in a stack / alone)
  search    W placed an order; some listing of W's order never appeared in any of L's observations
            (sub: saw none of W's listings / saw some)
  ending    L did not place an order although W did (sub: L's termination code, and whether L carted W's listing);
            or W passed by declining and L placed an order
  choice    L saw all of W's listings and placed a different order (sub: same listings other quantities / shares a line /
            no shared line)
  same order  L placed W's order (same listings and quantities) and still failed (sub: L's failure category)
Net per stage = pairs train won - pairs train lost. Two-sided exact sign test per stage.

Usage: python3 -I -B paired_stage.py RAW_DIR [--a train] [--b sasu_v8] [--rows OUT.jsonl]
"""
import argparse
import collections
import json
import math
import os
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import runs as R  # noqa: E402


def sign_p(w, l):
    n = w + l
    if n == 0:
        return 1.0
    k = min(w, l)
    p = sum(math.comb(n, i) for i in range(0, k + 1)) / 2 ** n * 2
    return min(1.0, p)


def stage_of(W, L, held):
    heardW, heardL = W['heard'] & held, L['heard'] & held
    lack = sorted(heardW - heardL)
    if lack:
        worst = sorted({R.how(L, p) for p in lack}, key=['never', 'in a stack', 'alone'].index)[0]
        return 'dialogue', f'asked {worst}'
    if W['placed']:
        if L['placed'] and L['cart'] == W['cart']:
            return 'same order', str(L['category'])
        wl = W['order']
        if not wl <= L['seen']:
            return 'search', 'saw none of the winner\'s listings' if not wl & L['seen'] else 'saw some of the winner\'s listings'
        if not L['placed']:
            got = 'carted' if L['carted'] & wl else 'opened' if L['opened'] & wl else 'shown'
            return 'ending', f"{L['termination']}; winner's listing {got}"
        if L['order'] == wl:
            return 'choice', 'same listings, other quantities'
        return 'choice', 'shares a line' if L['order'] & wl else 'no shared line'
    if L['placed']:
        return 'ending', 'ordered where the winner declined'
    return 'ending', f"both unplaced; L {L['termination']} {L['category']}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('raw')
    ap.add_argument('--a', default='train')
    ap.add_argument('--b', default='sasu_v8')
    ap.add_argument('--rows')
    args = ap.parse_args()
    runs = R.load(args.raw)
    by_task, vocab, held, shape, budget, accepted, passable, family = R.annotate(runs)
    va = collections.Counter(r['validator'] for r in runs if r['agent'] == args.a)
    vb = collections.Counter(r['validator'] for r in runs if r['agent'] == args.b)
    shared = sorted(set(va) & set(vb))
    print(f'== {os.path.basename(os.path.dirname(args.raw.rstrip("/")))}: {args.a} validators {dict((k[:6], v) for k, v in va.items())}; '
          f'{args.b} {dict((k[:6], v) for k, v in vb.items())}; shared {[s[:6] for s in shared]}')
    pairs = []
    for t, g in sorted(by_task.items()):
        A = {r['validator']: r for r in g if r['agent'] == args.a}
        B = {r['validator']: r for r in g if r['agent'] == args.b}
        for v in shared:
            if v in A and v in B:
                pairs.append(('shared', t, A.pop(v), B.pop(v)))
        ra, rb = list(A.values()), list(B.values())
        for x, y in zip(ra, rb):
            pairs.append(('other', t, x, y))
    rows = []
    for kind, t, a, b in pairs:
        if a['passed'] == b['passed']:
            continue
        W, L = (a, b) if a['passed'] else (b, a)
        st, sub = stage_of(W, L, held[t])
        rows.append({'pair': kind, 'task': t, 'family': family[t][:6], 'shape': shape[t], 'winner': W['agent'],
                     'stage': st, 'detail': sub, 'held': sorted(held[t]), 'heard_W': sorted(W['heard'] & held[t]),
                     'heard_L': sorted(L['heard'] & held[t]), 'W_order': {k: v for k, v in W['cart'].items()},
                     'L_order': {k: v for k, v in L['cart'].items()}, 'L_category': L['category'], 'L_termination': L['termination'],
                     'W_termination': W['termination'], 'msgs_W': len(W['pairs']), 'msgs_L': len(L['pairs']), 'budget': budget[t],
                     'events_W': W['events'], 'events_L': L['events'], 'validator_a': a['validator'][:6], 'validator_b': b['validator'][:6]})
    n_pairs = collections.Counter(k for k, *_ in pairs)
    print(f'pairs: shared {n_pairs["shared"]}, other-validator {n_pairs["other"]}; discordant shared '
          f'{sum(r["pair"] == "shared" for r in rows)}, other {sum(r["pair"] == "other" for r in rows)}')
    for k in ('shared', 'other'):
        pa = sum(a['passed'] for kk, _, a, b in pairs if kk == k)
        pb = sum(b['passed'] for kk, _, a, b in pairs if kk == k)
        print(f'   passes in {k} pairs: {args.a} {pa}, {args.b} {pb}')

    def table(sel, title):
        print(f'\n-- {title}')
        c = collections.Counter((r['stage'], r['winner'] == args.a) for r in sel)
        tw = sum(v for (s, w), v in c.items() if w)
        tl = sum(v for (s, w), v in c.items() if not w)
        print(f'   {"stage":11s} {args.a + " won":>9s} {args.a + " lost":>10s}  net   sign-p')
        for s in ('dialogue', 'search', 'choice', 'ending', 'same order'):
            w, l = c[(s, True)], c[(s, False)]
            if w or l:
                print(f'   {s:11s} {w:9d} {l:10d}  {w - l:+4d}   {sign_p(w, l):.2f}')
        print(f'   {"total":11s} {tw:9d} {tl:10d}  {tw - tl:+4d}   {sign_p(tw, tl):.2f}')

    def details(sel):
        c = collections.Counter((r['stage'], r['detail'], r['winner'] == args.a) for r in sel)
        keys = sorted({(s, d) for s, d, _ in c}, key=lambda k: (['dialogue', 'search', 'choice', 'ending', 'same order'].index(k[0]), k[1]))
        for s, d in keys:
            print(f'      {s:10s} {d:58s} won {c[(s, d, True)]:2d}  lost {c[(s, d, False)]:2d}')

    shared_rows = [r for r in rows if r['pair'] == 'shared']
    table(shared_rows, 'shared validator pairs')
    details(shared_rows)
    table(rows, 'all pairs (shared + other-validator)')
    details(rows)
    for fam in sorted({r['family'] for r in rows}):
        for sh in ('one', 'several'):
            sel = [r for r in rows if r['family'] == fam and r['shape'] == sh]
            if sel:
                table(sel, f'all pairs, world {fam}, shape {sh}')
    for sh in ('one', 'several'):
        table([r for r in rows if r['shape'] == sh], f'all pairs, shape {sh} (all worlds)')
    if args.rows:
        with open(args.rows, 'w') as fh:
            for r in rows:
                fh.write(json.dumps(r) + '\n')


if __name__ == '__main__':
    main()
