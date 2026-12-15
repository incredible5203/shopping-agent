"""Replay the one finish input changed by the R6 recount.

Run in private/oro with python3 -I -B. The episode is data. The version
replays use only the local candidates and the builder's offline harness.
"""
from collections import Counter, defaultdict
import gzip
import json
from pathlib import Path
import pickle
import sys

F = Path('forks/fork_2')
for lib in ('v17-build', 'e2-judge/replay', 'v21-instruments/replay'):
    sys.path.insert(0, str(F / 'analysis' / lib))
import engine51 as E
import roles_v21 as R
import decline_replay as D
import finish_replay as finish

work = Path('../../local-runs/anthony-2026-12-15/v21-replay54')


class Data(pickle.Unpickler):
    def find_class(self, module, name):
        return {('collections', 'Counter'): Counter, ('collections', 'defaultdict'): defaultdict,
                ('builtins', 'list'): list, ('builtins', 'set'): set, ('builtins', 'dict'): dict}[module, name]


def read(name):
    with open(work / name, 'rb') as stream:
        return Data(stream).load()


R.load(E, work / 'roles54.json')
D.G['parsed'] = read('parsed54.pkl')[1]
D.G['ne'] = read('needs54.pkl')
D.G['acc'] = read('finish_replay54_v21_task.pkl')['acc']
path = Path('../../local-runs/wesley-2026-12-15/race54/raw/feedback/30/30bf3768-98c8-4880-9448-812e5be6e00c.json.gz')
with gzip.open(path) as stream:
    body = json.load(stream)['body']
task = body['task_id']
calls = E.calls_of(body)
k = next(i for i, c in enumerate(calls) if c['role'] == 'refuse')
j, = [i for i, c in enumerate(calls[:k]) if c['obs'] == {'failure_message': 'MISSING_ITEM'}]
bad = calls[j]['args']['product']
original = E.cart_at(calls, k)
corrected = E.cart_at(calls[:j] + calls[j + 1:], k - 1)
assert {**corrected, bad: 1} == original and bad not in corrected
print(task, body['termination_code'], 'passed', body['passed'], 'accepted items', sorted(D.G['acc'][task]))
print('Stored interpretation', original, 'excluding failed write', corrected)

# Check the additional v21 replay rule (I6). Its stock refusal is irrelevant
# to this run only if no checkout carries a line the stock field rules out.
plain = E.build
bad_lookup = []
stock_conflicts = []


def checked(ver, *args, **kwargs):
    ep, store = plain(ver, *args, **kwargs)
    sk = ep.stock_key
    gone = {i for i, row in ep.rows.items() if sk and isinstance(row.get(sk), int) and row[sk] <= 0}
    assert bad not in ep.rows

    def send(payload):
        if payload['action']['name'] == 'checkout':
            stock_conflicts.extend(i for i, q in store.cart.items() if q and i in gone)
        try:
            return store.respond(payload)
        except KeyError as failure:
            bad_lookup.append(failure.args[0])
            raise

    ver.client.handler = send
    return ep, store


E.build = checked
for version in ('v19', 'v20', 'v21'):
    E.PATHS[version] = F / f'agent_{version}.py'
    D.G['V'] = E.Version(version)
    for basis in ('cart', 'task'):
        D.G['task_items'] = basis == 'task'
        for left in (None, 20):
            comparison = []
            for state in (original, corrected):
                outcome = finish._act(calls, k, state, task, left)
                label = D._label(body['passed'], body['termination_code'], outcome, task)
                comparison.append((outcome, label))
            print(version, basis, left or 'least', *comparison)
print('Unavailable checkout lines', stock_conflicts, 'store lookup failures', dict(Counter(bad_lookup)))
assert not stock_conflicts and bad_lookup == [bad] * 6
