"""The bars of the v19 brief read from paid run folders: whole runs, answered calls, the spend lines, starved episodes.

Reads any run folder the fork track's runner writes (summary.json, plan.json, calls.jsonl, episodes.jsonl, events/):
the fork's own eval/runNN folders and the matrix folders CELL-ARM-sSEED alike. Nothing is run and nothing is written.

For each folder: the build commit and the artifact's SHA-256 it ran, episodes, cost, the dearest episode, the most an
episode had spent when a call of the heavy model had just been paid, calls by status, and the episodes in which the
spend guard refused the loop's call (a refusal for the light model followed at once by one for the spare model).

Then the bars, each PASS or FAIL over all folders given:
  1  every run is whole: it has a summary, and the runner refused no call for the run's limit
  2  no call came back with status 402 or 403 (the key or the account ran out: the wave is spoiled). Calls with
     another status than 200 are a provider's failures, which the agent retries; they are counted and shown, not judged
  3  no episode has an error, hung, cost nothing, or holds a crash in its trace
  4  every run ran the artifact named by --artifact, if one is given
  5  no episode cost more than the light line ($0.0489)
  6  no call of the heavy model was paid with more than the heavy line ($0.0377) spent after it
  7  no episode took 300 seconds or more
  8  in every episode with a refused loop call: the state was recorded once (trace kind starved), and the refused call
     was not sent again at once (no second refusal directly after the first)
Bar 8 is for a build that carries the state (v19). On an earlier build it fails by design: give --no-state to list
the same facts without judging them. A later refusal in the same episode is no fault: when the store turns the
finish back, the loop is entered once more and its call is refused once more.

The trace records a refusal with the model and not with the kind of call. The loop's call asks the light model and
then the spare one, and so do two small calls (note, dropped). A refused call of those two kinds would be counted
here as the loop's; none is in the records read so far. It shows as a refusal with no starved entry, after which
the loop goes on.

usage: python3 -I -B run_lines.py [--artifact SHA256] [--no-state] RUN_DIR [RUN_DIR ...]
"""
import collections
import json
import os
import sys

sys.dont_write_bytecode = True
LIGHT_LINE, HEAVY_LINE, TASK_SECONDS = 0.0489, 0.0377, 300.0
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


def refused_pairs(trace):
    out = []
    for index, event in enumerate(trace[:-1]):
        after = trace[index + 1]
        if event.get('kind') == 'spend_skip' and 'haiku' in str(event.get('model')) and after.get('kind') == 'spend_skip' \
                and 'haiku' not in str(after.get('model')) and 'sonnet' not in str(after.get('model')):
            out.append(index)
    return out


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
        pairs = refused_pairs(trace)
        if pairs:
            starved += 1
            marks = [i for i, e in enumerate(trace) if e.get('kind') == 'starved']
            passes = [i for i, e in enumerate(trace) if e.get('kind') == 'code_pass']
            end = next((e for e in trace if e.get('kind') == 'end'), {})
            left = trace[marks[0]].get('left') if marks else None
            ran = bool(passes) and (not marks or passes[-1] > marks[0])
            again = sum(1 for a, b in zip(pairs, pairs[1:]) if b == a + 2)
            first = trace[pairs[0]].get('at')
            verdict = ep.get('verdict') or {}
            row = (label, len(pairs), again, len(marks), ran, left, first, end.get('at'), 'ordered' if ep.get('orders') else 'declined' if ep.get('declines') else 'no ending',
                   verdict.get('category'), cost)
            starved_rows.append(row)
            if judge_state and not (len(marks) == 1 and again == 0):
                fails[8].append(f'{label}: state recorded {len(marks)} times, loop call refused {len(pairs)} times ({again} at once after another)')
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
print(f"\nepisodes in which the guard refused the loop's call: {totals['starved']}")
for row in starved_rows:
    print('   %s: loop call refused %d times (%d at once after another); state recorded %d times; pass by code after it %s; steps left %s; first refusal at %s s, end at %s s; %s (%s); cost $%.4f' % row)
NAMES = {1: 'every run is whole and no call was refused by a run\'s limit', 2: 'no call with status 402 or 403',
         3: 'no episode with an error, hung, without cost or with a crash', 4: f'every run ran artifact {artifact[:12]}…' if artifact else 'the artifact (no --artifact given: not judged)',
         5: f'no episode above ${LIGHT_LINE}', 6: f'no heavy call paid with more than ${HEAVY_LINE} spent after it', 7: 'no episode of 300 seconds or more',
         8: 'a refused loop call: state recorded once, not sent again at once' if judge_state else 'a refused loop call (--no-state: listed, not judged)'}
print('\nbars')
for number in range(1, 9):
    skipped = (number == 4 and not artifact) or (number == 8 and not judge_state)
    print(f"   {number}  {'----' if skipped else 'FAIL' if fails[number] else 'PASS'}  {NAMES[number]}")
    for line in fails[number][:12]:
        print(f'            {line}')
ok = not any(fails.values())
print('\nresult:', 'every bar judged passes' if ok else 'A BAR FAILS: stop and trace it before going on')
sys.exit(0 if ok else 1)
