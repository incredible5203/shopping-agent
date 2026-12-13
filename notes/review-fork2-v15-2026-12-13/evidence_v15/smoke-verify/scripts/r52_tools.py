import sys; sys.path.insert(0, sys.argv[1]); from race_load import load_race
import collections, json
R='/work/_tensor/oro/harvest/race52-2026-12-13/raw2'
runs=load_race(R, {'train':'06b1d546-b2a6-7e6d-8000-5092ead76fef','sasu':'06b18422-cab0-7988-8000-c61201e76116'})
print('runs', collections.Counter((r['agent'], r['verdict']) for r in runs))
print('missing feedback', sum(r['steps'] is None for r in runs))
tools=collections.defaultdict(collections.Counter); args=collections.defaultdict(collections.Counter)
for r in runs:
    for s in r['steps'] or []:
        for c in s.get('calls') or []:
            tools[r['family']][c['tool_name']]+=1
            if c['tool_name'] in ('TaskWrapUp','order_end') : args[c['tool_name']][json.dumps(c['args'],sort_keys=True)[:80]]+=1
for f,c in tools.items(): print(f, dict(c))
for k,v in args.items(): print(k, v.most_common(8))
print('failure categories', collections.Counter((r['agent'], (r['fb'] or {}).get('failure_category'), (r['fb'] or {}).get('end_reason')) for r in runs).most_common(30))
