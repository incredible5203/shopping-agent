import json, gzip, glob, sys, collections
raw = sys.argv[1]; vid = sys.argv[2]
sel = json.load(open(raw + '/race-selection.json'))['agents']
rid = next(a['race_id'] for a in sel if a['agent_version_id'] == vid)
doc = json.load(gzip.open(f'{raw}/race/{rid}/{vid}/problems.json.gz'))
fams = collections.Counter()
shown = set()
for group in doc['body'].get('generated_results') or []:
    for item in (group.get('items') or {}).get('items') or []:
        eid = item['episode_result_id']
        p = glob.glob(f'{raw}/feedback/{eid[:2]}/{eid}.json.gz')
        b = json.load(gzip.open(p[0]))['body']
        fam = b['family']
        fams[fam] += 1
        if fam in shown: continue
        shown.add(fam)
        print('== family', fam, b['task_id'])
        for s in (b['interaction'] or [])[:6]:
            for c in s['calls']:
                print('  ', c['tool_name'], json.dumps(c['args'])[:150], '->', json.dumps(c['observation'])[:400])
            if s.get('message'): print('   MSG', s['message'][:200], '|| REPLY', str(s.get('shopper_message'))[:200])
print(fams)
