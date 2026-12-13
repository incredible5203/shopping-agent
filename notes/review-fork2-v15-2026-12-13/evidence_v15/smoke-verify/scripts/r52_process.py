import sys; sys.path.insert(0, sys.argv[1]); from race_load import load_race
import collections, json
R='/work/_tensor/oro/harvest/race52-2026-12-13/raw2'
runs=load_race(R, {'train':'06b1d546-b2a6-7e6d-8000-5092ead76fef','sasu':'06b18422-cab0-7988-8000-c61201e76116'})
pm=[r for r in runs if (r['fb'] or {}).get('failure_category')=='process_requirement_missed']
print(len(pm))
for r in pm[:3]:
    fb=r['fb']; print(r['agent'], r['family'], json.dumps(fb.get('observable_issues'))[:600], json.dumps(fb.get('diagnostics_state'))[:600], fb.get('outcome'), fb.get('termination_code'))
print(collections.Counter((r['agent'],r['family']) for r in pm))
iss=collections.Counter()
for r in pm:
    for i in (r['fb'].get('observable_issues') or []):
        iss[(r['agent'], json.dumps(i)[:140])]+=1
for k,v in iss.most_common(40): print(v,k)
