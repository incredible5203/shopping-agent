"""Q2 (field): where does F1 flip silent_on in the real race worlds (races 49-51), and are the flips right?

For every task: every record the field's runs read (any observed dict with a p- id and a facts block), every
requirement any run heard from the shopper for that task (the parsed shopper replies of e2-judge/replay, read from
the race work directory), matched to the record's category. silent_on(record, need) is computed on v13 and v14 in an
episode holding all the task's records. Records enter the episode through the agent's own `unspelled` + `absorb` (engine51.feed), so string-encoded
worlds are restored as the agent restores them. Every flip (v13 True -> v14 False) is listed with the fact key(s) whose value
near-holds the wanted value, and with the record's standing in the field: in a passing order of the task (accepted),
only in failing orders, or never ordered.

Read-only on the harvests. No model, no network.
Usage: python3 -I q2_race_sweep.py RACE
"""
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, '/tmp/claude-1001/s/316611170844/scratchpad/v14wf/f1')
sys.path.insert(0, '/work/_tensor/oro/private/oro/forks/fork_2/analysis/e2-judge/replay')
import collections
import glob
import gzip
import json
import pickle
import re
import f1lib as L
import engine51 as E

RACE = int(sys.argv[1])
HARV = {49: '/work/_tensor/oro/harvest/race49-2026-12-10', 50: '/work/_tensor/oro/harvest/race50-2026-12-11', 51: '/work/_tensor/oro/harvest/race51-2026-12-12'}[RACE]
_, PARSED, _ = pickle.load(open(f'/tmp/claude-1001/s/316611170844/scratchpad/v14wf/ev/work/race{RACE}/parsed{RACE}.pkl', 'rb'))
PID = re.compile(r'^p-[0-9a-f]{12}$')
BOTH = L.load_both()
E.PATHS.update({'v13': L.AGENTS['v13'], 'v14': L.AGENTS['v14']})
VERS = {v: E.Version(v) for v in ('v13', 'v14')}


def walk(node, out, depth=0):
    if depth > 6:
        return
    if isinstance(node, dict):
        ident = next((v for v in node.values() if isinstance(v, str) and PID.match(v)), None)
        if ident and any(isinstance(v, dict) and sum(isinstance(x, (str, int, float)) and not isinstance(x, bool) for x in v.values()) >= 2 for v in node.values()):
            out.setdefault(ident, {}).update(node)
            return
        for v in node.values():
            walk(v, out, depth + 1)
    elif isinstance(node, list):
        for v in node:
            walk(v, out, depth + 1)


def category(r):
    for k in ('category', 'aisle_name', 'aisle', 'section', 'shelf', 'department', 'kind', 'type_of_goods'):
        if isinstance(r.get(k), str):
            return r[k]
    for k, v in r.items():
        if isinstance(v, str) and re.search('categ|aisle|shelf|section|depart|goods|kind', k, re.I):
            return v
    return ''


def main():
    tasks = collections.defaultdict(lambda: {'records': {}, 'needs': set(), 'acc': set(), 'fail': set(), 'family': None, 'calls': []})
    for f in glob.glob(HARV + '/raw/feedback/**/*.json.gz', recursive=True):
        try:
            b = json.load(gzip.open(f)).get('body') or {}
        except Exception:
            continue
        if not b.get('interaction'):
            continue
        t = tasks[b['task_id']]
        t['family'] = b.get('family')
        calls = E.calls_of(b)
        t['calls'].append(calls)
        for c in calls:
            if c['obs'] is not None and c['role'] != 'ask':
                walk(E.unwrap(c['obs']), t['records'])
            if c['reply']:
                x = PARSED.get((b['task_id'], c['reply']))
                if x and not x.get('ref') and x.get('prop') and x.get('value'):
                    t['needs'].add((str(x.get('item') or '').lower(), f"{x['prop']}: {x['value']}"))
        if b.get('termination_code') == 'placed_order':
            k = E.final_buy(calls)
            if k is not None:
                (t['acc'] if b.get('passed') else t['fail']).update(E.cart_at(calls, k))
    flips, pairs, breaks, fams = [], 0, [], collections.Counter()
    for tid, t in sorted(tasks.items()):
        if not t['needs']:
            continue
        items = sorted({i for i, _ in t['needs']})
        res = {}
        for ver in ('v13', 'v14'):
            V = VERS[ver]
            calls_all = [c for calls in t['calls'] for c in calls]
            ep, _ = V.loom(calls_all, 60)
            for calls in t['calls']:
                E.feed(ep, calls, len(calls))
            ep.items = [V.m.Item(i or 'item', i or 'item', 1, []) for i in items]
            for n, i in enumerate(items, 1):
                ep.items[n - 1].told = [nd for it, nd in t['needs'] if it == i]
            t['full'] = ep.full
            for ident in list(ep.full):
                cat = str(E.section_of(ep, ident) or '').lower()
                for item, need in t['needs']:
                    if item and cat and not (cat == item or cat.startswith(item) or item.startswith(cat) or _sing(cat) == _sing(item)):
                        continue
                    try:
                        res.setdefault((ident, need), {})[ver] = ep.silent_on(ident, need)
                    except Exception as exc:
                        res.setdefault((ident, need), {})[ver] = f'EXC {exc}'
        for (ident, need), v in res.items():
            pairs += 1
            if v.get('v14') is True and v.get('v13') is not True:
                breaks.append((tid, ident, need, v))
            if v.get('v13') is True and v.get('v14') is False:
                m = BOTH['v14'][0]
                prop, _, value = need.partition(':')
                value = m._bare_value(value).strip()
                block = m._fact_block(t['full'][ident]) or {}
                keys = [(k, str(bv)[:80]) for k, bv in block.items() if m._near_holds(value, str(bv))]
                standing = 'accepted' if ident in t['acc'] else 'failing-only' if ident in t['fail'] else 'never ordered'
                flips.append({'task': tid, 'family': t['family'], 'id': ident, 'need': need, 'keys': keys, 'standing': standing})
                fams[t['family']] += 1
    print(f'race {RACE}: {len(tasks)} tasks, {pairs} (record, heard need) pairs; v14 True & v13 not True: {len(breaks)}; flips v13 True -> v14 False: {len(flips)}')
    for b in breaks[:20]:
        print('  BREAK', b)
    print('flips by family:', dict(fams))
    print('flips by standing:', dict(collections.Counter(f['standing'] for f in flips)))
    seen = set()
    for f in sorted(flips, key=lambda f: (f['need'], f['task'])):
        key = (f['task'], f['need'], tuple(k for k, _ in f['keys']), f['standing'])
        if key in seen:
            continue
        seen.add(key)
        n = sum(1 for g in flips if (g['task'], g['need'], tuple(k for k, _ in g['keys']), g['standing']) == key)
        print(f"  {f['task']} [{f['family']}] need {f['need']!r} <- {f['keys'][:3]} | {f['standing']} x{n}")
    json.dump(flips, open(str(L.HERE / f'out/q2_race{RACE}_flips.json'), 'w'), indent=0)


def _sing(w):
    return re.sub('(es|s)$', '', w)


if __name__ == '__main__':
    main()
