"""What the plan model sends back, per arm: words before the JSON, size, cost, and what the plan holds.

Reads the recorded model calls of run folders CELL-ARM-sSEED (cells A to D) under roots given as ROOT:ARM. A plan
reply is a call whose prompt begins with the planner's first words. Per arm: how many replies carry words before
the JSON object and how many characters; output tokens and cost of the call; picks per plan and picks with a hint;
on tasks with a held-back need, how often a pick that came with a hint, among the first three, is the held-back
property (the hint rule's precision), and how often the property is among the first two and first three picks.
Also per arm: cart judgments on the heavy model, heavy calls the guard refused, needs heard, passes, the labels the
code left out of the question order (trace plan_unlisted), and the replies in which the model used reasoning tokens.

usage: python3 -I -B plan_replies.py ROOT:ARM [ROOT:ARM ...] [--seeds DIGITS]
"""
import collections
import glob
import json
import os
import re
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, '/work/_tensor/oro/private/oro/tests')
import r20_replica_world as RW  # noqa: E402

args = sys.argv[1:]
seeds = None
if '--seeds' in args:
    i = args.index('--seeds')
    seeds = set(args[i + 1])
    del args[i:i + 2]
STORE = RW.Store.get()
names = lambda label, need: RW.SubjectShopper._names(label, need) != 'none'
HEAD = 'You choose the questions a shopping agent sends'
print('arm              plans   words before the JSON   median chars   output tokens   plan cost   picks   with a hint | need tasks: hinted pick in first three is the need   need in first two / three picks | '
      'heavy judgments   refused heavy calls   needs heard   passed   labels the code left out   replies that used reasoning tokens')
for spec in args:
    root, arm = spec.rsplit(':', 1)
    c = collections.Counter()
    pre_chars = []
    for run in sorted(glob.glob(f'{root.rstrip("/")}/*-{arm}-s[0-9]')):
        cell, _, seed = os.path.basename(run).rsplit('-', 2)
        if cell not in ('A', 'B', 'C', 'D') or (seeds and seed[1:] not in seeds) or not os.path.exists(run + '/summary.json'):
            continue
        for line in open(run + '/calls.jsonl'):
            if HEAD not in line[:8000]:
                continue
            r = json.loads(line)
            try:
                text = r['response']['choices'][0]['message']['content'] or ''
                usage = r['response'].get('usage') or {}
            except Exception:
                continue
            at = text.find('{"ask"') if '{"ask"' in text else text.find('{')
            before = text[:max(at, 0)].strip()
            c['plans'] += 1
            c['pre'] += len(before) > 20
            if len(before) > 20:
                pre_chars.append(len(before))
            c['out'] += usage.get('completion_tokens') or 0
            c['reasoned'] += ((usage.get('completion_tokens_details') or {}).get('reasoning_tokens') or 0) > 0
            c['usd_milli'] += round(1e6 * (r.get('cost') or 0))
        for line in open(run + '/episodes.jsonl'):
            ep = json.loads(line)
            task = ep['task']
            trace = [e for e in json.load(open(f"{run}/events/{ep['slot']}-{task}.json")) if isinstance(e, dict)]
            world = json.load(open(f"{run}/worlds/{ep['slot']}-{task}.json"))
            calls = next((e.get('model') or [] for e in trace if e.get('kind') == 'calls'), [])
            plan = next((e for e in trace if e.get('kind') == 'plan'), None) or {}
            picks = [(str(p.get('label') or ''), bool(str(p.get('hint') or '').strip())) for p in plan.get('ask') or [] if isinstance(p, dict)]
            c['episodes'] += 1
            c['passed'] += bool(ep['verdict'].get('correct'))
            c['picks'] += len(picks)
            c['hinted'] += sum(h for _, h in picks)
            c['heavy'] += sum(1 for x in calls if str(x.get('call')).startswith('check') and 'sonnet' in str(x.get('model')))
            c['refused'] += sum(1 for e in trace if e.get('kind') == 'spend_skip')
            c['own'] += sum(1 for e in trace if e.get('kind') == 'plan_unlisted')
            needs = STORE.tasks[task].get('hidden_needs') or []
            for need in needs:
                texts = {need.get('reveal', '')} | set((need.get('reveals') or {}).keys())
                value = str(need.get('value') or '').lower()
                c['needs'] += 1
                c['heard'] += any(x in texts or (value and value in str(x).lower()) for x in world.get('replies') or [])
                c['need_top2'] += any(names(l, need) for l, _ in picks[:2])
                c['need_top3'] += any(names(l, need) for l, _ in picks[:3])
            if needs:
                for l, h in picks[:3]:
                    if h:
                        c['hint_top3'] += 1
                        c['hint_top3_need'] += any(names(l, need) for need in needs)
    if not c['plans']:
        continue
    pre_chars.sort()
    n = c['plans']
    print(f"{spec.split('/')[-1]:15s} {n:5d}   {c['pre']:5d} ({c['pre'] / n:4.0%})          {(pre_chars[len(pre_chars) // 2] if pre_chars else 0):6d}         {c['out'] / n:6.0f}        {c['usd_milli'] / n / 1e6:.4f}    {c['picks'] / max(c['episodes'], 1):4.2f}     {c['hinted'] / max(c['episodes'], 1):4.2f}     | "
          f"{c['hint_top3_need']:3d} of {c['hint_top3']:3d} ({c['hint_top3_need'] / max(c['hint_top3'], 1):4.0%})                          {c['need_top2']:3d} / {c['need_top3']:3d} of {c['needs']:3d}            | "
          f"{c['heavy']:5d}             {c['refused']:5d}              {c['heard']:3d} of {c['needs']:3d}    {c['passed']:3d} of {c['episodes']:3d}        {c['own']:3d}                        {c['reasoned']:3d}")
