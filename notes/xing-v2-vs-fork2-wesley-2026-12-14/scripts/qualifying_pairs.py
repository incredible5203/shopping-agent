"""Qualifying episodes of several agents on the same suite, side by side by task: passed or failed and how, the
questions asked and the answers, the cart lines written and the steps. Reads the public records as saved by
qualifying_fetch.py: AGENT_DIR/qualifying-problems.json and AGENT_DIR/episodes/TASK-VALIDATOR-VERDICT.json.

usage: python3 -I -B qualifying_pairs.py AGENT_DIR [AGENT_DIR ...]
"""
import glob
import json
import os
import re
import sys

dirs = sys.argv[1:]
PID = re.compile(r'p-[0-9a-f]{12}')
results = {}
for d in dirs:
    name = os.path.basename(d.rstrip('/'))
    probs = json.load(open(os.path.join(d, 'qualifying-problems.json')))
    for g in probs.get('generated_results') or []:
        v = g['identity']['validator_hotkey'][:8]
        for it in g['items']['items']:
            results.setdefault(it['item_id'], {}).setdefault(name, []).append((v, it.get('verdict_status') == 'passed', it.get('step_count')))
names = [os.path.basename(d.rstrip('/')) for d in dirs]
print('suite: ' + ', '.join(f"{n} {json.load(open(os.path.join(d, 'qualifying-problems.json'))).get('suite_id')}" for n, d in zip(names, dirs)))
print('passes of runs: ' + ', '.join(f"{n} {sum(ok for t in results.values() for _, ok, _ in t.get(n, []))} of {sum(len(t.get(n, [])) for t in results.values())}" for n in names))
print('\n== tasks any of them failed (runs passed of runs made) ==')
for task in sorted(results):
    row = results[task]
    if all(ok for n in names for _, ok, _ in row.get(n, [])):
        continue
    print(f"   {task}: " + '; '.join(f"{n} {sum(ok for _, ok, _ in row.get(n, []))} of {len(row.get(n, []))}" for n in names))
print('\n== the episodes saved for those tasks ==')
for task in sorted(results):
    files = [f for d in dirs for f in sorted(glob.glob(os.path.join(d, 'episodes', task + '-*.json')))]
    if not files:
        continue
    print(f'   {task}')
    for f in files:
        fb = json.load(open(f))
        name = os.path.basename(os.path.dirname(os.path.dirname(f)))
        asked, lines = [], []
        for step in fb.get('interaction') or []:
            for c in step.get('calls') or []:
                args = c.get('args') or {}
                text = json.dumps(args)
                if step.get('shopper_message') is not None or any(isinstance(v, str) and '?' in v for v in args.values()):
                    question = next((v for v in args.values() if isinstance(v, str)), '')
                    asked.append((question, str(step.get('shopper_message') or c.get('observation'))))
                elif PID.search(text) and re.search('quantity|cart|basket|count', (c.get('tool_name') or '') + text, re.I) and not re.search('detail|contrast|line_up|compare|inspect|open|offer', c.get('tool_name') or '', re.I):
                    lines.append(PID.search(text).group(0))
        validator = os.path.basename(f).split('-')[2]
        print(f"      {name:10s} {validator} {'passed' if fb.get('passed') else 'FAILED'} {str(fb.get('failure_category') or ''):18s} steps {fb.get('step_count'):3d} {fb.get('termination_code')}; cart lines written: {' -> '.join(lines) or 'none'}")
        for question, answer in asked:
            print(f"           asked: {question[:110]}")
            print(f"           heard: {answer[:110]}")
