"""What the race shopper does with a question, on one-item tasks and on tasks of several items.

For finding F4 of the v18 review (f4-root-cause.md). Reads the cached per-run records of the public race bodies
(runs<race>.pkl). A point is a known held-back property of the task (a name some reply revealed in two runs or
more), and on a task of several items it belongs to the item most often named by the questions whose reply
revealed it. A reply reveals a point when it is not a stock reply (a text met in five or more tasks of its race)
and holds the point's words. A world paces when a tenth or more of the replies to its lists are pacing replies.

  1. Replies by the task's shape and by what the question names: no point (of the item asked), or a point alone,
     first of a list, or behind other names.
  2. Tasks of several items by kind of world: the same, with lists of two and of three or more apart.
  3. A question of one name on a point: the same text revealed in one run and not followed in another (noise), and
     the same property asked for another item of the task.
  4. A question of one name on a point, by whether the item's own name holds "or" or a comma.
  5. Tasks of several items: a point of the item asked by its place in lists of exactly one, two and three names
     and of four or more, by kind of world: revealed, and refused for pace.
  6. Tasks of several items with a known point: one-name questions that name no point of the item asked. Does the
     kind of reply say that the item holds a point? And is the reply a property of the name (names asked alone
     three times or more)?

usage: python3 -I -B race_shopper_several.py CACHE_DIR[,CACHE_DIR] RACE [RACE ...]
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
ITEM = re.compile(r'\bfor (?:the|your|my|a|an|this|that)\s+(.+?)\s*\??\s*$', re.I)
squash = lambda s: ' '.join(str(s).lower().split())
KINDS = ['revealed it', 'revealed another point', 'pacing', 'did not follow', 'no preference', 'other']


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


def phrase(question):
    m = ITEM.search(str(question).strip())
    return m.group(1).lower() if m else ''


item_of = lambda q: frozenset(plain(phrase(q)))
t1, t2, orq, t5, t6 = (collections.defaultdict(collections.Counter) for _ in range(5))
alone = collections.defaultdict(collections.Counter)
texts = collections.defaultdict(collections.Counter)
by_point = collections.defaultdict(lambda: collections.defaultdict(collections.Counter))
worlds = {}
for race in races:
    path = next(f'{c}/runs{race}.pkl' for c in caches if os.path.exists(f'{c}/runs{race}.pkl'))
    runs = pickle.load(open(path, 'rb'))
    reply_tasks = collections.defaultdict(set)
    by = collections.defaultdict(list)
    wc = collections.defaultdict(collections.Counter)
    for r in runs:
        by[r['task']].append(r)
        for m in r['msgs']:
            reply_tasks[squash(m['reply'])].add(r['task'])
            if len(Q.listed(m['text'])) >= 2:
                wc[r['world']]['lists'] += 1
                wc[r['world']]['paced'] += replykind.kind(m['reply'], SR.generic_class) == 'pacing'
    for w, c in wc.items():
        worlds[w] = 'pacing' if c['paced'] >= 0.1 * max(c['lists'], 1) else 'no pacing'
    states = lambda a, h: len(reply_tasks[squash(a)]) < 5 and bool(Q.words(h)) and Q.words(h) <= Q.words(a)
    for task, g in by.items():
        several = g[0]['shape'] != 'one'
        held = sorted(g[0].get('held_spread') or ())
        votes = collections.defaultdict(collections.Counter)
        for r in g:
            for m in r['msgs']:
                for h in held:
                    if states(m['reply'], h) and any(lists(p, h) for p in Q.listed(m['text'])):
                        votes[h][item_of(m['text'])] += 1
        need_item = {h: votes[h].most_common(1)[0][0] for h in held if votes[h]}
        for r in g:
            for m in r['msgs']:
                props = Q.listed(m['text'])
                if not props:
                    continue
                it = item_of(m['text'])
                mine = [h for h in need_item if (not several) or (it and need_item[h] and (it & need_item[h]))]
                elsewhere = [h for h in need_item if several and h not in mine]
                places = [k for k, p in enumerate(props) if any(lists(p, h) for h in mine)]
                size = 'alone' if len(props) == 1 else 'a list of two' if len(props) == 2 else 'a list of three or more'
                if several:
                    width = str(len(props)) if len(props) <= 3 else '4 or more'
                    c5 = t5[worlds[r['world']], f'any question of {width}']
                    c5['n'] += 1
                    c5['paced'] += replykind.kind(m['reply'], SR.generic_class) == 'pacing'
                if places:
                    k = places[0]
                    h = next(h for h in mine if lists(props[k], h))
                    kind = 'revealed it' if states(m['reply'], h) else replykind.kind(m['reply'], SR.generic_class)
                    if several:
                        c5 = t5[worlds[r['world']], f"a point in place {min(k + 1, 4)}{' or later' if k >= 3 else ''} of {width}"]
                        c5['n'] += 1
                        c5['revealed'] += kind == 'revealed it'
                        c5['paced'] += kind == 'pacing'
                    what = 'a point, alone' if len(props) == 1 else 'a point, first of a list' if k == 0 else 'a point, behind other names'
                    detail = 'a point alone' if len(props) == 1 else f"a point {'first in' if k == 0 else 'behind others in'} {size}"
                    if len(props) == 1 and several:
                        texts[race, task, squash(m['text'])]['revealed' if kind == 'revealed it' else kind] += 1
                        key = 'the item\'s name holds "or" or a comma' if re.search(r',|\bor\b', phrase(m['text'])) else "the item's name is plain"
                        orq[key][kind] += 1
                else:
                    kind = 'revealed another point' if any(states(m['reply'], h) for h in held) else replykind.kind(m['reply'], SR.generic_class)
                    what = 'no point of it, one name' if len(props) == 1 else 'no point of it, several names'
                    detail = what
                    if several and need_item and len(props) == 1 and it and kind in ('did not follow', 'no preference'):
                        t6[kind]['questions'] += 1
                        t6[kind]['the item holds a point'] += bool(mine)
                        alone[race, task, tuple(sorted(it)), plain(props[0])][kind] += 1
                    if len(props) == 1 and several and any(lists(props[0], h) for h in elsewhere):
                        t1['several items', "another item's point, one name"][kind] += 1
                t1['several items' if several else 'one item', what][kind] += 1
                if several:
                    t2[worlds[r['world']], detail][kind] += 1


def show(table, keys):
    for key in keys:
        c = table[key]
        n = sum(c.values())
        if n:
            print(f"   {key[0]:13s} {key[1]:44s} {n:6d}  " + '  '.join(f'{k} {c[k] / n:4.0%}' for k in KINDS if c[k]))


print(f"races {races}; worlds that pace {sum(v == 'pacing' for v in worlds.values())} of {len(worlds)}")
print('\n1. replies by the shape of the task and what the question names (of the item it asks about)')
show(t1, sorted(t1))
print('\n2. tasks of several items, by kind of world')
show(t2, sorted(t2))
conf = {k: c for k, c in texts.items() if c['did not follow']}
print(f"\n3. questions of one name on a point of the item asked, tasks of several items: {sum(sum(c.values()) for c in texts.values())}; not followed {sum(c['did not follow'] for c in texts.values())},"
      f" of which on a text that another run had revealed {sum(c['did not follow'] for c in conf.values() if c['revealed'])}")
print('\n4. the same questions, by the item\'s own name')
show({('', k): v for k, v in orq.items()}, sorted(('', k) for k in orq))
print('\n5. tasks of several items: a point of the item asked, by its place and the size of the list')
for key in sorted(t5):
    c = t5[key]
    print(f"   {key[0]:9s} {key[1]:38s} {c['n']:5d}  " + (f"revealed {c['revealed'] / c['n']:4.0%}  " if 'point' in key[1] else ' ' * 15) + f"refused for pace {c['paced'] / c['n']:4.0%}")
print('\n6. tasks of several items with a known point: one-name questions that name no point of the item asked')
for kind in ('did not follow', 'no preference'):
    c = t6[kind]
    print(f"   reply {kind:15s} {c['questions']:5d} questions; the item asked holds a point in {c['the item holds a point'] / max(c['questions'], 1):.0%}")
often = [c for c in alone.values() if sum(c.values()) >= 3]
print(f"   names asked alone three times or more: {len(often)}; never followed {sum(1 for c in often if not c['no preference'])}, always \"no preference\" {sum(1 for c in often if not c['did not follow'])},"
      f" both {sum(1 for c in often if c['no preference'] and c['did not follow'])}")
