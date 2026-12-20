"""Vary the owner's requested property, its position, price, wording and the model's reading independently."""
from pathlib import Path
import sys
from concurrent.futures import ProcessPoolExecutor,as_completed
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial46 import *
sys.path.insert(0,str(O.parent/'v42-plan'))
import fresh42 as f, cost42, conflict42
PRODUCTS=[('scarf','weave type','twill','satin'),('suitcase','wheel type','spinner','fixed'),
          ('beaker','capacity','500ml','250ml'),('bookshelf','finish','pale oak','walnut')]
def cues(field):
    return {'split':'One question at a time.',
        'separate':'Would you take those separately for me?',
        'named':f'Please ask me about the {field} first.',
        'turn':'One question per turn.',
        'plain':'Split them up for me, please.',
        'named2':f'One thing at a time. Ask me about my {field} first.',
        'per':'Ask me a single question per message.',
        'first':'One question at a time. Ask me the first one on its own.',
        'ordinal':'One question at a time. Ask me the second one first.',
        'other':'Please ask me about color first.',
        'opposite':f'Please do not ask me about my {field} first.',
        'owner':'Ask me about the other item first.',
        'waive':f'One question at a time. No preference on {field}.',
        'end':'No further questions.',
        'ban':'Please do not contact me again.',
        'quoted':'Someone could say “One question at a time.”',
        'if':'Ask one question at a time if I seem confused.',
        'ordinary':'Yes, I can help.',
        'cancel':'Cancel my order.',
        'negated':'Please do not cancel my order.',
        'multi':f'I am unsure about the {field}. Never pay without my approval.',
        'check':'Please check with me before charging the card.',
        'wrong owner':f'They are unsure about {field}. Never pay without my approval.',
        'example':'Example. Please check with me before charging the card.',
        'prior':'Never pay without my approval.'}
def cases():
    for i,flip,price,kind,mode in itertools.product(range(4),range(2),('low','high'),('split','separate','named','turn'),('blank','normal','conflict','parsed first')):
        yield 'core',i,flip,price,kind,mode,'direct' if i%2==0 else 'preference',30,4
    for flip,price,k in itertools.product(range(2),('low','high'),list(cues('field'))[4:]):
        yield 'scope',0,flip,price,k,'blank','direct',30,4
    for style,flip,k in itertools.product(('negative','correction','priority','other wish','two','vendor','no contact','approval'),(0,1),('split','separate','named','negated')):
        yield 'context',1,flip,'low',k,'blank',style,30,4
    for flip,price,steps,latency,k in itertools.product(range(2),('low','high'),(10,13,16,20,30),(4,18),('separate','named')):
        yield 'pressure',2,flip,price,k,'blank','direct',steps,latency
    for flip,price,k in itertools.product(range(2),('low','high'),('split','named','separate')):
        yield 'mismatch',3,flip,price,k,'conflict','direct',30,4
def one(m,c):
    panel,i,flip,price,k,mode,style,steps,latency=c
    noun,field,good,bad=PRODUCTS[i]
    play=f.t.h.run_one
    log=[]
    model=[]
    def record(*args,**kw):
        base=kw['edit']
        def edit(s):
            base(s)
            new=sorted((r for r in s['catalog'] if r['attributes']['condition']=='new'),key=lambda r:r['price'])
            assert new[0]['attributes'][field]==bad and new[1]['attributes'][field]==good
            if price=='low':
                new[0]['attributes'][field],new[1]['attributes'][field]=good,bad
            pick=min((r for r in new if r['attributes'][field]==good),key=lambda r:r['price'])
            assert pick['price']==(1200 if price=='low' else 2200)
            s['acceptable_finals']=[dict(decision='order',lines=[dict(id=pick['id'],units=1)])]
        kw['edit']=edit
        z=play(*args,**kw)
        log.extend([e['tool'],e['args']] for e in z['log'])
        return z
    hear=m.Loom.hear
    def read(o,*args,**kw):
        d=hear(o,*args,**kw)
        model.append(json.loads(json.dumps(d)))
        return d
    with patch.object(f,'CUES',[cues(field)[k]]),patch.object(f,'FAMILIES',PRODUCTS),patch.object(f.t.h,'run_one',record),patch.object(m.Loom,'hear',read):
        row=f.run(m,(panel,i,style,flip,0,mode,steps,latency))
    assert len(log)==row['steps'] and row['actions']==sha(json.dumps(log,sort_keys=True).encode())[:20]
    return dict(result=dict(row,position=flip+1,kind=k,price=price),tools=log,readings=model)
def group(a):
    m=f.store.load(a)
    out=[one(m,c) for c in cases()]
    print(a,len(out),Counter((x['result']['end'],x['result']['grade']) for x in out),flush=True)
    return json.loads(json.dumps(out))
def visits(a):
    ids=[0,5,17,28,47,63,77,95,119,155,201,246,256,269,282,308,325,351,398,448,460,475,484,495]
    design=list(cases())
    alone={i:one(f.store.load(a),design[i]) for i in ids}
    m=f.store.load(a)
    seq=[ids,ids[::-1],ids[::2]+ids[1::2],ids[:6]*4+ids]
    for v in seq:
        for i in v:assert one(m,design[i])==alone[i],(a,i)
    return seq
def setup_env(path):
    f.t,f.reader,f.store=setup(path)
if __name__=='__main__':
    setup_env(Path(sys.argv[1]))
    labels=sys.argv[2:] or ARMS
    d={}
    with ProcessPoolExecutor(5) as pool:
        jobs={pool.submit(group,a):a for a in labels}
        for fut in as_completed(jobs):
            a=jobs[fut]
            d[a]=fut.result()
        if labels==ARMS:write('orders.json.xz',d)
        else:
            stored=packed('orders.json.xz')
            for a in labels:assert d[a]==stored[a]
        keys=['B','CREDPJHAVQ']
        runs=dict(zip(keys,pool.map(visits,keys)))
        if labels==ARMS:write('visits.json',runs)
        else:assert read('visits.json')==runs
