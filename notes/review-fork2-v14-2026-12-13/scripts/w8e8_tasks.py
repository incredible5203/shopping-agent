"""World w-8e8aeb57598c, race 52: train (fork_2 v13) against sasu_v8 and Curlew2, task by task.

For every task of the world where the three agents' pass counts differ, one line per run: validator, pass, failure
category, how the run ended, steps, messages sent, the properties each question named, cart calls and the final cart
line count. Then totals per failure category and ending, and the first point where train's run and sasu_v8's run on
the same validator part (the first tool-call kind that differs).

usage: python3 -I w8e8_tasks.py <harvest raw2 dir> [world]
"""
import collections
import glob
import gzip
import json
import os
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, '/work/_tensor/oro/private/oro/forks/fork_2/analysis/tools')
import race_process_probe as P  # noqa: E402

ROOT = sys.argv[1]
WORLD = sys.argv[2] if len(sys.argv) > 2 else 'w-8e8aeb57598c'
NAMES = ['train', 'sasu_v8', 'Curlew2']
sel = json.load(open(os.path.join(ROOT, 'race-selection.json')))['agents']
ids = {a['agent_name']: a['agent_version_id'] for a in sel}
CART = {'hold_item', 'HoldToBasket', 'stash_to_basket'}


def runs(aid):
    p = glob.glob(os.path.join(ROOT, 'race', '*', aid, 'problems.json.gz'))[0]
    for g in json.load(gzip.open(p))['body']['generated_results']:
        val = g['identity']['validator_hotkey'][:6]
        for it in g['items']['items']:
            if it['family'] != WORLD:
                continue
            e = it['episode_result_id']
            f = os.path.join(ROOT, 'feedback', e[:2], e + '.json.gz')
            yield val, it['item_id'], it['verdict_status'] == 'passed', (json.load(gzip.open(f))['body'] if os.path.exists(f) else None)


def summary(b):
    if b is None:
        return None
    calls, msgs, cart_calls, final_n = [], [], 0, 0
    for st in b.get('interaction') or []:
        for c in st.get('calls') or []:
            calls.append(c.get('tool_name'))
            if c.get('tool_name') in CART:
                cart_calls += 1
                o = c.get('observation') or {}
                if isinstance(o, dict) and isinstance(o.get('contents_lines'), list):
                    final_n = len(o['contents_lines'])
        if st.get('shopper_message'):
            text = ' '.join(str(v) for c in st.get('calls') or [] for v in (c.get('args') or {}).values() if isinstance(v, str))
            msgs.append((sorted(P.asked_properties(text)), str(st['shopper_message'])[:90]))
    return dict(fail=b.get('failure_category') or '-', end=b.get('termination_code'), steps=b.get('step_count'),
                msgs=msgs, cart_calls=cart_calls, final_n=final_n, calls=calls)


R = {n: [(v, t, ok, summary(b)) for v, t, ok, b in runs(ids[n])] for n in NAMES}
tasks = sorted({t for n in NAMES for _, t, _, _ in R[n]})
passes = {n: collections.Counter(t for _, t, ok, _ in R[n] if ok) for n in NAMES}
print('world', WORLD, '| tasks', len(tasks), '| passes', {n: sum(passes[n].values()) for n in NAMES})

print('\n== failure category and ending, all runs ==')
for n in NAMES:
    c = collections.Counter((s['fail'] if not ok else 'passed', s['end']) for _, _, ok, s in R[n] if s)
    print(n, dict(c.most_common()))

print('\n== tasks where the pass counts differ ==')
for t in tasks:
    row = [passes[n][t] for n in NAMES]
    if len(set(row)) == 1:
        continue
    print(f'\n-- {t}  passes train/sasu/Curlew2 = {row}')
    for n in NAMES:
        for v, tt, ok, s in R[n]:
            if tt != t:
                continue
            if s is None:
                print(f'   {n:8s} {v} {"PASS" if ok else "fail"} <no body>')
                continue
            print(f'   {n:8s} {v} {"PASS" if ok else "fail"} {s["fail"]:27s} {s["end"]:12s} steps={s["steps"]:3d}'
                  f' cart_calls={s["cart_calls"]} final_lines={s["final_n"]}')
            for props, reply in s['msgs']:
                print(f'            asked {props} -> {reply!r}')

print('\n== first differing tool call, train vs sasu_v8 on the same validator and task ==')
first = collections.Counter()
for v, t, ok, s in R['train']:
    other = [x for x in R['sasu_v8'] if x[0] == v and x[1] == t]
    if not other or s is None or other[0][3] is None:
        continue
    a, b = s['calls'], other[0][3]['calls']
    i = next((k for k in range(min(len(a), len(b))) if a[k] != b[k]), min(len(a), len(b)))
    first[(ok, other[0][2], (a[i] if i < len(a) else '<end>'), (b[i] if i < len(b) else '<end>'))] += 1
for k, c in first.most_common():
    print(f'   train {"PASS" if k[0] else "fail"} / sasu {"PASS" if k[1] else "fail"}: train {k[2]} vs sasu {k[3]}: {c}')
