import sys; sys.path.insert(0, sys.argv[1]); from race_load import load_race
import collections, json
RACES={'r50':('/work/_tensor/oro/harvest/race50-2026-12-11/raw','06b1a93e-1129-7e5d-8000-8f587de472cd'),
       'r51':('/work/_tensor/oro/harvest/race51-2026-12-12/raw','06b1c18e-4993-77b8-8000-9f3b3fb20d6a')}
for rn,(root,tr) in RACES.items():
    runs=load_race(root, {'train':tr,'sasu':'06b18422-cab0-7988-8000-c61201e76116'})
    tools=collections.defaultdict(collections.Counter)
    for r in runs:
        for s in r['steps'] or []:
            for c in s.get('calls') or []:
                tools[r['family']][c['tool_name']]+=1
    print('==', rn, 'runs', collections.Counter((r['agent'],r['verdict']) for r in runs), 'missing fb', sum(r['steps'] is None for r in runs))
    for f,c in tools.items(): print('  ', f, dict(c))
