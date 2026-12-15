"""Race 51's price-change refusals by wording: does a message that says the price rose come with a higher price?

For the review of the v22 plan draft. Every refused one-line checkout of the races given whose messages carry R3's price
ground and no stock ground; each distinct price message is tallied with the direction of the line's price between the
last read before the refusal and the first read after it (the raw price field, read with v20's parser: `price_of`).

usage: python3 -I -B price_words.py REPO_ROOT WORK_ROOT AGENT_V20_COPY RACE [RACE ...]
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


def price_at(calls, upto, line):
    keys, ep = E.keys_for(G['V'], calls, upto)
    ep.price_key, ep.stock_key = keys
    return ep.price_of(line)


def work(e):
    b = e['body']
    calls = E.calls_of(b)
    out = []
    for k, c in enumerate(calls):
        if c['role'] != 'buy' or R.classify(E, c['obs']) != 'refused':
            continue
        o = E.unwrap(c['obs'])
        texts = [t for t in (o.get('refusal') or []) if isinstance(t, str)] if isinstance(o, dict) else []
        grounds = {ground(t) for t in texts}
        cart = E.cart_at(calls, k)
        if 'price' not in grounds or 'stock' in grounds or len(cart) != 1:
            continue
        line = next(iter(cart))
        after = [j for j in range(k + 1, len(calls)) if calls[j]['obs'] is not None and line in json.dumps(calls[j]['obs'])]
        if not after:
            continue
        try:
            p0, p1 = price_at(calls, k, line), price_at(calls, after[0] + 1, line)
        except Exception:
            continue
        if not isinstance(p0, (int, float)) or not isinstance(p1, (int, float)):
            continue
        way = 'higher' if p1 > p0 + 1e-9 else 'lower' if p1 < p0 - 1e-9 else 'same'
        for t in texts:
            if ground(t) == 'price':
                out.append((t[:110], way))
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
                for text, way in rows:
                    c[(text, way)] += 1
        print(f'race {race}: price messages of refusals whose line was read again, by the price\'s direction on that read')
        for text in sorted({t for t, _ in c}):
            print(f'   higher {c[(text, "higher")]:3d}, same {c[(text, "same")]:3d}, lower {c[(text, "lower")]:3d}  {text}')


if __name__ == '__main__':
    main()
