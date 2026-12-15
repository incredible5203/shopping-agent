"""Change B of fork_3 v4 (`_shuns_ok`) with the exclusions the request reading actually wrote, on the replica
catalogue's own values.

The wordings are the requirements listed in Part 1 of absence_musts.out (every logged request reading under the local
run roots that `_shuns_ok` reads as an exclusion). For each wording, every listing of the catalogue with a field named
for the property is tested as v3 and v4 test it (`Cairn.states_needs`: a plain word match, or in v4 the exclusion
test), and its fields are judged by a lenient reading of "the listing has the excluded thing": the excluded value's
content words (articles and the property's own name left out, a plural taken as its singular) all appear among the
words of one field, read the same way. `_shuns_ok` itself takes the excluded words as written, so an article, the
property's name repeated, or a plural against a singular ("no laces" against "lace-up") make it miss the thing.

A v4 accept of a listing that has the excluded thing is a false accept; a v4 accept of one that has not is a gain
over v3, which accepted none of these.

usage: python3 -I -B exclusion_wordings.py AGENT_V4 AGENT_V3 ABSENCE_MUSTS_OUT
"""
import collections
import importlib.util
import re
import sys
from pathlib import Path

ROOT = Path('/work/_tensor/oro/private/oro')
agent_v4, agent_v3, part1 = sys.argv[1], sys.argv[2], sys.argv[3]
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


m4, m3 = load(agent_v4), load(agent_v3)
EXCL = re.compile(r'\s*(?:not|no|without|anything but|anything except|other than|except|excluding)\s+(.+?)\s*', re.I)
STOP = {'a', 'an', 'the', 'any'}


def single(word):
    if re.search(r'(?:ch|sh|ss|x|z)es$', word):
        return word[:-2]
    return word[:-1] if len(word) > 3 and word.endswith('s') and not word.endswith('ss') else word


def lenient(text):
    return {single(w) for w in re.sub(r'[,/;|()\[\]"{}:]', ' ', m4._words(text)).split()}


wordings = collections.Counter()
for line in open(part1):
    hit = re.match(r'\s{6}(t-[^:]+): "(.+)"', line)
    if hit:
        wordings[hit.group(2)] += 1


def fill_test(m, block, need):
    prop, _, value = need.partition(':')
    split = lambda text: set(re.sub('[,/;|]', ' ', m._words(text)).split())
    words = split(value)
    plain = bool(words) and any(m._names(m._spelled(prop), m._spelled(k)) and words <= split(str(v)) for k, v in block.items())
    return plain or bool(m._shuns_ok(block, need) if hasattr(m, '_shuns_ok') else False)


STORE = RW.Store.get()
blocks = {pid: m4._fact_block((rec or {}).get('detail') or {}) or {} for pid, rec in STORE.catalogue.items()}
print(f'replica catalogue: {len(blocks)} listings; exclusion wordings from the request readings: {len(wordings)}')
grand = collections.Counter()
for need, n_tasks in wordings.most_common():
    prop, _, value = need.partition(':')
    hit = EXCL.fullmatch(value)
    content = {single(w) for w in m4._words(hit.group(1)).split()} - STOP - {single(w) for w in m4._words(prop).split()}
    tally = collections.Counter()
    false_vals = collections.Counter()
    for pid, block in blocks.items():
        fields = [str(v) for k, v in block.items() if m4._names(m4._spelled(prop), m4._spelled(k)) and v not in (None, '', [], {}) and not isinstance(v, bool)]
        if not fields:
            continue
        has = bool(content) and any(content <= lenient(v) for v in fields)
        f3, f4 = fill_test(m3, block, need), fill_test(m4, block, need)
        tally[(has, f3, f4)] += 1
        if has and f4:
            false_vals['; '.join(fields)[:50]] += 1
    count = lambda has, pos=None: sum(n for key, n in tally.items() if key[0] == has and (pos is None or key[pos]))
    print(f'\n"{need}" ({n_tasks} task(s)); excluded content words read leniently: {sorted(content)}')
    print(f'   listings with a field named for "{prop.strip()}": {sum(tally.values())}')
    print(f'   has the excluded thing: {count(True):4d};  accepted v3 {count(True, 1)}, v4 {count(True, 2)}  (v4 false accepts)')
    print(f'   has it not:             {count(False):4d};  accepted v3 {count(False, 1)}, v4 {count(False, 2)}')
    for val, n in false_vals.most_common(6):
        print(f'      false accept ({n}): "{val}"')
    grand['has'] += count(True)
    grand['has_v4'] += count(True, 2)
    grand['has_v3'] += count(True, 1)
    grand['not'] += count(False)
    grand['not_v4'] += count(False, 2)
    grand['not_v3'] += count(False, 1)
print(f"\nall wordings: has the excluded thing {grand['has']} (accepted v3 {grand['has_v3']}, v4 {grand['has_v4']});"
      f" has it not {grand['not']} (accepted v3 {grand['not_v3']}, v4 {grand['not_v4']})")
