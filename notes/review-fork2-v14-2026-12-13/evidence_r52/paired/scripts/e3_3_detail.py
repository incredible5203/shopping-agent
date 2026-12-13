"""E3-3 detail from field_divergence rows: failed runs with first stage 'dialogue, asked never', by world, and task overlap.
Usage: e3_3_detail.py RAW ROWS.jsonl"""
import json, sys, gzip, collections
raw, rows = sys.argv[1], sys.argv[2]
sel = json.load(open(raw + '/race-selection.json'))['agents']
fam = {}
for a in sel:
    if a['agent_name'] not in ('train', 'sasu_v8'): continue
    doc = json.load(gzip.open(f"{raw}/race/{a['race_id']}/{a['agent_version_id']}/problems.json.gz"))
    for g in doc['body']['generated_results']:
        for it in g['items']['items']:
            fam[it['item_id']] = it['family'][:6]
R = [json.loads(l) for l in open(rows)]
nev = [r for r in R if r['stage'] == 'dialogue' and r['detail'].endswith('never')]
c = collections.Counter((r['agent'], fam[r['task']]) for r in nev)
for a in ('train', 'sasu_v8'):
    print(a, 'never-asked failures', sum(v for k, v in c.items() if k[0] == a), {k[1]: v for k, v in sorted(c.items()) if k[0] == a})
st = collections.Counter((r['agent'], r['stage']) for r in R)
print('stages', dict(st))
tr = collections.Counter((r['task'], r['validator']) for r in nev if r['agent'] == 'train')
sa = collections.Counter((r['task'], r['validator']) for r in nev if r['agent'] == 'sasu_v8')
tt, ss = {t for t, v in tr}, {t for t, v in sa}
print('tasks: train-only', len(tt - ss), 'sasu-only', len(ss - tt), 'both', len(tt & ss))
for r in nev:
    print('  ', r['agent'], r['validator'], fam[r['task']], r['task'], 'missing', r['missing'], 'held', r['held'], 'passers', r['passing_runs'])
