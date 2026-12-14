"""What an episode does after the spend guard refuses the loop's call.

For finding F3 of the v18 review (f3-root-cause.md). Reads run folders CELL-ARM-sSEED, each run once.

The trace records a refusal (kind spend_skip) with the model, the spend and the call's estimate, not with the kind
of call. The loop's call is one of three kinds whose second model is the spare one (loop, note, dropped), so a
refusal for the light model followed at once by one for the spare model is taken as the loop's; where the first
such pair has another estimate than the next (a note written while the conversation is trimmed), the next is
taken. Episodes where only another light call was refused are listed apart.

For each episode with a refused loop call: the line in force, the spend, the estimate and the room at the first
refusal, what the loop's last paid call cost and how much of its prompt came from the cache, the clock at the
first refusal and at the end, the refused attempts, whether the pass by code ran, and how the episode ended.

For baskets declined after a refusal, each part's accepted listings (the replica's labels: single-line orders
judged correct) are looked up in the store's record of the episode: in the cart when the finish refused it,
opened, shown in a result, or never shown.

Parts: 1 the episodes; 2 totals by kind of task; 3 the gate of the pass by code; 4 the declined baskets, part by
part; 5 by line; 6 the spend of every episode read against its line.

usage: python3 -I -B money_stops.py [--list] ROOT [ROOT ...]
       arms cap10, capl and v18 have the $0.0489 line for the light model, wide has the source's $0.078;
       ctl and wide are the source's functions with the fork's guard and hold no pass by code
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
listing = '--list' in args
args = [a for a in args if a != '--list']
STORE = RW.Store.get()
PID = re.compile(r'p-[0-9a-f]{12}')
LINE = collections.defaultdict(lambda: 0.0377, {'cap10': 0.0489, 'capl': 0.0489, 'v18': 0.0489, 'wide': 0.078})
NO_PASS = {'ctl', 'wide'}
ROOM = 0.004


def accepted_of(task):
    out = set()
    for key, entry in ((STORE.tasks[task].get('labels') or {}).get('orders') or {}).items():
        lines = json.loads(key)
        if entry.get('category') == 'correct' and len(lines) == 1:
            out.add(lines[0][0])
    return out


def skipped(e, name):
    return e.get('kind') == 'spend_skip' and name in str(e.get('model'))


seen, rows, others, episodes, spends = set(), [], [], collections.Counter(), collections.defaultdict(list)
for root in args:
    for run in sorted(glob.glob(root.rstrip('/') + '/*-s[0-9]*')):
        real = os.path.realpath(run)
        if real in seen or not os.path.isdir(run) or not os.path.exists(run + '/summary.json'):
            continue
        seen.add(real)
        cell, arm, seed = os.path.basename(run).rsplit('-', 2)
        for line in open(run + '/episodes.jsonl'):
            ep = json.loads(line)
            path = f"{run}/events/{ep['slot']}-{ep['task']}.json"
            if not os.path.exists(path):
                continue
            n = ep['task'].count('+') + 1
            episodes[n > 1] += 1
            spends[arm].append(ep.get('cost_usd') or 0)
            trace = [e for e in json.load(open(path)) if isinstance(e, dict)]
            light = [i for i, e in enumerate(trace) if skipped(e, 'haiku')]
            if not light:
                continue
            pairs = [i for i in light if i + 1 < len(trace) and skipped(trace[i + 1], 'gpt-6-luna')]
            if not pairs:
                others.append((arm, cell, seed, ep['task'][:12], len(light)))
                continue
            guess = lambda i: trace[i].get('guess') or 0
            first = next((a for a, b in zip(pairs, pairs[1:]) if abs(guess(b) - guess(a)) <= 0.05 * max(guess(a), 1e-9)), pairs[0])
            pairs = [i for i in pairs if i >= first]
            e0, after = trace[first], [e for e in trace[first:] if e.get('kind') not in ('spend_skip', 'calls', 'end')]
            kinds = [e.get('kind') for e in after]
            calls = next((e.get('model') or [] for e in trace if e.get('kind') == 'calls'), [])
            loops = [c for c in calls if c.get('call') == 'loop' and c.get('usd')]
            end = next((e for e in trace if e.get('kind') == 'end'), {})
            brief = next((e.get('brief') or {} for e in trace if e.get('kind') == 'brief'), {})
            v = ep.get('verdict') or {}
            if n > 1:
                d = (v.get('details') or [{}])[0]
                goals, declined = sum(p['category'] == 'correct' for p in d.get('parts') or []), bool(d.get('declined'))
            else:
                goals, declined = int(bool(v.get('correct'))), bool(ep.get('declines'))
            world = json.load(open(f"{run}/worlds/{ep['slot']}-{ep['task']}.json"))
            state, cart = [], []
            if n > 1 and declined:
                shown, opened = set(), set()
                for call, obs in zip(world.get('canonical_calls') or [], world.get('canonical_observations') or []):
                    if call.get('name') == 'find_goods':
                        shown |= set(PID.findall(json.dumps(obs)))
                    elif call.get('name') in ('detail_product', 'contrast_products'):
                        opened |= set(PID.findall(json.dumps(call.get('args') or {})))
                cart = next((e.get('lines') or [] for e in after if e.get('kind') == 'short_cart_refused'), [])
                for task in ep['task'].split('+'):
                    acc = accepted_of(task)
                    state.append('in the cart' if acc & set(cart) else 'opened' if acc & opened else 'shown' if acc & shown else 'never shown')
            last = loops[-1] if loops else {}
            rows.append(dict(arm=arm, cell=cell, seed=seed, task=ep['task'], n=n, line=LINE[arm], cost=e0.get('cost') or 0, guess=guess(first), at=e0.get('at') or 0, end=end.get('at') or 0,
                             cost_end=trace[pairs[-1]].get('cost') or 0, before=sum(1 for i in light if i < first), steps=len(world.get('calls') or []), limit=world.get('max_steps') or 0,
                             last=last.get('usd') or 0, cached=(last.get('cached') or 0) / max(last.get('in') or 0, 1), tries=len(pairs), code='code_pass' in kinds,
                             hunted=any(e.get('kind') == 'hunt_fits' for e in trace[:first]), goals=goals, declined=declined, state=state, cart=len(cart), after=kinds,
                             pass_at=next((e.get('at') or 0 for e in after if e.get('kind') == 'code_pass'), 0),
                             whole=n > 1 and brief.get('budget') is not None and brief.get('budget_scope') == 'total'))
med = lambda xs: sorted(xs)[len(xs) // 2] if xs else 0
print(f"episodes read: {episodes[False]} of one item, {episodes[True]} baskets; with a refused loop call: {sum(r['n'] == 1 for r in rows)} and {sum(r['n'] > 1 for r in rows)};"
      f" with another light call refused and the loop's never: {len(others)}")
for o in others:
    print(f"   another light call only: {o[0]} {o[1]} {o[2]} {o[3]} ({o[4]} refusals)")
if listing:
    print('\n1. the episodes (line, spend, estimate and room at the first refusal of the loop\'s call, its last paid call and the cached share of that call\'s prompt, seconds at the refusal and at the end,'
          ' steps of the limit, refused attempts, other light calls refused before it)')
    for r in sorted(rows, key=lambda r: (r['n'], r['arm'], r['task'], r['seed'])):
        print(f"   {r['arm']:6s} {r['cell']:3s} {r['seed']} {r['task'][:12]} ${r['line']:.4f} ${r['cost']:.4f} ${r['guess']:.4f} ${r['line'] - r['cost']:.4f} ${r['last']:.4f} {r['cached']:4.0%} {r['at']:4.0f} {r['end']:4.0f} {r['steps']:3d}/{r['limit']:<3d} {r['tries']:2d} {r['before']:1d}"
              f" {'code pass' if r['code'] else '         '} {'declined' if r['declined'] else 'ordered '} {r['goals']}/{r['n']} {'order budget' if r['whole'] else '            '} {' '.join(k for k in r['after'] if k != 'code_pass')[:60]}")
print('\n2. totals (the estimate, room and cost figures leave out the arm at the source\'s limits)')
for label, pick in (('one item', lambda r: r['n'] == 1), ('baskets', lambda r: r['n'] > 1)):
    rs = [r for r in rows if pick(r)]
    if not rs:
        continue
    own = [r for r in rs if r['arm'] != 'wide']
    early = [r for r in rs if r['at'] < 150]
    print(f"   {label}: {len(rs)} episodes; the estimate at the first refusal ${med([r['guess'] for r in own]):.4f} (median), the loop's last paid call ${med([r['last'] for r in own]):.4f}"
          f" with {med([r['cached'] for r in own]):.0%} of its prompt from the cache, the estimate {med([r['guess'] / max(r['last'], 1e-9) for r in own]):.1f} times that cost, room left ${med([r['line'] - r['cost'] for r in own]):.4f}"
          f" or {med([(r['line'] - r['cost']) / max(r['last'], 1e-9) for r in own]):.1f} such calls; refused attempts {med([r['tries'] for r in rs])} (median), {max(r['tries'] for r in rs)} at most")
    print(f"      refused before 150 seconds: {len(early)}, and they then waited {med([r['end'] - r['at'] for r in early]):.0f} seconds (median) to the end; steps left at the end {med([r['limit'] - r['steps'] for r in rs])} (median)")
    held = [r for r in rs if r['arm'] not in NO_PASS]
    print(f"      in arms that hold the pass by code: {len(held)} episodes, the pass ran in {sum(r['code'] for r in held)}; all {len(rs)}: ended declined {sum(r['declined'] for r in rs)}, ordered {sum(not r['declined'] for r in rs)};"
          f" goals met {sum(r['goals'] for r in rs)} of {sum(r['n'] for r in rs)}; whole tasks met {sum(r['goals'] == r['n'] for r in rs)}"
          + (f"; a budget for the whole order in force in {sum(r['whole'] for r in rs)}" if label == 'baskets' else ''))
held = [r for r in rows if r['arm'] not in NO_PASS]
tight = [r for r in held if r['line'] - r['cost_end'] < ROOM]
print(f"\n3. the gate of the pass by code, in the {len(held)} episodes of arms that hold it: room under ${ROOM} when the loop ended in {len(tight)}, and the pass ran in {sum(r['code'] for r in tight)} of them;"
      f" room of ${ROOM} or more in {len(held) - len(tight)}, and the pass ran in {sum(r['code'] for r in held if r not in tight)} of them")
ran = [r for r in held if r['code']]
print(f"   where it ran: the loop's call first refused at {', '.join(str(round(r['at'])) for r in ran)} seconds, the pass began at {', '.join(str(round(r['pass_at'])) for r in ran)}, the episode ended at {', '.join(str(round(r['end'])) for r in ran)}")
lost = [r for r in rows if r['n'] > 1 and r['declined']]
parts = collections.Counter(s for r in lost for s in r['state'])
worst = collections.Counter('never shown' if 'never shown' in r['state'] else 'shown' if 'shown' in r['state'] else 'opened' if 'opened' in r['state'] else 'all in the cart' for r in lost)
short = collections.Counter(sum(s != 'in the cart' for s in r['state']) for r in lost)
print(f'\n4. the {len(lost)} baskets declined after a refusal: {sum(len(r["state"]) for r in lost)} parts, {sum(r["cart"] for r in lost)} lines in their carts')
print(f"   parts with an accepted listing in the cart: {parts['in the cart']}; without one: its accepted listing opened {parts['opened']}, shown in a result and not opened {parts['shown']}, never shown {parts['never shown']}")
print(f'   baskets by the number of parts without one: {dict(sorted(short.items()))}; by the worst such part: {dict(worst)}')
print(f"   baskets by the number of parts with no line in the cart: {dict(sorted(collections.Counter(r['n'] - r['cart'] for r in lost).items()))}, {sum(r['n'] - r['cart'] for r in lost)} parts in all;"
      f" lines held that are not an accepted listing: {sum(r['cart'] - r['state'].count('in the cart') for r in lost)}")
clean = [r for r in lost if r['cart'] == r['state'].count('in the cart')]
print(f"   baskets whose every held line is an accepted listing: {len(clean)}; they lack {dict(sorted(collections.Counter(r['n'] - r['cart'] for r in clean).items()))} lines, whose accepted listing was:"
      f" {dict(collections.Counter(s for r in clean for s in r['state'] if s != 'in the cart'))}; refused before 150 seconds: {sum(r['at'] < 150 for r in clean)};"
      f" in arms that hold the pass by code: {sum(r['arm'] not in NO_PASS for r in clean)}; with a budget for the whole order: {sum(r['whole'] for r in clean)}")
print(f"   the value search had run before the refusal in {sum(r['hunted'] for r in lost)} of them; refused before 150 seconds: {sum(r['at'] < 150 for r in lost)}; steps left at the end {med([r['limit'] - r['steps'] for r in lost])} (median);"
      f" a budget for the whole order in force in {sum(r['whole'] for r in lost)}; arms without the pass by code: {sum(r['arm'] in NO_PASS for r in lost)}")
print('\n5. baskets by line (the light model\'s)')
for line in sorted({r['line'] for r in rows if r['n'] > 1}):
    rs = [r for r in rows if r['n'] > 1 and r['line'] == line]
    print(f"   ${line:.4f}: {len(rs)} baskets; room at the first refusal ${med([r['line'] - r['cost'] for r in rs]):.4f} (median), estimate ${med([r['guess'] for r in rs]):.4f}; first refused at {min(r['at'] for r in rs):.0f} to {max(r['at'] for r in rs):.0f} seconds"
          f" ({sum(r['at'] < 150 for r in rs)} before 150); declined {sum(r['declined'] for r in rs)}; whole tasks met {sum(r['goals'] == r['n'] for r in rs)}; by arm {dict(collections.Counter(r['arm'] for r in rs))}")
print('\n6. the spend of every episode read against its line')
for arm in sorted(spends):
    over = [c for c in spends[arm] if c > LINE[arm]]
    print(f"   {arm:6s} line ${LINE[arm]:.4f}: {len(spends[arm])} episodes, the dearest ${max(spends[arm]):.4f}, above the line {len(over)}")
