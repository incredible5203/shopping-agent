"""Elimination cut per race from the harvested race index (read-only).
For each race: raw_score (window entry for this race) and eliminated_at per qualifier; survivor min, eliminated max,
counts at the boundary, and survival of every harvested agent. Writes cut.json."""
import json, gzip, os, collections
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = {49: ('/work/_tensor/oro/harvest/race49-2026-12-10/raw', '41ccd66b-e718-4749-8a92-c272f5e62204'),
       50: ('/work/_tensor/oro/harvest/race50-2026-12-11/raw', '3694f8e4-eefa-48a5-8c43-220a4e51c135')}
res = {}
for rn, (raw, rid) in SRC.items():
    p = f'{raw}/index/races/{rid}.json.gz'
    d = json.load(gzip.open(p)); b = d['body']
    assert b['race']['race_number'] == rn and b['race']['status'] == 'RACE_COMPLETE'
    rows = []
    for q in b['qualifiers']:
        w = [x for x in q['window'] if x['race_id'] == rid]
        raw_s = w[0]['raw_score'] if w else None
        rows.append(dict(name=q['agent_name'], avid=q['agent_version_id'], raw=raw_s, eps=None if raw_s is None else round(raw_s * 180),
                         elim=bool(q.get('eliminated_at')), qtype=q['qualification_type'], race_rank=q['race_rank']))
    scored = [r for r in rows if r['raw'] is not None]
    surv = [r for r in scored if not r['elim']]; el = [r for r in scored if r['elim']]
    smin = min(r['eps'] for r in surv); emax = max(r['eps'] for r in el) if el else None
    boundary = collections.Counter((r['eps'], r['elim']) for r in scored if smin - 1 <= r['eps'] <= (emax or smin) + 1)
    sel = json.load(open(raw + '/race-selection.json'))['agents']
    harv = {a['agent_version_id']: a['agent_name'] for a in sel}
    hrows = [r for r in rows if r['avid'] in harv]
    print(f"race {rn}: observed {d['observed_at']} qualifiers {len(rows)} scored {len(scored)} survivors {len(surv)} eliminated {len(el)}")
    print(f"  survivor min eps {smin} ({smin/180:.4f}), eliminated max eps {emax}; counts near boundary (eps, eliminated): {sorted(boundary.items())}")
    print('  survivors by type', collections.Counter(r['qtype'] for r in surv), 'eliminated by type', collections.Counter(r['qtype'] for r in el))
    k = sum(1 for r in scored if r['eps'] > emax) if emax is not None else None
    print(f'  scored strictly above eliminated-max: {k} ({k/len(scored):.3f} of scored)')
    for r in sorted(hrows, key=lambda r: -r['eps']):
        print(f"   {r['name']:12s} eps {r['eps']:3d} raw {r['raw']:.4f} elim {r['elim']} type {r['qtype']}")
    tie_eps = [e for e in range(smin, (emax or smin) + 1)]
    tie_surv = {e: (sum(1 for r in scored if r['eps'] == e and not r['elim']), sum(1 for r in scored if r['eps'] == e)) for e in tie_eps}
    res[rn] = dict(smin=smin, emax=emax, n_scored=len(scored), n_surv=len(surv), tie=tie_surv,
                   harvested={r['name']: dict(eps=r['eps'], elim=r['elim'], qtype=r['qtype']) for r in hrows},
                   field=sorted([r['eps'] for r in scored], reverse=True))
    print('  survival at boundary scores (survived, total):', tie_surv)
json.dump(res, open(os.path.join(HERE, 'cut.json'), 'w'), indent=1)
