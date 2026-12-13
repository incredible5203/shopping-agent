import json, glob, hashlib, collections, re
E='/work/_tensor/oro/private/oro/forks/fork_2/eval/'
def parse(c):
    try:
        m=re.search(r'\{.*\}', c, re.S); return json.loads(m.group(0))
    except Exception: return None
groups=collections.defaultdict(list)
for f in sorted(glob.glob(E+'run*/calls.jsonl')):
    run=f.split('/eval/')[1].split('/')[0]
    for l in open(f):
        r=json.loads(l)
        req=r.get('request') or {}
        if not isinstance(req,dict) or 'messages' not in req: continue
        head=json.dumps(req['messages'][0].get('content'))[:200]
        kind='plan' if 'You choose the questions' in head else 'brief' if 'You prepare a shopping task' in head else None
        if not kind: continue
        h=hashlib.sha256(json.dumps(req,sort_keys=True).encode()).hexdigest()[:16]
        try: c=r['response']['choices'][0]['message']['content']
        except Exception: continue
        p=parse(c)
        if kind=='plan':
            key=json.dumps([(a.get('item'),a.get('label')) for a in (p or {}).get('ask',[])]) if p else None
            first=json.dumps([(a.get('item'),a.get('label')) for a in (p or {}).get('ask',[])][:2]) if p else None
        else:
            key=json.dumps(p,sort_keys=True) if p else None; first=None
        groups[(kind,h)].append((run, r['episode'], key, first))
stat=collections.Counter(); ex=[]
for (kind,h),v in groups.items():
    if len(v)<2: continue
    stat[(kind,'groups')]+=1
    keys=set(k for _,_,k,_ in v)
    stat[(kind,'same_parsed' if len(keys)==1 else 'differing_parsed')]+=1
    if kind=='plan':
        firsts=set(f for _,_,_,f in v)
        stat[(kind,'same_first_two_labels' if len(firsts)==1 else 'differing_first_two_labels')]+=1
        if len(firsts)>1 and len(ex)<6: ex.append([(r,e,f) for r,e,_,f in v][:4])
print(dict(stat))
for e in ex: print(e)
