"""Per-task record vocabulary from race observations: fact keys, fact values, section names (read-only)."""
import pickle, collections, json, re, sys
PID=re.compile(r'^p-[0-9a-f]{12}$')
def walk(o,d=0):
    if d>8: return
    if isinstance(o,dict):
        yield o
        for v in o.values(): yield from walk(v,d+1)
    elif isinstance(o,list):
        for v in o: yield from walk(v,d+1)
FACTS=('facts','item_properties','attributes','specs','properties','details','features')
def records(obs):
    """dict records with a p- id; text 'id: p-..' records parsed loosely."""
    out=[]
    for d in walk(obs):
        ids=[v for v in d.values() if isinstance(v,str) and PID.match(v)]
        if ids: out.append(d)
    return out
def text_record(s):
    # 'id: p-xxx | key: value | ...' or newline separated
    parts=re.split(r'\s*\|\s*|\n',s)
    rec={}
    for p in parts:
        k,c,v=p.partition(':')
        if c: rec[k.strip()]=v.strip()
    return rec
def task_vocab(eps):
    V=collections.defaultdict(lambda:{'keys':collections.Counter(),'vals':collections.defaultdict(collections.Counter),'sections':collections.Counter()})
    for e in eps:
        b=e['body']
        if not b: continue
        t=b['task_id']
        for s in b['interaction']:
            for c in s['calls']:
                o=c['observation']
                if isinstance(o,dict) and set(o)=={'value'} and isinstance(o['value'],str) and 'id: p-' in o['value']:
                    o=text_record(o['value'])
                for r in records(o):
                    for fk in FACTS:
                        blk=r.get(fk)
                        if isinstance(blk,dict):
                            for k,v in blk.items():
                                V[t]['keys'][k.lower().replace('_',' ')]+=1
                                V[t]['vals'][k.lower().replace('_',' ')][str(v).lower()]+=1
                    for k,v in r.items():
                        if isinstance(v,str) and re.search(r'section|category|department|aisle|shelf|dept',k,re.I):
                            V[t]['sections'][v]+=1
    return V
if __name__=='__main__':
    race=int(sys.argv[1])
    eps=pickle.load(open(f'/tmp/claude-0/s/135468745016/scratchpad/fork2-rca/rc3-data/eps{race}.pkl','rb'))
    V=task_vocab(eps)
    out={t:{'keys':dict(v['keys']),'vals':{k:dict(c) for k,c in v['vals'].items()},'sections':dict(v['sections'])} for t,v in V.items()}
    pickle.dump(out,open(f'vocab{race}.pkl','wb'))
    print(len(out)); t='t-2b39ddf3c1'
    if t in out: print(out[t]['keys'], out[t]['sections'])
