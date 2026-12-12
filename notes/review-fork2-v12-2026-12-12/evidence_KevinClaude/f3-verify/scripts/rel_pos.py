"""Raw race score minus the survival boundary, for versions in the harvested selections of races 49-51 (same version
id in several races). Boundaries: race 49 0.1945, race 50 0.3667 (lowest survivor seen in race 51's windows), race 51
0.2556. Public data, read-only."""
import json, collections, statistics
B = {49: 0.1945, 50: 0.3667, 51: 0.2556}
H = {49: 'race49-2026-12-10', 50: 'race50-2026-12-11', 51: 'race51-2026-12-12'}
pos = collections.defaultdict(dict)
names = {}
for r, d in H.items():
    for a in json.load(open(f'/work/_tensor/oro/harvest/{d}/raw/race-selection.json'))['agents']:
        if a.get('race_score') is None:
            continue
        pos[a['agent_version_id']][r] = a['race_score'] - B[r]
        names[a['agent_version_id']] = a['agent_name']
multi = {k: v for k, v in pos.items() if len(v) >= 2}
sds = []
for k, v in sorted(multi.items(), key=lambda kv: names[kv[0]]):
    vals = [v[r] for r in sorted(v)]
    sd = statistics.stdev(vals)
    sds.append(sd)
    print(f'{names[k][:14]:14s} ' + ' '.join(f'r{r}:{v[r]*100:+5.1f}' for r in sorted(v)) + f'  sd {sd*100:.1f}')
print('versions in >=2 races', len(multi), 'median within-version SD of (raw - boundary), pp', round(statistics.median(sds) * 100, 1),
      'pooled RMS', round((sum(s * s for s in sds) / len(sds)) ** 0.5 * 100, 1))
for r in (50, 51):
    for k, v in pos.items():
        if names[k] in ('train', 'sasu_v8') and r in v:
            print('race', r, names[k], f'{v[r]*100:+.1f} pp vs boundary')
