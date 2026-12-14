"""Held-back properties on race tasks of several items: where each one goes, by agent group.

For finding F4 of the v18 review (f4-root-cause.md). Reads the cached per-run records of the public race bodies
(runs<race>.pkl, made by build_runs.py of the v17 review or by build_race_runs.py here): every message a run sent
with its reply, the task's known held-back names (a name some reply of the task revealed, so a property the whole
field failed to hear is not known), the world's message budget and the task's number of items.

A held-back name is kept when some reply states it on its own (as in reask_heard.py). Its item is the item most
often named by the questions whose reply revealed it ("... would you like for the ITEM?"). A reply reveals a
property when it holds the property's words and is not a stock reply (a reply text met in five or more tasks).

Every kept property of every run is placed at the first stage it did not pass:
   item not asked    no message of the run names the property's item;
   not listed        messages name the item and none lists the property (by its own words, or with words added);
   not answered      every message that lists it got a pacing reply or a reply that the shopper did not follow;
   not revealed      a message that lists it was answered, and no reply of the run revealed it;
   heard             a reply revealed it.

Parts: 1 tasks by items, known properties and budget; 2 the stages by group and number of items; 3 runs: messages,
items reached, all heard, passed; 4 the first message and what follows a pacing reply; 5 pacing replies to a
question of one property, by whether the item's own name holds "or" or a comma; 6 several items in one message;
7 the kind of the first reply, and what the second question does after each kind.

usage: python3 -I -B race_item_hearing.py CACHE_DIR RACE [RACE ...]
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

cache, races = sys.argv[1], [int(a) for a in sys.argv[2:] if a.isdigit()]
LEADERS = {'emerald', 'Pinnacle', 'XING', 'MINATO', 'Star', 'Cooooool', 'sk8', 'Curlew2', 'kittiwake2'}
GROUPS = ['train', 'sasu_v8', 'leaders', 'field']
STAGES = ['item not asked', 'not listed', 'not answered', 'not revealed', 'heard']
ITEM = re.compile(r'\bfor (?:the|your|my|a|an|this|that)\s+(.+?)\s*\??\s*$', re.I)
group_of = lambda a: 'train' if a == 'train' else 'sasu_v8' if a == 'sasu_v8' else 'leaders' if a in LEADERS else 'field'
size_of = lambda n: '2 items' if n == 2 else '3 items' if n == 3 else '4 or more'
squash = lambda s: ' '.join(str(s).lower().split())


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


def item_phrase(question):
    m = ITEM.search(str(question).strip())
    return m.group(1) if m else ''


def item_of(question):
    return frozenset(plain(item_phrase(question)))


tasks1, stage, runs3, first4, orq, mixed, after7 = (collections.defaultdict(collections.Counter) for _ in range(7))
for race in races:
    runs = pickle.load(open(f'{cache}/runs{race}.pkl', 'rb'))
    reply_tasks = collections.defaultdict(set)
    by = collections.defaultdict(list)
    for r in runs:
        by[r['task']].append(r)
        for m in r['msgs']:
            reply_tasks[squash(m['reply'])].add(r['task'])
    stock = lambda a: len(reply_tasks[squash(a)]) >= 5
    states = lambda a, h: (not stock(a)) and bool(Q.words(h)) and Q.words(h) <= Q.words(a)
    pacing_world = collections.Counter()
    for r in runs:
        for m in r['msgs']:
            kind = replykind.kind(m['reply'], SR.generic_class)
            pacing_world[r['world'], 'messages'] += 1
            pacing_world[r['world'], 'paced'] += kind == 'pacing'
    paces = {w for (w, k) in pacing_world if k == 'paced' and pacing_world[w, 'paced'] >= 0.05 * pacing_world[w, 'messages']}
    for task, g in by.items():
        if g[0]['shape'] != 'several':
            continue
        names = sorted(g[0].get('held_spread') or ())
        stated_in = collections.defaultdict(set)
        votes = collections.defaultdict(collections.Counter)
        for r in g:
            for m in r['msgs']:
                for h in names:
                    if states(m['reply'], h):
                        stated_in[h].add(squash(m['reply']))
                        if item_of(m['text']) and any(lists(p, h) for p in Q.listed(m['text'])):
                            votes[h][item_of(m['text'])] += 1
        kept = [h for h in names if not [o for o in names if o != h and stated_in[h] <= stated_in[o]
                                         and (stated_in[h] < stated_in[o] or len(Q.words(o)) > len(Q.words(h)) or (len(Q.words(o)) == len(Q.words(h)) and o < h))]]
        need_item = {h: (votes[h].most_common(1)[0][0] if votes[h] else frozenset()) for h in kept}
        size, budget = size_of(g[0]['items']), g[0]['budget']
        t = tasks1[size]
        t['tasks'] += 1
        t['with a known held-back property'] += bool(kept)
        t['known properties'] += len(kept)
        t['more known properties than messages'] += len(kept) > budget
        t['more items than messages'] += g[0]['items'] > budget
        t['items holding one'] += len({need_item[h] for h in kept if need_item[h]})
        t['budget %d' % budget] += 1
        for r in g:
            group = group_of(r['agent'])
            sent = [(m['text'], m['reply'], Q.listed(m['text']), item_of(m['text']), replykind.kind(m['reply'], SR.generic_class)) for m in r['msgs']]
            asked = [s for s in sent if s[2]]
            # part 4 and 5 and 6 count every run on a task of several items
            f = first4[group]
            if len(asked) >= 2:
                held_all = sorted(g[0].get('held_spread') or ())
                first_kind = 'revealed a point' if any(states(asked[0][1], h) for h in held_all) else asked[0][4]
                a7 = after7[group, first_kind]
                a7['runs'] += 1
                a7['same item'] += bool(asked[0][3] & asked[1][3])
                a7['same first name'] += bool(asked[0][3] & asked[1][3]) and plain(asked[0][2][0]) == plain(asked[1][2][0])
                a7['one name'] += len(asked[1][2]) == 1
            if asked:
                text, reply, props, item, kind = asked[0]
                f['runs with a question'] += 1
                f['first lists %s' % ('1' if len(props) == 1 else '2' if len(props) == 2 else '3+')] += 1
                f['first reply pacing'] += kind == 'pacing'
                if kind == 'pacing' and len(asked) > 1:
                    f['after a pacing first reply: runs with a second question'] += 1
                    f['   the second names the same item'] += bool(item & asked[1][3]) or (not item and not asked[1][3])
                    f['   the second lists one property'] += len(asked[1][2]) == 1
                f['messages'] += len(asked)
                f['budget'] += budget
                f['items'] += min(g[0]['items'], 6)
                clusters = []
                for s in asked:
                    if s[3] and not any(s[3] & c for c in clusters):
                        clusters.append(s[3])
                f['items named'] += len(clusters)
            for text, reply, props, item, kind in asked:
                if r['world'] in paces and len(props) == 1:
                    phrase = item_phrase(text)
                    key = 'item name holds "or" or a comma' if re.search(r',|\bor\b', phrase) else 'item name plain'
                    orq[key]['questions of one property in pacing worlds'] += 1
                    orq[key]['paced'] += kind == 'pacing'
                several = len(re.findall(r'\bfor (?:the|your|my) ', text, re.I)) >= 2
                if several:
                    mixed[group]['messages naming two items or more'] += 1
                    mixed[group]['   revealed a held-back property'] += any(states(reply, h) for h in kept)
                    mixed[group]['   paced'] += kind == 'pacing'
            if not kept:
                continue
            heard_now = {h for h in kept if any(states(s[1], h) for s in sent)}
            c3 = runs3[group, size]
            c3['runs'] += 1
            c3['properties'] += len(kept)
            c3['heard'] += len(heard_now)
            c3['heard all'] += len(heard_now) == len(kept)
            c3['passed'] += bool(r['passed'])
            c3['passed, heard all'] += bool(r['passed']) and len(heard_now) == len(kept)
            c3['messages'] += len(asked)
            c3['budget'] += budget
            holders = {need_item[h] for h in kept if need_item[h]}
            c3['items holding one'] += len(holders)
            c3['of them named'] += sum(any(s[3] & it for s in asked) for it in holders)
            for h in kept:
                it = need_item[h]
                on_item = [s for s in asked if (not it) or (not s[3]) or (s[3] & it)]
                named = [s for s in on_item if any(lists(p, h) for p in s[2])]
                if h in heard_now:
                    where = 'heard'
                elif not on_item:
                    where = 'item not asked'
                elif not named:
                    where = 'not listed'
                elif all(s[4] in ('pacing', 'did not follow') for s in named):
                    where = 'not answered'
                else:
                    where = 'not revealed'
                stage[group, size][where] += 1
                stage[group, 'all sizes'][where] += 1
                if where == 'heard' and named:
                    first = next(s for s in sent if states(s[1], h))
                    c3['heard: the question listed it alone'] += len(first[2]) == 1
                    c3['heard: first of a list'] += len(first[2]) > 1 and lists(first[2][0], h)
SIZES = ['2 items', '3 items', '4 or more']
print(f'races {races}')
print('\n1. tasks of several items')
for size in SIZES:
    t = tasks1[size]
    print(f"   {size}: {t['tasks']} tasks; with a known held-back property {t['with a known held-back property']} ({t['known properties']} properties on {t['items holding one']} items);"
          f" more known properties than messages {t['more known properties than messages']}; more items than messages {t['more items than messages']};"
          f" budgets {dict(sorted((k, v) for k, v in t.items() if k.startswith('budget')))}")
print('\n2. known held-back properties by the first stage they did not pass')
print(f"   {'group':8s} {'tasks of':10s} {'properties':>10s}  " + '  '.join(f'{s:>15s}' for s in STAGES))
for group in GROUPS:
    for size in SIZES + ['all sizes']:
        c = stage[group, size]
        total = sum(c.values())
        if total:
            print(f"   {group:8s} {size:10s} {total:10d}  " + '  '.join(f'{c[s]:8d} ({c[s] / total:4.0%})' for s in STAGES))
print('\n3. runs on tasks with a known held-back property')
for group in GROUPS:
    for size in SIZES:
        c = runs3[group, size]
        if c['runs']:
            print(f"   {group:8s} {size:10s} runs {c['runs']:4d}; messages {c['messages'] / c['runs']:.2f} of a budget of {c['budget'] / c['runs']:.2f}; items holding a property named {c['of them named']} of {c['items holding one']}"
                  f" ({c['of them named'] / max(c['items holding one'], 1):.0%}); heard {c['heard']} of {c['properties']} ({c['heard'] / c['properties']:.0%}); heard all {c['heard all']} ({c['heard all'] / c['runs']:.0%});"
                  f" passed {c['passed']} ({c['passed, heard all']} of them heard all); heard by a question that listed it alone {c['heard: the question listed it alone']}, first of a list {c['heard: first of a list']}")
print('\n4. every run on a task of several items: the first question, and what follows a pacing reply to it')
for group in GROUPS:
    f = first4[group]
    n = max(f['runs with a question'], 1)
    print(f"   {group:8s} runs with a question {f['runs with a question']}; messages {f['messages'] / n:.2f} of {f['budget'] / n:.2f}; items named {f['items named'] / n:.2f} of {f['items'] / n:.2f};"
          f" the first lists one property {f['first lists 1'] / n:.0%}, two {f['first lists 2'] / n:.0%}, three or more {f['first lists 3+'] / n:.0%}; first reply pacing {f['first reply pacing'] / n:.0%};"
          f" after it, the second names the same item {f['   the second names the same item']} of {f['after a pacing first reply: runs with a second question']}, and lists one property {f['   the second lists one property']}")
print('\n5. questions of one property in pacing worlds (worlds where 5% or more of the replies pace), all agents')
for key, c in sorted(orq.items()):
    n = c['questions of one property in pacing worlds']
    print(f"   {key}: {n} questions, paced {c['paced']} ({c['paced'] / max(n, 1):.0%})")
print('\n6. messages that name two items or more ("for the ... for the ...")')
for group in GROUPS:
    c = mixed[group]
    n = c['messages naming two items or more']
    print(f"   {group:8s} {n} messages; revealed a held-back property {c['   revealed a held-back property']}; paced {c['   paced']}")
print('\n7. the first reply, and the second question after it (runs with two questions or more)')
for group in GROUPS:
    for kind in ('did not follow', 'pacing', 'revealed a point', 'no preference', 'other'):
        a7 = after7[group, kind]
        if a7['runs']:
            print(f"   {group:8s} first reply {kind:16s} runs {a7['runs']:4d}; the second question is on the same item {a7['same item'] / a7['runs']:4.0%}, leads with the same name {a7['same first name'] / a7['runs']:4.0%},"
                  f" lists one name {a7['one name'] / a7['runs']:4.0%}")
