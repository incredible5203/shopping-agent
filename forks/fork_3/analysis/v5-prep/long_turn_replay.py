"""R4 of the fork_3 v5 plan: long-task loop turns of the light model, sent again at cheaper reasoning settings, with the
tool calls chosen compared against the recorded turn.

The turns are every light-model call in the given run folders' calls.jsonl that carries tools and no reasoning field
(the agent sends none on a task of 60 steps or more: `_v15_effort_due`). A fixed sample (seed 0) of SAMPLE turns,
stratified by run folder in proportion to its count, is replayed. Each is sent with the recorded body (messages,
tools, tool_choice, max_tokens, temperature) and one reasoning setting:
- low:     {"effort": "low", "exclude": true}
- off:     {"enabled": false}
- control: no reasoning field, as recorded (a subset of CONTROL turns), the measure of chance; reported only.

A turn agrees when the set of its tool calls (name and arguments, the arguments parsed and key-sorted) equals the
recorded set; agreement on names alone is reported beside it. A call is invalid when its arguments do not parse as a
JSON object or its name is not one of the request's tools.

Modes: --list (nothing sent), --probe SETTING (one call, to see what the response shows), --run (all), --read (the
summary from OUT_DIR/replay.jsonl). The key is read from the key file and is never printed or written.

usage: python3 -I -B long_turn_replay.py OUT_DIR KEY_FILE LIMIT_USD [--list | --probe SETTING | --run | --read] RUN_DIR [RUN_DIR ...]
"""
import collections
import glob
import json
import os
import random
import re
import statistics
import sys
import time
import urllib.error
import urllib.request

args = sys.argv[1:]
mode = next((a for a in args if a in ('--list', '--probe', '--run', '--read')), '--list')
probe = args[args.index('--probe') + 1] if mode == '--probe' else None
args = [a for i, a in enumerate(args) if a not in ('--list', '--probe', '--run', '--read') and not (mode == '--probe' and i > 0 and args[i - 1] == '--probe')]
out_dir, key_file, limit = args[0], args[1], float(args[2])
runs = args[3:]
URL = 'https://openrouter.ai/api/v1/chat/completions'
KEY_PATTERN = re.compile(r'sk-or-[A-Za-z0-9_-]{8,}')
LIGHT = 'anthropic/claude-haiku-5.5'
SAMPLE, CONTROL, WORST = 100, 25, 0.008
SETTINGS = {'low': {'effort': 'low', 'exclude': True}, 'off': {'enabled': False}, 'control': None}


def calls_of(message):
    out = []
    for c in (message or {}).get('tool_calls') or []:
        f = (c or {}).get('function') or {}
        try:
            a = json.loads(f.get('arguments') or '{}')
            ok = isinstance(a, dict)
        except ValueError:
            a, ok = f.get('arguments'), False
        out.append((f.get('name'), json.dumps(a, sort_keys=True) if ok else None))
    return out


turns = []
for run in runs:
    path = os.path.join(run, 'calls.jsonl')
    for line in open(path):
        r = json.loads(line)
        q = r.get('request') or {}
        if r.get('model') != LIGHT or not q.get('tools') or 'reasoning' in q:
            continue
        resp = r.get('response') if isinstance(r.get('response'), dict) else {}
        msg = ((resp.get('choices') or [{}])[0] or {}).get('message') or {}
        usage = resp.get('usage') or {}
        turns.append(dict(name=f"{os.path.basename(run.rstrip('/'))}:{r['episode'].split(':', 1)[1]}#{r['call']}", run=os.path.basename(run.rstrip('/')),
                          body={k: q[k] for k in ('messages', 'tools', 'tool_choice', 'max_tokens', 'temperature') if k in q},
                          calls=calls_of(msg), cost=float(r.get('cost') or 0.0), seconds=float(r.get('elapsed') or 0.0),
                          thought=((usage.get('completion_tokens_details') or {}).get('reasoning_tokens'))))
by_run = collections.defaultdict(list)
for t in turns:
    by_run[t['run']].append(t)
rng = random.Random(0)
sample = []
for run in sorted(by_run):
    k = round(SAMPLE * len(by_run[run]) / len(turns))
    sample += rng.sample(by_run[run], min(k, len(by_run[run])))
control = rng.sample(sample, min(CONTROL, len(sample)))
jobs = [(t, s) for t in sample for s in ('low', 'off')] + [(t, 'control') for t in control]
print(f'long-task light turns {len(turns)} in {len(by_run)} folders; sample {len(sample)} {dict(collections.Counter(t["run"] for t in sample))}; '
      f'control {len(control)}; calls {len(jobs)}; worst ${WORST * len(jobs):.2f}; limit ${limit:.2f}')
if mode == '--list':
    sys.exit(0)


def send(key, t, setting):
    body = dict(t['body'], model=LIGHT, usage={'include': True})
    if SETTINGS[setting] is not None:
        body['reasoning'] = SETTINGS[setting]
    request = urllib.request.Request(URL, data=json.dumps(body).encode(), method='POST',
                                     headers={'Authorization': 'Bearer ' + key, 'Content-Type': 'application/json'})
    began = time.monotonic()
    try:
        with urllib.request.urlopen(request, timeout=120) as reply:
            status, data = reply.status, json.loads(reply.read().decode())
    except urllib.error.HTTPError as error:
        status, data = error.code, {'error': error.read().decode()[:400]}
    except Exception as error:
        status, data = None, {'error': repr(error)[:400]}
    usage = data.get('usage') if isinstance(data, dict) else None
    choice = ((data.get('choices') or [{}])[0] or {}) if isinstance(data, dict) else {}
    row = dict(turn=t['name'], setting=setting, status=status, seconds=round(time.monotonic() - began, 2),
               cost=float((usage or {}).get('cost') or 0.0), out=(usage or {}).get('completion_tokens'),
               thought=((usage or {}).get('completion_tokens_details') or {}).get('reasoning_tokens'),
               finish=choice.get('finish_reason'), calls=calls_of(choice.get('message') or {}),
               error=data.get('error') if isinstance(data, dict) else None)
    line = json.dumps(row, ensure_ascii=False)
    assert not KEY_PATTERN.search(line)
    return row, line


os.makedirs(out_dir, exist_ok=True)
if mode == '--probe':
    key = open(key_file).read().strip()
    row, line = send(key, sample[0], probe)
    print(line[:600])
    sys.exit(0)

log = os.path.join(out_dir, 'replay.jsonl')
rows = []
if mode == '--run':
    key = open(key_file).read().strip()
    spent = 0.0
    for t, setting in jobs:
        if spent + WORST > limit:
            print(f'stopped at the limit: ${spent:.4f} spent')
            break
        row, line = send(key, t, setting)
        spent += row['cost']
        with open(log, 'a') as handle:
            handle.write(line + '\n')
        rows.append(row)
    print(f'calls made {len(rows)}; spent ${spent:.4f}')
else:
    rows = [json.loads(line) for line in open(log)]

by_name = {t['name']: t for t in turns}
tools_of = {t['name']: {(tool.get('function') or {}).get('name') for tool in t['body']['tools']} for t in turns}
print(f'\nrecorded turns of the sample: cost median ${statistics.median(t["cost"] for t in sample):.4f}, '
      f'seconds median {statistics.median(t["seconds"] for t in sample):.1f}, thinking tokens median '
      f'{statistics.median((t["thought"] or 0) for t in sample):.0f}')
summary = {}
for setting in ('low', 'off', 'control'):
    mine = [r for r in rows if r['setting'] == setting]
    if not mine:
        continue
    paired = {r['turn'] for r in rows if r['setting'] == 'low' and r['status'] == 200} & {r['turn'] for r in rows if r['setting'] == 'off' and r['status'] == 200}
    ok = [r for r in mine if r['status'] == 200 and (setting == 'control' or r['turn'] in paired)]
    agree = names = invalid = invalid_new = 0
    for r in ok:
        t = by_name[r['turn']]
        got = [tuple(c) for c in r['calls']]
        want = [tuple(c) for c in t['calls']]
        agree += set(got) == set(want)
        names += sorted(n for n, _ in got) == sorted(n for n, _ in want)
        bad = [c for c in got if c[1] is None or c[0] not in tools_of[r['turn']]]
        bad_rec = [c for c in want if c[1] is None or c[0] not in tools_of[r['turn']]]
        invalid += bool(bad)
        invalid_new += bool(bad) and not bad_rec
    n = len(ok)
    summary[setting] = dict(calls=len(mine), answered=n, agree=agree, agree_share=round(agree / n, 3) if n else None,
                            names=names, names_share=round(names / n, 3) if n else None, invalid_turns=invalid, invalid_not_in_recorded=invalid_new,
                            cost_median=round(statistics.median(r['cost'] for r in ok), 5) if ok else None,
                            seconds_median=round(statistics.median(r['seconds'] for r in ok), 2) if ok else None,
                            thinking_median=statistics.median((r['thought'] or 0) for r in ok) if ok else None,
                            finish=dict(collections.Counter(r['finish'] for r in mine)), spent=round(sum(r['cost'] for r in mine), 4))
    print(f'{setting:8s} {json.dumps(summary[setting])}')
print(f'\ntotal spent ${sum(r["cost"] for r in rows):.4f} over {len(rows)} calls')
for setting in ('low', 'off'):
    s = summary.get(setting)
    if s:
        if s['answered'] < 60:
            print(f'REGISTERED BAR, {setting}: {s["answered"]} paired turns, under the 60 needed -> not decided')
            continue
        enters = s['agree_share'] is not None and s['agree_share'] >= 0.90 and s['invalid_not_in_recorded'] == 0
        print(f'REGISTERED BAR, {setting}: agreement {s["agree_share"]} (needs >= 0.90), new invalid calls {s["invalid_not_in_recorded"]} (needs 0) -> '
              f'{"ENTERS" if enters else "does not enter"}')
with open(os.path.join(out_dir, 'summary.json'), 'w') as handle:
    json.dump(summary, handle, indent=1)
