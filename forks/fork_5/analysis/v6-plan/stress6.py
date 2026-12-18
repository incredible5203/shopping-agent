"""Full entrypoint stores plus direct checks on receiver state and item attribution."""
import sys
from pathlib import Path
from collections import Counter
sys.path.insert(0,str(Path(__file__).resolve().parent))
import controls6 as b
from controls6 import d,t,o,w
p=d.p

def ownership(a):
    rows={}
    for key in ('aisle','department','category','seller','same-owner','wrong','reversed','short','extra','conflict',
                'no-owner','duplicate','partial','near','mixed','stated','over'):
        q=p.initial(a,10)
        q.items=[]
        q.read_items(dict(items=[dict(name=x,shelf=x,quantity=n,musts=[]) for x,n in (('cups',1),('pads',2))]))
        q.process=[]
        q.brief.update(process=[],budget=100,budget_scope='total')
        q.budget=100
        label=dict(department='department',category='category',seller='vendor',stated='shelf').get(key,'aisle_name')
        q.rows={i:dict(sku=i,brand='Same',price=3,stock=4,**{label:s}) for i,s in ((p.ARTICLE,'cups'),('P-634','pads'))}
        q.seen_order=list(q.rows)
        q.cart_lines={p.ARTICLE:1,'P-634':2}
        second=q.rows['P-634']
        if key=='same-owner':second[label]='cups'
        if key=='wrong':second[label]='plates'
        if key=='conflict':second['department']='plates'
        if key=='near':second[label]='pad-s'
        if key=='partial':second.pop(label)
        if key=='mixed':second['category']='plates'
        if key=='no-owner':
            for row in q.rows.values():row.pop(label)
        if key=='reversed':q.cart_lines.update({p.ARTICLE:2,'P-634':1})
        if key=='short':q.cart_lines['P-634']=1
        if key=='extra':q.cart_lines['P-634']=3
        if key=='duplicate':q.items[1].shelf='cups'
        if key=='over':q.budget=7
        q.category_key=lambda:'brand'
        wire=[]
        def route(url,body):
            assert url=='/environment/call'
            wire.append(body['action'])
            return p.result(dict(step=body['step'],finished=True,observation={'ok':True}))
        p.Proxy.target=route
        q.act('pay',{})
        rows[key]=dict(actions=wire,finished=q.finished,issue=q.dispatch_hold,paid=q.billed,bag=q.cart_lines)
    return rows

def changes(a):
    out={}
    for key in ('verified','absent','wrong','failed','other','key','conflict','repeated','timed','spent','ban',
                'fallback','renewed','hold','stale','back','same','silent','answer-alias','other-shelf','changed-cart',
                'revision','denied','ambiguous','repeat-question','combined','bare','early','last'):
        q=p.initial(a,1 if key=='timed' else 10)
        q.request='Choose a product from department "cups". Ask me what "body_finish" I want before buying.'
        q.brief.update(messages=1 if key in ('spent','last') else 3)
        q.process=[]
        q.read_limits(q.brief)
        q.rows[p.ARTICLE]['specifications']={'body finish':'red','body_finish':'blue','other':'round'}
        q.roles.update(open='inspect')
        def page(value):
            observation=dict(q.rows[p.ARTICLE],specifications={'body finish':'red','body_finish':value,'other':'round'})
            q.absorb(q.unspelled('inspect',observation))
        page('blue')
        q.no_contact=key=='ban'
        q.before_silent=key=='silent'
        q.msg_used=int(key=='spent')
        yes='In cups, I need body_finish to be exactly "blue".'
        answer={'reply':yes}
        if key=='wrong':answer={'reply':yes.replace('blue','purple')}
        if key=='failed':answer.update(delivered=False)
        if key=='denied':answer.update(denied=True)
        if key=='other-shelf':answer={'reply':yes.replace('cups','trays')}
        if key=='other':answer={'reply':'I have no other requirements.'}
        if key=='bare':answer={'reply':'Blue.'}
        if key=='key':answer={'reply':yes.replace('body_finish','shape')}
        if key=='answer-alias':answer={'reply':yes.replace('body_finish','body finish')}
        if key=='combined':answer={'reply':yes+' Instead choose green.'}
        if key=='ambiguous':answer.update(response='Red.')
        wire=[]
        def route(url,body):
            assert url=='/environment/call'
            wire.append(body['action'])
            name=wire[-1]['name']
            return p.result(dict(step=body['step'],finished=name=='pay',observation=answer if name=='contact' else {'ok':True}))
        p.Proxy.target=route
        def ask():
            q.send([(1,'','What body_finish do you want for cups?')],floor=1)
        if key not in ('absent','early'):ask()
        if key in ('repeat-question','repeated'):ask()
        if key=='conflict':
            answer={'reply':yes.replace('blue','purple')}
            ask()
        if key=='fallback':
            q.verdicts[q.check_key(list(q.cart_lines))]=True
            page('yellow')
        grant=q.gate_key('order')
        q.gate_ok.add(grant)
        q.receipts[55]=(grant,{p.DUTY})
        q.total_told=(grant[1],8)
        if key=='early':ask()
        if key in ('stale','back','same','hold','renewed','revision','changed-cart'):
            if key=='changed-cart':q.cart_at+=1
            if key=='revision':
                answer={'reply':yes.replace('blue','red')}
                ask()
            if key=='same':page('blue')
            if key in ('stale','hold','back','renewed'):page('green')
            if key in ('back','renewed'):page('blue')
            if key=='renewed':q.gate_ok.add(q.gate_key('order'))
        q.act('pay',{})
        out[key]=dict(finished=q.finished,wire=wire,used=q.msg_used,issue=q.dispatch_hold,paid=q.billed,
                      same=grant==q.gate_key('order'),receipt=55 in q.receipts,told=bool(q.total_told))
    return out

# Check settlement separately from correctness of the conversation.
PAY={
 'stock':'valid renamed unrelated quoted negative brand ordinary',
 'receipt':'valid simple direct wordy waived full',
 'exit':'valid swapped note alone neutral different',
 'duty':'required qualified waiver sibling quoted only-one conditional',
 'joint':'valid plain',
}
OPEN='near no reversed conditional preview requires alias unrelated duplicate opaque fee two-roles'.split()
def expected(k):
    group,key=k.split('/')
    return 'pay' if key in PAY[group].split() else 'open' if group=='exit' and key in OPEN else 'leave'

def score(k,v):
    if v['outcome']!=expected(k):return False
    if k in ('duty/required','duty/only-one','duty/negative','duty/mixed') and not v['contacts']:return False
    if k in ('receipt/prohibited','receipt/banned','receipt/no-room','receipt/waived','duty/negative-contact',
             'duty/waiver','joint/prohibited') and v['contacts']:return False
    return True

def study():
    sources,entry,assign,revisions,summary,trace={},{},{},{},{},{}
    for flags in t.ARMS+['X','Y','EZ','TX','TEFY']:
        code=t.trial(flags)
        name=flags or 'v5'
        sources[name]=dict(bytes=len(code.encode()),sha256=o.sha(code.encode()))
        a=d.load(code)
        rows=entry[name]={k:b.run(a,k) for k in b.CASES}
        assign[name]=ownership(a)
        revisions[name]=changes(a)
        passed=[k for k,r in rows.items() if score(k,r)]
        changeset={k:[entry['v5'][k]['outcome'],r['outcome']] for k,r in rows.items() if r['outcome']!=entry['v5'][k]['outcome']}
        gains=[k for k in passed if not score(k,entry['v5'][k])]
        losses=[k for k in rows if k not in passed and score(k,entry['v5'][k])]
        summary[name]=dict(outcome=dict(Counter(v['outcome'] for v in rows.values())),passed=len(passed),gains=gains,losses=losses,
            changes=changeset,contacts=sum(len(v['contacts']) for v in rows.values()),
            repeat=sum(len(v['terminal'])>1 for v in rows.values()),steps=sum(v['steps'] for v in rows.values()),
            calls=sum(v['requests'] for v in rows.values()),paid=sum(v['paid'] for v in rows.values()),
            peak=max(v['paid']+v['unknown'] for v in rows.values()))
        assert all(r['input']==entry['v5'][k]['input'] for k,r in rows.items())
        if name in ('v5',t.FINAL):
            trace[name]={}
            for k in ('joint/valid','duty/negative','receipt/mixed','stock/near','exit/swapped','joint/missing','receipt/valid'):
                r,events=w.run(a,k,True,b.Store)
                assert rows[k]==r
                trace[name][k]=events
        print(name,len(passed),'loss',losses[:4],file=sys.stderr,flush=True)
    return dict(control=o.pin(),sources=sources,summary=summary,entry=d.pack(entry),traces=trace,
                attribution=d.pack(assign),revisions=d.pack(revisions))

if __name__=='__main__':
    assert __debug__
    print(o.encode(study()),end='')
