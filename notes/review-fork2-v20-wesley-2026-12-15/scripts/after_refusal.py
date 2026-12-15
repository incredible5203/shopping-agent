"""After a refused checkout: the calls a run made before its next checkout, and how it ended.

For the v20 review. `rebuild_cart` (removed in v20) ran only inside `finish`, after the store refused the code's own
checkout: it edited the cart and checked out again, with no reading and no message in between. A race body holds
no trace, so the function cannot be seen directly. What a body can show is an upper bound: runs in which a refused
checkout is followed by cart edits only and then another checkout. The model's own repair looks the same when it
needs no reading, so the count bounds the function's reach from above.

Reads replay folders (eps<RACE>.pkl; read only) with the build's engine for the roles of calls.

Races 53 and 54 need --fixed: without the roles of replay_roles.py three of their cart tools have no role and the
pattern cannot be seen there.

usage: python3 -I -B after_refusal.py REPO_ROOT [--fixed] RACE=WORK_DIR [RACE=WORK_DIR ...] [--agents NAME,NAME]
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

if '--fixed' in sys.argv:   # races 53 and 54: the roles of replay_roles.py, without which their cart tools have no role
    sys.argv.remove('--fixed')
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import replay_roles  # noqa: E402
    replay_roles.apply(E)
args = sys.argv[2:]
watch = args.pop(args.index('--agents') + 1).split(',') if '--agents' in args else ['train', 'sasu_v8']
args = [a for a in args if a != '--agents']
EDITS = ('cart', 'cart_view')


def refused(c):
    obs = E.unwrap(c['obs'])
    return isinstance(obs, dict) and 'refusal' in obs


for spec in args:
    race, work = spec.split('=', 1)
    eps = pickle.load(open(os.path.join(work, f'eps{race}.pkl'), 'rb'))
    E.learn_roles([e['body'] for e in eps if e['body']])
    print(f'race {race}')
    for name in watch:
        g = collections.Counter()
        shown = []
        for e in eps:
            b = e['body']
            if not b or e['agent'] != name:
                continue
            g['runs'] += 1
            calls = E.calls_of(b)
            buys = [k for k, c in enumerate(calls) if c['role'] == 'buy']
            bad = [k for k in buys if refused(calls[k])]
            if not bad:
                continue
            g['runs with a refused checkout'] += 1
            last = bad[-1]
            g['refused checkouts'] += len(bad)
            edits_only = 0
            for k in bad:
                nxt = [j for j in buys if j > k]
                between = calls[k + 1:(nxt[0] if nxt else len(calls))]
                roles = [c['role'] for c in between]
                if nxt and roles and all(r in EDITS for r in roles):
                    edits_only += 1
                    g['... followed by cart edits only, then a checkout'] += 1
                    g['...... and that checkout was accepted'] += E.ok_finish(calls[nxt[0]]['obs'])
                elif nxt and not roles:
                    g['... followed at once by another checkout'] += 1
            ends_refused = last == buys[-1]
            g['runs whose last checkout was refused'] += ends_refused
            if ends_refused:
                tail = [c['role'] for c in calls[last + 1:]]
                kind = 'declined after it' if 'refuse' in tail else 'ended with no order and no decline'
                g[f'... {kind}'] += 1
                g['... and the run passed'] += bool(b['passed'])
                g['... and nothing but cart edits or the decline followed'] += all(r in EDITS + ('refuse',) for r in tail)
            if edits_only and len(shown) < 4:
                shown.append((b['task_id'], e['run'], bool(b['passed']), [c['role'] for c in calls[bad[0]:bad[0] + 8]]))
        print(f'   {name}: ' + '; '.join(f'{k} {v}' for k, v in g.items()))
        for row in shown:
            print(f'      e.g. {row}')
