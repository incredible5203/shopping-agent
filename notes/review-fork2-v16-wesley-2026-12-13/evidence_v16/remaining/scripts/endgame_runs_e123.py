"""Per-run endgame listing for races 50-52 with the frozen race-53 reader (g1_race_measures.load/annotate/endgame),
plus two alternative E-3 readings, to see which runs each E measure counts and what pick_swap-shaped writes
precede the first finishing call.

- E-3 (frozen): A->B->A among cart states written in the 8 steps before the first finishing call.
- E-3w (window with entry state): the same, but the cart state held when the window opens is prepended.
- swap: an add/drop signature in the window: a state S, then S plus one listing, then that listing without one of
  S's listings (swap_line's add-then-drop), whoever made it.

Read-only: imports the repo's analysis tool with bytecode off. Usage: python3 -I -B endgame_runs_e123.py
"""
import sys
sys.dont_write_bytecode = True
import collections
sys.path.insert(0, '/work/_tensor/oro/private/oro/forks/fork_2/analysis/tools')
import g1_race_measures as G  # noqa: E402

RACES = {50: '/work/_tensor/oro/harvest/race50-2026-12-11/raw', 51: '/work/_tensor/oro/harvest/race51-2026-12-12/raw',
         52: '/work/_tensor/oro/harvest/race52-2026-12-13/raw2'}


def alt(r):
    first = r['ends'][0] if r['ends'] else None
    if not first:
        return False, False, [], False
    before = [(si, ci, s) for si, ci, s in r['carts'] if (si, ci) < first[:2]]
    inwin = [x for x in before if x[0] >= first[0] - G.WINDOW]
    entry = [x for x in before if x[0] < first[0] - G.WINDOW][-1:]
    states = [s for _, _, s in entry + inwin]
    e3w = any(states[i] == states[i + 2] and states[i + 1] != states[i] for i in range(len(states) - 2))
    swap = False
    for i in range(len(states) - 2):
        a, b, c = states[i], states[i + 1], states[i + 2]
        ia, ib, ic = {x for x, _ in a}, {x for x, _ in b}, {x for x, _ in c}
        if ib - ia and ia <= ib and (ib - ic) and (ic - ia) and len(ib - ia) == 1:
            swap = True
    seq = [(si, sorted(x for x, _ in s)) for si, _, s in entry + inwin]
    ret = any(states[j] == states[i] and any(states[k] != states[i] for k in range(i + 1, j)) for i in range(len(states)) for j in range(i + 2, len(states)))
    return e3w, swap, seq, ret


def main():
    for race, raw in RACES.items():
        runs = G.load(raw)
        G.annotate(runs)
        print(f'=== race {race}: {len(runs)} runs')
        tot = collections.defaultdict(lambda: collections.Counter())
        for r in runs:
            e1, e2, e3 = G.endgame(r)
            e3w, swap, seq, ret = alt(r)
            who = r['agent'] if r['agent'] in ('train', 'sasu_v8') else 'field'
            c = tot[who]
            c['runs'] += 1; c['E1'] += e1; c['E2'] += e2; c['E3'] += e3; c['E3w'] += e3w; c['swap'] += swap; c['ret'] += ret; c['swapret'] += (swap and ret)
            if who != 'field' and (e1 or e2 or e3 or e3w or swap or ret):
                first = r['ends'][0] if r['ends'] else None
                print(f"  {who:8} {r['task']} {r['world'][:8]} {r['validator']} passed={r['passed']} {r['category']} term={r['term']} "
                      f"steps={r['steps']} lim={r['limit']} first_end={(first[0] + 1, first[2], 'note' if first[3] else '') if first else None} "
                      f"E1={int(e1)} E2={int(e2)} E3={int(e3)} E3w={int(e3w)} swap={int(swap)} return={int(ret)}")
                print('           carts in window:', [(si + 1, [x[-6:] for x in s]) for si, s in seq])
        for who in ('train', 'sasu_v8', 'field'):
            c = tot[who]
            print(f"  TOTAL {who:8} runs {c['runs']} E1 {c['E1']} E2 {c['E2']} E3 {c['E3']} E3w {c['E3w']} add/drop-swap {c['swap']} return-to-earlier-state {c['ret']} add/drop-swap-then-return {c['swapret']}")


if __name__ == '__main__':
    main()
