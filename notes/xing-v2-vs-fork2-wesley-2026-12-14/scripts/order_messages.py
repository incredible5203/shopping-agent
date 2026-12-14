"""Messages sent after the first cart write that are not property questions (a total told, an approval asked), per
agent and race, and whether the task owed one.

A task owes an order-stage message when at least 80% of the harvested runs that passed it by ordering sent one
(two or more such runs needed); it owes none when under 20% did. For each agent: runs that sent such a message and
how many passed; on tasks that owe one, how many of the agent's runs sent it; on tasks that owe none, the runs that
sent one anyway, their outcome, and how many other harvested runs passed those tasks.

usage: python3 -I -B order_messages.py CACHE RACES AGENT[,AGENT...]
"""
import collections
import pickle
import re
import sys

cache, races, agents = sys.argv[1], [int(x) for x in sys.argv[2].split(',')], sys.argv[3].split(',')
for n in races:
    runs = pickle.load(open(f'{cache}/runs{n}.pkl', 'rb'))
    by = collections.defaultdict(list)
    for r in runs:
        by[r['task']].append(r)
    owed = {}
    for t, g in by.items():
        p = [r for r in g if r['passed'] and r['term'] == 'placed_order']
        if len(p) >= 2:
            owed[t] = sum(r['post_np'] > 0 for r in p) / len(p)
    yes = {t for t, v in owed.items() if v >= 0.8}
    no = {t for t, v in owed.items() if v < 0.2}
    print(f'== race {n}: tasks with two or more passing orders {len(owed)}; owing an order-stage message {len(yes)}; owing none {len(no)} ==')
    print(f"   {'agent':10s} runs that sent one / passed | on tasks owing one: runs, sent, passed | on tasks owing none: runs that sent one, passed, failed as a process miss, other agents' passes on those tasks | kinds of the messages")
    for a in agents:
        g = [r for r in runs if r['agent'] == a]
        if not g:
            continue
        sent = [r for r in g if r['post_np'] > 0]
        kinds = collections.Counter()
        for r in sent:
            first = r['carts'][0][:2] if r['carts'] else (10 ** 9, 0)
            for m in r['msgs']:
                if m['pos'] >= first and not re.match(r'^\s*(?:what|which) ', m['text'], re.I):
                    t = m['text'].lower()
                    kinds['total' if re.search(r'total|comes to|altogether|\bsum\b', t) else 'approval' if re.search(r'shall i|should i|go ahead|confirm|proceed|place the order|approve', t) else 'other'] += 1
        a_yes = [r for r in g if r['task'] in yes]
        a_no = [r for r in sent if r['task'] in no]
        others = sum(1 for r in a_no for o in by[r['task']] if o['agent'] != a and o['passed'])
        print(f"   {a:10s} {len(sent):3d} / {sum(r['passed'] for r in sent):3d}                 | {len(a_yes):3d}, {sum(r['post_np'] > 0 for r in a_yes):3d}, {sum(r['passed'] for r in a_yes):3d}"
              f"                         | {len(a_no):3d}, {sum(r['passed'] for r in a_no):3d}, {sum(r['category'] == 'process_requirement_missed' for r in a_no if not r['passed']):3d}, {others:4d}"
              f"                                                              | {dict(kinds)}")
