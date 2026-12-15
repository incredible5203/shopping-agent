"""Strict offline replay from private/oro. Only recorded replies to identical requests are served.
Compares final v21 against its previous stage on the same calls, in both directions for KE6.
"""
from collections import Counter
import copy
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
from types import SimpleNamespace

fork = Path('forks/fork_2')
work = Path('../../local-runs/anthony-2026-12-15')
sys.path.insert(0, str(fork / 'analysis/v21-build'))
import cross_replay_v21 as cr

paths = {'v20': fork / 'agent_v20.py', 'G': fork / 'agent_v21.py', 'F': work / 'v21-stages/agent_v21_f.py'}
digests = {k: sha256(v.read_bytes()).hexdigest() for k, v in paths.items()}
for name, path in paths.items():
    expected = ('a69689fddf4eb8a1a321c28375a2eae487652ef78dffded5bd8de5d5bb305b5b'
                if name == 'F' else json.loads(path.with_suffix('.json').read_text())['artifact']['sha256'])
    assert digests[name] == expected
cr.PATHS.update(paths)
misses = []
EXCLUDE = {'t-e622afe641', 't-fa3dff6e42', 't-fc0b16b797'}


def run(arm, episode, recording, variants):
    task = episode['task']
    basket = '+' in task
    world = (cr.br.ReplicaBasket(task.split('+'), variants=variants) if basket
             else cr.rw.ReplicaWorld(task, variants=variants))
    m = cr.module_for(arm)
    clock = [1000.0]
    scale = episode['wall_seconds'] / sum(r['elapsed'] for r in recording)
    rows = copy.deepcopy(recording)
    changed = None

    class Proxy(cr.br.replay.ReplayProxy):
        def _inference(self, body):
            n = self.index
            if n >= len(rows) or body != rows[n]['request']:
                raise cr.StopReplay
            clock[0] += rows[n]['elapsed'] * scale
            return super()._inference(body)

        def _environment(self, body):
            if 'actions' in body and 'action' not in body:
                return None, {'kind': 'upstream', 'status': 422,
                              'body': '{"error": "invalid_request", "detail": "one action per call"}'}
            return super()._environment(body)

    proxy = Proxy(world, rows)
    m.ProxyClient = lambda **kwargs: proxy
    m._llm = m._env = proxy
    m._llm_short.clear()
    tick = lambda: clock[0]
    m.time = SimpleNamespace(monotonic=tick, time=tick, perf_counter=tick, sleep=lambda seconds: None)
    ep = m.Loom(world.episode())
    try:
        ep.run()
    except cr.StopReplay:
        changed = proxy.index + 1
    verdict = None if changed else cr.result_of(world, basket)
    wanted = ([p['category'] for p in episode['verdict']['details'][0]['parts']] or ['declined']
              if basket else [episode['verdict']['category']])
    checks = dict(requests=not changed and proxy.index == len(rows),
                  calls=[c['name'] for c in world.calls] == episode['world_calls'],
                  orders=world.orders == episode['orders'], declines=world.declines == episode['declines'],
                  verdict=verdict == wanted)
    terminal = 'order' if world.orders else 'decline' if world.declines else 'unfinished'
    return dict(miss=[k for k, ok in checks.items() if not ok], change=changed, calls=world.calls,
                terminal=terminal, event=(world.checkout_event or {}).get('ground'),
                trace=Counter(t['kind'] for t in ep.trace), limit=getattr(ep, 'stated_limit', None))


def recorded_times(folder, ep, rows):
    log = json.loads((folder / 'events' / f"X0-{ep['task']}.json").read_text())
    paid = next(e['model'] for e in reversed(log) if e['kind'] == 'calls')
    anchored, prior = copy.deepcopy(rows), 0.0
    for row in anchored:
        usage = row['response']['usage']
        i = next(i for i, p in enumerate(paid) if p['model'] == row['model'] and p['usd'] == row['cost']
                 and p['in'] == usage['prompt_tokens'] and p['out'] == usage['completion_tokens'])
        p = paid.pop(i)
        end = max(prior, p['at'] + p['seconds'])
        row['elapsed'] = end - prior
        prior = end
    assert not paid
    return dict(ep, wall_seconds=prior), anchored


def compare(label, folders, native, other):
    if len(sys.argv) > 1 and label.split()[0] != sys.argv[1]:
        return
    stat, grounds = Counter(), Counter()
    for folder in folders:
        os.environ['REPLICA_SHOPPER_SEED'] = folder.name[-1] if '-s' in folder.name and folder.name[-1].isdigit() else '0'
        plan = json.loads((folder / 'plan.json').read_text())
        assert plan['artifacts']['X0'][1] == digests[native]
        recordings = cr.br.replay.load_calls(folder / 'calls.jsonl')
        for ep in map(json.loads, (folder / 'episodes.jsonl').read_text().splitlines()):
            task = ep['task']
            stat['total'] += 1
            if folder.name.startswith('AE-') and task in EXCLUDE:
                stat['run limit exclusions'] += 1
                continue
            path = folder / 'worlds' / f'X0-{task}.json'
            world = json.loads(path.read_text()) if path.exists() else None
            variants = tuple(world['variants']) if world else ('subject_shopper',)
            args = ep, recordings[task], variants
            own = run(native, *args)
            if own['miss'] or (world and world['calls'] != own['calls']):
                stat['clock retries'] += 1
                args = *recorded_times(folder, ep, recordings[task]), variants
                own = run(native, *args)
            if own['miss'] or (world and world['calls'] != own['calls']):
                print('Native mismatch', folder.name, task[:12], own['miss'], own['change'],
                      'recorded store calls match', bool(world and world['calls'] == own['calls']), flush=True)
                misses.append((folder.name, task))
                continue
            stat['native'] += 1
            stat['requests'] += len(recordings[task])
            if own['event']:
                grounds[own['event']] += 1
            cross = run(other, *args)
            if not cross['miss'] and own['calls'] == cross['calls']:
                stat['same'] += 1
                continue
            stat['diverged'] += 1
            print('Different', folder.name, task[:12], own['event'], native, own['terminal'],
                  other, cross['terminal'], 'first unmatched request', cross['change'],
                  'difference', cross['miss'], 'limits', own['limit'], cross['limit'], flush=True)
    print(label, native, 'to', other, dict(stat), 'events', dict(sorted(grounds.items())), flush=True)


compare('Final event baskets', sorted((work / 'v21-events-g').glob('KE6-v21-s?')), 'G', 'F')
compare('Prior event baskets', sorted((work / 'v21-events').glob('KE6-v21-s?')), 'F', 'G')
compare('Singles event', [work / 'v21-events/AE-v21-s0'], 'F', 'G')
compare('Ordinary smoke', [next((fork / 'eval').glob(f'run{n}-*')) for n in (84, 85)], 'F', 'G')
compare('Six-goal ordinary', sorted((work / 'v21-p2').glob('K*-v21-s?')), 'F', 'G')
compare('Earlier smoke', [next((fork / 'eval').glob(f'run{n}-*')) for n in (82, 83)], 'v20', 'G')
print('Native mismatches excluded', len(misses))
