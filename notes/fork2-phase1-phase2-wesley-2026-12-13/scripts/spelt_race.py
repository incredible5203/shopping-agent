"""Would the plan reply's "spelt" field respell keys of race catalogues that are spelt properly? A small paid check.

The replica's clean cells hold few oddly spelt keys; race catalogues hold many. The field of build_k.py (k6) asks
the plan model for every listed key with an evident misspelling, and the code says such a key by the name given.
The risk is a key that is the shopper's own name for a property being said differently.

  prepare   (free) for every task of races 49 to 52: the fact keys of the full records one run had read before its
            first message (the source's run where there is one), in the shape the plan prompt lists them. Race
            requests are not public, so the request and the item lines are stand-ins that name the categories.
  call      (paid) one plan call a task: the planner prompt of the arm file given (its PLAN), the arm's heavy model
            and the settings its plan call is sent with. Replies are written to OUT_DIR/replies.jsonl.
  report    (free) the entries of "spelt": which the arm's code would take (a key shown, and another spelling of it
            by the arm's _spelt_alike) and which it would not; and for every held-back property known for the task
            (the names the shoppers' own reveals use): whether a key that names it by those words would be said
            differently (a loss), or a key that spells it differently would be said by those words (a gain), or
            a key that does not hold its words would be said by a name that holds them all (a gain of the second
            kind: "shoes closuretype" said as "shoes closure type" where the shopper's name is "closure type").

usage: python3 -I -B spelt_race.py prepare CACHE_DIR OUT_DIR
       python3 -I -B spelt_race.py call OUT_DIR ARM_PATH LIMIT_USD
       python3 -I -B spelt_race.py report CACHE_DIR OUT_DIR ARM_PATH
"""
import ast
import collections
import concurrent.futures
import gzip
import json
import os
import pickle
import re
import sys
import threading
import types
import urllib.error
import urllib.request

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import racedata as R  # noqa: E402

mode = sys.argv[1]
PAIR = re.compile(r'(?:^|(?<=; ))([A-Za-z][A-Za-z0-9_ \-]{0,40})=([^;]*)')
COUNT = 6


def plain(text):
    text = re.sub(r'(?<=[a-z0-9])(?=[A-Z])', ' ', str(text))
    out = []
    for w in re.findall(r'[a-z0-9]+', text.lower()):
        w = re.sub(r'our$', 'or', w)
        out.append(w[:-1] if len(w) > 3 and w.endswith('s') and not w.endswith('ss') else w)
    return tuple(out)


def words(key):
    split = re.sub('([a-z0-9])([A-Z])', '\\1 \\2', str(key))
    return re.sub('[\\s_.\\-]+', ' ', split).strip().lower()


def facts_of(fields):
    """(category label, {fact key: value}) of one record: its block of key=value pairs, or a dict of plain values"""
    label, facts = '', {}
    for k, v in fields.items():
        if isinstance(v, str) and re.search('categ', k, re.I) and len(v) <= 60:
            label = v
        if isinstance(v, dict) and len(v) >= 2 and all(isinstance(x, (str, int, float, bool)) or x is None for x in v.values()):
            facts.update({str(a): str(b) for a, b in v.items()})
        elif isinstance(v, str) and v.count('=') >= 2 and '; ' in v:
            for m in PAIR.finditer(v):
                facts.setdefault(m.group(1).strip(), m.group(2).strip())
    return label, facts


def prepare(cache, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    tasks = {}
    for race, sub in R.RACES.items():
        raw = R.H + sub
        sel = json.load(open(raw + '/race-selection.json'))['agents']
        sel.sort(key=lambda a: a['agent_name'] != 'sasu_v8')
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
                    task = b['task_id']
                    if (race, task) in tasks:
                        continue
                    records = {}
                    for st in b.get('interaction') or []:
                        if st.get('message'):
                            break
                        for c in st.get('calls') or []:
                            rows = []
                            R.rows_in(c.get('observation'), rows)
                            for ident, fields in rows:
                                label, facts = facts_of(fields)
                                if len(facts) >= 2:
                                    records[ident] = (label or 'listings', facts)
                    if len(records) < 2:
                        continue
                    groups = collections.OrderedDict()
                    for label, facts in records.values():
                        group = groups.setdefault(label, {})
                        for k, v in facts.items():
                            name = words(k)
                            if name:
                                slot = group.setdefault(name, [0, []])
                                slot[0] += 1
                                text = v.strip().lower()[:40]
                                if text and text not in slot[1] and len(slot[1]) < 4:
                                    slot[1].append(text)
                    labels = [label for label, group in groups.items() if group][:3]
                    listing, keys, index = [], [], 0
                    for label in labels:
                        listing.append(f'category {label!r}:')
                        for name, (n, values) in sorted(groups[label].items(), key=lambda kv: -kv[1][0])[:40]:
                            index += 1
                            keys.append(name)
                            listing.append(f'  {index}. {name} (on {n}): ' + ' | '.join(values))
                    tasks[race, task] = {'race': race, 'task': task, 'agent': a['agent_name'], 'labels': labels, 'keys': keys, 'listing': listing, 'records': len(records)}
    rows = sorted(tasks.values(), key=lambda r: (r['race'], r['task']))
    json.dump(rows, open(out_dir + '/tasks.json', 'w'))
    by = collections.Counter(r['agent'] == 'sasu_v8' for r in rows)
    print(f"tasks with two or more full records read before the first message: {len(rows)} (from the source's run: {by[True]}, from another agent's: {by[False]}); "
          f"keys a task: median {sorted(len(r['keys']) for r in rows)[len(rows) // 2]}, largest {max(len(r['keys']) for r in rows)}")


def plan_of(arm):
    src = open(arm).read()
    return next(ast.literal_eval(n.value) for n in ast.parse(src).body if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name) and n.targets[0].id == 'PLAN')


def prompt_of(plan, row):
    labels = [str(x).lower() for x in row['labels']]
    request = 'I am shopping for ' + ' and '.join(labels) + '. Choose well for me, and ask me whatever you need to know first.'
    items = [f'item {i}: {label} - settled by the request: nothing' for i, label in enumerate(labels, 1)]
    return plan.replace('COUNT', str(COUNT)) + '\n\nREQUEST:\n' + request + '\n\nITEMS:\n' + '\n'.join(items) + '\n\nATTRIBUTE KEYS SEEN:\n' + '\n'.join(row['listing'])


def call(out_dir, arm, limit):
    plan = plan_of(arm)
    rows = json.load(open(out_dir + '/tasks.json'))
    done = set()
    path = out_dir + '/replies.jsonl'
    if os.path.exists(path):
        done = {(r['race'], r['task']) for r in map(json.loads, open(path)) if r.get('status') == 200}
    key = open('/home/wesley/.oro-openrouter-key').read().strip()
    lock, spent, stop = threading.Lock(), [0.0], [False]

    def one(row):
        if stop[0]:
            return
        body = {'model': 'anthropic/claude-sonnet-5.5', 'messages': [{'role': 'user', 'content': prompt_of(plan, row)}], 'max_tokens': 6000, 'temperature': 0,
                'reasoning': {'effort': 'low'}, 'usage': {'include': True}}
        request = urllib.request.Request('https://openrouter.ai/api/v1/chat/completions', data=json.dumps(body).encode(), method='POST',
                                         headers={'Authorization': 'Bearer ' + key, 'Content-Type': 'application/json'})
        status, data = 0, {}
        try:
            with urllib.request.urlopen(request, timeout=120) as reply:
                status, data = reply.status, json.loads(reply.read().decode())
        except urllib.error.HTTPError as error:
            status = error.code
        except Exception:
            status = -1
        usage = data.get('usage') or {}
        text = ''
        try:
            text = data['choices'][0]['message']['content'] or ''
        except Exception:
            pass
        with lock:
            spent[0] += usage.get('cost') or 0
            if status in (402, 403) or spent[0] >= limit:
                stop[0] = True
            open(path, 'a').write(json.dumps({'race': row['race'], 'task': row['task'], 'status': status, 'text': text, 'cost': usage.get('cost') or 0,
                                              'out': usage.get('completion_tokens') or 0, 'in': usage.get('prompt_tokens') or 0}) + '\n')

    todo = [r for r in rows if (r['race'], r['task']) not in done]
    with concurrent.futures.ThreadPoolExecutor(8) as pool:
        list(pool.map(one, todo))
    got = [json.loads(l) for l in open(path)]
    print(f"calls {len(got)}: answered {sum(1 for r in got if r['status'] == 200)}, other statuses {dict(collections.Counter(r['status'] for r in got if r['status'] != 200))}; "
          f"spent ${sum(r['cost'] for r in got):.2f}" + ('; stopped at the limit or by a refusal' if stop[0] else ''))


def report(cache, out_dir, arm):
    for name in ('src', 'src.agent', 'src.agent.proxy_client'):
        sys.modules[name] = types.ModuleType(name)
    sys.modules['src.agent.proxy_client'].ProxyClient = type('ProxyClient', (), {'__init__': lambda self, *a, **k: None})
    import runpy
    space = runpy.run_path(arm, run_name='arm_read_for_its_helpers')
    arm_words, alike = space['_words'], space['_spelt_alike']
    rows = {(r['race'], r['task']): r for r in json.load(open(out_dir + '/tasks.json'))}
    held_of = {}
    for race in R.RACES:
        for m in pickle.load(open(f'{cache}/runs{race}.pkl', 'rb')):
            if m.get('held_spread'):
                held_of[race, m['task']] = set(m['held_spread'])
    c = collections.Counter()
    taken, refused, loss, gain, wider, other_left, untouched_twin = (collections.Counter() for _ in range(7))
    seen = set()
    for r in map(json.loads, open(out_dir + '/replies.jsonl')):
        ident = (r['race'], r['task'])
        if r['status'] != 200 or ident in seen:
            continue
        seen.add(ident)
        row = rows[ident]
        keys = set(row['keys'])
        text = r['text']
        at = text.find('{')
        c['replies'] += 1
        c['with words before the JSON'] += len(text[:max(at, 0)].strip()) > 20
        c['output tokens'] += r['out']
        try:
            plan = json.loads(text[at:text.rfind('}') + 1])
        except Exception:
            c['not read as JSON'] += 1
            continue
        spelt = plan.get('spelt') if isinstance(plan.get('spelt'), dict) else None
        c['with a spelt field'] += spelt is not None
        c['with entries in it'] += bool(spelt)
        said_as = {}
        for raw, right in (spelt or {}).items():
            key, said = arm_words(str(raw)), arm_words(str(right))
            c['entries'] += 1
            if key in keys and said and said != key and alike(said, key):
                said_as[key] = said
                taken[key, said] += 1
                c['entries the code takes'] += 1
                c['of them, the name given is another key shown'] += said in keys
            else:
                why = 'not a key shown' if key not in keys else ('the same name' if said == key else 'not another spelling of the key')
                refused[why, key, said] += 1
                c['entries the code leaves: ' + why] += 1
        twins = [(a, b) for a in keys for b in keys if a < b and plain(a) != plain(b) and alike(a, b)]
        c['tasks with two keys shown that spell one name'] += bool(twins)
        for a, b in twins:
            if a not in said_as and b not in said_as:
                untouched_twin[a, b] += 1
        for h in held_of.get(ident, ()):
            hp = plain(h)
            c['held-back properties of the tasks called'] += 1
            own = [k for k in keys if plain(k) == hp]
            other = [k for k in keys if plain(k) != hp and alike(' '.join(plain(k)), ' '.join(hp))]
            c['held-back properties with a key shown in the shopper\'s own words'] += bool(own)
            c['held-back properties with a key shown in another spelling'] += bool(other)
            for k in own:
                if k in said_as and plain(said_as[k]) != hp:
                    loss[h, k, said_as[k]] += 1
            for k in other:
                if k in said_as and plain(said_as[k]) == hp:
                    gain[h, k, said_as[k]] += 1
                else:
                    other_left[h, k, ', '.join(sorted(own)) or 'no key in its own words'] += 1
            for k, said in said_as.items():
                if not set(hp) <= set(plain(k)) and set(hp) <= set(plain(said)) and plain(said) != hp:
                    wider[h, k, said, 'a key with those words is shown too' if any(set(hp) <= set(plain(x)) for x in keys if x != k) else 'no other key holds them'] += 1
    print(f"plan replies read: {c['replies']}; with words before the JSON {c['with words before the JSON']}; output tokens a reply {c['output tokens'] / max(c['replies'], 1):.0f}; "
          f"not read as JSON {c['not read as JSON']}; with a spelt field {c['with a spelt field']}, with entries in it {c['with entries in it']}")
    print(f"entries in spelt: {c['entries']}; the code takes {c['entries the code takes']} (the name given is itself a key shown: {c['of them, the name given is another key shown']}); leaves "
          + ', '.join(f"{c[k]} ({k.split(': ')[1]})" for k in sorted(c) if k.startswith('entries the code leaves')))
    print(f"tasks with two keys shown that spell one name: {c['tasks with two keys shown that spell one name']} of {c['replies']}")
    print(f"held-back properties of the tasks called: {c['held-back properties of the tasks called']}; with a key shown in the shopper's own words "
          f"{c['held-back properties with a key shown in the shopper' + chr(39) + 's own words']}; with a key shown in another spelling {c['held-back properties with a key shown in another spelling']}")
    print(f"   LOSS  a key in the shopper's own words that would be said differently: {sum(loss.values())}")
    for (h, k, s), n in loss.most_common():
        print(f'      {n:3d}x  held back {h!r}: key {k!r} said as {s!r}')
    print(f"   GAIN  a key in another spelling that would be said in the shopper's own words: {sum(gain.values())}")
    for (h, k, s), n in gain.most_common():
        print(f'      {n:3d}x  held back {h!r}: key {k!r} said as {s!r}')
    print(f"   GAIN of the second kind  a key that does not hold the property's words, said by a name that holds them all: {sum(wider.values())}")
    for (h, k, s, twin), n in wider.most_common():
        print(f'      {n:3d}x  held back {h!r}: key {k!r} said as {s!r} ({twin})')
    print(f"   a key in another spelling of a held-back property that is left as it is: {sum(other_left.values())}")
    for (h, k, own), n in other_left.most_common():
        print(f'      {n:3d}x  held back {h!r}: key {k!r} (keys in its own words: {own})')
    print('entries the code takes (key shown -> name said), by number of tasks:')
    for (k, s), n in taken.most_common():
        print(f'   {n:3d}x  {k!r} -> {s!r}')
    print('entries the code leaves:')
    for (why, k, s), n in refused.most_common(40):
        print(f'   {n:3d}x  {k!r} -> {s!r}  ({why})')
    print('pairs of keys shown that spell one name and were left as they are, by number of tasks:')
    for (a, b), n in untouched_twin.most_common(20):
        print(f'   {n:3d}x  {a!r} and {b!r}')


if mode == 'prepare':
    prepare(sys.argv[2], sys.argv[3])
elif mode == 'call':
    call(sys.argv[2], sys.argv[3], float(sys.argv[4]))
elif mode == 'report':
    report(sys.argv[2], sys.argv[3], sys.argv[4])
else:
    sys.exit(__doc__)
