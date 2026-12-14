"""Report on the condition matrix: arms compared cell by cell on the replica, paired on tasks and shopper seeds.

Reads run folders named CELL-ARM-sSEED under the root given (made by run_cell.sh): episodes.jsonl (verdicts, cost),
worlds/ (the store's record of every call) and events/ (the agent's trace). For one-item cells it places every
failed episode at the stage where the accepted listing was lost (never shown; shown, not opened; opened, not
carted; carted, not ordered), using the replica's own labels: a task's accepted listings are those whose
single-unit order real episodes passed. Hearing is the share of a task's held-back needs the shopper revealed.

Parts: 1 passes per cell and arm; 2 paired differences between consecutive arms; 3 failure classes and stages;
4 hearing, messages, steps, cost, model use, guard events, soft crashes; 5 baskets by goal.

Only finished runs are read (those with a summary.json). --seeds 01 keeps the runs of those shopper seeds.

usage: python3 -I -B matrix_report.py RUN_ROOT [--seeds DIGITS] [ARM ...]      (arms in the order to compare; default: all found)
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

root = sys.argv[1].rstrip('/')
SEEDS = None
if '--seeds' in sys.argv:
    at = sys.argv.index('--seeds')
    SEEDS = set(sys.argv[at + 1])
    del sys.argv[at:at + 2]
STORE = RW.Store.get()
PID = re.compile(r'p-[0-9a-f]{12}')
STAGES = ['never shown', 'shown, not opened', 'opened, not carted', 'carted, not ordered']


def accepted_of(task):
    labels = (STORE.tasks[task].get('labels') or {}).get('orders') or {}
    out = set()
    for key, entry in labels.items():
        lines = json.loads(key)
        if entry.get('category') == 'correct' and len(lines) == 1:
            out.add(lines[0][0])
    return out


def heard_needs(task, replies):
    needs = STORE.tasks[task].get('hidden_needs') or []
    got = 0
    for need in needs:
        texts = {need.get('reveal', '')} | set((need.get('reveals') or {}).keys())
        value = str(need.get('value') or '').lower()
        if any(r in texts or (value and value in str(r).lower()) for r in replies):
            got += 1
    return len(needs), got


rows, goals = [], []
for run in sorted(glob.glob(root + '/*-s[0-9]*')):
    if not os.path.isdir(run):
        continue
    cell, arm, seed = os.path.basename(run).rsplit('-', 2)
    if SEEDS is not None and seed[1:] not in SEEDS:
        continue
    if not os.path.exists(run + '/summary.json'):      # a run still in flight is left out
        continue
    for line in open(run + '/episodes.jsonl') if os.path.exists(run + '/episodes.jsonl') else []:
        ep = json.loads(line)
        task = ep['task']
        wpath = f"{run}/worlds/{ep['slot']}-{task}.json"
        epath = f"{run}/events/{ep['slot']}-{task}.json"
        world = json.load(open(wpath)) if os.path.exists(wpath) else {}
        trace = [e for e in (json.load(open(epath)) if os.path.exists(epath) else []) if isinstance(e, dict)]
        kinds = collections.Counter(e.get('kind') for e in trace)
        calls = (next((e for e in trace if e.get('kind') == 'calls'), {}) or {}).get('model') or []
        heavy = collections.Counter(c.get('call') for c in calls if 'sonnet' in (c.get('model') or ''))
        light = collections.Counter(c.get('call') for c in calls if 'sonnet' not in (c.get('model') or ''))
        log = collections.Counter(e.get('kind') for e in world.get('shopper_log') or [])
        base = dict(cell=cell, arm=arm, seed=seed, task=task, cost=ep.get('cost_usd') or 0.0, error=bool(ep.get('error')), hung=bool(ep.get('hung')), wall=ep.get('wall_seconds') or 0.0,
                    steps=len(world.get('calls') or ep.get('world_calls') or []), msgs=len(world.get('messages') or []),
                    confused=log['confused'], pacing=log['pacing'], soft=kinds['soft_crash'], plan_light=kinds['plan_light'], spend_skip=kinds['spend_skip'],
                    heavy_plan=heavy['plan'], light_plan=light['plan'], heavy_judge=heavy['check.judges'], light_judge=light['check.judges'],
                    fallback=len(world.get('fallbacks') or []) + len(world.get('unrecorded_details') or []), kinds=kinds)
        if '+' in task:
            detail = (ep['verdict'].get('details') or [{}])[0]
            parts = detail.get('parts') or []
            judged = {p.get('task'): p.get('category') for p in parts}
            # every goal of the basket counts, also in a basket that was declined or has no order: such a basket has no
            # part verdicts, and its goals are not correct (until December 13, 22:30 UTC these goals were left out of the pairs)
            parts = [{'task': t, 'category': judged.get(t, 'no order')} for t in task.split('+')]
            base.update(correct=bool(ep['verdict'].get('correct')), category=ep['verdict'].get('category'), n_goals=len(task.split('+')),
                        goals_ok=sum(p.get('category') == 'correct' for p in parts), declined=bool(detail.get('declined')), parts=parts)
            needs = heard = 0
            for part in world.get('parts') or []:      # the basket's own replies: its parts' worlds do not receive the messages
                n, h = heard_needs(part['task'], world.get('replies') or [])
                needs, heard = needs + n, heard + h
            base.update(needs=needs, heard=heard)
            goals.append(base)
            continue
        acc = accepted_of(task)
        shown, opened, carted = set(), set(), set()
        for call, obs in zip(world.get('canonical_calls') or [], world.get('canonical_observations') or []):
            name, args = call.get('name'), call.get('args') or {}
            if name == 'find_goods':
                shown |= set(PID.findall(json.dumps(obs)))
            elif name in ('detail_product', 'contrast_products'):
                opened |= set(PID.findall(json.dumps(args)))
            elif name == 'put_quantity':
                carted |= set(PID.findall(json.dumps(args)))
        ordered = {l['id'] for o in (world.get('orders') or ep.get('orders') or [])[-1:] for l in o.get('lines') or []}
        category = ep['verdict'].get('category')
        correct = bool(ep['verdict'].get('correct'))
        declined = bool(world.get('declines') or ep.get('declines')) and not ordered
        stage = ''
        if not correct and acc:
            stage = 'carted, not ordered' if acc & carted else 'opened, not carted' if acc & opened else 'shown, not opened' if acc & shown else 'never shown'
        needs, heard = heard_needs(task, world.get('replies') or [])
        ending = 'correct' if correct else 'declined' if declined else category
        base.update(correct=correct, category=category, ending=ending, stage=stage, declined=declined, needs=needs, heard=heard,
                    decline_correct=((STORE.tasks[task].get('labels') or {}).get('decline') or {}).get('category') == 'correct',
                    cheapest=bool(((STORE.tasks[task].get('labels') or {}).get('rules') or {}).get('cheapest')),
                    shown=len(shown), opened=len(opened))
        rows.append(base)

arms = sys.argv[2:] or sorted({r['arm'] for r in rows + goals})
cells = sorted({r['cell'] for r in rows})
mean = lambda xs: sum(xs) / len(xs) if xs else float('nan')


def sign_p(b, c):
    n, k = b + c, min(b, c)
    if n == 0:
        return 1.0
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n)


print(f'runs under {root}: one-item episodes {len(rows)}, baskets {len(goals)}; arms {arms}; errors {sum(r["error"] for r in rows + goals)}, hung {sum(r["hung"] for r in rows + goals)}, soft crashes {sum(r["soft"] for r in rows + goals)}')
print('\n== 1. one-item cells: passes per run (each seed), the pooled pass rate, and [the rate among judged episodes; unjudged per 30] ==')
print('   (an order is unjudged when no real episode and no validated rule judges it; it never counts as a pass)')
print('   cell  ' + ''.join(f'{a:>34s}' for a in arms))
for cell in cells + ['ALL', 'B,C,D']:
    out = [f'   {cell:5s}']
    for a in arms:
        rs = [r for r in rows if (cell == 'ALL' or r['cell'] == cell or (cell == 'B,C,D' and r['cell'] in 'BCD')) and r['arm'] == a]
        per = [f"{sum(r['correct'] for r in rs if r['seed'] == s)}/{sum(1 for r in rs if r['seed'] == s)}" for s in sorted({r['seed'] for r in rs})] if len(cell) == 1 else []
        judged = [r for r in rs if r['category'] != 'unjudged']
        out.append(f"{' '.join(per):>12s} {mean([r['correct'] for r in rs]):6.1%} [{mean([r['correct'] for r in judged]):5.1%}; {30 * (len(rs) - len(judged)) / len(rs):3.1f}]" if rs else f"{'-':>33s}")
    print(' '.join(out))
print('\n   the same task with the two seeds, same arm: episodes that passed with one seed and failed with the other (of the pairs)')
for cell in cells:
    out = [f'   {cell:5s}']
    for a in arms:
        ks = collections.defaultdict(dict)
        for r in rows:
            if r['cell'] == cell and r['arm'] == a:
                ks[r['task']][r['seed']] = r['correct']
        pairs = [v for v in ks.values() if len(v) >= 2]
        out.append(f"{sum(len(set(v.values())) > 1 for v in pairs):>20d}/{len(pairs):<3d}         ")
    print(' '.join(out))

print('\n== 2. paired on task and seed: each arm against the arm before it (wins / losses, two-sided sign test) ==')
for i in range(1, len(arms)):
    a, b = arms[i - 1], arms[i]
    print(f'   {b} against {a}')
    tw = tl = 0
    tally = []
    for cell in cells:
        ka = {(r['seed'], r['task']): r['correct'] for r in rows if r['cell'] == cell and r['arm'] == a}
        kb = {(r['seed'], r['task']): r['correct'] for r in rows if r['cell'] == cell and r['arm'] == b}
        both = sorted(set(ka) & set(kb))
        win = sum(kb[k] and not ka[k] for k in both)
        loss = sum(ka[k] and not kb[k] for k in both)
        tw, tl = tw + win, tl + loss
        ja = {(r['seed'], r['task']) for r in rows if r['cell'] == cell and r['arm'] == a and r['category'] != 'unjudged'}
        jb = {(r['seed'], r['task']) for r in rows if r['cell'] == cell and r['arm'] == b and r['category'] != 'unjudged'}
        jw = sum(kb[k] and not ka[k] for k in both if k in ja and k in jb)
        jl = sum(ka[k] and not kb[k] for k in both if k in ja and k in jb)
        z = (win - loss) / math.sqrt(win + loss) if win + loss else 0.0
        tally.append((cell, win, loss, jw, jl))
        print(f'      cell {cell}: pairs {len(both):3d}; {b} only {win:2d}, {a} only {loss:2d}; net {win - loss:+3d} ({(win - loss) / max(len(both), 1):+.1%}); z = {z:+.2f}; p = {sign_p(win, loss):.2f}   | both judged: {jw} / {jl}')
    for label, pick in (('all cells', lambda c: True), ('race-like cells B, C, D', lambda c: c in 'BCD')):
        w, l = sum(t[1] for t in tally if pick(t[0])), sum(t[2] for t in tally if pick(t[0]))
        jw, jl = sum(t[3] for t in tally if pick(t[0])), sum(t[4] for t in tally if pick(t[0]))
        print(f'      {label}: {b} only {w}, {a} only {l}; net {w - l:+d}; z = {((w - l) / math.sqrt(w + l) if w + l else 0.0):+.2f}; p = {sign_p(w, l):.3f}   | both judged: {jw} / {jl}, z = {((jw - jl) / math.sqrt(jw + jl) if jw + jl else 0.0):+.2f}')
    gw = gl = gp = 0
    for cell in sorted({g['cell'] for g in goals}):
        ka = {(g['seed'], g['task'], p['task']): p.get('category') == 'correct' for g in goals if g['cell'] == cell and g['arm'] == a for p in g['parts']}
        kb = {(g['seed'], g['task'], p['task']): p.get('category') == 'correct' for g in goals if g['cell'] == cell and g['arm'] == b for p in g['parts']}
        both = set(ka) & set(kb)
        gp += len(both)
        gw += sum(kb[k] and not ka[k] for k in both)
        gl += sum(ka[k] and not kb[k] for k in both)
    if gp:
        print(f'      basket goals (K cells): pairs {gp}; {b} only {gw}, {a} only {gl}; net {gw - gl:+d}; z = {((gw - gl) / math.sqrt(gw + gl) if gw + gl else 0.0):+.2f}')
    rw, rl = sum(t[1] for t in tally if t[0] in 'BCD') + gw, sum(t[2] for t in tally if t[0] in 'BCD') + gl
    aw, al = sum(t[1] for t in tally) + gw, sum(t[2] for t in tally) + gl
    print(f'      THE RULE: race-like cells B, C, D and basket goals: {b} only {rw}, {a} only {rl}; net {rw - rl:+d}; z = {((rw - rl) / math.sqrt(rw + rl) if rw + rl else 0.0):+.2f}'
          f'   | every cell and basket goals: {aw} / {al}; z = {((aw - al) / math.sqrt(aw + al) if aw + al else 0.0):+.2f}')
    na = {(r['cell'], r['seed'], r['task']): (r['needs'], r['heard']) for r in rows if r['arm'] == a and r['needs']}
    nb = {(r['cell'], r['seed'], r['task']): (r['needs'], r['heard']) for r in rows if r['arm'] == b and r['needs']}
    common = set(na) & set(nb)
    if common:
        print(f'      held-back needs heard on the same episodes: {b} {sum(nb[k][1] for k in common)} of {sum(nb[k][0] for k in common)}, {a} {sum(na[k][1] for k in common)} of {sum(na[k][0] for k in common)}; episodes where {b} heard more {sum(nb[k][1] > na[k][1] for k in common)}, fewer {sum(nb[k][1] < na[k][1] for k in common)}')
if len(arms) > 2:
    a, b = arms[0], arms[-1]
    tw = tl = 0
    for cell in cells:
        ka = {(r['seed'], r['task']): r['correct'] for r in rows if r['cell'] == cell and r['arm'] == a}
        kb = {(r['seed'], r['task']): r['correct'] for r in rows if r['cell'] == cell and r['arm'] == b}
        both = sorted(set(ka) & set(kb))
        tw += sum(kb[k] and not ka[k] for k in both)
        tl += sum(ka[k] and not kb[k] for k in both)
    print(f'   {b} against {a}, all cells: {b} only {tw}, {a} only {tl}; net {tw - tl:+d}; p = {sign_p(tw, tl):.3f}')

print('\n== 3. how episodes ended, per 30 episodes (pooled seeds) ==')
ends = ['correct', 'declined', 'request_not_met', 'needs_not_found', 'not_the_best_option', 'process_requirement_missed', 'did_not_finish', 'unjudged']
print('   cell  arm      ' + ''.join(f'{e[:14]:>15s}' for e in ends) + '    wrong declines   declines on decline-correct tasks')
for cell in cells + ['ALL']:
    for a in arms:
        rs = [r for r in rows if (cell == 'ALL' or r['cell'] == cell) and r['arm'] == a]
        if not rs:
            continue
        k = 30 / len(rs)
        c = collections.Counter(r['ending'] for r in rs)
        other = sum(v for e, v in c.items() if e not in ends)
        print(f"   {cell:5s} {a:8s} " + ''.join(f'{c[e] * k:15.1f}' for e in ends) + f"    {sum(r['declined'] and not r['decline_correct'] for r in rs) * k:8.1f}        {sum(r['declined'] and r['decline_correct'] for r in rs) * k:8.1f}" + (f'   other {other * k:.1f}' if other else ''))
print('\n   failed episodes on tasks with an accepted listing: where it was lost, per 30 episodes')
print('   cell  arm      ' + ''.join(f'{s:>22s}' for s in STAGES) + '     of the failures: cheapest-rule tasks')
for cell in cells + ['ALL']:
    for a in arms:
        rs = [r for r in rows if (cell == 'ALL' or r['cell'] == cell) and r['arm'] == a]
        if not rs:
            continue
        k = 30 / len(rs)
        c = collections.Counter(r['stage'] for r in rs if r['stage'])
        print(f"   {cell:5s} {a:8s} " + ''.join(f'{c[s] * k:22.1f}' for s in STAGES) + f"     {sum(1 for r in rs if r['stage'] and r['cheapest']) * k:6.1f}")

print('\n== 4. hearing, messages, steps, cost, models ==')
print('   cell  arm       held-back needs heard   messages   confused/pacing replies   steps   listings shown / opened   cost mean (max)    plan heavy   judge heavy/light   plan_light  spend_skip  fallbacks')
for cell in cells + ['ALL']:
    for a in arms:
        rs = [r for r in rows if (cell == 'ALL' or r['cell'] == cell) and r['arm'] == a]
        if not rs:
            continue
        n = len(rs)
        print(f"   {cell:5s} {a:8s}   {sum(r['heard'] for r in rs):3d} of {sum(r['needs'] for r in rs):3d} ({sum(r['heard'] for r in rs) / max(sum(r['needs'] for r in rs), 1):4.0%})      {mean([r['msgs'] for r in rs]):4.2f}        {mean([r['confused'] for r in rs]):4.2f} / {mean([r['pacing'] for r in rs]):4.2f}           {mean([r['steps'] for r in rs]):5.1f}      {mean([r['shown'] for r in rs]):5.1f} / {mean([r['opened'] for r in rs]):4.1f}          {mean([r['cost'] for r in rs]):.4f} ({max(r['cost'] for r in rs):.4f})"
              f"     {sum(r['heavy_plan'] > 0 for r in rs) / n:4.0%}        {sum(r['heavy_judge'] for r in rs):3d} / {sum(r['light_judge'] for r in rs):3d}          {sum(r['plan_light'] for r in rs):3d}        {sum(r['spend_skip'] for r in rs):3d}       {sum(r['fallback'] > 0 for r in rs):3d}")

if goals:
    print('\n== 5. baskets: goals correct of goals, baskets complete, hearing ==')
    print('   cell  arm       baskets   complete   goals correct        declined   needs heard     steps    cost mean (max)   plan heavy   plan_light  spend_skip')
    for cell in sorted({g['cell'] for g in goals}):
        for a in arms:
            gs = [g for g in goals if g['cell'] == cell and g['arm'] == a]
            if not gs:
                continue
            print(f"   {cell:5s} {a:8s}   {len(gs):4d}      {sum(g['correct'] for g in gs):3d}      {sum(g['goals_ok'] for g in gs):3d} of {sum(g['n_goals'] for g in gs):3d} ({sum(g['goals_ok'] for g in gs) / max(sum(g['n_goals'] for g in gs), 1):4.0%})     {sum(g['declined'] for g in gs):3d}      {sum(g['heard'] for g in gs):2d} of {sum(g['needs'] for g in gs):2d}       {mean([g['steps'] for g in gs]):5.1f}    {mean([g['cost'] for g in gs]):.4f} ({max(g['cost'] for g in gs):.4f})"
                  f"      {sum(g['heavy_plan'] > 0 for g in gs) / len(gs):4.0%}        {sum(g['plan_light'] for g in gs):3d}        {sum(g['spend_skip'] for g in gs):3d}")
        for i in range(1, len(arms)):
            a, b = arms[i - 1], arms[i]
            ka = {(g['seed'], g['task'], p['task']): p.get('category') == 'correct' for g in goals if g['cell'] == cell and g['arm'] == a for p in g['parts']}
            kb = {(g['seed'], g['task'], p['task']): p.get('category') == 'correct' for g in goals if g['cell'] == cell and g['arm'] == b for p in g['parts']}
            both = set(ka) & set(kb)
            win, loss = sum(kb[k] and not ka[k] for k in both), sum(ka[k] and not kb[k] for k in both)
            if both:
                print(f'         goals paired, {b} against {a}: pairs {len(both)}; {b} only {win}, {a} only {loss}; net {win - loss:+d}; p = {sign_p(win, loss):.2f}')
print('\nepisodes by arm: longest in seconds, how many ran past 170 seconds (the agent winds down at 175), how many cost more than the ceiling of $0.0377')
for a in arms:
    rs = [r for r in rows + goals if r['arm'] == a]
    if rs:
        print(f"   {a:8s} episodes {len(rs):5d}; longest {max(r['wall'] for r in rs):6.1f}; past 170 s: {sum(r['wall'] > 170 for r in rs)}; above the ceiling: {sum(r['cost'] > 0.0377 for r in rs)} (largest {max(r['cost'] for r in rs):.4f})")
soft = collections.Counter((r['arm'], e) for r in rows + goals for e in [1] if r['soft'])
if soft:
    print('\nsoft crashes by arm (episodes with one or more):', dict(collections.Counter(r['arm'] for r in rows + goals if r['soft'])))
