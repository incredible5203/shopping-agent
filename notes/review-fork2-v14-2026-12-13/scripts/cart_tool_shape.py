"""How each agent drives the cart tools in one race-52 world, from released feedback bodies.

World w-8e8aeb57598c's cart tool sets the whole cart in one call
(hold_item {"stuff": [{"item_id", "units_total"}, ...]}). This script counts,
per agent, the cart calls per run, the line counts sent per call, calls that
drop a line held by the previous call (a swap or a loss), calls after which the
cart holds fewer lines than before (shrink, not counting a clear), the tool errors returned, and how the
run ended. It splits runs by the number of distinct lines the run ever held.

usage: python3 -I cart_tool_shape.py <harvest raw2 dir> [world]
"""
import collections
import glob
import gzip
import json
import os
import sys

ROOT = sys.argv[1]
WORLD = sys.argv[2] if len(sys.argv) > 2 else 'w-8e8aeb57598c'
NAMES = ['train', 'sasu_v8', 'Curlew2']

sel = json.load(open(os.path.join(ROOT, 'race-selection.json')))['agents']
ids = {a['agent_name']: a['agent_version_id'] for a in sel}


def runs(aid):
    p = glob.glob(os.path.join(ROOT, 'race', '*', aid, 'problems.json.gz'))[0]
    body = json.load(gzip.open(p))['body']
    for g in body['generated_results']:
        val = g['identity']['validator_hotkey'][:6]
        for it in g['items']['items']:
            yield val, it['item_id'], it['family'], it['verdict_status'] == 'passed', it['episode_result_id']


def feedback(eid):
    p = os.path.join(ROOT, 'feedback', eid[:2], eid + '.json.gz')
    return json.load(gzip.open(p))['body'] if os.path.exists(p) else None


def calls(fb):
    for step in fb.get('interaction') or []:
        for c in step.get('calls') or []:
            yield step.get('step_index'), c


def is_error(obs):
    s = json.dumps(obs)[:400].lower()
    return any(k in s for k in ('"error"', 'invalid', 'unknown item', 'not found', 'rejected'))


tool_names = collections.Counter()
summary = {}
examples = collections.defaultdict(list)
for n in NAMES:
    rows = []
    for val, tid, fam, ok, eid in runs(ids[n]):
        if fam != WORLD:
            continue
        fb = feedback(eid)
        if fb is None:
            continue
        held_ever, last, drops, sizes, errs, cart_calls = set(), None, 0, [], 0, 0
        cart_n, max_n, shrinks = 0, 0, 0
        for si, c in calls(fb):
            name = c.get('tool_name')
            tool_names[(n, name)] += 1
            if name != 'hold_item':
                continue
            cart_calls += 1
            stuff = (c.get('args') or {}).get('stuff')
            if not isinstance(stuff, list):
                errs += 1
                examples[(n, 'bad_args')].append((eid, c.get('args')))
                continue
            cur = {str(x.get('item_id')) for x in stuff if isinstance(x, dict)}
            sizes.append(len(stuff))
            if last is not None and (last - cur):
                drops += 1
                if len(examples[(n, 'drop')]) < 4:
                    examples[(n, 'drop')].append((eid, sorted(last), sorted(cur)))
            if is_error(c.get('observation')):
                errs += 1
                if len(examples[(n, 'error')]) < 4:
                    examples[(n, 'error')].append((eid, json.dumps(c.get('observation'))[:300]))
            last = cur
            held_ever |= cur
            lines_now = (c.get('observation') or {}).get('contents_lines')
            if isinstance(lines_now, list):
                if 0 < len(lines_now) < cart_n:
                    shrinks += 1
                    if len(examples[(n, 'shrink')]) < 6:
                        examples[(n, 'shrink')].append((eid, cart_n, len(lines_now), ok))
                cart_n = len(lines_now)
                max_n = max(max_n, cart_n)
        rows.append(dict(task=tid, val=val, ok=ok, lines=len(held_ever), cart_calls=cart_calls,
                         final_n=cart_n, max_n=max_n, shrinks=shrinks,
                         drops=drops, sizes=sizes, errs=errs, end=fb.get('termination_code'),
                         fail=fb.get('failure_category'), steps=fb.get('step_count')))
    summary[n] = rows

print('world', WORLD)
print('\n== tool calls per agent (bodies harvested) ==')
for n in NAMES:
    print(n, {t: k for (a, t), k in sorted(tool_names.items()) if a == n})

print('\n== runs by distinct lines ever held ==')
for n in NAMES:
    rows = summary[n]
    if not rows:
        print(n, 'no bodies')
        continue
    by = collections.defaultdict(list)
    for r in rows:
        by[min(r['lines'], 4)].append(r)
    for k in sorted(by):
        rs = by[k]
        print(f"{n:8s} lines={k}{'+' if k == 4 else ' '} runs={len(rs):2d} passed={sum(r['ok'] for r in rs):2d}"
              f" cart_calls/run={sum(r['cart_calls'] for r in rs) / len(rs):.1f}"
              f" runs_with_drop={sum(r['drops'] > 0 for r in rs):2d}"
              f" runs_with_error={sum(r['errs'] > 0 for r in rs):2d}"
              f" declined={sum(r['end'] == 'declined' for r in rs):2d}"
              f" runs_cart_shrank={sum(r['shrinks'] > 0 for r in rs):2d}"
              f" final<max={sum(r['final_n'] < r['max_n'] for r in rs):2d}"
              f" mean_steps={sum(r['steps'] or 0 for r in rs) / len(rs):.1f}")

print('\n== runs by final cart lines at the end (placed orders) ==')
for n in NAMES:
    c = collections.Counter((min(r['final_n'], 4), r['ok']) for r in summary[n] if r['end'] == 'placed_order')
    print(n, {f"{k}{'+' if k == 4 else ''}:{'pass' if ok else 'fail'}": v for (k, ok), v in sorted(c.items())})

print('\n== failure category by agent ==')
for n in NAMES:
    print(n, dict(collections.Counter((r['fail'] or 'passed') for r in summary[n]).most_common()))

print('\n== examples ==')
for k, v in sorted(examples.items()):
    for e in v[:3]:
        print(k, str(e)[:400])
