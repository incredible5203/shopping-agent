"""X1's reach, measured with fork_3 v6's own `_v16_limit_state` (loaded through the fork's fixture loader; a stub
client, no network, no model).

The trigger, as the code reads it: a requirement whose property stem equals a field's name stem, whose number carries the
same unit (or none) as the field's first number, against a field holding several numbers whose first does not satisfy
it. `_v16_number` reads the first number of a text and the letters right after it as its unit.

Part 1, the replica. For the 30 one-item tasks, the requirements v6's own reading wrote in J5 that hold a number, and
for each, the labelled listings with a field named for its property that holds two or more numbers: the opportunities
C0's requirement test had on the replica, and their verdicts.

Part 2, race listings. For every distinct listing of a race whose details show a numeric-property field (size,
capacity, power, voltage, wattage, pack, ... as in multi_number_fields.py) holding two or more numbers, a hypothetical
equality requirement that copies the field's second number as written (its digits and any letters joined to them, such
as "38", "2TB", "60w") is put to `_v16_limit_state` with the field alone: listings judged broken, of the listings with a
numeric-property field. It measures how many race listings C0 would block if the shopper asked for a listed option
other than the first, written as the listing writes it.

usage: python3 -I -B x1_exposure.py AGENT_V6 J5_RUN_ROOT RACE=RAW_DIR ...
"""
import collections
import glob
import gzip
import importlib.util
import json
import os
import re
import sys
from pathlib import Path

ROOT = Path('/work/_tensor/oro/private/oro')
agent, logs, specs = sys.argv[1], sys.argv[2], sys.argv[3:]
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / 'tests'))
import r20_replica_world as RW  # noqa: E402

sys.argv = [sys.argv[0], agent]
spec = importlib.util.spec_from_file_location('g3', ROOT / 'forks/fork_3/analysis/v3-build/guard_fixtures_v3.py')
g3 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(g3)
g3.AGENT = Path(agent)
m, _ = g3.load()
PID = re.compile(r'p-[0-9a-f]{12}')
NUMERIC_PROP = re.compile(r'size|capacity|storage|memory|ram|power|volt|watt|length|width|height|weight|volume|pack|count|pieces|quantity', re.I)
SKIP = re.compile(r'price|cost|amount|stock|rating|review|id$|code|sku|model|year|date|ship', re.I)
NUMBER = re.compile(r'\d+(?:\.\d+)?')
TOKEN = re.compile(r'\d+(?:\.\d+)?[a-zA-Z%"]*')
HEAD = 'You prepare a shopping task'


def text_of(message):
    c = message.get('content')
    if isinstance(c, list):
        c = ' '.join(str(p.get('text', '')) for p in c if isinstance(p, dict))
    return str(c or '')


# Part 1
readings = collections.defaultdict(collections.Counter)
for f in glob.glob(f'{logs}/[ABCD]-*-s*/calls.jsonl'):
    for line in open(f):
        if HEAD not in line:
            continue
        r = json.loads(line)
        msgs = (r.get('request') or {}).get('messages') or []
        if not msgs or not ' '.join(text_of(msgs[0])[:80].split()).startswith(HEAD):
            continue
        out = text_of(((r.get('response') or {}).get('choices') or [{}])[0].get('message') or {})
        try:
            got = json.loads(out[out.find('{'):out.rfind('}') + 1])
        except ValueError:
            continue
        items = got.get('items') or []
        if len(items) == 1:
            readings[r['episode'].split(':', 1)[1]][tuple(str(x) for x in items[0].get('musts') or [])] += 1
STORE = RW.Store.get()
numeric_musts, opportunities = collections.Counter(), []
for task, counter in sorted(readings.items()):
    musts = [n for n in counter.most_common(1)[0][0] if NUMBER.search(n.partition(':')[2])]
    for need in musts:
        numeric_musts[need] += 1
        labels = ((STORE.tasks.get(task) or {}).get('labels') or {}).get('orders') or {}
        for key, entry in labels.items():
            lines = json.loads(key)
            if len(lines) != 1:
                continue
            block = m._fact_block((STORE.catalogue.get(lines[0][0]) or {}).get('detail') or {}) or {}
            fields = [v for v in m._v16_exact(block, need.partition(':')[0].strip()) if len(NUMBER.findall(v)) >= 2]
            if fields:
                opportunities.append((task, need, lines[0][0], entry.get('category'), fields[0][:40], m._v16_limit_state(block, need)))
print(f'Part 1. replica: {len(readings)} one-item tasks; requirements holding a number: {dict(numeric_musts)}')
print(f'   labelled listings with a multi-number field named for such a requirement: {len(opportunities)}')
for row in opportunities:
    print(f'      {row}')

# Part 2


def records(node):
    if isinstance(node, dict):
        pid = next((v for v in node.values() if isinstance(v, str) and PID.fullmatch(v)), None)
        if pid:
            facts = next((v for k, v in node.items() if isinstance(v, dict) and re.search('fact|attribute|spec|detail|propert', str(k), re.I)), None)
            yield pid, (facts if facts is not None else node)
        for v in node.values():
            yield from records(v)
    elif isinstance(node, list):
        for v in node:
            yield from records(v)


print('\nPart 2. race listings: a hypothetical equality requirement copying the second listed number as written')
for spec_ in specs:
    race, dirs = spec_.split('=', 1)
    numeric, multi, broken = set(), set(), set()
    shapes = collections.Counter()
    for raw in dirs.split(','):
        for path in glob.glob(os.path.join(raw, 'feedback', '*', '*.json.gz')):
            body = json.load(gzip.open(path))['body']
            for s in body.get('interaction') or []:
                for c in s.get('calls') or []:
                    for pid, facts in records(c.get('observation')):
                        fields = {k: v for k, v in facts.items() if isinstance(v, str) and NUMERIC_PROP.search(str(k)) and not SKIP.search(str(k)) and NUMBER.search(v)}
                        if not fields:
                            continue
                        numeric.add(pid)
                        for k, v in fields.items():
                            tokens = TOKEN.findall(v)
                            if len(NUMBER.findall(v)) < 2 or len(tokens) < 2:
                                continue
                            multi.add(pid)
                            verdict = m._v16_limit_state({k: v}, f'{k}: {tokens[1]}')
                            if verdict == 'broken':
                                broken.add(pid)
                                shapes[f'{k}: {v[:30]} | asked {tokens[1]}'] += 1
    print(f'   race {race}: {len(numeric)} listings with a numeric-property field; {len(multi)} with several numbers in one;'
          f' broken for the second listed number: {len(broken)} ({len(broken) / len(numeric):.1%} of the first)')
    for text, n in shapes.most_common(6):
        print(f'      {n:4d} observations  {text}')
