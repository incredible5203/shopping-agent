"""After a refused checkout of a one-line cart: when a run read that line again, did the store's own data show it unavailable?

For the review of the v22 plan draft (principle 2: a sold-out mark only from the store's evidence, such as a stock field
re-read). Races 51-54 (the builder's v21 replay folders, read only). For every refused checkout whose cart held one line
and whose messages R3 files under one ground (stock, or the other grounds as a control), and for race 53's price-fall
message ("... gone and got cheaper ...", which R3 and v21 file as stock): the later calls of the run whose replies name
the line; then the run's calls up to the last of them are fed to v20's parser (`absorb`, which marks a line unavailable
from a stock field; v20 has no refusal reader, so no word reading enters) and the line is looked up among the lines it
holds unavailable.

Printed per race and ground: refusals; re-read later; of those, the line shown unavailable by the store's data; and the
line's price as v20 reads it at the refusal against after the last re-read (higher, the same, lower).

usage: python3 -I -B stock_reread.py REPO_ROOT WORK_ROOT AGENT_V20_COPY RACE [RACE ...]
"""
import collections
import json
import os
import pickle
import runpy
import sys
from multiprocessing import Pool

sys.dont_write_bytecode = True
root, work_root, agent = sys.argv[1], sys.argv[2], os.path.realpath(sys.argv[3])
INSTR = os.path.join(root, 'forks/fork_2/analysis/v21-instruments')
sys.path.insert(0, os.path.join(INSTR, 'replay'))
sys.path.insert(0, os.path.join(root, 'forks/fork_2/analysis/e2-judge/replay'))
import engine51 as E  # noqa: E402
import roles_v21 as R  # noqa: E402

_argv = sys.argv
sys.argv = ['r3', root, work_root]
ground = runpy.run_path(os.path.join(INSTR, 'r3_checkout_events.py'), run_name='r3lib')['ground']
sys.argv = _argv
E.PATHS['v20'] = agent
G = {}


def _init(race):
    R.load(E, os.path.join(work_root, f'v21-replay{race}', f'roles{race}.json'))
    G['V'] = E.Version('v20')


def work(e):
    b = e['body']
    calls = E.calls_of(b)
    out = []
    for k, c in enumerate(calls):
        if c['role'] != 'buy' or R.classify(E, c['obs']) != 'refused':
            continue
        cart = E.cart_at(calls, k)
        if len(cart) != 1:
            continue
        line = next(iter(cart))
        o = E.unwrap(c['obs'])
        texts = o.get('refusal') if isinstance(o, dict) else None
        texts = [t for t in (texts if isinstance(texts, list) else [texts]) if isinstance(t, str)]
        grounds = sorted({ground(t) for t in texts})
        kind = 'price fall ("got cheaper")' if any('got cheaper' in t for t in texts) else '+'.join(grounds)
        later = [j for j in range(k + 1, len(calls)) if calls[j]['obs'] is not None and line in json.dumps(calls[j]['obs'])]
        shown, moved = None, None
        if later:
            try:
                keys, ep = E.keys_for(G['V'], calls, later[-1] + 1)
                ep.price_key, ep.stock_key = keys
                shown = line in ep.unavailable
                after = ep.price_of(line)
                keys0, ep0 = E.keys_for(G['V'], calls, k)
                ep0.price_key, ep0.stock_key = keys0
                before = ep0.price_of(line)
                if isinstance(before, (int, float)) and isinstance(after, (int, float)):
                    moved = 'higher' if after > before + 1e-9 else 'lower' if after < before - 1e-9 else 'same'
            except Exception:
                shown = None
        out.append((kind, bool(later), shown, bool(b.get('passed')), moved))
    return out


def main():
    for race in [int(r) for r in sys.argv[4:]]:
        eps = pickle.load(open(os.path.join(work_root, f'v21-replay{race}', f'eps{race}.pkl'), 'rb'))
        _init(race)
        todo = [e for e in eps if e['body']]
        del eps
        c = collections.Counter()
        with Pool(10, initializer=_init, initargs=(race,)) as pool:
            for rows in pool.imap_unordered(work, todo, chunksize=8):
                for kind, reread, shown, passed, moved in rows:
                    c[(kind, 'refusals')] += 1
                    if moved:
                        c[(kind, 'price ' + moved)] += 1
                    c[(kind, 're-read')] += reread
                    c[(kind, 'shown unavailable')] += bool(shown)
                    c[(kind, 'parse failed')] += reread and shown is None
        print(f'race {race}: refused checkouts of a one-line cart, by the grounds R3 reads in them')
        for kind in sorted({k[0] for k in c}):
            print(f'   {kind:30s} refusals {c[(kind, "refusals")]:4d}; the line read again later {c[(kind, "re-read")]:4d}; '
                  f'of those, unavailable by the store\'s data {c[(kind, "shown unavailable")]:4d}; the price read again: higher '
                  f'{c[(kind, "price higher")]}, the same {c[(kind, "price same")]}, lower {c[(kind, "price lower")]}' + (f'; parse failed {c[(kind, "parse failed")]}' if c[(kind, 'parse failed')] else ''))


if __name__ == '__main__':
    main()
