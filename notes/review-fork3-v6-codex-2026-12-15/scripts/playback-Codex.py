"""Reproduce the v6 and v5 recordings and cross them in both directions.
Run from private/oro. Reuse the registered strict, offline proxy on frozen paths.
"""
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys

fork = Path('forks/fork_3')
work = Path('../../local-runs/anthony-2026-12-15')
script = fork / 'analysis/v6-build/playback/playback_v6.py'
sha = json.loads((fork / 'agent_v6.json').read_text())['artifact']['sha256']
source = script.read_text()
# Load both versions without executing the original bulk driver.
assert source.count("fork / 'agent.py'") == 1
source = source.replace("fork / 'agent.py'", "fork / 'agent_v6.py'")
source = source[:source.index('for source, data in specs.items():')]
sys.argv = [str(script), sha, 'v5=unused']
p = {'__name__': 'offline', '__file__': str(script)}
exec(compile(source, script, 'exec'), p)
for native, other, directory, cells in [
    ('v6', 'v5', 'f3v6-j5', ['K4', 'K5', 'KE2', 'KE3', 'K2', 'K3', 'A', 'B', 'C', 'D']),
    ('v5', 'v6', 'f3v5', ['K4', 'K5', 'K2', 'K3', 'A', 'B', 'C', 'D'])]:
    for cell in cells:
        folder = work / directory / f'{cell}-f3{native}-s0'
        hashes = json.loads((folder/'plan.json').read_text())['artifacts']['X0']
        assert hashes[1] == hashlib.sha256((fork / f'agent_{native}.py').read_bytes()).hexdigest()
        recordings = p['replay'].load_calls(folder / 'calls.jsonl')
        totals, coverage = Counter(), Counter()
        for ep in map(json.loads, (folder / 'episodes.jsonl').read_text().splitlines()):
            t = ep['task']
            w = json.loads((folder / 'worlds' / f'X0-{t}.json').read_text())
            rec = recordings[t]
            own, cross = (p['play'](v, rec, w, t) for v in (native, other))
            totals['episodes'] += 1
            if (own['stop'] or len(own['sent']) != len(rec) or not own['matched_store'] or
                    own['orders'] != ep['orders'] or own['declines'] != ep['declines'] or
                    own['parts'] != p['expected'](ep)):
                print('native mismatch', native, cell, t, own['stop'])
                continue
            totals['native'] += 1
            totals['requests'] += len(rec)
            v6 = own if native == 'v6' else cross
            coverage.update(v6['counts'])
            if own['cost'] > p['agents'][native].SPEND_CEILING:
                print('over ceiling', native, cell, t, own['cost'], own['sent'][-1])
            if (cross['stop'] or len(cross['sent']) != len(rec) or
                    any(own[k] != cross[k] for k in ('calls', 'orders', 'declines', 'parts'))):
                print('different', native, cell, t, cross['stop'], cross.get('parts'), own['parts'])
            else:
                totals['identical'] += 1
        print(native, 'to', other, cell, dict(totals), 'v6', dict(sorted(coverage.items())), flush=True)
        assert len(recordings) == totals['native'] == totals['episodes']
