"""Independent: replica task shapes from labels (correct orders' line counts), decline-correct, hidden needs, confused pools, step limits, label categories."""
import gzip, json, collections
t=json.load(gzip.open('/work/_tensor/oro/private/oro/notes/qualifying-replica/data/tasks.json.gz'))
shape=collections.Counter(); dec=[]; hid=collections.Counter(); conf=0; steps=collections.Counter(); cats=collections.Counter(); nep=0
for tid,x in t.items():
    L=x['labels']; corr=[]
    for key,o in (L.get('orders') or {}).items():
        cats.update(o.get('counts',{}))
        if o.get('category')=='correct': corr.append(len(json.loads(key)))
    d=L.get('decline') or {}
    cats.update(d.get('counts',{}))
    if d.get('category')=='correct': dec.append(tid)
    shape[max(corr) if corr else None]+=1
    hid[len(x.get('hidden_needs') or [])]+=1
    conf+= bool((x.get('shopper') or {}).get('confused'))
    steps[x['step_limit']]+=1
    nep+=x.get('episodes',0)
print('tasks',len(t),'correct-order max lines',dict(shape)); print('decline-correct',dec)
print('hidden needs count per task',dict(hid)); print('confused pools',conf); print('step limits',dict(steps))
print('label category counts (episodes)',dict(cats), 'sum',sum(cats.values()), 'episodes field sum',nep)
