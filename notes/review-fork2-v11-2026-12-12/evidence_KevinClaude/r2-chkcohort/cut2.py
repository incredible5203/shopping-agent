"""Cut and survival from the race index files (my own code)."""
import gzip, json, collections, os
HERE = os.path.dirname(os.path.abspath(__file__))
IDX = {49: '/work/_tensor/oro/harvest/race49-2026-12-10/raw/index/races/41ccd66b-e718-4749-8a92-c272f5e62204.json.gz',
       50: '/work/_tensor/oro/harvest/race50-2026-12-11/raw/index/races/3694f8e4-eefa-48a5-8c43-220a4e51c135.json.gz'}
COH = {'06b18422-cab0-7988-8000-c61201e76116': 'sasu_v8', '06b16de2-5f46-7402-8000-354d48be7c26': 'ORO8',
       '06b165e0-6934-7172-8000-1ef319c69aa1': 'WinWinWin', '06b184c4-7343-7ecc-8000-133171036071': 'Tidewater',
       '06b16b1b-bf0b-775d-8000-7f89cb7ced88': 'Heron', '06b1840b-e962-7067-8000-b6baf880cc0c': 'KISAME',
       '06b18523-26ec-7089-8000-90f0e92ed1be': 'silver', '06b16d7c-24c9-75f9-8000-fdc558426991': 'MAGIC',
       '06b184d3-8c93-7bde-8000-66a8ad577388': 'Lenovo', '06b181b4-e1a3-7241-8000-ece9dce1a408': 'Turnstone42',
       '06b1a93e-1129-7e5d-8000-8f587de472cd': 'train', '06b1af30-6be3-7ba4-8000-8a7ffb2af0e6': 'MINATO',
       '06b184bb-62c6-7a2e-8000-c4266457512b': 'Star'}
res = {}
for rn, f in IDX.items():
    d = json.load(gzip.open(f)); q = d['body']['qualifiers']
    rows = []
    for x in q:
        if x['race_score'] is None: continue
        eps = round(x['race_score'] * 180)
        assert abs(eps / 180 - x['race_score']) < 6e-4, x['race_score']
        rows.append((eps, x['eliminated_at'] is not None, x['qualification_type'], x['agent_version_id'], x['agent_name']))
    surv = [r for r in rows if not r[1]]; el = [r for r in rows if r[1]]
    print(f"race {rn}: scored {len(rows)} survivors {len(surv)} eliminated {len(el)}; survivor min {min(r[0] for r in surv)}, eliminated max {max(r[0] for r in el)}")
    c = collections.Counter((r[0], r[1]) for r in rows)
    for e in range(min(r[0] for r in surv) - 1, max(r[0] for r in el) + 2):
        print(f"   eps {e}: survived {c[(e, False)]} eliminated {c[(e, True)]}")
    print('   incumbent:', [(r[4], r[0], 'elim' if r[1] else 'surv') for r in rows if r[2] == 'INCUMBENT'])
    lo = [(r[4], r[0], r[2]) for r in surv if r[0] < max(r[0] for r in el)]
    print('   survivors below elim-max:', lo)
    res[rn] = {}
    for r in rows:
        if r[3] in COH:
            res[rn][COH[r[3]]] = dict(eps=r[0], elim=r[1], qtype=r[2], name=r[4])
    for k, v in sorted(res[rn].items(), key=lambda kv: -kv[1]['eps']):
        print(f"   {k:12s} {v['eps']:3d} {'ELIM' if v['elim'] else 'surv'} {v['qtype']} (index name {v['name']})")
json.dump(res, open(os.path.join(HERE, 'cut2.json'), 'w'), indent=1)
