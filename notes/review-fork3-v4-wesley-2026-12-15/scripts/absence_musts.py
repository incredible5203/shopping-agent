"""Change B of fork_3 v4 (`_shuns_ok`) on requirements that ask for an absence ("no hood", "without pockets"), where
the excluded words name the property itself, so a listing that has the thing may state it without repeating them.

Part 1, how the request reading words exclusions: every logged answer to the request-reading prompt ("You prepare a
shopping task") under the given run roots. Each requirement whose value `_shuns_ok` reads as an exclusion (it returns
True or False, not None, on an empty record) is listed once per task with the run folders it came from, and marked as
an absence when the excluded words share a word with the property's name.

Part 2, the code test on the replica catalogue: for each property the catalogue itself states as absent somewhere
("pocket: no pocket"), the requirement is worded as the catalogue's own absence value, and every listing with a field
named for the property is tested as v3 and v4 test it:
- fill test (`Cairn.states_needs`): a plain word match, or in v4 the exclusion test;
- rescue test (`_v16_fit`, the strict rescue and budget rows): such a requirement is never plain there (`V16_PLAIN_NOT`
  holds "no", "not", "non"), so v3 refuses it and v4 takes `_shuns_ok` alone.
A listing's field either states the absence (it starts with no / not / without / none) or states something else (a
presence, a count, a kind). An accept of the latter is a false accept: the listing has what the shopper excluded.

The fork's file is loaded the way its own fixtures load it (forks/fork_3/analysis/v3-build/guard_fixtures_v3.py,
`load`): a stub proxy client, no network and no model.

usage: python3 -I -B absence_musts.py AGENT_V4 AGENT_V3 RUN_ROOT...
"""
import collections
import importlib.util
import json
import re
import sys
from pathlib import Path

ROOT = Path('/work/_tensor/oro/private/oro')
agent_v4, agent_v3, roots = sys.argv[1], sys.argv[2], sys.argv[3:]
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
HEAD = 'You prepare a shopping task'
ABSENT = re.compile(r'\s*(?:no|not|without|none)\b', re.I)


def text_of(message):
    c = message.get('content')
    if isinstance(c, list):
        c = ' '.join(str(p.get('text', '')) for p in c if isinstance(p, dict))
    return str(c or '')


def is_absence(need):
    prop, _, value = need.partition(':')
    hit = re.fullmatch(r'\s*(?:not|no|without|anything but|anything except|other than|except|excluding)\s+(.+?)\s*', value, re.I)
    return bool(hit) and bool(m4._spelled(prop) & m4._spelled(hit.group(1)))


# Part 1
readings = 0
folders = collections.Counter()
seen = collections.defaultdict(set)
for root in roots:
    for f in sorted(Path(root).rglob('calls.jsonl')):
        folder = '/'.join(f.parts[-4:-2])
        for line in open(f, errors='replace'):
            if HEAD not in line:
                continue
            try:
                r = json.loads(line)
            except ValueError:
                continue
            msgs = (r.get('request') or {}).get('messages') or []
            if not msgs or not ' '.join(text_of(msgs[0])[:80].split()).startswith(HEAD):
                continue
            task = str(r.get('episode') or '').split(':', 1)[-1]
            content = text_of(((r.get('response') or {}).get('choices') or [{}])[0].get('message') or {})
            at, end = content.find('{'), content.rfind('}')
            try:
                got = json.loads(content[at:end + 1])
            except ValueError:
                continue
            readings += 1
            folders[folder] += 1
            for item in got.get('items') or [] if isinstance(got, dict) else []:
                for need in item.get('musts') or []:
                    need = str(need)
                    if m4._shuns_ok({}, need) is not None:
                        seen[(task, need)].add(folder)

tasks = {t for t, _ in seen}
print(f'Part 1. request readings parsed: {readings} in {len(folders)} run folders')
print(f'   requirements read as an exclusion: {len(seen)} (task, requirement) pairs on {len(tasks)} tasks')
absences = sorted(k for k in seen if is_absence(k[1]))
print(f'   of which absences (the excluded words share a word with the property name): {len(absences)}')
for task, need in absences:
    print(f'      {task}  "{need}"  in {len(seen[(task, need)])} folders, e.g. {sorted(seen[(task, need)])[:3]}')
print('   readings per run folder:')
for folder, n in sorted(folders.items()):
    print(f'      {folder}: {n}')
print('   every requirement read as an exclusion (task: requirement; the run folders that wrote it):')
for task, need in sorted(seen):
    print(f'      {task}: "{need}"{"  [absence]" if is_absence(need) else ""}  <- {", ".join(sorted(seen[(task, need)]))}')

# Part 2
STORE = RW.Store.get()
blocks = {pid: m4._fact_block((rec or {}).get('detail') or {}) or {} for pid, rec in STORE.catalogue.items()}
wordings = collections.defaultdict(collections.Counter)
for block in blocks.values():
    for k, v in block.items():
        if isinstance(v, str) and is_absence(f'{k}: {v}'):
            wordings[m4._words(k)][v.strip().lower()] += 1


def fill_test(m, block, need):
    prop, _, value = need.partition(':')
    split = lambda text: set(re.sub('[,/;|]', ' ', m._words(text)).split())
    words = split(value)
    plain = bool(words) and any(m._names(m._spelled(prop), m._spelled(k)) and words <= split(str(v)) for k, v in block.items())
    return plain or bool(m._shuns_ok(block, need) if hasattr(m, '_shuns_ok') else False)


print(f'\nPart 2. replica catalogue: {len(blocks)} listings; properties stated as absent somewhere: {len(wordings)}')
total = collections.Counter()
for prop, words in sorted(wordings.items()):
    wording = words.most_common(1)[0][0]
    need = f'{prop}: {wording}'
    tally = collections.Counter()
    false_vals = collections.Counter()
    for pid, block in blocks.items():
        fields = [str(v) for k, v in block.items() if m4._names(m4._spelled(prop), m4._spelled(k)) and v not in (None, '', [], {}) and not isinstance(v, bool)]
        if not fields:
            continue
        kind = 'absent' if all(ABSENT.match(v) for v in fields) else 'other'
        f3, f4 = fill_test(m3, block, need), fill_test(m4, block, need)
        r4 = bool(m4._shuns_ok(block, need))
        tally[(kind, f3, f4, r4)] += 1
        if kind == 'other' and (f4 or r4):
            false_vals['; '.join(fields)[:60]] += 1
    n_abs = sum(n for (k, *_), n in tally.items() if k == 'absent')
    n_oth = sum(n for (k, *_), n in tally.items() if k == 'other')
    acc = lambda kind, pos: sum(n for key, n in tally.items() if key[0] == kind and key[pos])
    print(f'\n   requirement "{need}": {n_abs} listings state the absence, {n_oth} state something else')
    print(f'      fill test accepts:   absence v3 {acc("absent", 1)} v4 {acc("absent", 2)};  something else v3 {acc("other", 1)} v4 {acc("other", 2)}')
    print(f'      rescue test accepts: absence v3 0 v4 {acc("absent", 3)};  something else v3 0 v4 {acc("other", 3)}')
    for val, n in false_vals.most_common(8):
        print(f'         false accept ({n}): "{val}"')
    for kind in ('absent', 'other'):
        total[(kind, 'n')] += n_abs if kind == 'absent' else n_oth
        total[(kind, 'fill3')] += acc(kind, 1)
        total[(kind, 'fill4')] += acc(kind, 2)
        total[(kind, 'rescue4')] += acc(kind, 3)
print('\n   all properties together:')
for kind in ('absent', 'other'):
    print(f"      field states {'the absence  ' if kind == 'absent' else 'something else'}: {total[(kind, 'n')]:5d} listings;"
          f" fill test accepts v3 {total[(kind, 'fill3')]}, v4 {total[(kind, 'fill4')]}; rescue test accepts v3 0, v4 {total[(kind, 'rescue4')]}")
