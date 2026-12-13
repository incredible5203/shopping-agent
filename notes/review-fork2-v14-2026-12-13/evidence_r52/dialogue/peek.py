import json,gzip,glob,sys
raw='/work/_tensor/oro/harvest/race52-2026-12-13/raw2'
sel=json.load(open(raw+'/race-selection.json'))['agents']
want=sys.argv[1]; world=sys.argv[2]; n=int(sys.argv[3])
for a in sel:
    if a['agent_name']!=want: continue
    doc=json.load(gzip.open(f"{raw}/race/{a['race_id']}/{a['agent_version_id']}/problems.json.gz"))
    k=0
    for g in doc['body']['generated_results']:
        for it in g['items']['items']:
            if it['family']!=world: continue
            eid=it['episode_result_id']
            p=glob.glob(f"{raw}/feedback/{eid[:2]}/{eid}.json.gz")
            if not p: continue
            b=json.load(gzip.open(p[0]))['body']
            k+=1
            if k<n: continue
            print('TASK',b['task_id'],b['passed'],b.get('failure_category'),b.get('termination_code'),it['validator_hotkey'][:6])
            for s in b['interaction']:
                for c in s.get('calls') or []:
                    o=json.dumps(c.get('observation'))
                    print('  CALL',c.get('tool_name'),json.dumps(c.get('args'))[:300],'=>',o[:400])
                if s.get('shopper_message'): print('  SHOPPER:',s['shopper_message'])
            sys.exit()
