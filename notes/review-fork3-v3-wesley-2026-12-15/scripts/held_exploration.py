"""Why a held-back property goes unheard: never named because the agent never saw it, or seen and not chosen?

For each run of the agents named, on a task that holds a property back (the race readers' held_spread: a property
whose specific answer two or more harvested runs heard), each held-back property is placed in one class:
- heard: a reply of this run answered it;
- named, not heard: a message of this run named it, and no specific answer came;
- never named, seen before the first message: the property's words stood in a listing record or search page the
  agent had read before its first message to the shopper (a choice of what to ask);
- never named, seen only later: the words appeared after the first message (the agent had then asked already);
- never named, never seen: the words appeared in nothing the run read.
"Seen" means the property's words (lower case, underscores and hyphens as spaces) occur in an observation the store
returned. The raw public feedback bodies are read; nothing is run.

usage: python3 -I -B held_exploration.py CACHE RACE=RAW[,RAW...] [RACE=RAW...] -- AGENT[,AGENT...]
       (CACHE holds runsN.pkl as build_runs.py writes them)
"""
import collections
import glob
import gzip
import json
import os
import pickle
import re
import sys

args = sys.argv[1:]
cut = args.index('--')
cache, specs, agents = args[0], args[1:cut], args[cut + 1].split(',')
norm = lambda t: ' '.join(re.sub(r'[^a-z0-9]+', ' ', str(t).lower()).split())


def bodies(raw_dirs, wanted):
    """(agent, task, validator) -> feedback body, for the agents wanted."""
    out = {}
    for raw in raw_dirs:
        sel = os.path.join(raw, 'race-selection.json')
        if not os.path.exists(sel):
            continue
        for agent in json.load(open(sel))['agents']:
            if agent['agent_name'] not in wanted:
                continue
            path = f"{raw}/race/{agent['race_id']}/{agent['agent_version_id']}/problems.json.gz"
            if not os.path.exists(path):
                continue
            doc = json.load(gzip.open(path))
            for group in (doc.get('body') or doc).get('generated_results') or []:
                for item in (group.get('items') or {}).get('items') or []:
                    eid = item.get('episode_result_id')
                    files = glob.glob(f"{raw}/feedback/{eid[:2]}/{eid}.json.gz") if eid else []
                    if files:
                        body = json.load(gzip.open(files[0])).get('body') or {}
                        out[(agent['agent_name'], body.get('task_id'), (item.get('validator_hotkey') or '')[:6])] = body
    return out


def asked_words(text):
    m = re.search(r'\b(?:what|which)\s+(.*?)\s+(?:would|do|should|are|is|might|could)\b', str(text), re.I)
    return norm(m.group(1)) if m else norm(text)


table = {a: collections.Counter() for a in agents}
for spec in specs:
    race, raws = spec.split('=', 1)
    runs = pickle.load(open(f'{cache}/runs{race}.pkl', 'rb'))
    got = bodies(raws.split(','), set(agents))
    for r in runs:
        if r['agent'] not in table or not r['held_spread']:
            continue
        body = got.get((r['agent'], r['task'], r['validator']))
        if body is None:
            table[r['agent']]['no body'] += 1
            continue
        steps = body.get('interaction') or []
        first_msg = next((i for i, s in enumerate(steps) if s.get('shopper_message')), len(steps))
        seen_before = norm(' '.join(json.dumps(c.get('observation'), ensure_ascii=False) for s in steps[:first_msg] for c in s.get('calls') or []))
        seen_after = norm(' '.join(json.dumps(c.get('observation'), ensure_ascii=False) for s in steps[first_msg:] for c in s.get('calls') or []))
        named = ' | '.join(asked_words(m['text']) for m in r['msgs'])
        for prop in r['held_spread']:
            p = norm(prop)
            if prop in r['heard_spread']:
                cls = 'heard'
            elif p and p in named:
                cls = 'named, not heard'
            elif p and p in seen_before:
                cls = 'never named, seen before the first message'
            elif p and p in seen_after:
                cls = 'never named, seen only later'
            else:
                cls = 'never named, never seen'
            table[r['agent']][cls] += 1
order = ('heard', 'named, not heard', 'never named, seen before the first message', 'never named, seen only later', 'never named, never seen')
print('held-back properties of the runs that face one, by what became of them')
print(f"   {'agent':12s} {'properties':>10s}  " + '  '.join(f'{c[:30]:>30s}' for c in order))
for a in agents:
    c = table[a]
    n = sum(c[k] for k in order)
    if not n:
        continue
    print(f"   {a[:12]:12s} {n:10d}  " + '  '.join(f'{c[k]:5d} ({100 * c[k] / n:4.1f}%)'.rjust(30) for k in order) + (f"   (runs without a body: {c['no body']})" if c['no body'] else ''))
