import json, glob, hashlib, collections
E='/work/_tensor/oro/private/oro/forks/fork_2/eval/'
groups=collections.defaultdict(list)
for f in sorted(glob.glob(E+'run*/calls.jsonl')):
    run=f.split('/eval/')[1].split('/')[0]
    for l in open(f):
        r=json.loads(l)
        req=r.get('request') or {}
        if not isinstance(req,dict) or 'messages' not in req: continue
        h=hashlib.sha256(json.dumps(req,sort_keys=True).encode()).hexdigest()[:16]
        try: c=r['response']['choices'][0]['message']; out=json.dumps({'content':c.get('content'),'tool_calls':c.get('tool_calls')},sort_keys=True)
        except Exception: continue
        kind=('plan' if 'You choose the questions' in json.dumps(req['messages'][0].get('content'))[:200] else 'brief' if 'You prepare a shopping task' in json.dumps(req['messages'][0].get('content'))[:200] else 'other')
        groups[(kind,h)].append((run, r['episode'], out))
stat=collections.Counter()
for (kind,h),v in groups.items():
    if len(v)<2: continue
    outs=set(o for _,_,o in v)
    stat[(kind,'groups')]+=1; stat[(kind,'identical_outputs' if len(outs)==1 else 'differing_outputs')]+=1
print(dict(stat))
