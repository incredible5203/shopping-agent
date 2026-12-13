"""Failure categories: qualifying replica labels vs race feedback (train, sasu_v8, field)."""
import gzip, json, glob, collections, sys
t = json.load(gzip.open('/work/_tensor/oro/private/oro/notes/qualifying-replica/data/tasks.json.gz'))
lab = collections.Counter()
for x in t.values():
    for k, v in (x['labels'].get('orders') or {}).items():
        for c, n in (v.get('counts') or {}).items(): lab[c] += n
    d = x['labels'].get('decline') or {}
    for c, n in (d.get('counts') or {}).items(): lab['decline:' + c] += n
print('replica label counts (real qualifying episodes):', dict(lab.most_common()))
for raw in sys.argv[1:]:
    sel = json.load(open(raw + '/race-selection.json'))
    names = {a['agent_version_id']: a['agent_name'] for a in sel['agents']}
    field = collections.Counter(); per = collections.defaultdict(collections.Counter)
    for f in glob.glob(raw + '/feedback/**/*.json.gz', recursive=True):
        try: d = json.load(gzip.open(f))
        except Exception: continue
        b = d.get('body') or {}
        if b.get('phase') != 'RACE': continue
        cat = 'passed' if b.get('passed') else (b.get('failure_category') or 'none')
        field[cat] += 1
    tot = sum(field.values())
    print('==', raw.split('/')[-2], 'field runs', tot, {k: f'{v} ({100*v/tot:.0f}%)' for k, v in field.most_common()})
