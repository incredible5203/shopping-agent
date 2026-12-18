"""Fixed decision boundaries only. No new completion, tool call, authority or rescore of the candidate."""
from pathlib import Path
from collections import Counter,defaultdict
import re,sys,json,runpy
sys.path.insert(0,str(Path(__file__).resolve().parent))
from paid21 import panel,replay,s
from anatomy21 import ARM,v

def pick(q,public,categories,check):
    # Diagnostic selector. Supply perfect category routing, isolate only evidence before price.
    basket={}
    for cat,qty in categories:
        hits=[k for k,p in public.items() if p.get('aisle_name')==cat and p.get('stock_ok') is True and not check(q,k)]
        if not hits:return {}
        basket[min(hits,key=lambda k:public[k]['price'])]=int(qty)
    return basket

def observe(apis,c,a,r):
    query=c['query']
    categories=[(cat,n) for n,cat in re.findall(r'(\d+) units? from the exact store category "([^"]+)"',query)]
    budget=int(re.search(r'at most (\d+) US cents',query)[1])
    assert len(categories)==len(c['lines'])
    states={}
    for code,agent in apis.items():
        q=object.__new__(agent.Heron)
        q.request=query
        q.rows={}
        q.id_key='id'
        states[code]=q
    public={}
    first=None
    def unproved(q,k):
        cat=public[k]['aisle_name'].casefold()
        if cat not in q.field_terms():return False
        return not q.field_terms()[cat][1] or k not in q.named_rows or q.field_conflict(k,(True,False))
    def snapshot():
        return {code:pick(states[ARM],public,categories,fn) for code,fn in {
            'positive':unproved,'all_sources':lambda q,k:unproved(states['ERNSWC'],k),'price':lambda q,k:False,'old':lambda q,k:states['ERSWC'].field_conflict(k,(False,True)),'E':lambda q,k:q.field_conflict(k,(False,)),
            'R':lambda q,k:q.field_conflict(k,(True,)),
            'S':lambda q,k:q.field_conflict(k,(False,True)),
            'strict':lambda q,k:q.field_conflict(k,(False,True)) or 'facts' not in public[k]}.items()}
    for i,act,o,shop in replay(c,a):
        name=act['name']
        if name=='put_quantity' and first is None:first=snapshot()
        if name=='contact_customer':
            for q in states.values():q.field_answer(o)
        if name in ('find_goods','detail_product','contrast_products'):
            for code,q in states.items():
                if 'J' not in code or name!='find_goods':q.field_details(o)
            for row in o.get('listings_set',[o]):
                if 'id' in row:public.setdefault(row['id'],{}).update(row)
    last=snapshot()
    def grade(bag):
        if not bag:return 'empty'
        if sum(public[k]['price']*n for k,n in bag.items())>budget:return 'cap'
        return s.evaluate(c,'order',bag,True,True,False)
    def score(picks):return {k:grade(b) for k,b in picks.items()}
    cart=shop.cart
    def flags(q,origins):return any(q.field_conflict(i,origins) for i in cart)
    q=states[ARM]
    blocks={code:flags(states[code],(False,True)) for code in ('G','L')}
    blocks.update(E=flags(q,(False,)),R=flags(q,(True,)),ER=flags(q,(True,False)))
    # Force-finalize is intentionally harmful. Test it on the recorded cart only.
    forced=s.evaluate(c,'order',cart,shop.asked,shop.consent,False) if cart else 'empty'
    return dict(verdict=r['verdict'],first=score(first or last),last=score(last),blocked=[k for k,b in blocks.items() if b],
                force=forced,approval=c['approval'],consent=shop.consent,
                overlap=last['S']==cart,steps_left_at_decision=56-len(a),messages_left=3-shop.messages)

def run():
    load=runpy.run_path(str(v.HERE.parent/'v3-plan/choice/probe.py'))['load']
    apis={arm:load(v.write(arm)) for arm in (ARM,'G','L','ERSWC','ERNSWC')}
    tasks={c['task']:observe(apis,c,a,r) for c,r,a,g in panel()}
    summary={}
    for key in sorted({r['verdict'] for r in tasks.values()}):
        group=[r for r in tasks.values() if r['verdict']==key]
        summary[key]=dict(n=len(group),blocks=Counter(k for r in group for k in r['blocked']),force=Counter(r['force'] for r in group))
        for point in ('first','last'):
            summary[key][point]={k:Counter(r[point][k] for r in group) for k in group[0][point]}
    return dict(arms={k:a.source_digest for k,a in apis.items()},summary=summary,tasks=tasks)

if __name__=='__main__':print(json.dumps(run(),sort_keys=True))
