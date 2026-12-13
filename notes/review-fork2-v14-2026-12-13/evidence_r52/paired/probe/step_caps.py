"""Per world and task: the field's maximum step_count; runs ending without a final order; whether they sit at the max. Read-only."""
import json, gzip, glob, sys, collections
raw = sys.argv[1]
sel = json.load(open(raw + '/race-selection.json'))['agents']
rows = []
for a in sel:
    doc = json.load(gzip.open(f"{raw}/race/{a['race_id']}/{a['agent_version_id']}/problems.json.gz"))
    for g in doc['body']['generated_results']:
        for it in g['items']['items']:
            eid = it['episode_result_id']
            ps = glob.glob(f"{raw}/feedback/{eid[:2]}/{eid}.json.gz")
            if not ps: continue
            b = json.load(gzip.open(ps[0]))['body']
            rows.append((a['agent_name'], it['family'][:6], b['task_id'], b.get('step_count'), b.get('termination_code'), b.get('end_reason')))
mx = collections.defaultdict(int)
for r in rows: mx[r[2]] = max(mx[r[2]], r[3])
fam = collections.defaultdict(list)
for r in rows: fam[r[1]].append(r[3])
for f, v in sorted(fam.items()):
    print(f, 'max steps', max(v), 'top', collections.Counter(v).most_common(4))
dnf = [r for r in rows if r[4] not in ('placed_order', 'declined')]
print('field runs without final order', len(dnf), collections.Counter((r[4], r[5]) for r in dnf))
print('by agent', collections.Counter(r[0] for r in dnf).most_common())
for r in dnf:
    if r[0] in ('train', 'sasu_v8'):
        print('  ', r, 'task max', mx[r[2]])
