"""Replay of the pre-call spend check on fork_2's recorded paid calls (agent_v3 plan, package P-cost; Wesley's F4).

**Root cause (F4).** v0 to v2 projected a call as the model's average paid cost per character so far, times the
call's characters, times 1.25. Output tokens do not scale with input, the first heavy calls are small, and the review
path's `heavy_guess` had no margin. In run25, `t-19e695ad40` call 23 ("audit.dear") was projected to bring the episode
exactly to the $0.0377 ceiling. It cost $0.027 and the episode ended at $0.0414.

**What this replays.** Every recorded call of the paid runs given on the command line, episode by episode in call
order, through the agent's own code:
- before each call, `call_guess(model, messages, kind)`, with the floor `heavy_guess` adds for the heavy review and
  trail calls;
- after it, `note_rates` on the call's recorded usage.

The call's kind is taken from the episode's own model-call record (events), matched by model and cost. The recorded
trajectory is followed even where the check would now refuse a call.

**Report.**
- **Overshoots:** calls the check lets through whose actual cost takes the episode over the ceiling. They must be 0.
- **Refusals:** calls the check would now refuse. This is the cost of the guarantee.
- **Calls above projection,** for comparison with v2's rule.

Usage: python3 -I checks/cost_replay.py AGENT_PATH EVAL_RUN_DIR [...]
"""
import ast
import collections
import gzip
import json
import os
import runpy
import sys
from pathlib import Path

LIB = runpy.run_path(str(Path(__file__).with_name('finish.py')), run_name='lib')


def plain(messages):
    out = []
    for m in messages:
        m = dict(m)
        c = m.get('content')
        if isinstance(c, list) and all(isinstance(p, dict) and p.get('type') == 'text' for p in c):
            m['content'] = ''.join(p['text'] for p in c)
        out.append(m)
    return out


def usage_of(row):
    resp = row.get('response')
    if isinstance(resp, str):
        try:
            resp = ast.literal_eval(resp)
        except (ValueError, SyntaxError):
            resp = {}
    return (resp or {}).get('usage') or {}


def kinds_of(run, episode):
    path = os.path.join(run, 'events', episode.replace(':', '-', 1) + '.json')
    if not os.path.exists(path):
        return []
    rows = []
    for event in json.load(open(path)):
        if isinstance(event, dict) and event.get('kind') == 'calls':
            rows += event.get('model') or []
    return rows


def main():
    m, _client = LIB['load'](sys.argv[1])
    cap = m.SPEND_CEILING
    tally = collections.Counter()
    overs, refusals = [], []
    for run in sys.argv[2:]:
        path = os.path.join(run, 'calls.jsonl.gz')
        if not os.path.exists(path):
            continue
        episodes = collections.defaultdict(list)
        for line in gzip.open(path, 'rt'):
            row = json.loads(line)
            episodes[row['episode']].append(row)
        for episode, calls in episodes.items():
            calls.sort(key=lambda r: r['call'])
            pool = kinds_of(run, episode)
            ep = m.Loom({'environment': {'policy_view': {'query': 'replay', 'tools': [], 'max_steps': 38}, 'binding': {}}})
            spent = 0.0
            for row in calls:
                model, cost = row['model'], float(row.get('cost') or 0)
                hit = next((r for r in pool if r.get('model') == model and abs(float(r.get('usd') or -1) - cost) < 1e-9), None)
                if hit is not None:
                    pool.remove(hit)
                kind = (hit or {}).get('call') or ''
                messages = plain((row.get('request') or {}).get('messages') or [])
                guess = ep.call_guess(model, messages, kind)
                if model == m.HEAVY and kind in ('audit.dear', 'trail'):
                    guess = max(guess, ep.limits.heavy_room)
                tally['calls'] += 1
                tally['kind known'] += hit is not None
                tally['cost above projection'] += cost > guess
                if spent + guess > cap:
                    tally['refused'] += 1
                    refusals.append((os.path.basename(run), episode.split(':', 1)[1][:24], row['call'], kind, model.split('/')[-1], round(spent, 4), round(guess, 4), round(cost, 4)))
                elif spent + cost > cap:
                    tally['overshoot'] += 1
                    overs.append((os.path.basename(run), episode.split(':', 1)[1][:24], row['call'], kind, model.split('/')[-1], round(spent, 4), round(guess, 4), round(cost, 4)))
                spent += cost
                usage = usage_of(row)
                if not isinstance(usage.get('cost'), (int, float)):
                    usage = {**usage, 'cost': cost}
                ep.note_rates(usage, model, kind, m._chars(messages))
    print(json.dumps({'ceiling': cap, **tally}))
    print('overshoots (run, episode, call, kind, model, spent before, projection, actual):')
    for o in overs:
        print('  ', o)
    print('refusals (run, episode, call, kind, model, spent before, projection, actual):')
    for r in refusals[:40]:
        print('  ', r)
    print('passed' if not overs else 'FAILED')


if __name__ == '__main__':
    main()
