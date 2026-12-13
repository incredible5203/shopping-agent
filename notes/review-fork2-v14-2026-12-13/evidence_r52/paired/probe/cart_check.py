"""Per world: placed runs whose final order the frozen loader rebuilds as empty; which tool calls set the cart. Read-only."""
import sys, collections, json, gzip, glob, importlib
sys.dont_write_bytecode = True
tooldir, raw = sys.argv[1], sys.argv[2]
sys.path.insert(0, tooldir)
FD = importlib.import_module('field_divergence')
O, M = FD.O, FD.O.M
sel = json.load(open(raw + '/race-selection.json'))['agents']
fam_of = {}
for a in sel:
    doc = json.load(gzip.open(f"{raw}/race/{a['race_id']}/{a['agent_version_id']}/problems.json.gz"))
    for g in (doc.get('body') or {}).get('generated_results') or []:
        for it in (g.get('items') or {}).get('items') or []:
            fam_of[it['item_id']] = it.get('family')
runs = FD.load(raw)
c = collections.Counter()
for r in runs:
    f = fam_of[r['task']]
    if r['placed']:
        c[(f, 'placed')] += 1
        c[(f, 'placed, empty order')] += not r['order']
for k, v in sorted(c.items()):
    print(k, v)
