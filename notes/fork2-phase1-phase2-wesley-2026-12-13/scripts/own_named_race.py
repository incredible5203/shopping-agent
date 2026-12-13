"""Property names an agent asks about that no listing record it had read carries: races 49-52, public bodies.

For every run of the agents named: the keys of every record shown before each message (dict keys anywhere in a
tool result, the keys of text records 'key: value | key: value', and the keys of a text fact block
'key=value; key=value' inside one), and the properties each question lists.
The first listed property of a question is "listed" when its words are the words of a key read before that
message (plural endings and -our/-or spellings aside), "near" when its words are part of such a key's words or
hold them all, and "own" when no key read shares its words that way.

Also, for every task with known held-back properties (the cached run records' held_spread): whether each one is
named by a key that any run of that task was shown, by any agent.

Results are cached in CACHE_DIR/ownnamed{race}.pkl.

usage: python3 -I -B own_named_race.py CACHE_DIR AGENT [AGENT ...]
"""
import collections
import gzip
import json
import os
import pickle
import re
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, '/work/_tensor/oro/private/oro/forks/fork_2/analysis/tools')
import questions as Q  # noqa: E402
import racedata as R  # noqa: E402
import shopper_replies as SR  # noqa: E402

cache, agents = sys.argv[1], sys.argv[2:]
TEXT_KEY = re.compile(r'(?:^|\| )([A-Za-z][A-Za-z0-9_ \-]{1,40}): ')
TEXT_PAIR = re.compile(r'(?:(?<=: )|(?<=; ))([A-Za-z][A-Za-z0-9_ \-]{0,40})=')


def plain(text):
    text = re.sub(r'(?<=[a-z0-9])(?=[A-Z])', ' ', str(text))
    out = []
    for w in re.findall(r'[a-z0-9]+', text.lower()):
        w = re.sub(r'our$', 'or', w)
        out.append(w[:-1] if len(w) > 3 and w.endswith('s') and not w.endswith('ss') else w)
    return tuple(out)


def keys_in(node, out):
    if isinstance(node, dict):
        for k, v in node.items():
            out.add(plain(k))
            keys_in(v, out)
    elif isinstance(node, list):
        for v in node:
            keys_in(v, out)
    elif isinstance(node, str) and ': ' in node and len(node) < 20000:
        for m in TEXT_KEY.finditer(node):
            out.add(plain(m.group(1)))
        for m in TEXT_PAIR.finditer(node):
            out.add(plain(m.group(1)))


def klass(label, keys):
    mine = plain(label)
    if not mine:
        return 'own'
    if mine in keys:
        return 'listed'
    s = set(mine)
    if any(k and (s <= set(k) or set(k) <= s) for k in keys):
        return 'near'
    return 'own'


def read(race):
    raw = R.H + R.RACES[race]
    sel = json.load(open(raw + '/race-selection.json'))['agents']
    task_keys = collections.defaultdict(set)
    runs = []
    for a in sel:
        path = f"{raw}/race/{a['race_id']}/{a['agent_version_id']}/problems.json.gz"
        if not os.path.exists(path):
            continue
        for g in json.load(gzip.open(path))['body'].get('generated_results') or []:
            for it in g['items']['items']:
                e = it.get('episode_result_id')
                f = f"{raw}/feedback/{e[:2]}/{e}.json.gz" if e else ''
                if not (e and os.path.exists(f)):
                    continue
                b = json.load(gzip.open(f))['body']
                keys = set()
                msgs = []
                for st in b.get('interaction') or []:
                    if st.get('message'):
                        msgs.append((st.get('message'), st.get('shopper_message'), frozenset(keys)))
                    for c in st.get('calls') or []:
                        keys_in(c.get('observation'), keys)
                task_keys[b['task_id']] |= keys
                runs.append(dict(race=race, agent=a['agent_name'], validator=(it.get('validator_hotkey') or '')[:6], task=b['task_id'], world=b.get('family'),
                                 passed=bool(b.get('passed')), msgs=msgs, first_keys=msgs[0][2] if msgs else frozenset(keys)))
    return runs, dict(task_keys)


def load(race):
    path = os.path.join(cache, f'ownnamed{race}.pkl')
    if os.path.exists(path):
        return pickle.load(open(path, 'rb'))
    got = read(race)
    pickle.dump(got, open(path, 'wb'))
    return got


held_class = collections.Counter()
held_first = collections.defaultdict(collections.Counter)
by = collections.defaultdict(lambda: collections.defaultdict(collections.Counter))
labels = collections.defaultdict(lambda: collections.defaultdict(collections.Counter))
examples = collections.defaultdict(list)
run_first = collections.defaultdict(collections.Counter)
own_held = []
for race in R.RACES:
    runs, task_keys = load(race)
    meta = {(m['agent'], m['task'], m['validator']): m for m in pickle.load(open(f'{cache}/runs{race}.pkl', 'rb'))}
    held_of = {}
    for m in meta.values():
        if m.get('held_spread'):
            held_of[m['task']] = set(m['held_spread'])
    for task, held in held_of.items():
        for h in held:
            k = klass(h, task_keys.get(task, set()))
            held_class[k] += 1
            if k != 'listed':
                own_held.append((race, task, h, k))
    reply_tasks = collections.defaultdict(set)
    for r in runs:
        for q, a, _ in r['msgs']:
            reply_tasks[' '.join(str(a).lower().split())].add(r['task'])
    for r in runs:
        if r['agent'] not in agents:
            continue
        held = held_of.get(r['task'], set())
        for h in held:
            held_first[r['agent']][klass(h, r['first_keys'])] += 1
        for i, (q, a, keys) in enumerate(r['msgs']):
            props = Q.listed(q)
            if not props:
                by[r['agent']]['no property read']['questions'] += 1
                continue
            k = klass(props[0], keys)
            stock = len(reply_tasks[' '.join(str(a).lower().split())]) >= 5
            aw = Q.words(a)
            revealed = (not stock) and any(Q.words(h) and Q.words(h) <= aw for h in held)
            kind = Q.reply_kind(str(a), revealed, SR.generic_class)
            names_held = any(Q.words(h) and Q.words(h) <= Q.words(props[0]) for h in held)
            c = by[r['agent']][k]
            c['questions'] += 1
            c[kind] += 1
            c['alone'] += len(props) == 1
            c['names a held-back property'] += names_held
            c['first message of the run'] += i == 0
            if i == 0:
                run_first[r['agent']][(k, r['passed'])] += 1
            if k == 'own':
                labels[r['agent']][props[0]][kind] += 1
                if kind in ('revealed', 'other') and len(examples[r['agent']]) < 14:
                    examples[r['agent']].append((race, r['world'][:8], r['task'], kind, ' '.join(str(q).split())[:110], ' '.join(str(a).split())[:150], sorted(held)))

total = sum(held_class.values())
print(f'1. held-back properties of the tasks (one per task and property, races 49-52): {total}')
for k in ('listed', 'near', 'own'):
    print(f'   named by a key shown in some run of the task: {k:7s} {held_class[k]:4d} ({held_class[k] / max(total, 1):5.1%})')
for race, task, h, k in own_held[:30]:
    print(f'      race {race} {task} {h!r}: {k}')
KINDS = ['revealed', 'no preference', 'pacing', 'confused', 'other']
for agent in agents:
    hf = held_first[agent]
    n = sum(hf.values())
    print(f'\n2. {agent}: held-back properties of its runs against the keys it had read before its first message: ' + ', '.join(f'{k} {hf[k]} ({hf[k] / max(n, 1):.0%})' for k in ('listed', 'near', 'own')))
    allq = sum(c['questions'] for c in by[agent].values())
    print(f'   questions {allq}; by the class of the first listed property:')
    print('   class              questions   share   alone   first message   names a held-back property   ' + ''.join(f'{k:>15s}' for k in KINDS))
    for k in ('listed', 'near', 'own', 'no property read'):
        c = by[agent][k]
        if not c['questions']:
            continue
        print(f"   {k:17s} {c['questions']:8d}   {c['questions'] / max(allq, 1):5.1%}   {c['alone']:5d}   {c['first message of the run']:8d}   {c['names a held-back property']:14d}                "
              + ''.join(f"{c[x] / c['questions']:15.0%}" for x in KINDS))
    rf = run_first[agent]
    for k in ('listed', 'near', 'own'):
        n = rf[(k, True)] + rf[(k, False)]
        if n:
            print(f'   runs whose first question leads with a {k} property: {n}; passed {rf[(k, True)]} ({rf[(k, True)] / n:.0%})')
    top = sorted(labels[agent].items(), key=lambda kv: -sum(kv[1].values()))
    print(f'   own-named first properties: {sum(sum(c.values()) for _, c in top)} questions, {len(top)} distinct names; the most frequent:')
    for name, c in top[:25]:
        print(f"      {sum(c.values()):4d}x  {name!r:34s} " + ', '.join(f'{x} {c[x]}' for x in KINDS if c[x]))
    for row in examples[agent]:
        print('      example:', row)
