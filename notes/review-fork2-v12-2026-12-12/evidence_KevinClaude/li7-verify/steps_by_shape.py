# Race step counts by task shape (shape from the number of distinct items the train/sasu_v8 runs asked about, as in
# first_prop.py), plus the whole field's maximum step_count per task from problems.json (no feedback needed).
import pickle, os, re, gzip, json, collections, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from first_prop import per_item, res  # noqa
from load import RAW
for race in ('r50', 'r51'):
    by = collections.defaultdict(list)
    for r in res[race]:
        by[r['task']].append(r)
    shape = {}
    for t, g in by.items():
        keys = set(k for r in g for k in per_item(r)[0])
        shape[t] = 'several' if len(keys) >= 2 else 'one'
    raw = RAW[race]
    sel = json.load(open(raw + '/race-selection.json'))['agents']
    field = collections.defaultdict(list)
    for a in sel:
        doc = json.load(gzip.open(f"{raw}/race/{a['race_id']}/{a['agent_version_id']}/problems.json.gz"))
        for group in doc['body'].get('generated_results') or []:
            for item in (group.get('items') or {}).get('items') or []:
                if item.get('step_count') is not None:
                    field[item['item_id']].append(item['step_count'])
    for sh in ('one', 'several'):
        ts = [t for t in shape if shape[t] == sh]
        mx = sorted(max(field[t]) for t in ts if field.get(t))
        print(race, sh, 'tasks', len(ts), 'field max step_count per task: min', mx[0], 'median', mx[len(mx)//2], 'max', mx[-1],
              '| tasks whose field max > 38:', sum(x > 38 for x in mx), '| > 60:', sum(x > 60 for x in mx))
        ours = sorted(r['steps'] for r in res[race] if shape[r['task']] == sh and r['steps'] is not None)
        print('    train+sasu_v8 runs step_count: median', ours[len(ours)//2], 'p90', ours[int(len(ours)*0.9)], 'max', ours[-1])
