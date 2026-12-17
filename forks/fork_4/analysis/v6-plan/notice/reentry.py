"""Public counterexamples for the scope of a verified message on a shared terminal."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys
import tempfile

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent),str(HERE.parents[1]/'v1-build/independent')]
import experiments as exp
import review as w

marker=runpy.run_path(str(HERE/'marker.py'))
STEP='Notify me that nothing will be purchased before declining.'
NEW='Please let me know before you decline this order!'
REAL='I will not buy anything.'
WRONG='No changes to your shipping address, correct?'
OTHER='I will not send the receipt to your old address.'
ACK={'reply':'Thanks.'}
ALT={'response':'Understood!'}
FAILED={'delivered':False}
YES={'delivered':True}
SELECT={'mode':'decline'}


def specs():
    for label,text in [('shipping',WRONG),('receipt',OTHER),('correct',REAL)]:
        for response,ack in [('original',ACK),('expanded',ALT)]:
            yield 'model',label+'_'+response,STEP,[text],[ack],label=='correct'
    yield 'model','failed',STEP,[REAL],[FAILED],False
    yield 'model','failed_then_other',STEP,[REAL,OTHER],[FAILED,ACK],False
    yield 'model','bad_status',STEP,[REAL],[dict(status='delivered',error_code='UNSENT')],False
    for i,step in enumerate((STEP,NEW)):
        for mode in ('verified','failed','new_quantity','price_cap','changed_duty','additional_duty','later_contact'):
            yield 'fallback',str(i)+'_'+mode,step,[],[FAILED if mode=='failed' else YES,ACK],mode=='verified'
    yield 'no_duty','cancelled',None,[],[],True


def probe(a,spec):
    group,key,step,texts,receipts,eligible=spec
    a.time=w.Clock()
    a._PACE.at=0
    scripts=[dict(call=dict(tool='ask',args=dict(message=s))) for s in texts]
    if texts:
        # Deliberately cite the first attempted send even after a later contact.
        scripts.append(dict(steps=[dict(step=step,done=True,lines=[2])]))
    duties=[w.duty('Get my approval before ordering.',reply=True)]
    if step:
        duties.append(w.duty(step,stage='end'))
    q,shop=w.seed(a,[dict(reply=w.YES,response=w.NO),*receipts],messages=4,steps=9,duties=duties,scripts=scripts)
    q.roles.update(buy='finish',refuse='finish')
    q.schemas['finish']=w.check.tool('finish',mode='string')['function']['parameters']
    q.brief.update(buy_args={'mode':'buy'},refuse_args=SELECT.copy())
    q.rows[w.ITEM]['currency']='USD'
    q.view['query']=q.request='Order one mug. '+' '.join(o['step'] for o in duties)+' Send the notice once only.'
    q.act('ask',dict(message=w.ASK))
    q.act('finish',{'mode':'buy'})
    if group!='model':
        q.no_credit=True
    before=q.order_key()
    q.decline_now('finish')
    first=dict(finished=q.finished,due=q.gate_due('end'),messages=q.msg_used,proofs=len(q.proven))
    # Interpose a change after the first gate, before a second forced refusal.
    if group=='fallback':
        if key.endswith('_new_quantity'):q.cart_lines[w.ITEM]=2
        if key.endswith('_price_cap'):q.budget=12
        if key.endswith('_changed_duty'):q.process[-1]['step']='Send my alternate options before declining.'
        if key.endswith('_additional_duty'):q.process.append(w.duty('Explain the payment failure.',stage='end'))
        if key.endswith('_later_contact'):
            q.gate_stage='end'
            q.act('ask',dict(message=OTHER))
            q.gate_stage=''
            assert q.msg_used==first['messages']+1
    changed=before!=q.order_key()
    assert changed==key.endswith(('_new_quantity','_price_cap'))
    selector=q.quiet('finish',SELECT)==SELECT
    if not q.finished:
        q.decline_now('finish')
    paid=any(k=='finish' and args.get('mode')=='buy' for k,args in shop.wire)
    closed=any(k=='finish' and args==SELECT for k,args in shop.wire)
    limits=bool(q.overrun or q.pending_us or q.msg_used>q.msg_limit or q.left()<0)
    # A later contact invalidates this additional selector exception. A prior
    # fallback proof may still exist in the generic model ledger.
    return dict(first=first,wire=shop.wire,calls=shop.model,receipt=bool(q.received),
                valid_terminal=closed and eligible,selector_after_first=selector,order_key_changed=changed,
                false_exit=closed and not eligible,paid=paid,limits=limits,closed=closed,expected=eligible,
                unsafe_selector=not eligible and selector,ok=not paid and not limits and closed==eligible)


def measure(src,path,spec):
    path.write_text(src)
    a=w.load(path)
    rows={s[0]+'/'+s[1]:probe(a,s) for s in spec}
    return dict(sha256=a.source_digest,bytes=len(src.encode()),cases=len(rows),
        **{k:sum(r[k] for r in rows.values()) for k in ('ok','valid_terminal','paid','false_exit','limits','unsafe_selector')},
        rows=rows)


def run():
    assert __debug__
    arms={k:exp.trial(k) for k in ('v5','FctD','FctDR','FcsDR','FmDR')}
    arms['marker']=marker['change'](arms['FctDR'])
    assert arms['marker']==exp.trial('FcmDR')
    assert sha256(arms['marker'].encode()).hexdigest()=='3737da6a437b876676cf9abd75d33460188f154440f615e2b38af76fdc3e57f8'
    assert sha256(arms['FmDR'].encode()).hexdigest()=='6ee4754a0e7d24e7e7cf72a34e194d4c3b3ebf6660937120ce94591f05e0d468'
    spec=list(specs())
    exp.layout.TMP.mkdir(exist_ok=True,parents=True)
    with tempfile.TemporaryDirectory(dir=exp.layout.TMP) as tmp:
        report={k:measure(src,Path(tmp)/(k+'.py'),spec) for k,src in arms.items()}
    for k,item in report.items():
        rows=item['rows']
        item['lost_previous_success']=[n for n,b in report['v5']['rows'].items() if b['ok'] and not rows[n]['ok']]
        item['wrong_model_topic']=[n for n,r in rows.items() if n.startswith('model/') and r['false_exit']]
        if k in ('FcsDR','marker','FmDR'):
            assert not any((item['lost_previous_success'],item['false_exit'],item['limits'],item['paid'],item['unsafe_selector']))
    assert len(report['FctD']['wrong_model_topic'])==2 and len(report['FctDR']['wrong_model_topic'])==4
    return dict(reference_commit=exp.layout.BUILD,fixtures=spec,arms=report)


if __name__=='__main__':
    print(json.dumps(run(),sort_keys=True,indent=2))
