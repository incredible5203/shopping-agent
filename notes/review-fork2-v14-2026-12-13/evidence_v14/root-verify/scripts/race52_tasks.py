"""Race 52 (raw2 harvest, in progress): train v3 (fork_2 v13) vs sasu_v8 per task, by validator and by task shape.
Shape = mode of distinct cart lines in final placed orders across all feedback bodies present (any agent)."""
import json, gzip, os, glob, collections, math
RAW='/work/_tensor/oro/harvest/race52-2026-12-13/raw2'
sel=json.load(open(RAW+'/race-selection.json'))['agents']
res={}
for a in sel:
    doc=json.load(gzip.open(f"{RAW}/race/{a['race_id']}/{a['agent_version_id']}/problems.json.gz"))['body']
    rows=[]
    for g in (doc.get('generated_results') or doc.get('validator_results') or []):
        v=g['identity']['validator_hotkey'][:8]
        for it in g['items']['items']:
            rows.append((it['item_id'], v, it['verdict_status']=='passed', it.get('episode_result_id'), it.get('step_count')))
    res[a['agent_name']]=rows
# shape from available feedback
sizes=collections.defaultdict(collections.Counter); fams={}
def final_cart(body):
    cart=collections.Counter()
    for st in body.get('interaction') or []:
        for c in st.get('calls') or []:
            a=c.get('args') or {}
            n=c.get('tool_name','')
            # crude: count distinct product ids mentioned in cart-add style calls
            for k,v in a.items():
                if isinstance(v,str) and v.startswith('p-') and ('cart' in n.lower() or 'basket' in n.lower() or 'add' in n.lower()): cart[v]+=1
    return cart
n=0
for f in glob.glob(RAW+'/feedback/*/*.json.gz'):
    try: b=json.load(gzip.open(f))['body']
    except Exception: continue
    n+=1; fams[b['task_id']]=b.get('family')
    if b.get('termination_code')=='placed_order' and b.get('passed'):
        sizes[b['task_id']][len(final_cart(b))]+=1
print('feedback bodies read', n, 'tasks with a passing placed order seen', len(sizes))
T=res['train']; S=res['sasu_v8']
tp=collections.Counter(t for t,v,p,_,_ in T if p); sp=collections.Counter(t for t,v,p,_,_ in S if p)
tasks=sorted({t for t,*_ in T}|{t for t,*_ in S})
better=sum(1 for t in tasks if tp[t]>sp[t]); worse=sum(1 for t in tasks if tp[t]<sp[t])
print('tasks', len(tasks), 'train passes', sum(tp.values()), 'sasu passes', sum(sp.values()))
print('task-level: train better', better, 'worse', worse, 'same', len(tasks)-better-worse)
def signp(a,b):
    n=a+b; k=min(a,b); return min(1.0, 2*sum(math.comb(n,i) for i in range(k+1))/2**n)
print('two-sided sign test p', round(signp(better,worse),3))
# shared validator
tv={v for _,v,_,_,_ in T}; sv={v for _,v,_,_,_ in S}; sh=tv&sv
print('validators train', tv, 'sasu', sv, 'shared', sh)
for v in sh:
    a={t:p for t,vv,p,_,_ in T if vv==v}; b={t:p for t,vv,p,_,_ in S if vv==v}
    only_s=sum(1 for t in a if b.get(t) and not a[t]); only_t=sum(1 for t in a if a[t] and not b.get(t))
    print(f'  shared {v}: train {sum(a.values())} sasu {sum(b.values())}; only sasu {only_s}, only train {only_t}, sign p {round(signp(only_s,only_t),3)}')
# by family (world)
fam=collections.defaultdict(lambda:[0,0,0])
for t in tasks:
    f=fams.get(t,'?'); fam[f][0]+=1; fam[f][1]+=tp[t]; fam[f][2]+=sp[t]
print('by family (tasks, train passes, sasu passes):', dict(fam))
# by shape
sh2=collections.defaultdict(lambda:[0,0,0])
for t in tasks:
    s=sizes[t].most_common(1)[0][0] if sizes[t] else None
    k='unknown(no pass seen)' if s is None else ('one-item' if s<=1 else 'several-item')
    sh2[k][0]+=1; sh2[k][1]+=tp[t]; sh2[k][2]+=sp[t]
print('by shape (tasks, train passes, sasu passes):', dict(sh2))
