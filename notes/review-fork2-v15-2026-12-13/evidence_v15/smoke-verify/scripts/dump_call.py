import json,sys
run, task, n = sys.argv[1], sys.argv[2], int(sys.argv[3])
ep='X0:'+task
for l in open(run+'/calls.jsonl'):
    r=json.loads(l)
    if r['episode']==ep and r['call']==n:
        for m in r['request']['messages']:
            c=m['content']
            if isinstance(c,list): c='\n'.join(x.get('text','') if isinstance(x,dict) else str(x) for x in c)
            print('['+m['role']+']'); print(c)
        print('=== RESPONSE'); print(json.dumps(r['response'])[:3000])
