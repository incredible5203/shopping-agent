"""Map every fork_2 eval run to its agent version by artifact SHA-256; list variants and pick_swap presence.
Usage: python3 -I -B run_versions.py"""
import sys; sys.dont_write_bytecode = True
import glob, hashlib, json, os, re
FORK = '/work/_tensor/oro/private/oro/forks/fork_2'
shas = {}
for f in glob.glob(FORK + '/agent_v*.py'):
    shas[hashlib.sha256(open(f, 'rb').read()).hexdigest()] = os.path.basename(f)[:-3]
src = hashlib.sha256(open(FORK + '/control/agent_v8.py', 'rb').read()).hexdigest()
shas[src] = 'sasu_v8'
out = {}
for d in sorted(glob.glob(FORK + '/eval/run*')):
    try:
        p = json.load(open(d + '/plan.json'))
    except Exception:
        continue
    arts = {k: shas.get(v[1], v[0] + ':' + v[1][:8]) for k, v in (p.get('artifacts') or {}).items()}
    keys = {k: p.get(k) for k in p if k not in ('jobs', 'artifacts', 'tasks')}
    n = 0
    for f in glob.glob(d + '/events/*.json'):
        n += open(f).read().count('"kind": "pick_swap"')
    out[os.path.basename(d)] = arts
    print(os.path.basename(d), arts, 'pick_swap_events', n, {k: keys[k] for k in keys if k in ('variants', 'store_variants', 'replica_variants', 'limit_usd', 'per_episode_calls')})
json.dump(out, open('/tmp/claude-1001/s/316611170844/scratchpad/v16wf/trade/out/run_versions.json', 'w'), indent=1)
