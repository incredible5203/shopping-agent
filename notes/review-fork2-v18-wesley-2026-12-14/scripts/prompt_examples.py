"""Do the examples in an agent's prompts come from catalogues or requests the team has read?

For finding F6 of the v18 review (f6-root-cause.md). The agent file is read as text and parsed; nothing of it is
run. Every string constant of 300 characters or more is taken as a prompt. From each prompt the fragments in
double quotes are taken (2 to 60 characters), and the bare tokens that follow such a fragment after " for " (as in
'"lid colour" for lidColour'). Each is looked up, after folding case, separators and camel case:

   as a fact key of the qualifying replica's catalogue, of the practice pack's catalogue (key names only), and of
   the keys one run had read on each task of races 49 to 52 (the list prepared for spelt_race.py);
   and, for fragments of three words or more, as a passage of a request text of the replica's or the practice
   pack's tasks (decision D44 allows those texts to be read).

A fragment that is one everyday word (colour, size, type ...) matches many keys and says nothing; such matches are
counted and not listed. Matches are listed with the prompts that hold them, and with whether the same fragment is
in the other agent files given (so that what a source's author wrote can be told from what was added).

A second part looks outside the quotes: every run of two to four words of a prompt that equals a catalogue key of
two words or more.

usage: python3 -I -B prompt_examples.py AGENT.py [OTHER_AGENT.py ...]
"""
import ast
import collections
import gzip
import json
import re
import sys
import tarfile

sys.dont_write_bytecode = True
REPLICA = '/work/_tensor/oro/private/oro/notes/qualifying-replica/data/catalogue.jsonl.gz'
PRACTICE = '/work/_tensor/oro/practice-runner/oro-6b1342b/data/local-test/env-pack.tar.gz'
RACE_KEYS = '/work/_tensor/oro/local-runs/wesley-2026-12-13/s1/tasks.json'
sys.path.insert(0, '/work/_tensor/oro/private/oro/tests')


def fold(text):
    text = re.sub(r'(?<=[a-z0-9])(?=[A-Z])', ' ', str(text))
    return ' '.join(re.findall(r'[a-z0-9]+', text.lower()))


def prompts_of(path):
    out = {}
    tree = ast.parse(open(path).read())
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            try:
                value = ast.literal_eval(node.value)
            except Exception:
                continue
            if isinstance(value, str) and len(value) >= 300:
                out[node.targets[0].id] = value
    return out


def fragments(text):
    found = set(re.findall(r'"([^"\n]{2,60})"', text))
    found |= {m.group(1) for m in re.finditer(r'"[^"\n]{2,60}" for ([A-Za-z][A-Za-z0-9_]{2,40})', text)}
    return {f for f in found if fold(f)}


replica_keys, practice_keys, race_keys = collections.Counter(), collections.Counter(), collections.Counter()
with gzip.open(REPLICA, 'rt') as f:
    for line in f:
        entry = json.loads(line)
        for part in ('detail', 'row_from_detail', 'row'):
            for key in ((entry.get(part) or {}).get('facts') or {}):
                replica_keys[fold(key)] += 1
pack = tarfile.open(PRACTICE)
for line in pack.extractfile('world/catalog.jsonl'):
    for key in (json.loads(line).get('facts') or {}):
        practice_keys[fold(key)] += 1
for row in json.load(open(RACE_KEYS)):
    for key in {fold(k) for k in row['keys']}:
        race_keys[key] += 1
requests = {}
for name in pack.getnames():
    if name.startswith('tasks/') and name.endswith('.json'):
        requests['practice ' + name[6:-5]] = fold(json.load(pack.extractfile(name)).get('request_text') or '')
import r20_replica_world as RW  # noqa: E402
for task_id, task in RW.Store.get().tasks.items():
    requests['replica ' + task_id] = fold(task.get('goal_text') or '')


def part_of_key(folded, keys):
    words = folded.split()
    return sum(n for key, n in keys.items() if len(words) == 1 and words[0] in key.split() and key != folded)


agents = {path: prompts_of(path) for path in sys.argv[1:]}
main = sys.argv[1]
print(f"{main.rsplit('/', 1)[-1]}: {len(agents[main])} prompts; catalogues read: replica {len(replica_keys)} keys, practice pack {len(practice_keys)} keys, races 49 to 52 {len(race_keys)} keys on 360 tasks;"
      f" request texts {len(requests)}")
EVERYDAY = set('color colour size type style material pattern brand model fit length width height weight shape finish gender capacity price name title category condition quantity pack flavor flavour'.split())
rows, everyday, total = [], 0, 0
for name, text in agents[main].items():
    for frag in sorted(fragments(text)):
        total += 1
        folded = fold(frag)
        hits = []
        for label, keys in (('replica', replica_keys), ('practice pack', practice_keys), ('races 49 to 52', race_keys)):
            if keys.get(folded):
                hits.append(f'{label}: a key ({keys[folded]})')
            else:
                inside = part_of_key(folded, keys)
                if inside and folded not in EVERYDAY and len(folded) >= 8:
                    hits.append(f'{label}: a word of keys ({inside})')
        if len(folded.split()) >= 3:
            where = [k for k, v in requests.items() if folded in v]
            if where:
                hits.append('a passage of request texts: ' + ', '.join(where[:4]))
        if not hits:
            continue
        if folded in EVERYDAY or (len(folded.split()) == 1 and len(folded) < 8):
            everyday += 1
            continue
        elsewhere = [p.rsplit('/', 1)[-1] for p in sys.argv[2:] if any(frag in t for t in agents[p].values())]
        rows.append((name, frag, hits, elsewhere))
print(f'fragments looked up: {total}; matches that are one everyday word (not listed): {everyday}; other matches: {len(rows)}')
for name, frag, hits, elsewhere in rows:
    print(f"   {name:8s} {frag!r:38s} {'; '.join(hits)}" + (f"   [also in {', '.join(elsewhere)}]" if elsewhere else '   [in this file only]'))
multi = {key for keys in (replica_keys, practice_keys, race_keys) for key in keys if len(key.split()) >= 2}


def runs_of(text):
    words = fold(text).split()
    return {' '.join(words[i:i + n]) for n in (2, 3, 4) for i in range(len(words) - n + 1)}


others = [(p.rsplit('/', 1)[-1], set().union(*[runs_of(t) for t in agents[p].values()] or [set()])) for p in sys.argv[2:]]
found = collections.defaultdict(set)
for name, text in agents[main].items():
    for run in runs_of(text) & multi:
        found[run].add(name)
print(f'\nruns of words in the prompts that equal a catalogue key of two words or more: {len(found)}')
for run in sorted(found):
    where = [label for label, keys in (('replica', replica_keys), ('practice pack', practice_keys), ('races 49 to 52', race_keys)) if run in keys]
    elsewhere = [name for name, runs in others if run in runs]
    print(f"   {run!r:24s} in {sorted(found[run])}; a key of: {', '.join(where)}" + (f"   [also in {', '.join(elsewhere)}]" if elsewhere else '   [in this file only]'))
