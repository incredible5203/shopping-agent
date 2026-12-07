import gzip, json, os, sys
P='/work/_tensor/oro/private/oro/notes/six-candidate-r17-remediation/paired/'
pat=sys.argv[1]
for run in ('release-tests-3','release-tests-4'):
    for s in ('control','current'):
        with gzip.open(P+run+'/'+s+'/shard-3.jsonl.gz','rt') as f:
            for line in f:
                if pat not in line: continue
                rec=json.loads(line)
                nid=rec.get('nodeid') or rec.get('node')
                if pat not in (nid or ''): continue
                print('==',run,s,nid, rec.get('outcome'), list(rec.keys()))
                for e in rec['episodes']:
                    w=e.get('world') or {}
                    print('   cand', e['candidate'].get('identity'), 'steps',e.get('env_steps'),'inf',e.get('inference_calls'),'finished',e.get('finished'))
                    print('   seq', [ (c[0], json.dumps(c[1])[:90]) for c in e['env_sequence']])
                    print('   world', json.dumps({k:w.get(k) for k in w if k not in ('catalogue','products')})[:1500])
                    print('   dialogue', json.dumps(e.get('dialogue'))[:800])
