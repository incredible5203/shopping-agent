"""XING v2's logged episodes by the number of goals in the request: what the request reading, the question plan
and the loop cost, what was spent before the first cart judgment, how an episode's loop ended, and the sum of
rule 2a of the fork plan (fork3-plan.md, section 6.2 and section 8.1).

A call's kind is read from the head of its prompt, against the source's own constants taken by syntax tree (as
spend_by_kind.py does). A loop turn is a call that offers the store's tools. The number of goals is the number of
tasks joined in the episode's name. Only whole episodes are read (no call refused with status 402 or 403, none
capped by the runner, some spend).

The sum of rule 2a at n goals: the 90th percentile of the request reading, of the plan and of the loop's spend at
n goals, and one light cart judgment (LIGHT_JUDGMENT). The heavy model plans at n goals when the sum is within the
ceiling. Beside it stands the check as an episode meets it: what the episode has spent when its plan starts, in
place of the reading's percentile.

How a loop ended, from four figures at the episode's end: money (the spend when the last loop turn started,
against the source's own limit), steps (the world's limit less the calls made), the clock (wall seconds), and
whether the episode ordered or declined.

usage: python3 -I -B by_goals.py SOURCE RUN_ROOT [RUN_ROOT ...]     (run folders named CELL-ARM-sSEED)
"""
import ast
import collections
import glob
import json
import os
import statistics
import sys

source, roots = sys.argv[1], sys.argv[2:]
CEILING = 0.0489
LIGHT_JUDGMENT = 0.0007
tree = ast.parse(open(source, encoding='utf-8').read())
consts = {}


def fold(node):
    if isinstance(node, ast.Constant) and isinstance(node.value, (str, int, float)):
        return node.value
    if isinstance(node, ast.Name) and node.id in consts:
        return consts[node.id]
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
        a, b = fold(node.left), fold(node.right)
        return a + b if isinstance(a, str) and isinstance(b, str) else a
    if isinstance(node, ast.IfExp):
        return fold(node.body) or fold(node.orelse)
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
        return fold(node.func.value)
    return None


for n in tree.body:
    if isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name):
        v = fold(n.value)
        if v is not None:
            consts[n.targets[0].id] = v
HEAVY = consts.get('HEAVY')
SPEND_HARD = consts.get('SPEND_HARD')
head_of = lambda name: ' '.join(str(consts.get(name) or '').split())[:48]
HEADS = {head_of('BRIEF'): 'reading', head_of('KM_PLAN'): 'plan', head_of('CHECK'): 'judgment', head_of('CHECK_FIT'): 'judgment', head_of('AUDIT'): 'review'}
HEADS.pop('', None)


def text_of(message):
    c = message.get('content')
    if isinstance(c, list):
        c = ' '.join(str(p.get('text', '')) for p in c if isinstance(p, dict))
    return str(c or '')


def q(values, p):
    values = sorted(values)
    return values[min(len(values) - 1, int(p * len(values)))] if values else 0.0


med = lambda v: statistics.median(v) if v else 0.0
episodes = []
for root in roots:
    for run in sorted(glob.glob(os.path.join(root, '*-s[0-9]*/'))):
        if not os.path.exists(os.path.join(run, 'summary.json')):
            continue
        name = os.path.basename(run.rstrip('/'))
        rows_of = collections.defaultdict(list)
        for line in open(os.path.join(run, 'calls.jsonl')):
            r = json.loads(line)
            rows_of[r['episode']].append(r)
        for line in open(os.path.join(run, 'episodes.jsonl')):
            e = json.loads(line)
            rows = rows_of.get(e['episode']) or []
            if any(r.get('status') in (402, 403) or r.get('capped') for r in rows) or not sum(r.get('cost') or 0 for r in rows):
                continue
            world = {}
            path = os.path.join(run, 'worlds', e['episode'].replace(':', '-') + '.json')
            if os.path.exists(path):
                world = json.load(open(path))
            spent, cost_of, loop, turns, c1, last_turn_at, plan_out, heavy_judgments = 0.0, collections.Counter(), 0.0, 0, None, None, 0, 0
            plan_model, plan_at = None, None
            for r in rows:
                msgs = (r.get('request') or {}).get('messages') or []
                head = ' '.join(text_of(msgs[0])[:600].split()) if msgs else ''
                kind = next((k for h, k in HEADS.items() if head.startswith(h)), None)
                cost = r.get('cost') or 0.0
                if (r.get('request') or {}).get('tools'):
                    loop += cost
                    turns += 1
                    last_turn_at = spent
                elif kind:
                    cost_of[kind] += cost
                    if kind == 'judgment' and c1 is None:
                        c1 = spent
                    if kind == 'judgment' and r.get('model') == HEAVY:
                        heavy_judgments += 1
                    if kind == 'plan':
                        plan_at = spent if plan_at is None else plan_at
                        plan_model = 'heavy' if r.get('model') == HEAVY else 'light'
                        usage = (r.get('response') or {}).get('usage') if isinstance(r.get('response'), dict) else None
                        plan_out = (usage or {}).get('completion_tokens') or 0
                spent += cost
            v = e.get('verdict') if isinstance(e.get('verdict'), dict) else {}
            parts = ((v.get('details') or [{}])[0] or {}).get('parts') if isinstance((v.get('details') or [None])[0], dict) else None
            goals = len(e['task'].split('+'))
            episodes.append(dict(run=name, task=e['task'], goals=goals, spent=spent, reading=cost_of['reading'], plan=cost_of['plan'], plan_model=plan_model, plan_out=plan_out,
                                 loop=loop, turns=turns, c1=c1, plan_at=plan_at, heavy_judgments=heavy_judgments, last_turn_at=last_turn_at, passed=bool(v.get('correct')),
                                 goals_ok=sum(p.get('category') == 'correct' for p in parts) if parts else (goals if v.get('correct') else 0),
                                 steps=len(world.get('calls') or []), max_steps=world.get('max_steps'), wall=e.get('wall_seconds') or 0.0,
                                 ordered=bool(e.get('orders')), declined=bool(e.get('declines')), calls=len(rows)))

print(f'source limits: the loop runs while spend is under ${SPEND_HARD}; heavy model {HEAVY}; episodes read {len(episodes)}')
by = collections.defaultdict(list)
for e in episodes:
    by[e['goals']].append(e)

print('\n== 1. cost by the number of goals (median / 90th percentile / largest) ==')
print('   goals episodes   request reading              question plan (model; output tokens median)        loop spend                  loop turns   before the first cart judgment   with a heavy judgment   episode')
for n in sorted(by):
    g = by[n]
    three = lambda key: f"${med([e[key] for e in g]):.4f} / ${q([e[key] for e in g], 0.9):.4f} / ${max(e[key] for e in g):.4f}"
    c1 = [e['c1'] for e in g if e['c1'] is not None]
    models = collections.Counter(e['plan_model'] for e in g)
    print(f"   {n:5d} {len(g):8d}   {three('reading')}   {three('plan')} ({', '.join(f'{k} {v}' for k, v in models.most_common())}; {med([e['plan_out'] for e in g]):.0f})   {three('loop')}   "
          f"{med([e['turns'] for e in g]):5.1f}       ${med(c1):.4f} / ${q(c1, 0.9):.4f} / ${max(c1) if c1 else 0:.4f}        {sum(e['heavy_judgments'] > 0 for e in g):3d} of {len(g):3d}          {three('spent')}")

print('\n== 2. the sum of rule 2a (90th percentiles of the reading, the plan and the loop, and a light cart judgment) ==')
for n in sorted(by):
    g = by[n]
    parts = [q([e[k] for e in g], 0.9) for k in ('reading', 'plan', 'loop')]
    total = sum(parts) + LIGHT_JUDGMENT
    meds = [med([e[k] for e in g]) for k in ('reading', 'plan', 'loop')]
    at = [e['plan_at'] for e in g if e['plan_at'] is not None]
    typical = med(at) + parts[1] + parts[2] + LIGHT_JUDGMENT          # the check as an episode meets it: what it has spent when the plan starts
    print(f"   {n} goals ({len(g):3d} episodes): ${parts[0]:.4f} + ${parts[1]:.4f} + ${parts[2]:.4f} + ${LIGHT_JUDGMENT} = ${total:.4f}  -> {'the heavy model plans' if total <= CEILING + 1e-9 else 'the light model plans'}"
          f"   | with the median spend when the plan starts (${med(at):.4f}; largest ${max(at) if at else 0:.4f}) in place of the reading: ${typical:.4f} -> {'heavy' if typical <= CEILING + 1e-9 else 'light'}"
          f"   | with medians throughout: ${sum(meds) + LIGHT_JUDGMENT:.4f}"
          f"   | the check episode by episode (its own spend when the plan starts, the plan's and the loop's 90th percentiles): the heavy model plans in {sum(x + parts[1] + parts[2] + LIGHT_JUDGMENT <= CEILING + 1e-9 for x in at)} of {len(at)}"
          f"; it does while the spend at the plan's start is at most ${CEILING - parts[1] - parts[2] - LIGHT_JUDGMENT:.4f}")

print('\n== 3. how an episode ended ==')
print('   goals episodes  passed  goals correct   ordered  declined   steps used / limit (median)   steps left (median, least)   wall seconds (median, largest)   spend at the last loop turn (median, largest)   last turn at or above the limit less $0.005')
for n in sorted(by):
    g = by[n]
    left = [e['max_steps'] - e['steps'] for e in g if e['max_steps']]
    at = [e['last_turn_at'] for e in g if e['last_turn_at'] is not None]
    print(f"   {n:5d} {len(g):8d} {sum(e['passed'] for e in g):7d}  {sum(e['goals_ok'] for e in g):4d} of {n * len(g):4d}   {sum(e['ordered'] for e in g):7d} {sum(e['declined'] for e in g):9d}   "
          f"{med([e['steps'] for e in g]):6.0f} / {med([e['max_steps'] for e in g if e['max_steps']]):4.0f}                 {med(left):5.0f}, {min(left) if left else 0:4.0f}                 "
          f"{med([e['wall'] for e in g]):6.0f}, {max(e['wall'] for e in g):5.0f}                      ${med(at):.4f}, ${max(at) if at else 0:.4f}                               {sum(x >= (SPEND_HARD or 0) - 0.005 for x in at):3d}")

print('\n== 4. every basket of four goals and more ==')
for e in sorted(episodes, key=lambda e: (e['goals'], e['task'])):
    if e['goals'] < 4:
        continue
    print(f"   {e['run']:12s} goals {e['goals']} passed {str(e['passed']):5s} goals correct {e['goals_ok']} | reading ${e['reading']:.4f} plan ${e['plan']:.4f} ({e['plan_model']}, {e['plan_out']} tokens out) loop ${e['loop']:.4f} in {e['turns']} turns | "
          f"before the first judgment {('$%.4f' % e['c1']) if e['c1'] is not None else 'none'}; heavy judgments {e['heavy_judgments']} | episode ${e['spent']:.4f}; last loop turn at ${e['last_turn_at'] or 0:.4f} | "
          f"steps {e['steps']} of {e['max_steps']} | {e['wall']:.0f} s | {'ordered' if e['ordered'] else 'declined' if e['declined'] else 'neither'}")
