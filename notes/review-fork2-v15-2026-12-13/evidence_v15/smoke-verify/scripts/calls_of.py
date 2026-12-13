import json,sys
run, task = sys.argv[1], sys.argv[2]
ep = 'X0:'+task
rows=[json.loads(l) for l in open(run+'/calls.jsonl')]
rows=[r for r in rows if r['episode']==ep or r['episode'].startswith(ep)]
for r in rows:
    req=r['request']
    msgs=req.get('messages',[])
    print(r['call'], r['model'], {k:v for k,v in req.items() if k not in ('messages','tools')}, 'nmsg',len(msgs), 'keys', list(r.keys()))
