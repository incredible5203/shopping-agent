"""Tasks on which one agent passed more runs than another: where the losing agent's failed runs were lost.

For a one-item task the accepted listings are the final carts of the runs that passed by ordering (any harvested
agent). A failed run of the losing agent is then placed at the first stage it did not reach: the accepted listing
never shown / shown, not opened / opened, not carted / carted, not in the final cart / ordered (the order held an
accepted listing and failed for another reason, by its outcome class). Several-item tasks are placed by ending and
outcome class only. The same is printed in the other direction.

usage: python3 -I -B paired_anatomy.py CACHE AGENT REFERENCE RACE=RAW[,RAW...] [RACE=RAW...]
"""
import collections
import os
import pickle
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import readers  # noqa: E402,F401  (one more cart-write form)
sys.path.insert(0, '/work/_tensor/oro/private/oro/notes/review-fork2-v17-wesley-2026-12-13/scripts')
import bodies as B  # noqa: E402

cache, agent, ref = sys.argv[1], sys.argv[2], sys.argv[3]
reach = []
shape = {}
for spec in sys.argv[4:]:
    race, raws = spec.split('=', 1)
    path = os.path.join(cache, f'reach{race}.pkl')
    if os.path.exists(path):
        got = pickle.load(open(path, 'rb'))
    else:
        got, seen = [], set()
        for raw in raws.split(','):
            for r in B.read(raw):
                key = (r['agent'], r['task'], r['validator'])
                if key not in seen:
                    seen.add(key)
                    r['race'] = int(race)
                    got.append(r)
        pickle.dump(got, open(path, 'wb'))
    reach += got
    for m in pickle.load(open(os.path.join(cache, f'runs{race}.pkl'), 'rb')):
        shape[(int(race), m['task'])] = (m['shape'], m['items'], bool(m['held_spread']), m['budget'])
by = collections.defaultdict(list)
for r in reach:
    by[(r['race'], r['task'])].append(r)


def stage(r, accepted):
    if r['term'] != 'placed_order' and r['term'] != 'declined':
        return 'no ending'
    if not accepted:
        return ('declined' if r['term'] == 'declined' else 'ordered') + ': ' + str(r['category'])
    if accepted & set(r['final']) and r['term'] == 'placed_order':
        return 'ordered the accepted listing: ' + str(r['category'])
    tail = ' (declined)' if r['term'] == 'declined' else ' (ordered another)'
    if accepted & set(r['carted']):
        return 'carted, not in the final cart' + tail
    if accepted & set(r['opened']):
        return 'opened, not carted' + tail
    if accepted & set(r['shown']):
        return 'shown, not opened' + tail
    return 'never shown' + tail


for x, y, title in ((agent, ref, f'tasks {agent} passed more often than {ref}: where {ref} lost its runs'), (ref, agent, f'tasks {ref} passed more often than {agent}: where {agent} lost its runs')):
    stages = {'one': collections.Counter(), 'several': collections.Counter()}
    tasks = collections.Counter()
    net = collections.Counter()
    held = collections.Counter()
    for (race, t), g in sorted(by.items()):
        a = [r for r in g if r['agent'] == x]
        b = [r for r in g if r['agent'] == y]
        if not a or not b or sum(r['passed'] for r in a) <= sum(r['passed'] for r in b):
            continue
        sh, items, has_held, budget = shape.get((race, t), ('?', 0, False, 0))
        tasks[sh] += 1
        net[sh] += sum(r['passed'] for r in a) - sum(r['passed'] for r in b)
        held[(sh, has_held)] += 1
        accepted = set()
        if sh == 'one':
            for r in g:
                if r['passed'] and r['term'] == 'placed_order':
                    accepted |= set(r['final'])
        for r in b:
            if not r['passed']:
                stages[sh][stage(r, accepted)] += 1
    print(f'== {title} ==')
    for sh in ('one', 'several'):
        print(f"   {sh}-item tasks {tasks[sh]} (net runs {net[sh]:+d}; of these tasks {held[(sh, True)]} hold back a property and {held[(sh, False)]} do not); the loser's failed runs by stage:")
        for k, n in stages[sh].most_common():
            print(f'      {n:3d}  {k}')
    print()
