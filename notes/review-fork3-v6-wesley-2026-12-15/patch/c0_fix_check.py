"""A candidate fix of X1 (fork_3 v6's final purchase check reads only the first number of a field), checked offline.
The fork's files are not changed: the patched agent is written to an output path given on the command line.

The candidate (c0_broken.py, comment-free, as it would stand in the agent) is one new function, `_c0_broken`, used by
`Cairn.buy_faults` in place of `_v16_limit_state(block, need) == 'broken'`. Nothing else changes, so `_v16_fit`,
`_v18_broken` and the plans that read `_v16_limit_state` keep v6's behaviour. `_c0_broken` returns True only when v6's
test says broken and no number or range listed in a field named for the requirement satisfies it, in a field that
lists two or more or states a range. By construction it never blocks a listing that v6 lets through.

Steps:
1. Write the patched agent: the function inserted after `_v16_limit_state`, the one expression replaced in
   `buy_faults`. Print its size and SHA-256, and write the unified diff against v6 beside it.
2. Direct calls, v6 against the patched agent: the X1 fields, and controls that must stay as v6 has them.
3. End to end through the fork's own fixture (guard_fixtures_v4 `basket`, a bowl and a cup held, `finish`): the cup's
   requirement against its size field, v6 against the patched agent.
4. "Never more": on the replica's labelled one-item orders (requirements from v6's J5 readings) and on race listings
   (a hypothetical equality requirement naming each several-number field's second listed number, as x1_exposure.py
   does), count the listings the patched agent blocks and v6 does not (must be 0), and the ones it releases.

usage (from private/oro): python3 -I -B notes/review-fork3-v6-wesley-2026-12-15/patch/c0_fix_check.py PATCHED_OUT DIFF_OUT J5_RUN_ROOT RACE=RAW_DIR ...
"""
import collections
import difflib
import glob
import gzip
import hashlib
import importlib.util
import json
import os
import re
import runpy
import sys
from pathlib import Path

ROOT = Path('/work/_tensor/oro/private/oro')
HERE = Path(__file__).resolve().parent
V6 = ROOT / 'forks/fork_3/agent_v6.py'
patched_out, diff_out, logs, specs = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3], sys.argv[4:]
sys.dont_write_bytecode = True

# 1. the patched agent
source = V6.read_text(encoding='utf-8')
candidate = (HERE / 'c0_broken.py').read_text(encoding='utf-8').rstrip('\n') + '\n'
anchor = '\n\ndef _v16_fit(obj, ident, number):'
old_expr = "(_shuns_ok(block, need, True) is False or _v16_limit_state(block, need) == 'broken')"
new_expr = "(_shuns_ok(block, need, True) is False or _c0_broken(block, need))"
assert source.count(anchor) == 1 and source.count(old_expr) == 1
patched = source.replace(anchor, '\n\n' + candidate + anchor, 1).replace(old_expr, new_expr, 1)
patched_out.write_text(patched, encoding='utf-8')
diff_out.write_text(''.join(difflib.unified_diff(source.splitlines(True), patched.splitlines(True), 'forks/fork_3/agent_v6.py', 'agent_v6 with _c0_broken')), encoding='utf-8')
print(f'patched agent: {patched_out} | {len(patched.encode())} bytes (v6 {len(source.encode())}; limit 900,000) | SHA-256 {hashlib.sha256(patched.encode()).hexdigest()}')
print(f'diff: {diff_out}')


def load(path):
    old = sys.argv
    try:
        sys.argv = [sys.argv[0], str(path)]
        spec = importlib.util.spec_from_file_location('g3_' + Path(path).stem, ROOT / 'forks/fork_3/analysis/v3-build/guard_fixtures_v3.py')
        g3 = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(g3)
        g3.AGENT = Path(path)
        return g3.load()[0]
    finally:
        sys.argv = old


m6, mp = load(V6), load(patched_out)


def c0_test(m, block, need):
    return m._shuns_ok(block, need, True) is False or (m._c0_broken(block, need) if hasattr(m, '_c0_broken') else m._v16_limit_state(block, need) == 'broken')


# 2. direct calls
print('\n2. direct calls: does C0 fault the listing? (v6 / patched)')
CASES = [
    ({'size': '36, 37, 38, 39, 40'}, 'size: 38'),
    ({'shoe size': 'EU 36-41'}, 'shoe size: 38'),
    ({'capacity': '1TB / 2TB / 4TB'}, 'capacity: 2TB'),
    ({'pack size': '2, 4, 6 pieces'}, 'pack size: 4'),
    ({'input voltage': '100-240 v'}, 'input voltage: 120'),
    ({'light bulb wattage': '50w, 25w, 60w, 40w, 25, 100w'}, 'light bulb wattage: 60w'),
    ({'size': '36, 37, 39, 40'}, 'size: 38'),
    ({'capacity': '1TB / 4TB'}, 'capacity: 2TB'),
    ({'size': '40'}, 'size: 38'),
    ({'size': '38'}, 'size: 38'),
    ({'lens power': '150, 250, 200, 350, 400, 300'}, 'lens power: up to +/- 6.00'),
    ({'screen size': '13.3, 14 inch'}, 'screen size: 15.6 inch or bigger'),
    ({'screen size': '13.3, 16 inch'}, 'screen size: 15.6 inch or bigger'),
    ({'material': 'leather'}, 'material: not leather'),
]
for block, need in CASES:
    print(f'   {need!r:36s} {json.dumps(block)[:52]:54s} v6 {str(c0_test(m6, block, need)):5s} patched {c0_test(mp, block, need)}')

# 3. end to end
print('\n3. end to end, the fork\'s fixture (a bowl and a cup held; finish): store actions')
FIX = str(ROOT / 'forks/fork_3/analysis/v4-build/guard_fixtures_v4.py')
for label, agent in (('v6', V6), ('patched', patched_out)):
    old = sys.argv
    try:
        sys.argv = [FIX, str(agent)]
        f = runpy.run_path(FIX, run_name='c0_fix_check')
    finally:
        sys.argv = old
    for need, value in (('size: 38', '36, 37, 38, 39, 40'), ('size: 38', 'EU 36-41'), ('size: 38', '36, 37, 39, 40'), ('size: 38', '38')):
        s = f['basket']()
        s.items[1].musts = [need]
        s.rows['C200'] = dict(s.rows['C200'], properties=dict(color='blue', size=value))
        s.full['C200'] = s.rows['C200']
        s.cart_lines = {'B100': 1, 'C200': 1}
        router = f['Router'](store={'set_qty': ({'lines': []}, False), 'order': ({'accepted': True}, True), 'decline': ({}, True)})
        f['proxy'].ProxyClient.post_verbose = router
        s.finish()
        print(f'   {label:8s} {need!r:12s} size={value!r:22s}: {router.actions}')

# 4. never more
print('\n4. never more: listings the patched agent blocks and v6 does not / v6 blocks and the patched agent releases')
HEAD = 'You prepare a shopping task'


def text_of(message):
    c = message.get('content')
    if isinstance(c, list):
        c = ' '.join(str(p.get('text', '')) for p in c if isinstance(p, dict))
    return str(c or '')


sys.path.insert(0, str(ROOT / 'tests'))
import r20_replica_world as RW  # noqa: E402
STORE = RW.Store.get()
readings = collections.defaultdict(collections.Counter)
for path in glob.glob(f'{logs}/[ABCD]-*-s*/calls.jsonl'):
    for line in open(path):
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
more = released = total = 0
for task, counter in readings.items():
    musts = counter.most_common(1)[0][0]
    for key in (((STORE.tasks.get(task) or {}).get('labels') or {}).get('orders') or {}):
        lines = json.loads(key)
        if len(lines) != 1:
            continue
        block = m6._fact_block((STORE.catalogue.get(lines[0][0]) or {}).get('detail') or {}) or {}
        for need in musts:
            total += 1
            a, b = c0_test(m6, block, need), c0_test(mp, block, need)
            more += (b and not a)
            released += (a and not b)
print(f'   replica labelled one-item orders x requirements: {total}; blocked more {more}; released {released}')
PID = re.compile(r'p-[0-9a-f]{12}')
NUMERIC_PROP = re.compile(r'size|capacity|storage|memory|ram|power|volt|watt|length|width|height|weight|volume|pack|count|pieces|quantity', re.I)
SKIP = re.compile(r'price|cost|amount|stock|rating|review|id$|code|sku|model|year|date|ship', re.I)
NUMBER = re.compile(r'\d+(?:\.\d+)?')
TOKEN = re.compile(r'\d+(?:\.\d+)?[a-zA-Z%"]*')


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


for spec_ in specs:
    race, dirs = spec_.split('=', 1)
    seen, v6_broken, p_broken, more_l = set(), set(), set(), set()
    for raw in dirs.split(','):
        for path in glob.glob(os.path.join(raw, 'feedback', '*', '*.json.gz')):
            body = json.load(gzip.open(path))['body']
            for st in body.get('interaction') or []:
                for c in st.get('calls') or []:
                    for pid, facts in records(c.get('observation')):
                        for k, v in facts.items():
                            if not (isinstance(v, str) and NUMERIC_PROP.search(str(k)) and not SKIP.search(str(k))):
                                continue
                            tokens = TOKEN.findall(v)
                            if len(NUMBER.findall(v)) < 2 or len(tokens) < 2:
                                continue
                            key = (pid, k)
                            if key in seen:
                                continue
                            seen.add(key)
                            need = f'{k}: {tokens[1]}'
                            a, b = m6._v16_limit_state({k: v}, need) == 'broken', mp._c0_broken({k: v}, need)
                            if a:
                                v6_broken.add(pid)
                            if b:
                                p_broken.add(pid)
                            if b and not a:
                                more_l.add(pid)
    print(f'   race {race}: several-number fields tested {len(seen)}; listings broken for the second listed number: v6 {len(v6_broken)}, patched {len(p_broken)}; blocked more {len(more_l)}')
