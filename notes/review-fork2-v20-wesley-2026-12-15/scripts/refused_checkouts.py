"""Checkouts the race's store refused, and what the run did next.

For the v20 review. v20 removes `rebuild_cart`: after a code checkout the store refused, v19 rebuilt the cart from
ranked fits (unproven listings allowed) and checked out again; v20 goes to the proven basket or declines. The build
log says the removed function never ran in a local run. The local store never refuses a checkout, so local runs
cannot say what the removal costs. The race bodies can say how often a checkout is refused at all, for our line
and for the field, and how such runs ended.

Reads the builder's replay folders (eps<RACE>.pkl; read only) with the build's engine for the roles of calls.
A checkout call counts as refused when its observation holds a refusal, as accepted when it ends the run with an
order. For every run with a refused checkout: whether an accepted checkout followed, whether the cart changed
between the two, and whether the run passed.

Races 53 and 54 need --fixed for the carts (role_survey.py): without it "with another cart" is read from stale carts.

usage: python3 -I -B refused_checkouts.py REPO_ROOT [--fixed] RACE=WORK_DIR [RACE=WORK_DIR ...] [--agents NAME,NAME]
"""
import collections
import os
import pickle
import sys

sys.dont_write_bytecode = True
root = sys.argv[1]
sys.path.insert(0, os.path.join(root, 'forks/fork_2/analysis/v17-build'))
sys.path.insert(0, os.path.join(root, 'forks/fork_2/analysis/e2-judge/replay'))
import engine51 as E  # noqa: E402

if '--fixed' in sys.argv:   # races 53 and 54: the roles and carts of replay_roles.py (see there)
    sys.argv.remove('--fixed')
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import replay_roles  # noqa: E402
    replay_roles.apply(E)
args = sys.argv[2:]
watch = args.pop(args.index('--agents') + 1).split(',') if '--agents' in args else ['train', 'sasu_v8']
args = [a for a in args if a != '--agents']
for spec in args:
    race, work = spec.split('=', 1)
    eps = pickle.load(open(os.path.join(work, f'eps{race}.pkl'), 'rb'))
    E.learn_roles([e['body'] for e in eps if e['body']])
    groups = collections.defaultdict(lambda: collections.Counter())
    texts = collections.Counter()
    for e in eps:
        b = e['body']
        if not b:
            continue
        calls = E.calls_of(b)
        buys = [(k, c) for k, c in enumerate(calls) if c['role'] == 'buy']
        refused = [k for k, c in buys if isinstance(E.unwrap(c['obs']), dict) and 'refusal' in E.unwrap(c['obs'])]
        for name in ['all'] + ([e['agent']] if e['agent'] in watch else []):
            g = groups[name]
            g['runs'] += 1
            g['runs with a checkout call'] += bool(buys)
            g['checkout calls'] += len(buys)
            g['refused checkout calls'] += len(refused)
            if refused:
                g['runs with a refused checkout'] += 1
                final = E.final_buy(calls)
                later = final is not None and final > refused[0]
                g['... then an accepted checkout'] += later
                if later:
                    changed = E.cart_at(calls, refused[0]) != E.cart_at(calls, final)
                    g['...... with another cart'] += changed
                    g['...... and the run passed'] += bool(b['passed'])
                    g['...... with another cart, and the run passed'] += bool(changed and b['passed'])
                else:
                    g['... no accepted checkout after it'] += 1
                    g['...... and the run passed'] += 0
                    g['... no accepted checkout, the run passed (by declining)'] += bool(b['passed'])
        for k in refused[:1]:
            obs = E.unwrap(calls[k]['obs'])
            texts[str(obs.get('refusal'))[:90]] += 1
    print(f'race {race}: {len(eps)} runs')
    for name in ['all'] + watch:
        g = groups.get(name)
        if not g:
            continue
        print(f'   {name}: ' + '; '.join(f'{k} {v}' for k, v in g.items()))
    print('   the first refusal of a run, by its text (most common):')
    for text, n in texts.most_common(6):
        print(f'      {n:5d}  {text}')
