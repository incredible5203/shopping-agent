"""Race 53 as the public bodies give it, for our line, its source and the race's first: a check of the headline figures.

Reads a harvest in the team's layout (race-selection.json, race/, feedback/). Per agent named: runs, passes, failure
categories, how the runs ended, passes by world, and the median step count of the runs that declined and of those
that ordered. The harvest of race 53 used here was made by the session that wrote
notes/xing-v2-vs-fork2-wesley-2026-12-14/analysis.md; this script only re-reads it.

usage: python3 -I -B race53_check.py HARVEST_RAW AGENT [AGENT ...]
"""
import collections
import gzip
import json
import os
import sys

sys.dont_write_bytecode = True
raw, names = sys.argv[1].rstrip('/'), sys.argv[2:]
sel = json.load(open(raw + '/race-selection.json'))['agents']
print(f'agents in the harvest: {len(sel)}')
for name in names:
    c, steps = collections.Counter(), collections.defaultdict(list)
    for a in sel:
        if a['agent_name'] != name:
            continue
        path = f"{raw}/race/{a['race_id']}/{a['agent_version_id']}/problems.json.gz"
        for g in json.load(gzip.open(path))['body'].get('generated_results') or []:
            for it in g['items']['items']:
                e = it.get('episode_result_id')
                f = f"{raw}/feedback/{e[:2]}/{e}.json.gz" if e else ''
                if not (e and os.path.exists(f)):
                    c['runs without a body'] += 1
                    continue
                b = json.load(gzip.open(f))['body']
                c['runs'] += 1
                c['passed'] += bool(b.get('passed'))
                if not b.get('passed'):
                    c['failed as ' + str(b.get('failure_category'))] += 1
                c['ended: ' + str(b.get('termination_code'))] += 1
                if b.get('end_reason') != 'finished':
                    c['stopped by the validator (' + str(b.get('end_reason')) + ')'] += 1
                c[('world ' + str(b.get('family'))[:8], bool(b.get('passed')))] += 1
                steps[str(b.get('termination_code'))].append(b.get('step_count') or 0)
    worlds = sorted({k[0] for k in c if isinstance(k, tuple)})
    med = lambda xs: sorted(xs)[len(xs) // 2] if xs else 0
    print(f"{name}: runs {c['runs']}, passed {c['passed']}; " + ', '.join(f'{k} {v}' for k, v in sorted(c.items(), key=lambda kv: str(kv[0])) if isinstance(k, str) and k.startswith(('failed', 'ended', 'stopped'))))
    print('   passes by world: ' + ', '.join(f'{w} {c[w, True]} of {c[w, True] + c[w, False]}' for w in worlds)
          + '; median steps of the runs that ' + ', '.join(f'{k}: {med(v)} ({len(v)} runs)' for k, v in sorted(steps.items())))
