"""A candidate repair of fork_3 v4's exclusion test (`_shuns_ok`), checked offline on the same data as the review's
other B checks. The candidate is defined here and run beside the frozen function; the fork's file is not changed.

The candidate keeps `_shuns_ok`'s gate (it answers None wherever `_shuns_ok` does: no exclusion form, a limit word, a
broken limit) and changes one thing: the excluded phrase is reduced to its content words before the field test.
Articles and the property's own name are dropped, and words on both sides are put through the fork's own singular
rule (`_spelled`). With no content word left (an absence, "hood: no hood") it answers None, so the requirement stays
unmet by code, as in v3.

Checks:
1. the exclusion wordings the request readings wrote (Part 1 of absence_musts.out), on every catalogue listing with a
   field named for the property, judged as in exclusion_wordings.py: accepts with and without the excluded thing;
2. the catalogue's own absence wordings (Part 2 of absence_musts.py): accepts where the field states something other
   than the absence;
3. the qualifying tasks with "Cross off anything with ...": fills of labelled single-listing orders, as in
   exclusion_on_labels.py.

usage: python3 -I -B shuns_fix_check.py AGENT_V4 ABSENCE_MUSTS_OUT CALL_LOG_ROOT
"""
import collections
import glob
import importlib.util
import json
import re
import sys
from pathlib import Path

ROOT = Path('/work/_tensor/oro/private/oro')
agent_v4, part1, logs = sys.argv[1], sys.argv[2], sys.argv[3]
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / 'tests'))
import r20_replica_world as RW  # noqa: E402


def load(path):
    sys.argv = [sys.argv[0], path]
    spec = importlib.util.spec_from_file_location('g3_' + Path(path).stem, ROOT / 'forks/fork_3/analysis/v3-build/guard_fixtures_v3.py')
    g3 = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(g3)
    g3.AGENT = Path(path)
    module, _ = g3.load()
    return module


m = load(agent_v4)
EXCL = re.compile(r'\s*(?:not|no|without|anything but|anything except|other than|except|excluding)\s+(.+?)\s*', re.I)
ARTICLES = {'a', 'an', 'the', 'any'}


def content(text):
    return set(m._spelled(re.sub(r'[,/;|()\[\]"{}]', ' ', m._words(text))))


def shuns_fix(block, need):
    """The candidate: `_shuns_ok` on content words."""
    if m._shuns_ok(block, need) is None:
        return None
    prop, _, value = str(need).partition(':')
    banned = content(EXCL.fullmatch(value).group(1)) - ARTICLES - content(prop)
    if not banned:
        return None
    named = [str(v) for k, v in block.items() if m._names(m._spelled(prop), m._spelled(k)) and v not in (None, '', [], {}) and not isinstance(v, bool)]
    return bool(named) and not any(banned <= content(v) for v in named)


def fill(block, need, shuns):
    """`Cairn.states_needs`'s test of one requirement, with the given exclusion test."""
    prop, _, value = need.partition(':')
    split = lambda text: set(re.sub('[,/;|]', ' ', m._words(text)).split())
    words = split(value)
    plain = bool(words) and any(m._names(m._spelled(prop), m._spelled(k)) and words <= split(str(v)) for k, v in block.items())
    return plain or bool(shuns(block, need))


def single(word):
    if re.search(r'(?:ch|sh|ss|x|z)es$', word):
        return word[:-2]
    return word[:-1] if len(word) > 3 and word.endswith('s') and not word.endswith('ss') else word


def lenient(text):
    return {single(w) for w in re.sub(r'[,/;|()\[\]"{}:]', ' ', m._words(text)).split()}


STORE = RW.Store.get()
blocks = {pid: m._fact_block((rec or {}).get('detail') or {}) or {} for pid, rec in STORE.catalogue.items()}
fields_of = lambda block, prop: [str(v) for k, v in block.items() if m._names(m._spelled(prop), m._spelled(k)) and v not in (None, '', [], {}) and not isinstance(v, bool)]

print('1. exclusion wordings of the request readings, on the catalogue (accepts: with the excluded thing / without it)')
wordings = []
for line in open(part1):
    hit = re.match(r'\s{6}(t-[^:]+): "(.+)"', line)
    if hit and hit.group(2) not in wordings:
        wordings.append(hit.group(2))
grand = collections.Counter()
for need in wordings:
    prop, _, value = need.partition(':')
    judge = {single(w) for w in m._words(EXCL.fullmatch(value).group(1)).split()} - ARTICLES - {single(w) for w in m._words(prop).split()}
    c = collections.Counter()
    for block in blocks.values():
        fields = fields_of(block, prop)
        if not fields:
            continue
        has = any(judge <= lenient(v) for v in fields)
        c[('has' if has else 'not', 'n')] += 1
        c[('has' if has else 'not', 'v4')] += fill(block, need, m._shuns_ok)
        c[('has' if has else 'not', 'fix')] += fill(block, need, shuns_fix)
    for k, n in c.items():
        grand[k] += n
    print(f'   "{need}": with {c[("has", "n")]:3d} accepted v4 {c[("has", "v4")]:3d} candidate {c[("has", "fix")]:3d};'
          f'  without {c[("not", "n")]:4d} accepted v4 {c[("not", "v4")]:4d} candidate {c[("not", "fix")]:4d}')
print(f'   all: with {grand[("has", "n")]} accepted v4 {grand[("has", "v4")]} candidate {grand[("has", "fix")]};'
      f' without {grand[("not", "n")]} accepted v4 {grand[("not", "v4")]} candidate {grand[("not", "fix")]}')

print('\n2. the catalogue\'s own absence wordings (accepts where the field states something other than the absence)')
ABSENT = re.compile(r'\s*(?:no|not|without|none)\b', re.I)
wordings2 = collections.defaultdict(collections.Counter)
for block in blocks.values():
    for k, v in block.items():
        hit = isinstance(v, str) and EXCL.fullmatch(v)
        if hit and m._spelled(k) & m._spelled(hit.group(1)):
            wordings2[m._words(k)][v.strip().lower()] += 1
for prop, words in sorted(wordings2.items()):
    need = f'{prop}: {words.most_common(1)[0][0]}'
    c = collections.Counter()
    for block in blocks.values():
        fields = fields_of(block, prop)
        if not fields or all(ABSENT.match(v) for v in fields):
            continue
        c['n'] += 1
        c['v4'] += fill(block, need, m._shuns_ok)
        c['fix'] += fill(block, need, shuns_fix)
    print(f'   "{need}": other fields {c["n"]:3d}; accepted v4 {c["v4"]:3d}, candidate {c["fix"]:3d}')

print('\n3. qualifying tasks with "Cross off anything with": labelled single-listing orders filled by code')


def text_of(message):
    c = message.get('content')
    if isinstance(c, list):
        c = ' '.join(str(p.get('text', '')) for p in c if isinstance(p, dict))
    return str(c or '')


tasks = {t for t, v in STORE.tasks.items() if 'Cross off anything with' in (v.get('goal_text') or '')}
musts = collections.defaultdict(collections.Counter)
for f in glob.glob(f'{logs}/[ABCD]-*-s0/calls.jsonl'):
    for line in open(f):
        r = json.loads(line)
        task = r['episode'].split(':', 1)[1]
        msgs = (r.get('request') or {}).get('messages') or []
        if task not in tasks or not msgs or not ' '.join(text_of(msgs[0])[:80].split()).startswith('You prepare a shopping task'):
            continue
        out = text_of(((r.get('response') or {}).get('choices') or [{}])[0].get('message') or {})
        try:
            got = json.loads(out[out.find('{'):out.rfind('}') + 1])
        except ValueError:
            continue
        for item in got.get('items') or []:
            musts[task][tuple(str(x) for x in item.get('musts') or [])] += 1
tally = collections.Counter()
for task in sorted(tasks):
    reqs = musts[task].most_common(1)[0][0] if musts[task] else ()
    for key, entry in ((STORE.tasks[task].get('labels') or {}).get('orders') or {}).items():
        lines = json.loads(key)
        if len(lines) != 1 or lines[0][1] != 1:
            continue
        block = m._fact_block((STORE.catalogue.get(lines[0][0]) or {}).get('detail') or {}) or {}
        ok = entry.get('category') == 'correct'
        tally[('correct' if ok else 'not correct', 'n')] += 1
        tally[('correct' if ok else 'not correct', 'v4')] += all(fill(block, n, m._shuns_ok) for n in reqs)
        tally[('correct' if ok else 'not correct', 'fix')] += all(fill(block, n, shuns_fix) for n in reqs)
for label in ('correct', 'not correct'):
    print(f'   label {label:11s}: {tally[(label, "n")]:2d} listings; filled v4 {tally[(label, "v4")]:2d}, candidate {tally[(label, "fix")]:2d}')
