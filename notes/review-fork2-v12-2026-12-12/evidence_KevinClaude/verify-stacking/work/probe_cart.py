import json, gzip, glob, sys, collections, re
raw = sys.argv[1]
PID = re.compile(r'p-[0-9a-f]{12}')
sel = json.load(open(raw + '/race-selection.json'))['agents']
ex = {}
for a in sel:
    doc = json.load(gzip.open(f"{raw}/race/{a['race_id']}/{a['agent_version_id']}/problems.json.gz"))
    for g in doc['body'].get('generated_results') or []:
        for it in (g.get('items') or {}).get('items') or []:
            eid = it['episode_result_id']
            ps = glob.glob(f"{raw}/feedback/{eid[:2]}/{eid}.json.gz")
            if not ps: continue
            body = json.load(gzip.open(ps[0]))['body']
            for s in body.get('interaction') or []:
                for c in s.get('calls') or []:
                    nm = c.get('tool_name')
                    args = c.get('args') or {}
                    if PID.search(json.dumps(args)) and re.search(r'add|stash|select|cart|basket|hold|lineup|line_up|match', nm, re.I):
                        if nm not in ex:
                            ex[nm] = (json.dumps(args)[:300], json.dumps(c.get('observation'))[:300])
for k, v in ex.items():
    print(k); print('   ARGS', v[0]); print('   OBS ', v[1])
