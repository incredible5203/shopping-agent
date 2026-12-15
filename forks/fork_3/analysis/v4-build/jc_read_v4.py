"""Judge JC of fork_3 v4 (build-log-agent-v4.md): the C arm against v4, read as registered. Nothing is run.

The seven one-item tasks that hold a need back, cells A-D, seeds 0-3, for v4 (`f3v4`) and the arm (`f3v4c`).
- heard: a shopper reply in the world record states the task's held-back value (hidden_needs[].value or one of its
  value_variants), as a whole word; the shopper log's `hidden_need` replies are counted beside it as a cross-check;
- passes: the replica's verdict, paired by task, cell and seed; z = (arm wins - arm losses) / sqrt(wins + losses).
C enters v4 if heard rises by 4 or more of 112 and passes are not lower at z <= -2, overall and in cells C and D taken
alone. The first message's size is reported to show the change acting.

usage: python3 -I -B jc_read_v4.py JC_ROOT
"""
import collections
import gzip
import json
import math
import os
import re
import sys

root = sys.argv[1].rstrip('/')
TASKS = json.load(gzip.open('/work/_tensor/oro/private/oro/notes/qualifying-replica/data/tasks.json.gz', 'rt'))
JC = ['t-0040fbe66b', 't-108fbf1075', 't-20fcb00ff0', 't-3254025544', 't-4c419a2ae3', 't-6fd2a792df', 't-e622afe641']


def load(cell, arm, seed):
    d = os.path.join(root, f'{cell}-{arm}-s{seed}')
    out = {}
    path = os.path.join(d, 'episodes.jsonl')
    if not os.path.exists(path):
        return out
    for line in open(path):
        e = json.loads(line)
        wpath = os.path.join(d, 'worlds', f'X0-{e["task"]}.json')
        w = json.load(open(wpath)) if os.path.exists(wpath) else {}
        out[e['task']] = (e, w)
    return out


def heard(w, task):
    replies = ' '.join(str(r) for r in w.get('replies') or []).lower()
    n = 0
    for need in TASKS[task].get('hidden_needs') or []:
        values = {str(need.get('value') or '')} | set((need.get('value_variants') or {}).keys())
        n += any(v and re.search(r'\b' + re.escape(v.lower()) + r'\b', replies) for v in values)
    return n


def listed(text):
    head = re.split(r'\bwould you like\b|\bdo you (?:want|need|prefer)\b', str(text), maxsplit=1, flags=re.I)[0]
    return head.count(',') + len(re.findall(r'\bor\b', head)) + 1


def main():
    rows = []
    for cell in 'ABCD':
        for seed in range(4):
            v4, arm = load(cell, 'f3v4', seed), load(cell, 'f3v4c', seed)
            for task in JC:
                if task in v4 and task in arm:
                    rows.append((cell, seed, task, v4[task], arm[task]))
    print(f'pairs found: {len(rows)} of 112')
    missing = [(c, s) for c in 'ABCD' for s in range(4) for a in ('f3v4', 'f3v4c') if not load(c, a, s)]
    print(f'missing runs: {missing or "none"}')

    def summary(sel, label):
        h4 = sum(heard(r[3][1], r[2]) for r in sel)
        h5 = sum(heard(r[4][1], r[2]) for r in sel)
        k4 = sum(sum(q['kind'] == 'hidden_need' for q in r[3][1].get('shopper_log') or []) for r in sel)
        k5 = sum(sum(q['kind'] == 'hidden_need' for q in r[4][1].get('shopper_log') or []) for r in sel)
        p4 = sum(bool((r[3][0].get('verdict') or {}).get('correct')) for r in sel)
        p5 = sum(bool((r[4][0].get('verdict') or {}).get('correct')) for r in sel)
        wins = sum(1 for r in sel if (r[4][0]['verdict'] or {}).get('correct') and not (r[3][0]['verdict'] or {}).get('correct'))
        losses = sum(1 for r in sel if (r[3][0]['verdict'] or {}).get('correct') and not (r[4][0]['verdict'] or {}).get('correct'))
        z = (wins - losses) / math.sqrt(wins + losses) if wins + losses else 0.0
        print(f'   {label:10s} pairs {len(sel):3d} | heard v4 {h4:3d}, arm {h5:3d} (diff {h5 - h4:+d}); hidden_need replies v4 {k4}, arm {k5}'
              f' | passes v4 {p4}, arm {p5}; arm wins {wins}, losses {losses}, z {z:+.2f}')
        return h5 - h4, z

    print('\n== Heard and passes')
    dh, z_all = summary(rows, 'all')
    zs = {}
    for cell in 'ABCD':
        _, zs[cell] = summary([r for r in rows if r[0] == cell], f'cell {cell}')
    _, z_cd = summary([r for r in rows if r[0] in 'CD'], 'cells C+D')
    for task in JC:
        summary([r for r in rows if r[2] == task], task)

    print('\n== The change acting: properties named in the first message')
    for arm_i, name in ((3, 'v4'), (4, 'arm')):
        sizes = collections.Counter()
        for r in rows:
            msgs = r[arm_i][1].get('messages') or []
            if msgs:
                sizes[min(listed(msgs[0]), 4)] += 1
        print(f'   {name}: {dict(sorted(sizes.items()))} (4 means 4 or more)')

    enter = dh >= 4 and z_all > -2 and z_cd > -2 and zs['C'] > -2 and zs['D'] > -2
    print(f'\nREGISTERED RULE: heard +{dh} (needs >= 4); z all {z_all:+.2f}, C {zs["C"]:+.2f}, D {zs["D"]:+.2f}, C+D {z_cd:+.2f} (each must be > -2)'
          f' -> C {"ENTERS v4" if enter else "STAYS OUT"}')


if __name__ == '__main__':
    main()
