"""Two arms paired on cell, seed and task, over the episodes that ran whole: no model call refused for the key's limit.

On December 13 at about 18:00 UTC the API key reached its total limit while runs were in flight; every model call
after that was refused (status 403) and the episodes ended at once. This report reads only episodes in which no
call was refused and which spent something, in both arms of a pair. One-item cells only.

Prints the pairs, the passes of each arm on them, wins and losses, the held-back needs heard, and for arms with the
planner rule of build_k.py: the labels the code left out (trace kind plan_unlisted), the keys said in another
spelling (kind respelt), and the questions whose first property names no key read.

usage: python3 -I -B paired_valid.py RUN_ROOT REF ARM [ARM ...]
"""
import collections
import glob
import json
import math
import os
import re
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, '/work/_tensor/oro/private/oro/tests')
import r20_replica_world as RW  # noqa: E402

root, ref, arms = sys.argv[1].rstrip('/'), sys.argv[2], sys.argv[3:]
STORE = RW.Store.get()


def plain(text):
    text = re.sub(r'(?<=[a-z0-9])(?=[A-Z])', ' ', str(text))
    out = []
    for w in re.findall(r'[a-z0-9]+', text.lower()):
        w = re.sub(r'our$', 'or', w)
        out.append(w[:-1] if len(w) > 3 and w.endswith('s') and not w.endswith('ss') else w)
    return tuple(out)


def fact_keys(node, out):
    if isinstance(node, dict):
        facts = node.get('facts')
        if isinstance(facts, dict):
            out.update(plain(k) for k in facts)
        for v in node.values():
            fact_keys(v, out)
    elif isinstance(node, list):
        for v in node:
            fact_keys(v, out)


def own_named(label, keys):
    mine = set(plain(label))
    return not mine or not any(k and (mine <= set(k) or set(k) <= mine) for k in keys)


rows = {}
for run in sorted(glob.glob(root + '/*-s[0-9]*')):
    if not os.path.isdir(run) or not os.path.exists(run + '/calls.jsonl') or not os.path.exists(run + '/episodes.jsonl'):
        continue
    cell, arm, seed = os.path.basename(run).rsplit('-', 2)
    if arm not in [ref] + arms or cell not in ('A', 'B', 'C', 'D'):
        continue
    refused = set()
    for line in open(run + '/calls.jsonl'):
        r = json.loads(line)
        if r.get('status') in (402, 403):
            refused.add(r.get('episode'))
    for line in open(run + '/episodes.jsonl'):
        ep = json.loads(line)
        task = ep['task']
        if ep['episode'] in refused or not (ep.get('cost_usd') or 0) or '+' in task:
            continue
        w = json.load(open(f"{run}/worlds/{ep['slot']}-{task}.json"))
        trace = [e for e in json.load(open(f"{run}/events/{ep['slot']}-{task}.json")) if isinstance(e, dict)]
        msgs = w.get('messages') or []
        first = len(w['canonical_calls'])
        if msgs:
            for i, c in enumerate(w['canonical_calls']):
                if msgs[0] in [v for v in (c.get('args') or {}).values() if isinstance(v, str)]:
                    first = i
                    break
        keys = set()
        fact_keys(w['canonical_observations'][:first], keys)
        needs = STORE.tasks[task].get('hidden_needs') or []
        heard = 0
        for need in needs:
            texts = {need.get('reveal', '')} | set((need.get('reveals') or {}).keys())
            value = str(need.get('value') or '').lower()
            heard += any(r in texts or (value and value in str(r).lower()) for r in w.get('replies') or [])
        led = [RW.listed_properties(q) for q in msgs]
        rows[(cell, arm, seed, task)] = dict(correct=bool(ep['verdict'].get('correct')), needs=len(needs), heard=heard, questions=sum(1 for p in led if p),
                                             own_led=sum(1 for p in led if p and own_named(p[0], keys)), own_any=sum(1 for p in led for x in p if own_named(x, keys)),
                                             unlisted=[x for e in trace if e.get('kind') == 'plan_unlisted' for x in e.get('labels') or []],
                                             respelt=[(e.get('key'), e.get('said')) for e in trace if e.get('kind') == 'respelt'], cost=ep.get('cost_usd') or 0.0)
for arm in arms:
    pairs = [(k, rows[k], rows[(k[0], ref, k[2], k[3])]) for k in rows if k[1] == arm and (k[0], ref, k[2], k[3]) in rows]
    print(f'=== {arm} against {ref}: {len(pairs)} pairs of whole episodes ({sum(1 for k in rows if k[1] == arm)} whole episodes of {arm}) ===')
    if not pairs:
        continue
    by = collections.Counter((k[0], k[2]) for k, _, _ in pairs)
    print('   pairs by cell and seed: ' + ', '.join(f'{c} {s}: {n}' for (c, s), n in sorted(by.items())))
    w = sum(1 for _, a, b in pairs if a['correct'] and not b['correct'])
    l = sum(1 for _, a, b in pairs if b['correct'] and not a['correct'])
    z = (w - l) / math.sqrt(w + l) if w + l else 0.0
    n = len(pairs)
    print(f"   passed: {arm} {sum(a['correct'] for _, a, _ in pairs)} ({sum(a['correct'] for _, a, _ in pairs) / n:.1%}), {ref} {sum(b['correct'] for _, _, b in pairs)} ({sum(b['correct'] for _, _, b in pairs) / n:.1%}); "
          f'{arm} only {w}, {ref} only {l}; net {w - l:+d}; z = {z:+.2f}')
    print(f"   held-back needs heard: {arm} {sum(a['heard'] for _, a, _ in pairs)} of {sum(a['needs'] for _, a, _ in pairs)}, {ref} {sum(b['heard'] for _, _, b in pairs)} of {sum(b['needs'] for _, _, b in pairs)}")
    for name, pick in ((arm, 1), (ref, 2)):
        rs = [p[pick] for p in pairs]
        q = sum(r['questions'] for r in rs)
        print(f"   {name:6s} questions {q}; led by a property no key read names: {sum(r['own_led'] for r in rs)} ({sum(r['own_led'] for r in rs) / max(q, 1):.1%}); such properties anywhere in a question: {sum(r['own_any'] for r in rs)}; "
              f"episodes with one: {sum(1 for r in rs if r['own_any'])}; cost mean {sum(r['cost'] for r in rs) / len(rs):.4f}")
    left = collections.Counter(x for _, a, _ in pairs for x in a['unlisted'])
    print(f"   labels the code left out of the lane ({arm}): {sum(left.values())} in {sum(1 for _, a, _ in pairs if a['unlisted'])} episodes: " + ', '.join(f'{x!r} {c}' for x, c in left.most_common(14)))
    resp = collections.Counter(x for _, a, _ in pairs for x in a['respelt'])
    if resp:
        print(f'   keys said in another spelling ({arm}): ' + ', '.join(f'{k!r} as {s!r} {c}' for (k, s), c in resp.most_common(12)))
