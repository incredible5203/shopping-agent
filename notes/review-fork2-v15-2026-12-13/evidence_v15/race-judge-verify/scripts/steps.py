import sys, json
sys.dont_write_bytecode = True
sys.path.insert(0, "/tmp/claude-1001/s/316611170844/scratchpad/v15wf/race-judge-verify/scripts")
from vload import load

race = int(sys.argv[1]); task = sys.argv[2]; agents = sys.argv[3].split(',')
w = int(sys.argv[4]) if len(sys.argv) > 4 else 160
for r in load(race):
    if r['task'] != task or r['agent'] not in agents:
        continue
    print(f"## {r['agent']} {r['task']} {r['world']} {r['val'][:6]} pass={r['passed']} term={r.get('term')} end={r.get('end_reason')} fail={r.get('fail_cat')} steps={len(r['steps'])}")
    for s in r['steps']:
        for c in s['calls']:
            print(f"  s{s['i']} {c[0]} {json.dumps(c[1])[:w]} -> {str(c[2])[:w]}")
        if s['msg'] is not None:
            print(f"      MSG: {s['msg']}\n      REPLY: {s['reply']}")
