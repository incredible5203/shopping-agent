"""The paid-run bars (v20-prep/run_lines.py) with bar 8 read on actions only: v21 instrument I8.

Why. F (v20) records its estimate as a trace entry `loop_guess`, written just before the light model's refusal.
v20-prep's bar 8 tests "the refused call sent again at once" by adjacency on raw trace positions: a refused pair
directly after the `starved` entry. A re-send after `starved` is preceded by its own `loop_guess`, so the pair sits two
places after the entry and the fault is not seen (Kevin's Codex v20 review: caught 1 of 6 injected re-sends; ignoring
`loop_guess` catches 6 of 6). The root cause: adjacency on raw positions breaks whenever a build adds a trace kind that
records an estimate rather than an action.

The change. Trace entries that record an estimate, not an action (ESTIMATES: `loop_guess`), are dropped when a trace is
read. No other bar reads them. Everything else is v20-prep/run_lines.py unchanged, which stays as it is for the
records made with it. The self-test adds two cases with `loop_guess` entries; bar8_injection.py repeats Codex's check
on recorded traces.

Reads any run folder the fork track's runner writes (summary.json, plan.json, calls.jsonl, episodes.jsonl, events/):
the fork's own eval/runNN folders and the matrix folders CELL-ARM-sSEED alike. Nothing is run and nothing is written.

For each folder: the build commit and the artifact's SHA-256 it ran, episodes, cost, the dearest episode, the most an
episode had spent when a call of the heavy model had just been paid, calls by status, and the episodes in which the
spend guard refused a call for the light model and at once for the spare model (the loop's call asks those two).

Then the bars, each PASS or FAIL over all folders given:
  1  every run is whole: it has a summary, and the runner refused no call for the run's limit
  2  no call came back with status 402 or 403 (the key or the account ran out: the wave is spoiled). Calls with
     another status than 200 are a provider's failures, which the agent retries; they are counted and shown, not judged
  3  no episode has an error, hung, cost nothing, or holds a crash in its trace
  4  every run ran the artifact named by --artifact, if one is given
  5  no episode cost more than the light line ($0.0489)
  6  no call of the heavy model was paid with more than the heavy line ($0.0377) spent after it
  7  no episode took 300 seconds or more
  8  in every episode in which the loop's call was refused: the state was recorded once (trace kind starved), by the
     refusal itself, and the refused call was not sent again at once (no refused pair directly after the entry)
Bar 8 is for a build that carries the state (v19). On an earlier build it fails by design: give --no-state to list
the same facts without judging them.

How bar 8 reads a trace. The trace records a refusal with the model and not with the kind of call, and two small
calls (note, dropped) ask the same two models as the loop. So:
  - the loop's refusal is the refused pair that the starved entry directly follows;
  - a refused pair directly after that entry is the same call sent again: a fault;
  - refused pairs later in the episode are listed and not judged: when the store turns the finish back, a note call
    can be refused and the loop, entered once more, is refused once more, one directly after the other;
  - a refused pair with no starved entry anywhere, after which the loop goes on (a turn entry follows), is a refused
    call of another kind: listed, not judged; with no turn after it, the loop's call was refused and no state was
    recorded: a fault.
--self-test runs these readings on six made-up traces and prints them.

usage: python3 -I -B v21-instruments/run_lines.py [--artifact SHA256] [--no-state] RUN_DIR [RUN_DIR ...]
       python3 -I -B v21-instruments/run_lines.py --self-test
"""
import collections
import json
import os
import sys

sys.dont_write_bytecode = True
LIGHT_LINE, HEAVY_LINE, TASK_SECONDS = 0.0489, 0.0377, 300.0
ESTIMATES = ('loop_guess',)   # trace kinds that record an estimate, not an action
args = sys.argv[1:]
artifact = args.pop(args.index('--artifact') + 1) if '--artifact' in args else ''
if '--artifact' in args and not (len(artifact) == 64 and all(c in '0123456789abcdef' for c in artifact)):
    sys.exit('--artifact must be followed by the 64 characters of a SHA-256 (is the variable empty?)')
judge_state = '--no-state' not in args
runs = [os.path.realpath(a) for a in args if not a.startswith('--') and a != artifact]
fails = collections.defaultdict(list)
totals = collections.Counter()
cost_total = 0.0
dearest_all, after_heavy_all = (0.0, ''), (0.0, '')
starved_rows = []
other_status = collections.Counter()


def actions(trace):
    return [e for e in trace if e.get('kind') not in ESTIMATES]


def refused_pairs(trace):
    out = []
    for index, event in enumerate(trace[:-1]):
        after = trace[index + 1]
        if event.get('kind') == 'spend_skip' and 'haiku' in str(event.get('model')) and after.get('kind') == 'spend_skip' \
                and 'haiku' not in str(after.get('model')) and 'sonnet' not in str(after.get('model')):
            out.append(index)
    return out


def refusals(trace):
    """What a trace says about refused pairs: (facts, faults). Faults are for a build that carries the state."""
    pairs = refused_pairs(trace)
    marks = [i for i, e in enumerate(trace) if e.get('kind') == 'starved']
    turns = [i for i, e in enumerate(trace) if e.get('kind') == 'turn']
    facts = {'pairs': len(pairs), 'marks': len(marks), 'by_refusal': False, 'again': 0, 'later': 0, 'before': 0, 'loop_went_on': False}
    faults = []
    if not pairs:
        return facts, faults
    if not marks:
        facts['loop_went_on'] = bool(turns) and turns[-1] > pairs[-1]
        facts['again'] = sum(1 for a, b in zip(pairs, pairs[1:]) if b == a + 2)
        if not facts['loop_went_on']:
            faults.append('a refused pair, no starved entry and no loop turn after it: the state was not recorded')
        return facts, faults
    mark = marks[0]
    facts['by_refusal'] = mark - 2 in pairs
    facts['again'] = int(mark + 1 in pairs)
    facts['before'] = sum(1 for p in pairs if p < mark - 2)
    facts['later'] = sum(1 for p in pairs if p > mark + 1)
    if len(marks) != 1:
        faults.append(f'the state was recorded {len(marks)} times')
    if not facts['by_refusal']:
        faults.append('the starved entry does not directly follow a refused pair')
    if facts['again']:
        faults.append('a refused pair directly after the starved entry: the call was sent again at once')
    return facts, faults


def self_test():
    light, spare = {'kind': 'spend_skip', 'model': 'anthropic/claude-haiku-5.5'}, {'kind': 'spend_skip', 'model': 'openai/gpt-6-luna'}
    mark, turn, other, end = {'kind': 'starved'}, {'kind': 'turn'}, {'kind': 'forced_buy'}, {'kind': 'end'}
    guess = {'kind': 'loop_guess', 'full': 0.0086, 'f': 0.0061, 'cost': 0.039}
    cases = [
        ('the state at the first refusal, then the finish', [turn, light, spare, mark, other, end], True),
        ('the same, the finish turned back: a note refused, then the loop refused once more', [turn, light, spare, mark, other, light, spare, light, spare, other, end], True),
        ('no state: the refused call sent three times (v18)', [turn, light, spare, light, spare, light, spare, other, end], False),
        ('the state, and the call sent again at once', [turn, light, spare, mark, light, spare, other, end], False),
        ('a refused call of another kind, the loop goes on', [turn, light, spare, turn, turn, other, end], True),
        ('the state recorded twice', [turn, light, spare, mark, other, light, spare, mark, end], False),
        ('F: an estimate before the refusal, then the finish', [turn, guess, light, spare, mark, other, end], True),
        ('F: the state, then the call sent again at once after its own estimate', [turn, guess, light, spare, mark, guess, light, spare, other, end], False),
    ]
    good = 0
    for name, trace, want in cases:
        facts, faults = refusals(actions(trace))
        ok = (not faults) == want
        good += ok
        print('ok ' if ok else 'BAD', name, '| passes bar 8:', not faults, '|', facts, faults or '')
    print('passed', good, 'of', len(cases))
    sys.exit(0 if good == len(cases) else 1)


if '--self-test' in sys.argv:
    self_test()

for run in runs:
    name = os.path.basename(run)
    if not os.path.exists(run + '/summary.json'):
        fails[1].append(f'{name}: no summary.json (the run did not finish)')
        print(f'{name}: NOT WHOLE (no summary.json)')
        continue
    summary, plan = json.load(open(run + '/summary.json')), json.load(open(run + '/plan.json'))
    shas = sorted({v[1] for v in plan.get('artifacts', {}).values()})
    if summary.get('refused_by_limit'):
        fails[1].append(f"{name}: {summary['refused_by_limit']} calls refused by the run's limit")
    if artifact and shas != [artifact]:
        fails[4].append(f'{name}: ran {shas}')
    status = collections.Counter()
    for line in open(run + '/calls.jsonl'):
        status[json.loads(line).get('status')] += 1
    if status.get(402) or status.get(403):
        fails[2].append(f'{name}: calls by status {dict(status)}')
    other_status.update({k: v for k, v in status.items() if k not in (200, 402, 403)})
    episodes, dearest, after_heavy, starved = 0, 0.0, 0.0, 0
    for line in open(run + '/episodes.jsonl'):
        ep = json.loads(line)
        episodes += 1
        label = f"{name} {ep['task'][:40]}"
        cost = ep.get('cost_usd') or 0.0
        path = f"{run}/events/{ep['slot']}-{ep['task']}.json"
        trace = [e for e in json.load(open(path)) if isinstance(e, dict)] if os.path.exists(path) else []
        trace = actions(trace)
        kinds = collections.Counter(e.get('kind') for e in trace)
        if ep.get('error') or ep.get('hung') or cost <= 0 or kinds.get('crash') or not trace:
            fails[3].append(f"{label}: error {ep.get('error')!r}, hung {ep.get('hung')}, cost ${cost:.4f}, crash events {kinds.get('crash', 0)}, trace {'read' if trace else 'missing'}")
        if cost > LIGHT_LINE:
            fails[5].append(f'{label}: ${cost:.4f}')
        if (ep.get('wall_seconds') or 0) >= TASK_SECONDS:
            fails[7].append(f"{label}: {ep.get('wall_seconds')} seconds")
        spent, most = 0.0, 0.0
        for row in next((e.get('model') or [] for e in trace if e.get('kind') == 'calls'), []):
            spent += row.get('usd') or 0.0
            if 'sonnet' in str(row.get('model')) and (row.get('usd') or 0) > 0:
                most = max(most, spent)
        if most > HEAVY_LINE:
            fails[6].append(f'{label}: ${most:.4f} spent when a heavy call had just been paid')
        dearest, after_heavy = max(dearest, cost), max(after_heavy, most)
        if cost > dearest_all[0]:
            dearest_all = (cost, label)
        if most > after_heavy_all[0]:
            after_heavy_all = (most, label)
        facts, faults = refusals(trace)
        if facts['pairs']:
            pairs = refused_pairs(trace)
            marks = [i for i, e in enumerate(trace) if e.get('kind') == 'starved']
            passes = [i for i, e in enumerate(trace) if e.get('kind') == 'code_pass']
            end = next((e for e in trace if e.get('kind') == 'end'), {})
            left = trace[marks[0]].get('left') if marks else None
            ran = bool(passes) and (not marks or passes[-1] > marks[0])
            verdict = ep.get('verdict') or {}
            if marks or not facts['loop_went_on']:
                starved += 1
            row = (label, facts['pairs'], facts['marks'], 'yes' if facts['by_refusal'] else 'no', facts['again'], facts['later'], facts['before'],
                   'the loop went on' if facts['loop_went_on'] else 'no loop turn after', ran, left, trace[pairs[0]].get('at'), end.get('at'),
                   'ordered' if ep.get('orders') else 'declined' if ep.get('declines') else 'no ending', verdict.get('category'), cost)
            starved_rows.append(row)
            if judge_state and faults:
                fails[8].append(f'{label}: ' + '; '.join(faults))
    totals['runs'] += 1
    totals['episodes'] += episodes
    totals['calls'] += sum(status.values())
    totals['starved'] += starved
    cost_total += summary.get('spent_usd') or 0.0
    print(f"{name}: build {str(summary.get('build'))[:9]}, artifact {', '.join(s[:8] for s in shas)}; episodes {episodes}; cost ${summary.get('spent_usd') or 0:.4f}; "
          f"dearest episode ${dearest:.4f}; most spent after a heavy call ${after_heavy:.4f}; calls {dict(status)}; loop call refused in {starved} episodes")

print(f"\nall: runs {totals['runs']} of {len(runs)} given; episodes {totals['episodes']}; calls {totals['calls']}; cost ${cost_total:.4f}")
print(f"     calls with another status than 200, 402 or 403 (a provider's failures; not judged): {dict(other_status) or 'none'}")
print(f'     dearest episode ${dearest_all[0]:.4f} ({dearest_all[1]}); most spent when a heavy call had just been paid ${after_heavy_all[0]:.4f} ({after_heavy_all[1]})')
print(f"\nepisodes with a refused pair (light model, then spare model): {len(starved_rows)}; of them with the loop's call refused: {totals['starved']}")
for row in starved_rows:
    print('   %s: refused pairs %d; starved entries %d, directly after a refused pair: %s; sent again at once %d; refused pairs later %d, earlier %d; %s; '
          'pass by code after the state %s; steps left %s; first refusal at %s s, end at %s s; %s (%s); cost $%.4f' % row)
NAMES = {1: 'every run is whole and no call was refused by a run\'s limit', 2: 'no call with status 402 or 403',
         3: 'no episode with an error, hung, without cost or with a crash', 4: f'every run ran artifact {artifact[:12]}…' if artifact else 'the artifact (no --artifact given: not judged)',
         5: f'no episode above ${LIGHT_LINE}', 6: f'no heavy call paid with more than ${HEAVY_LINE} spent after it', 7: 'no episode of 300 seconds or more',
         8: 'a refused loop call: state recorded once by the refusal, not sent again at once' if judge_state else 'a refused loop call (--no-state: listed, not judged)'}
print('\nbars')
for number in range(1, 9):
    skipped = (number == 4 and not artifact) or (number == 8 and not judge_state)
    print(f"   {number}  {'----' if skipped else 'FAIL' if fails[number] else 'PASS'}  {NAMES[number]}")
    for line in fails[number][:12]:
        print(f'            {line}')
ok = not any(fails.values())
print('\nresult:', 'every bar judged passes' if ok else 'A BAR FAILS: stop and trace it before going on')
sys.exit(0 if ok else 1)
