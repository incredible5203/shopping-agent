"""On race tasks of several items: how often a message leads with a point, and how runs end by what they heard.

For finding F4 of the v18 review (f4-root-cause.md). Reads the cached per-run records of the public race bodies
(runs<race>.pkl). Points, their items and reveals are read as in race_shopper_several.py.

  1. Runs on tasks with a known point, by group: messages a run, names a message; the share of messages that ask
     about an item holding a point, whose first name is a point of that item, and that list one anywhere; the
     share of points that led some message; runs in which every point led one; runs that heard every point; passes.
  2. How runs on tasks of several items end, by group and by what they heard of the known points.
  3. Every agent of the races given: passes, declines, process misses, points heard, and the form of its questions.

usage: python3 -I -B race_lead_hits.py CACHE_DIR[,CACHE_DIR] RACE [RACE ...]
"""
import collections
import os
import pickle
import re
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', '..', 'fork2-phase1-phase2-wesley-2026-12-13', 'scripts'))
sys.path.insert(0, '/work/_tensor/oro/private/oro/forks/fork_2/analysis/tools')
import questions as Q  # noqa: E402
import replykind  # noqa: E402
import shopper_replies as SR  # noqa: E402

caches, races = sys.argv[1].split(','), [int(a) for a in sys.argv[2:]]
LEADERS = {'emerald', 'Pinnacle', 'XING', 'MINATO', 'Star', 'Cooooool', 'sk8', 'Curlew2', 'kittiwake2'}
ITEM = re.compile(r'\bfor (?:the|your|my|a|an|this|that)\s+(.+?)\s*\??\s*$', re.I)
squash = lambda s: ' '.join(str(s).lower().split())
group_of = lambda a: 'train' if a == 'train' else 'sasu_v8' if a == 'sasu_v8' else 'leaders' if a in LEADERS else 'field'


def plain(text):
    text = re.sub(r'(?<=[a-z0-9])(?=[A-Z])', ' ', str(text))
    out = []
    for w in re.findall(r'[a-z0-9]+', text.lower()):
        w = re.sub(r'our$', 'or', w)
        out.append(w[:-1] if len(w) > 3 and w.endswith('s') and not w.endswith('ss') else w)
    return tuple(out)


def lists(prop, held):
    a, h = plain(prop), plain(held)
    return bool(a) and bool(h) and (a == h or sorted(a) == sorted(h) or set(h) < set(a))


def item_of(question):
    m = ITEM.search(str(question).strip())
    return frozenset(plain(m.group(1))) if m else frozenset()


lead, ends, agents = (collections.defaultdict(collections.Counter) for _ in range(3))
for race in races:
    path = next(f'{c}/runs{race}.pkl' for c in caches if os.path.exists(f'{c}/runs{race}.pkl'))
    runs = pickle.load(open(path, 'rb'))
    reply_tasks = collections.defaultdict(set)
    by = collections.defaultdict(list)
    for r in runs:
        by[r['task']].append(r)
        for m in r['msgs']:
            reply_tasks[squash(m['reply'])].add(r['task'])
    states = lambda a, h: len(reply_tasks[squash(a)]) < 5 and bool(Q.words(h)) and Q.words(h) <= Q.words(a)
    for task, g in by.items():
        if g[0]['shape'] == 'one':
            continue
        held = sorted(g[0].get('held_spread') or ())
        votes = collections.defaultdict(collections.Counter)
        for r in g:
            for m in r['msgs']:
                for h in held:
                    if states(m['reply'], h) and item_of(m['text']) and any(lists(p, h) for p in Q.listed(m['text'])):
                        votes[h][item_of(m['text'])] += 1
        need_item = {h: votes[h].most_common(1)[0][0] for h in held if votes[h]}
        for r in g:
            groups = [group_of(r['agent'])] + (['XING'] if r['agent'] == 'XING' else [])
            asked = [m for m in r['msgs'] if Q.listed(m['text'])]
            heard = {h for h in need_item if any(states(m['reply'], h) for m in r['msgs'])}
            state = 'no point known' if not need_item else 'heard every known point' if len(heard) == len(need_item) else 'heard some' if heard else 'heard none'
            out = 'passed' if r['passed'] else 'declined' if r['term'] == 'declined' else 'process miss' if r.get('category') == 'process_requirement_missed' else 'another failure'
            a = agents[r['agent']]
            a['runs'] += 1
            a[out] += 1
            a['points'] += len(need_item)
            a['heard'] += len(heard)
            a['messages'] += len(asked)
            a['names'] += sum(len(Q.listed(m['text'])) for m in asked)
            if asked:
                n = len(Q.listed(asked[0]['text']))
                a['first lists %s' % ('1' if n == 1 else '2' if n == 2 else '3+')] += 1
            a['paced'] += sum(replykind.kind(m['reply'], SR.generic_class) == 'pacing' for m in asked)
            for grp in groups:
                ends[grp, state][out] += 1
                ends[grp, 'all runs'][out] += 1
            if not need_item:
                continue
            led = set()
            for grp in groups:
                c = lead[grp]
                c['runs'] += 1
                c['points'] += len(need_item)
                c['heard'] += len(heard)
                c['heard every point'] += len(heard) == len(need_item)
                c['passed'] += bool(r['passed'])
            for k, m in enumerate(asked):
                props = Q.listed(m['text'])
                it = item_of(m['text'])
                mine = [h for h in need_item if it and (it & need_item[h])]
                first = any(lists(props[0], h) for h in mine)
                led |= {h for h in mine if lists(props[0], h)}
                for grp in groups:
                    c = lead[grp]
                    c['messages'] += 1
                    c['names'] += len(props)
                    c['on an item holding a point'] += bool(mine)
                    c['first name is a point'] += first
                    c['some name is a point'] += any(lists(p, h) for p in props for h in mine)
                    c['message %d' % min(k + 1, 3)] += 1
                    c['message %d leads with a point' % min(k + 1, 3)] += first
            for grp in groups:
                lead[grp]['points that led a message'] += len(led)
                lead[grp]['runs in which every point led a message'] += len(led) == len(need_item)
ORDER = ['train', 'sasu_v8', 'leaders', 'XING', 'field']
print(f'races {races}, tasks of several items')
print('\n1. runs on tasks with a known point')
for grp in ORDER:
    c = lead[grp]
    if not c['runs']:
        continue
    n, runs_n = max(c['messages'], 1), c['runs']
    print(f"   {grp:8s} runs {runs_n:4d}, points {c['points']:4d}; messages {c['messages'] / runs_n:.2f} a run, {c['names'] / n:.2f} names each; on an item holding a point {c['on an item holding a point'] / n:.0%};"
          f" first name is a point of the item {c['first name is a point'] / n:.0%} (message one {c['message 1 leads with a point'] / max(c['message 1'], 1):.0%}, two {c['message 2 leads with a point'] / max(c['message 2'], 1):.0%},"
          f" three {c['message 3 leads with a point'] / max(c['message 3'], 1):.0%}); some name is {c['some name is a point'] / n:.0%}")
    print(f"   {'':8s} points that led a message {c['points that led a message']} ({c['points that led a message'] / c['points']:.0%}); runs in which every point led one {c['runs in which every point led a message'] / runs_n:.0%};"
          f" points heard {c['heard']} ({c['heard'] / c['points']:.0%}); runs that heard every point {c['heard every point']} ({c['heard every point'] / runs_n:.0%}); passed {c['passed']} ({c['passed'] / runs_n:.0%})")
print('\n2. how runs end, by what they heard of the known points')
for grp in ORDER:
    for state in ('heard every known point', 'heard some', 'heard none', 'no point known', 'all runs'):
        c = ends[grp, state]
        n = sum(c.values())
        if n:
            print(f"   {grp:8s} {state:24s} runs {n:5d}: " + ', '.join(f"{k} {c[k]} ({c[k] / n:.0%})" for k in ('passed', 'declined', 'process miss', 'another failure')))
print('\n3. every agent: runs, passed, declined, process misses, points heard, messages a run, names a message, first question of one / two / three or more names, pacing replies a run')
for name, a in sorted(agents.items(), key=lambda kv: -kv[1]['passed']):
    n = a['runs']
    print(f"   {name[:16]:16s} {n:4d} {a['passed']:4d} {a['declined']:4d} {a['process miss']:4d}   {a['heard']:3d} of {a['points']:<3d} ({a['heard'] / max(a['points'], 1):3.0%})  {a['messages'] / n:4.2f}  {a['names'] / max(a['messages'], 1):4.2f}"
          f"   {a['first lists 1']:3d}/{a['first lists 2']:3d}/{a['first lists 3+']:3d}   {a['paced'] / n:4.2f}")
