import sys; sys.path.insert(0, "/tmp/claude-1001/s/316611170844/scratchpad/cw/beh")
"""Mid-episode world notes (event_probe.notes_of / kind_of) for the three agents: pass rate with and without an event,
by shape; within-task comparison; what each agent did after the first event.
Usage: python3 -I -B events.py RUNS.pkl [...]"""
import collections, json, re
from common import *
AG = ["Curlew2", "sasu_v8"]
sys.path.insert(0, '/work/_tensor/oro/private/oro/forks/fork_2/analysis/tools')
import event_probe as E


def first_event(r):
    for k, (role, name, a, obs, m, rep) in enumerate(r['calls']):
        notes = E.notes_of(obs)
        if notes:
            return k, E.kind_of(notes), notes, role
    return None


def main():
  for path in sys.argv[1:]:
        runs, by_task, vocab, spread, held, shape, accepted = prepare(path)
        print('==', path)
        ev = {}
        for r in runs:
            if r['agent'] in AG:
                ev[id(r)] = first_event(r)
        for part in ('one', 'several', 'all'):
            for a in AG:
                g = [r for r in runs if r['agent'] == a and (part == 'all' or shape[r['task']] == part)]
                w = [r for r in g if ev[id(r)]]; wo = [r for r in g if not ev[id(r)]]
                print(f'  {part:7s} {a:8s} with an event {len(w):3d} passed {sum(r["passed"] for r in w):3d} ({sum(r["passed"] for r in w) / max(1, len(w)):.0%}) | without {len(wo):3d} passed {sum(r["passed"] for r in wo):3d} ({sum(r["passed"] for r in wo) / max(1, len(wo)):.0%})')
        # where events arise: role of the call that delivered the first note
        for a in AG:
            c = collections.Counter((ev[id(r)][3], ev[id(r)][1].split('+')[0]) for r in runs if r['agent'] == a and ev[id(r)])
            print(f'  first note delivered on: {a:8s} ' + ', '.join(f'{k[0]}/{k[1]} {v}' for k, v in c.most_common(8)))
        # within task: tasks where both agents' runs all had an event
        for other in ('sasu_v8', 'train'):
            d = []; n = 0; wins = loss = 0
            for t, g in by_task.items():
                A = [r for r in g if r['agent'] == 'Curlew2' and ev[id(r)]]; B = [r for r in g if r['agent'] == other and ev[id(r)]]
                if A and B:
                    n += 1
                    x = sum(r['passed'] for r in A) / len(A) - sum(r['passed'] for r in B) / len(B)
                    d.append(x); wins += x > 0; loss += x < 0
            print(f'  tasks where both Curlew2 and {other} had an event: {n}; mean pass difference {sum(d) / max(1, len(d)):+.2f}; Curlew2 higher {wins}, lower {loss}')
        # response after event
        for a in AG:
            c = collections.Counter(); n = 0
            for r in runs:
                if r['agent'] != a or not ev[id(r)]: continue
                k, kind, notes, role = ev[id(r)]; n += 1
                after = r['calls'][k + 1:]
                roles = collections.Counter(x[0] for x in after)
                c['steps after'] += len(after)
                c['searched after'] += roles['search'] > 0
                c['viewed after'] += (roles['view'] + roles['compare']) > 0
                c['cart_set after'] += roles['cart_set'] > 0
                c['cart_view after'] += roles['cart_view'] > 0
                c['messaged after'] += roles['message'] > 0
                c['ordered'] += r['placed']
                c['at finish'] += role == 'buy'
                c['passed'] += r['passed']
            print(f'  after the first event: {a:8s} n={n} ' + ', '.join(f'{k} {v / n:.2f}' if k == 'steps after' else f'{k} {v / n:.0%}' for k, v in c.items()))


if __name__ == '__main__':
    main()
