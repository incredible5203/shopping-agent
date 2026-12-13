import json, glob, hashlib, collections, re
E='/work/_tensor/oro/private/oro/forks/fork_2/eval/'
groups=collections.defaultdict(list)
for f in sorted(glob.glob(E+'run*/calls.jsonl')):
    run=f.split('/eval/')[1].split('/')[0]
    for l in open(f):
        r=json.loads(l)
        if 't-6fd2a792df' not in r['episode'] and 't-108fbf1075' not in r['episode'] and 't-3254025544' not in r['episode']: continue
        req=r.get('request') or {}
        head=json.dumps(req.get('messages',[{}])[0].get('content'))[:200]
        if 'You choose the questions' not in head: continue
        h=hashlib.sha256(json.dumps(req,sort_keys=True).encode()).hexdigest()[:12]
        c=r['response']['choices'][0]['message']['content']
        p=json.loads(re.search(r'\{.*\}',c,re.S).group(0))
        groups[h].append((run, r['episode'][3:20], [a['label'] for a in p['ask']][:3]))
for h,v in groups.items():
    if len(v)>1: print(h, v)
