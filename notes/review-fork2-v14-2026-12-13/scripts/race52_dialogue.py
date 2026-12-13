"""Race-52 dialogue of train (fork_2 v13), sasu_v8 and Curlew2 v2, per world, from released feedback bodies.

Per agent and world: runs with a body, messages per run, properties named per question (all, and by message
position 1/2/3+), distinct properties per run, the share of single-property questions, reply classes, and
declines. Properties come from fork_2's race_process_probe and reply classes from its dialect-free
shopper_replies (both imported read-only); the reply spread and each task's property vocabulary are taken over every
harvested body of the race, all agents.

usage: python3 -I race52_dialogue.py <harvest raw2 dir>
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
import shopper_replies as S  # noqa: E402

ROOT = sys.argv[1]
NAMES = ['train', 'sasu_v8', 'Curlew2']
sel = json.load(open(os.path.join(ROOT, 'race-selection.json')))['agents']
ids = {a['agent_name']: a['agent_version_id'] for a in sel}


def bodies(aid):
    p = glob.glob(os.path.join(ROOT, 'race', '*', aid, 'problems.json.gz'))[0]
    doc = json.load(gzip.open(p))['body']
    for g in doc['generated_results']:
        for it in g['items']['items']:
            e = it['episode_result_id']
            f = os.path.join(ROOT, 'feedback', e[:2], e + '.json.gz')
            if os.path.exists(f):
                yield it['family'], it['verdict_status'] == 'passed', json.load(gzip.open(f))['body']


def pairs(body):
    out = []
    for step in body.get('interaction') or []:
        if not step.get('shopper_message'):
            continue
        text = ' '.join(str(v) for c in step.get('calls') or [] for v in (c.get('args') or {}).values() if isinstance(v, str))
        out.append((text, str(step['shopper_message'])))
    return out


def mean(xs):
    xs = list(xs)
    return sum(xs) / len(xs) if xs else float('nan')


field = []
for f in glob.glob(os.path.join(ROOT, 'feedback', '*', '*.json.gz')):
    b = json.load(gzip.open(f))['body']
    field.append({'task': b.get('task_id'), 'pairs': pairs(b)})
spread = S.reply_spread(field)
vocab = collections.defaultdict(set)
for r in field:
    for m, _ in r['pairs']:
        vocab[r['task']] |= P.asked_properties(m)
vocab = {t: sorted(v, key=len, reverse=True) for t, v in vocab.items()}
print('field bodies read', len(field))

rows = collections.defaultdict(list)
for n in NAMES:
    for fam, ok, b in bodies(ids[n]):
        ps = pairs(b)
        qs = [P.asked_properties(m) for m, _ in ps]
        rows[(n, fam)].append(dict(
            ok=ok, msgs=len(ps), widths=[len(q) for q in qs if q], named=set().union(set(), *qs),
            classes=[S.reply_class(r, spread, vocab.get(b.get('task_id'), []))[0] for _, r in ps], declined=b.get('termination_code') == 'declined',
            steps=b.get('step_count') or 0))

worlds = sorted({w for _, w in rows})
for w in worlds + ['ALL']:
    print('==', w)
    for n in NAMES:
        rs = [r for (a, f), g in rows.items() if a == n and (w == 'ALL' or f == w) for r in g]
        if not rs:
            print(f'   {n:8s} no bodies')
            continue
        ws = [x for r in rs for x in r['widths']]
        pos = collections.defaultdict(list)
        for r in rs:
            for i, x in enumerate(r['widths']):
                pos[min(i, 2)].append(x)
        cls = collections.Counter(c for r in rs for c in r['classes'])
        tot = sum(cls.values()) or 1
        print(f"   {n:8s} runs={len(rs):3d} passed={sum(r['ok'] for r in rs):3d} msgs/run={mean(r['msgs'] for r in rs):.2f}"
              f" props/q={mean(ws):.2f} width#1/#2/#3+={mean(pos[0]):.2f}/{mean(pos[1]):.2f}/{mean(pos[2]):.2f}"
              f" single={sum(x == 1 for x in ws) / max(len(ws), 1):.0%} distinct/run={mean(len(r['named']) for r in rs):.2f}"
              f" declined={sum(r['declined'] for r in rs):3d} steps={mean(r['steps'] for r in rs):.1f}")
        print('            replies: ' + ', '.join(f'{k} {v / tot:.0%}' for k, v in cls.most_common()))
