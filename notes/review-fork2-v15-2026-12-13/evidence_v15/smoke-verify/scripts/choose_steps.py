import json, glob, collections, re
E='/work/_tensor/oro/private/oro/forks/fork_2/eval/'
c=collections.Counter(); bytask=collections.defaultdict(set)
for f in glob.glob(E+'*/events/*.json'):
    try: d=json.load(open(f))
    except Exception: continue
    if not isinstance(d,list): continue
    task=f.split('/')[-1].split('-',1)[1][:-5]
    for e in d:
        if isinstance(e,dict) and e.get('kind')=='brief':
            for p in e['brief'].get('process') or []:
                if isinstance(p,dict) and p.get('when')=='choose':
                    c[p['step']]+=1; bytask[task].add(p['step'][:60])
APPROVE=re.compile(r'approv|confirm|okay|ok\b|total|basket|cart|before (checking|placing|ordering|buying)|order', re.I)
print('distinct choose steps', len(c), 'tasks', {t:len(v) for t,v in bytask.items()})
for s,n in c.most_common():
    print(n, ('ORDER-LIKE ' if APPROVE.search(s) else '')+s)
