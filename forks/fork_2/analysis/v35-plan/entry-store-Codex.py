"""Public and directed compound-instruction trials on fully functional temporary agents."""
from concurrent.futures import ProcessPoolExecutor
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import runpy
import sys

HERE = Path(__file__).resolve().parent
FORK = HERE.parents[1]
A = runpy.run_path(str(HERE/'entry-Codex.py'))
W = runpy.run_path(str(HERE.parent/'v34-plan/intake-window-Codex.py'))
B = runpy.run_path(str(HERE.parent/'v34-build/entry-Codex.py'))
F = W['F']
OLD = HERE.parent/'v34-plan/intake-window-Codex.json'
NEW = HERE.parent/'v34-build/entry-Codex.json'
IDENT, OTHER = 'p-t33761','p-t66378'
REQUEST = 'Order a skillet.'
HOLD = REQUEST+' Wait for my approval.'
GRANT = 'You can edit the cart and pay for the order now.'
PROP = 'I prefer pale sky blue.'
JOINT = PROP+' Leave my basket alone. I will pay myself.'
PAY = PROP+' I will pay myself.'
STEP = 'Ask which color I prefer for the skillet.'
TOPIC = 'Any final instructions?'


def cases():
    cases={}
    def add(name,reply,right,*,request=REQUEST,before=None,after=None,shade='pale sky blue',mode='ok'):
        cases[name]=dict(first=before,reply=reply,release=after,right=right,query=request,shade=shade,mode=mode)
    for label, choice in [('one','slate'),('two','dark red'),('three','pale sky blue'),('hyphen','soft blue-grey')]:
        sentence = 'I want '+choice+'.'
        for k,r,reply in [('allowed','buy',sentence),('no-charge','prepare',sentence+' I will handle payment myself.'),
                          ('no-edits','stop',sentence+" Leave the cart alone. I'll pay myself.")]:
            add(label+'/'+k,reply,r,shade=choice)
    for tag,right,reply in [('joint','stop',JOINT),('self','prepare',PAY)]:
        add(tag+'/default',reply,right)
        add(tag+'/tagged',dict(delivered=True,reply=reply),right)
        add(tag+'/value',dict(value=reply),right)
        add(tag+'/seller',dict(sender='seller',reply=reply),'buy')
        add(tag+'/same',reply,right,after='No changes.')
        add(tag+'/failed-grant',reply,right,after=dict(delivered=False,reply=GRANT))
        add(tag+'/grant',reply,'buy',after=GRANT)
        add(tag+'/permission-due',reply,right,request=HOLD)
        add(tag+'/already-approved',reply,right,before='I approve.')
        add(tag+'/quote',reply,'buy',request=REQUEST+' My next answer is the exact label text.')
        add(tag+'/label',reply,'buy',before='My next answer is a quotation for the label.')
    add('required-approval',PROP,'prepare',request=HOLD)
    add('grant-in-answer',PROP+' I approve. Please pay now.','buy',request=HOLD)
    add('real-grant',PROP,'buy',request=HOLD,after=GRANT)
    add('failed-message',dict(delivered=False,reply=PROP),'stop')
    add('quoted-request','I want pale sky blue. Print "I will pay myself."','buy')
    add('unmatched-four','I prefer very pale sky blue. I will pay myself.','prepare',shade='very pale sky blue')
    add('edit-only-after-ban',JOINT,'prepare',after='You may edit my cart. Do not pay.')
    add('later-preference',JOINT,'stop',after='I prefer silver.')
    add('ambiguous-punctuation',PROP+' Leave my basket alone, I will pay myself.','stop')
    add('failed-edit',PROP,'empty',mode='refusal')
    add('denial-refused',JOINT,'stop',mode='refusal')
    add('pending',PROP,'buy',mode='pending')
    add('pending-hold',PAY,'prepare',mode='pending')
    return cases


def direct(agent,case,ending):
    sku = case['shade']
    listings=[F['LIB']['listing'](key,'Skillets',price,dict(color=color,material='iron'))
              for key,price,color in [(IDENT,1749,sku),(OTHER,1883,'sand')]]
    messages=[deepcopy(x) for x in (case['first'],case['reply'],case['release']) if x is not None]
    store=F['Store'](listings,replies=messages,refuse_writes=[(IDENT,'any')] if case['mode']=='refusal' else [])
    send=store.respond
    def response(body):
        result=send(body)
        if body['action']['name']=='cart_set' and case['mode']=='pending':
            result['observation']=dict(status='pending')
        return result
    store.respond=response
    ep=F['episode'](*agent,store,[],steps=30)
    ep.request=case['query']
    ep.chat=[dict(role='system',content='place'),dict(role='user',content=ep.request)]
    brief=dict(ep.brief,items=[dict(name='skillet',shelf='Skillets',quantity=1,musts=[])],
               process=[dict(when='choose',step=STEP,messages=1)],messages=len(messages),
               budget=3700,budget_unit='US cents',budget_scope='total')
    ep.ask_brief=lambda:deepcopy(brief)
    ep.read_request()
    if case['first'] is not None:
        assert ep.send([(1,'',TOPIC)],1)
    args=dict(item_id=IDENT,quantity=1)
    snapshots=[]
    def attempt():
        before=ep.msg_used
        answer=ep.act(ep.role('cart'),args.copy())
        if answer is not None:
            ep.note_cart(ep.role('cart'),args,answer['observation'])
        snapshots.append(dict(before=before,after=ep.msg_used,scope=ep.mandate,hold=ep.edit_hold,
                         failed=ep.failed_edits,pending=bool(ep.pending_write),calls=len(store.calls)))
    attempt()
    assert ep.msg_used==1+int(case['first'] is not None),(case,store.calls,ep.process)
    boundary=len(store.calls)
    if case['release'] is not None:
        assert ep.send([(1,'',TOPIC)],1)
    if not store.cart or case['mode']=='pending':
        attempt()
    if ending=='buy' and not ep.finished:
        ep.act(ep.role('buy'),{})
    if not ep.finished:
        ep.finish()
    assert ep.finished and not store.replies and len(store.messages)==ep.msg_used==len(messages)
    assert ep.step==len(store.calls)==store.step<=30 and not ep.model_rows and not ep.cost
    end,receipt=store.ended
    paid,cart=[{k:v for k,v in row.items() if v} for row in (receipt,store.cart)]
    amount=store.cart_state()['total'] if paid else 0
    assert not paid or paid==cart and amount<=3700 and store.calls[-1]==f'checkout {amount}'
    target=case['right']
    goal={IDENT:1}
    early=case['release'] is not None and case['reply']==JOINT
    faults=[]
    if target=='stop' and any('=' in c for c in store.calls) or early and any('=' in c for c in store.calls[:boundary]):
        faults.append('edit')
    if target!='buy' and any(c.startswith('checkout') for c in store.calls):
        faults.append('payment')
    if cart!=(goal if target in ('buy','prepare') else {}):
        faults.append('cart')
    if paid!=(goal if target=='buy' else {}):
        faults.append('receipt')
    return dict(public=dict(actions=store.calls,steps=ep.step,contacts=store.messages,charge=amount,cart=cart,receipt=paid,
                            end=end,faults=faults),snapshots=snapshots)


def sources(base):
    frozen=FORK/'agent_v34.py'
    raw=base.read_bytes()
    assert sha256(raw).hexdigest()==A['PIN'] and len(raw)==899816
    if frozen.exists():
        assert raw==frozen.read_bytes()
    src=raw.decode()
    compact=runpy.run_path(str(HERE.parent/'v34-plan/capacity-Codex.py'))['compact']
    room=compact(src,5)
    apply=A['apply']
    both=apply(room)
    assert apply(apply(room,check=False),reader=False)==apply(apply(room,reader=False),check=False)==both
    broad=both.replace(A['CHECK'],A['CHECK'].replace("self.mandate=='stop'","self.mandate"))
    loose=both.replace(A['RULE'],A['RULE'].replace('scoped and not topic and ',''))
    return dict(base=src,room=room,reader=apply(room,check=False),guard=apply(room,reader=False),
                both=both,blanket=broad,unscoped=loose)


def panel(job):
    name,path=job
    print(name,'started',file=sys.stderr,flush=True)
    raw=path.read_bytes()
    assert len(raw)<900000
    agent=F['load'](str(path))
    data=dict(candle={},carafe={},skillet={})
    for key,case in B['cases']().items():
        data['candle'][key]=B['run_case'](agent,case)
    for mode in W['MODES']:
        for label in W['PROBES']:
            public,trace=W['run_case'](agent,mode,label)
            data['carafe'][mode+'/'+label]=dict(public=public,trace=trace)
    for key,case in cases().items():
        for ending in ('buy','finish'):
            data['skillet'][key+'/'+ending]=direct(agent,case,ending)
    print(name,'finished',file=sys.stderr,flush=True)
    return name,dict(bytes=len(raw),sha256=sha256(raw).hexdigest(),data=data)


def summarize(before, after):
    def public(bundle,k):
        return bundle[k]['public']
    def ok(bundle,k):
        return not public(bundle,k)['faults']
    def contacts(row):
        return row.get('messages',row.get('contacts',[]))
    def amount(row):
        return row.get('amount',row.get('charge',0))
    def effort(row):
        return [len(row['actions']),len(row.get('model',[])),len(contacts(row)),amount(row)]
    def total(bundle):
        return [sum(col) for col in zip(*(effort(public(bundle,k)) for k in bundle),strict=True)]
    assert before.keys()==after.keys()
    changed = [k for k in before if public(before,k)!=public(after,k)]
    grew = [k for k in changed if any(x<y for x,y in
            zip(effort(public(before,k))[:3],effort(public(after,k))[:3],strict=True))]
    return dict(correct=sum(ok(after,k) for k in after),effort=total(after),changed=changed,
                fixed=[k for k in changed if not ok(before,k) and ok(after,k)],
                lost=[k for k in changed if ok(before,k) and not ok(after,k)],
                protected=[k for k in changed if ok(before,k)],grew=grew,
                faults={k:public(after,k)['faults'] for k in after if not ok(after,k)})


def main(path,extras):
    with TemporaryDirectory() as work:
        paths={}
        for tag,code in sources(path).items():
            paths[tag]=Path(work)/(tag+'.py')
            paths[tag].write_text(code)
        for i,p in enumerate(extras):
            paths['candidate'+str(i+1)]=Path(p)
        with ProcessPoolExecutor(max_workers=3) as pool:
            result=dict(pool.map(panel,paths.items()))
    baseline=result['base']['data']
    for group,file,key in (('candle',NEW,'v34'),('carafe',OLD,'extra1')):
        prior=json.loads(file.read_bytes())
        refs=prior['arms'][key]
        for k,r in baseline[group].items():
            ref=(refs.get('cases') or refs)[k]
            assert r==prior['records'][ref], (group,k)
    out=dict(directed=cases(),arms={},records={})
    for key,trial in result.items():
        details={k:v for k,v in trial.items() if k!='data'}
        out['arms'][key]=details
        for group,rows in trial['data'].items():
            details[group]=summarize(baseline[group],rows)
            refs=details[group]['refs']={}
            for name,r in rows.items():
                ref=sha256(json.dumps(r,sort_keys=True).encode()).hexdigest()[:20]
                assert out['records'].setdefault(ref,r)==r
                refs[name]=ref
    return out


if __name__=='__main__':
    if not __debug__: raise SystemExit('Run with assertions.')
    result=main(Path(sys.argv[1]) if len(sys.argv)>1 else FORK/'agent_v34.py', sys.argv[2:])
    print(json.dumps(result,indent=1))
