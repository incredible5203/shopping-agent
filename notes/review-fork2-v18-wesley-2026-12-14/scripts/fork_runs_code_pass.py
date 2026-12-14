"""In the fork's own paid runs: did the pass by code follow a refused loop call?

For finding F3 of the v18 review (f3-root-cause.md). Reads forks/fork_2/eval/run*/events (the agent's trace of
every episode) and each run's record of the artifact it ran, which is matched to a frozen version by SHA-256
("working source" when no frozen version has those bytes). The loop's refusals are told as in money_stops.py: a
refusal for the light model followed at once by one for the spare model. Lists the episodes that hold one: the
spend, the estimate and the room under the line of $0.0377 at the first, and whether the pass by code ran.

The pass by code entered the fork with package P-N (commit 4639c1a3b, December 10, 10:28 UTC); runs 17 and 18 were
made before it. The estimate changed with version 3 (commit 1aaac159a, December 11, 06:19 UTC).

usage: python3 -I -B fork_runs_code_pass.py FORK_DIR
"""
import glob
import gzip
import json
import os
import sys

sys.dont_write_bytecode = True
fork = sys.argv[1].rstrip('/')
LINE = 0.0377
version = {}
for p in glob.glob(fork + '/agent_v*.json'):
    j = json.load(open(p))
    version[(j.get('artifact') or {}).get('sha256')] = 'v' + str(j.get('version'))


def skipped(e, name):
    return e.get('kind') == 'spend_skip' and name in str(e.get('model'))


number = lambda r: int(''.join(c for c in os.path.basename(r)[3:6] if c.isdigit()) or 0)
runs = episodes = 0
print('run, the bytes it ran, spend, estimate and room at the first refused loop call, and whether the pass by code ran')
for run in sorted(glob.glob(fork + '/eval/run*'), key=number):
    plan = next((json.load(open(f'{run}/{name}')) for name in ('summary.json', 'plan.json') if os.path.exists(f'{run}/{name}')), None)
    if not plan:
        continue
    runs += 1
    sha = next((v[1] if isinstance(v, list) else v for v in (plan.get('artifacts') or {}).values()), None)
    for f in sorted(glob.glob(run + '/events/*.json') + glob.glob(run + '/events/*.json.gz')):
        try:
            trace = [e for e in json.load(gzip.open(f) if f.endswith('.gz') else open(f)) if isinstance(e, dict)]
        except (OSError, ValueError):
            continue
        episodes += 1
        pairs = [i for i, e in enumerate(trace[:-1]) if skipped(e, 'haiku') and skipped(trace[i + 1], 'gpt-6-luna')]
        if not pairs:
            continue
        guess = lambda i: trace[i].get('guess') or 0
        first = next((a for a, b in zip(pairs, pairs[1:]) if abs(guess(b) - guess(a)) <= 0.05 * max(guess(a), 1e-9)), pairs[0])
        last = [i for i in pairs if i >= first][-1]
        ran = any(e.get('kind') == 'code_pass' for e in trace)
        note = 'before the pass by code existed' if number(run) < 19 else 'the pass ran' if ran else 'no pass'
        print(f"   {os.path.basename(run)[:30]:30s} {version.get(sha, 'working source'):14s} ${trace[first].get('cost') or 0:.4f}  ${guess(first):.4f}  ${LINE - (trace[last].get('cost') or 0):.4f}  {note}")
print(f'{runs} runs and {episodes} episodes read')
