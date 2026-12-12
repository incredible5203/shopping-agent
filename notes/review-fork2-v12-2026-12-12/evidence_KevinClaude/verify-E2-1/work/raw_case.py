import json, gzip, glob, sys, re
RAW = sys.argv[1]; AGENT = sys.argv[2]; TASK = sys.argv[3]
sel = json.load(open(RAW + '/race-selection.json'))['agents']
a = next(x for x in sel if x['agent_version_id'] == AGENT)
doc = json.load(gzip.open(f"{RAW}/race/{a['race_id']}/{AGENT}/problems.json.gz"))
for group in (doc.get('body') or {}).get('generated_results') or []:
    for item in (group.get('items') or {}).get('items') or []:
        p = glob.glob(f"{RAW}/feedback/{item['episode_result_id'][:2]}/{item['episode_result_id']}.json.gz")
        if not p: continue
        b = json.load(gzip.open(p[0]))['body']
        if b['task_id'] != TASK: continue
        print('==', item['validator_hotkey'][:8], 'passed', b['passed'], b.get('failure_category'), b['termination_code'], 'steps', b['step_count'])
        for s in (b.get('interaction') or [])[-int(sys.argv[4]):]:
            for c in s.get('calls') or []:
                o = json.dumps(c.get('observation'))
                print('   step', s['step_index'], c.get('tool_name'), json.dumps(c.get('args'))[:160], '->', o[:200])
            if s.get('message'): print('     msg:', str(s.get('message'))[:300])
            if s.get('shopper_message'): print('     shopper:', str(s.get('shopper_message'))[:200])
