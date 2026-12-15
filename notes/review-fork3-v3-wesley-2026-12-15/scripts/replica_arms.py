"""The replica judges of XING v2 and fork_3 v0-v3 (and any other arm linked in the root), counted as a race counts
them: a one-item task passes or fails, and a basket passes only when every goal is right (a race pays a run 1 or 0;
race 53's 3,600 episodes hold no other reward). Beside that, the goals-correct count the judges used, and every
declined basket with the lines its cart still held when it declined (from the store's own answers to the cart
writes, in the world record).

usage: python3 -I -B replica_arms.py ROOT ARM [ARM ...]      (ROOT holds CELL-ARM-s0 run folders, cells A-D and K2-K5)
"""
import glob
import json
import os
import re
import sys

root, arms = sys.argv[1], sys.argv[2:]
PID = re.compile(r'p-[0-9a-f]{12}')
print('arm     one-item passed of 120 (judged pairs: passed of judged)   baskets complete of 33 (K2 / K3 / K4 / K5)   goals correct of 129   one-item + complete baskets of 153')
declined = []
for arm in arms:
    one = judged = one_ok = 0
    complete = {}
    goals = goals_ok = 0
    for run in sorted(glob.glob(os.path.join(root, f'*-{arm}-s0'))):
        cell = os.path.basename(run).split('-')[0]
        for line in open(os.path.join(run, 'episodes.jsonl')):
            e = json.loads(line)
            v = e.get('verdict') or {}
            if not cell.startswith('K'):
                one += 1
                judged += v.get('category') != 'unjudged'
                one_ok += bool(v.get('correct'))
                continue
            detail = (v.get('details') or [{}])[0] if isinstance((v.get('details') or [{}])[0], dict) else {}
            parts = detail.get('parts') or []
            n = len(e['task'].split('+'))
            goals += n
            goals_ok += sum(p.get('category') == 'correct' for p in parts)
            complete[cell] = complete.get(cell, 0) + bool(v.get('correct'))
            if detail.get('declined'):
                world = glob.glob(os.path.join(run, 'worlds', '*' + e['task'] + '*.json'))
                held = {}
                if world:
                    w = json.load(open(world[0]))
                    for call, obs in zip(w.get('calls') or [], w.get('canonical_observations') or []):
                        ids = PID.findall(json.dumps(call.get('args') or {}))
                        if ids and isinstance(obs, dict) and 'qty' in obs and obs.get('id') == ids[0]:
                            held[ids[0]] = obs['qty']
                declined.append((arm, cell, e['task'], n, sum(1 for q in held.values() if q), e.get('cost_usd') or 0.0))
    c = sum(complete.values())
    print(f"{arm:7s} {one_ok:3d} ({one_ok} of {judged} judged)                                {c:3d} ({' / '.join(str(complete.get(k, 0)) for k in ('K2', 'K3', 'K4', 'K5'))})"
          f"                              {goals_ok:3d}                    {one_ok + c:3d}")
print('\ndeclined baskets: arm, cell, task, goals, lines the cart held at the decline, episode cost')
for d in declined:
    print(f'   {d[0]:7s} {d[1]:3s} {d[2][:60]:60s} goals {d[3]}  lines held {d[4]}  ${d[5]:.4f}')
