"""Observed local actions and current evidence readers. No model output is reconstructed."""
import csv,json,lzma,sys,runpy
from collections import Counter
from pathlib import Path
from hashlib import sha256
sys.path.insert(0,str(Path(__file__).resolve().parent))
import candidate27 as v
E=v.HERE.parent/'v26-eval'
sys.path[:0]=[str(E),str(v.HERE.parent/'v21-plan')]
import report
import paid21 as old
from shop import Shop,evaluate
load=runpy.run_path(str(v.HERE.parent/'v3-plan/choice/probe.py'))['load']

def panel():
    d=v.c.read(E/'results.json')
    assert __debug__ and d['freeze']==v.BASE and d['agent_sha256']==v.PIN
    digest=sha256((E/'evidence.json.xz').read_bytes()).hexdigest()
    assert digest==d['evidence_sha256']=='50e1e5b96a454c2ab20b71602e36d558aee83db8c08ed5e66925121bd29b58b8'
    assert sha256((E/'paired.csv').read_bytes()).hexdigest()==d['pairs_sha256']
    pairs={r['task']:r for r in csv.DictReader((E/'paired.csv').read_text().splitlines())}
    data=json.loads(lzma.decompress((E/'evidence.json.xz').read_bytes()))
    trials={t['result']['task']:t for batch in data.values() for t in batch['records']}
    assert len(trials)==len(pairs)==540
    for c in report.runner.schedule():
        key=c['task']
        trial=trials[key]
        row=trial['result']
        pair=pairs[key]
        assert row['verdict']==pair['v26_verdict'] and report.cart_state(c,row)==pair['v26_state']
        yield c,row,trial['actions'],pair

def probe(agent,c,r,actions,g):
    q=object.__new__(agent.Heron)
    q.request=c['query']
    q.rows={}
    q.id_key='id'
    q.field_terms()
    seen={}
    asks=[]
    edits=[]
    cuts=[]
    def state(sku):
        x=seen.get(sku,{})
        cat=x.get('aisle_name','').casefold()
        t=q.named_terms.get(cat)
        if not t:return 'unconstrained'
        if not t[1]:return 'waiting'
        if sku not in q.named_rows:return 'unread'
        if q.field_conflict(sku,(False,True)):
            return 'conflict' if q.named_rows[sku][1] else 'omitted'
        return 'match'
    for i,act,o,shop in old.replay(c,actions):
        name=act['name']
        if name=='contact_customer':
            before=dict(q.named_terms)
            q.field_answer(o)
            text=act['args']['note_text']
            asks.append(dict(i=i,lost=sorted(set(before)-set(q.named_terms)),order=q.order_question(text),
                permission=q.permission(text),asked=shop.asked,grant=o.get('value','').startswith('Yes, I approve'),
                phrase=text,answer=o.get('value'),lines=sorted(state(k) for k in shop.cart)))
        if name in ('find_goods','detail_product','contrast_products'):
            if name!='find_goods':q.field_details(o)
            for x in o.get('listings_set',[o]):
                if 'id' in x:seen.setdefault(x['id'],{}).update(x)
        if name=='put_quantity' and 'qty' in o:
            k=o['id']
            edits.append(dict(i=i,qty=o['qty'],state=state(k),sku=k))
        if shop.cart:
            defects=sorted(k for k in shop.cart if state(k) in ('conflict','omitted'))
            if defects and not cuts:cuts.append(dict(i=i,first=defects,messages=shop.messages))
    assert shop.verdict()==r['verdict'] and r['cart']==dict(shop.cart)
    proper=any(x['grant'] and x['order'] for x in asks)
    flags=sorted(state(k) for k in shop.cart)
    obs=old.inspect(c,r,actions,[])
    return dict(group=g['v26_state'],old=g['v20_state'],change=g['change'],asks=asks,flags=flags,edits=edits,
                recognized=proper,cut=cuts,wall=r['wall'],**obs)

def run():
    agent=load(v.write('base'))
    data={}
    for c,r,a,g in panel():
        data[c['task']]=probe(agent,c,r,a,g)
    return dict(sha256=agent.source_digest,tasks=data)

if __name__=='__main__':print(json.dumps(run(),sort_keys=True))
