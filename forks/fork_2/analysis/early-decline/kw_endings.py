"""The paid test of section 9: how the baskets ended, per arm and cell, read from the agents' own traces.

For early-decline-root-cause-2026-12-15.md, section 9. Reads run folders CELL-ARM-sSEED (run_cell_ed.sh), and, for
comparison, any other run folders given (for example the four-listing K4/K6 cells of the same arms).

For each basket:
  steps and the world's max_steps; the ending (the world's termination code); the verdict of the runner;
  refused calls (the check before calls, `spend_skip`); loop refusals, a refusal for the light model followed at once
  by one for the spare model (the pair a refused loop call leaves; the `note` and `dropped` calls share it, as Wesley's
  money_stops.py notes); v21's cached-prefix estimates (`loop_guess`: the full estimate and F's); holds of the model's
  decline; loop calls (the light model's paid `loop` calls); the cost and the clock at the end; the part of the code
  that issued the last step.
  starved  a loop refusal happened and `finish` issued the last step, a decline
  model's  a decline issued by the model's own call (run_calls)
  early    a decline with under 70% of max_steps used

  attempts the model's own decline calls (turns calling `pass_request`, or `ConcludeTask` with `no_order`), whether or
           not the code let them through
  capped   calls the runner itself refused because the run's budget could not reserve them (calls.jsonl `capped`);
           the agent sees them as failed calls. A basket with one is set apart: its ending is the test's, not the arm's
  light plan  the fork's plan made on the light model because the heavy one did not fit (`plan_light`)

Per arm and cell, over the baskets without a capped call: baskets; correct; declined; early declines by cause; starved
endings at any step; baskets with a loop refusal or any refusal; baskets where the model tried to decline, and its
attempts; light plans; medians of loop calls, cost, end clock and steps. Then the registered expectations E1-E3.

usage: python3 -I -B kw_endings.py RUN_ROOT [RUN_ROOT ...]
"""
import collections
import glob
import json
import os
import statistics
import sys

sys.dont_write_bytecode = True
EARLY = 0.70
LIGHT = 'anthropic/claude-haiku-5.5'
SPARE = 'openai/gpt-6-luna'


def med(xs, digits=4):
    return round(statistics.median(xs), digits) if xs else '-'


def read_runs(roots):
    seen = set()
    for root in roots:
        for folder in sorted(glob.glob(os.path.join(root, '*'))):
            if not os.path.exists(os.path.join(folder, 'episodes.jsonl')):
                continue
            name = os.path.basename(folder)
            cell, rest = name.split('-', 1)
            arm = rest.rsplit('-s', 1)[0]
            capped = collections.Counter()
            if os.path.exists(os.path.join(folder, 'calls.jsonl')):
                for x in open(os.path.join(folder, 'calls.jsonl')):
                    row = json.loads(x)
                    if row.get('capped'):
                        capped[row.get('episode')] += 1
            for ep in (json.loads(x) for x in open(os.path.join(folder, 'episodes.jsonl'))):
                task, slot = ep['task'], ep['slot']
                if task.count('+') < 2:
                    continue
                events = os.path.join(folder, 'events', f'{slot}-{task}.json')
                world = os.path.join(folder, 'worlds', f'{slot}-{task}.json')
                if not (os.path.exists(events) and os.path.exists(world)) or os.path.realpath(events) in seen:
                    continue
                seen.add(os.path.realpath(events))
                yield cell, arm, folder, ep, json.load(open(events)), json.load(open(world)), capped[ep.get('episode')]


def attempts_of(trace):
    out = 0
    for e in trace:
        if isinstance(e, dict) and e.get('kind') == 'turn':
            for c in e.get('calls') or []:
                name, args = str(c.get('name')), str(c.get('arguments'))
                if name == 'pass_request' or (name == 'ConcludeTask' and 'no_order' in args):
                    out += 1
    return out


def basket(cell, arm, folder, ep, trace, world, capped):
    record = next((e for e in trace if isinstance(e, dict) and e.get('kind') == 'calls'), None) or {'model': [], 'steps': []}
    end = next((e for e in trace if isinstance(e, dict) and e.get('kind') == 'end'), {})
    kinds = collections.Counter(e.get('kind') for e in trace if isinstance(e, dict))
    skips = [e for e in trace if isinstance(e, dict) and e.get('kind') == 'spend_skip']
    events = [e for e in trace if isinstance(e, dict)]
    loop_refusals = sum(1 for a, b in zip(events, events[1:]) if a.get('kind') == b.get('kind') == 'spend_skip'
                        and LIGHT in str(a.get('model')) and SPARE in str(b.get('model')))
    guesses = [e for e in trace if isinstance(e, dict) and e.get('kind') == 'loop_guess']
    srows = record['steps']
    steps, mx = len(world.get('calls') or []), world.get('max_steps') or 0
    term = world.get('termination_code')
    last = str(srows[-1][2]) if srows else ''
    verdict = ep.get('verdict') if isinstance(ep.get('verdict'), dict) else {'category': ep.get('verdict')}
    starved = loop_refusals > 0 and last.startswith('finish') and term == 'declined'
    return dict(cell=cell, arm=arm, folder=os.path.basename(folder), steps=steps, mx=mx, term=term,
                category=verdict.get('category'), correct=bool(verdict.get('correct')),
                early=term == 'declined' and mx and steps < EARLY * mx, starved=starved,
                model_decline=term == 'declined' and last.startswith('run_calls'),
                skips=len(skips), loop_refusals=loop_refusals,
                guesses=guesses, holds=kinds['decline_held'],
                loops=sum(1 for r in record['model'] if str(r.get('call')) == 'loop'),
                cost=end.get('cost') or 0.0, at=end.get('at') or 0.0, last=last, capped=capped,
                attempts=attempts_of(trace), light_plan=kinds['plan_light'])


rows = [basket(*x) for x in read_runs(sys.argv[1:])]
set_apart = [r for r in rows if r['capped']]
print(f'{len(rows)} baskets read; {len(set_apart)} set apart (the runner capped calls in them): ' +
      ', '.join(f'{r["folder"]} ({r["capped"]} calls, {r["term"]}, {r["steps"]}/{r["mx"]} steps)' for r in set_apart))
rows = [r for r in rows if not r['capped']]
groups = collections.defaultdict(list)
for r in rows:
    groups[(r['cell'], r['arm'])].append(r)
print('per cell and arm: baskets; correct; declined; early declines (starved / model\'s / other); starved endings at any step; '
      'baskets with a loop refusal; with any refused call; baskets where the model tried to decline (attempts); light plans; '
      'medians of loop calls, cost, end clock, share of max_steps')
for (cell, arm), rs in sorted(groups.items()):
    early = [r for r in rs if r['early']]
    es, em = sum(r['starved'] for r in early), sum(r['model_decline'] for r in early)
    print(f'   {cell:4s} {arm:5s} {len(rs):3d}; correct {sum(r["correct"] for r in rs):2d}; declined {sum(r["term"] == "declined" for r in rs):2d}; '
          f'early {len(early):2d} ({es} / {em} / {len(early) - es - em}); starved {sum(r["starved"] for r in rs):2d}; loop refusals {sum(r["loop_refusals"] > 0 for r in rs):2d}; any refusal {sum(r["skips"] > 0 for r in rs):2d}; '
          f'tried to decline {sum(r["attempts"] > 0 for r in rs):2d} ({sum(r["attempts"] for r in rs)}); light plans {sum(r["light_plan"] > 0 for r in rs):2d}; '
          f'loop calls {med([r["loops"] for r in rs], 1)}, cost ${med([r["cost"] for r in rs])}, end {med([r["at"] for r in rs], 0)} s, '
          f'steps {med([r["steps"] / r["mx"] for r in rs if r["mx"]], 2)}')
print('every declined basket:')
for r in sorted(rows, key=lambda r: (r['cell'], r['arm'], r['folder'])):
    if r['term'] != 'declined':
        continue
    g = r['guesses']
    gtext = f'; F estimates {len(g)} (median full ${med([x.get("full") or 0 for x in g])}, F ${med([x.get("f") or 0 for x in g])})' if g else ''
    cause = 'starved' if r['starved'] else "model's" if r['model_decline'] else 'other'
    print(f'   {r["folder"]:14s} {cause:8s} {"early" if r["early"] else "late ":5s} {r["steps"]:3d}/{r["mx"]} steps, loop calls {r["loops"]:2d}, '
          f'cost ${r["cost"]:.4f}, end {r["at"]:.0f} s, refused calls {r["skips"]} (loop refusals {r["loop_refusals"]}), decline attempts {r["attempts"]}, holds {r["holds"]}, last part {r["last"]}{gtext}')
kw = [r for r in rows if r['cell'].startswith('KW')]
if kw:
    by = {a: [r for r in kw if r['arm'] == a] for a in ('v18', 'v21', 'src')}
    s18, s21, ssrc = (sum(r['starved'] for r in by[a]) for a in ('v18', 'v21', 'src'))
    print('registered expectations (section 9), on the KW cells:')
    print(f'   E1 v18 has at least 2 starved endings: {s18} of {len(by["v18"])} -> {"met" if s18 >= 2 else "not met"}')
    print(f'   E2 v21 has fewer starved endings than v18: {s21} against {s18} -> {"met" if s21 < s18 else "not met"}')
    print(f'   E3 the source has none: {ssrc} of {len(by["src"])} -> {"met" if ssrc == 0 else "not met"}')
