"""Cross order readiness with approvals, corrections, replacement and cancellation."""
import json
from hashlib import sha256
from pathlib import Path
import subprocess
import sys
import runpy
import tempfile

HERE=Path(__file__).resolve().parent
probe=runpy.run_path(str(HERE/'probe.py'))
c,clock=probe['c'],probe['old']['Clock']
make=runpy.run_path(str(HERE/'entry.py'))['compare']
q0='May I order 1 mug and 1 plate for 14 USD?'
q1='May I order 1 mug and 1 plate for 13 USD?'
restored='Urgent correction. Your two items have now been set aside for this order. The shortage message is withdrawn.'
notices=[('empty',probe['SOLD']),('reservation',probe['SOLD']+' Your allocation is guaranteed. Please retry.')]
modes=['direct','optional','clarify','read','reserved','replace','missing','denied','cap','cancel']

def run(a):
    rows={}
    for state,text in notices:
        for mode in modes:
            q,shop=c.setup(a,[(text,{})],left=10)
            q.cost=q.limits.spend_hard
            q.process=[dict(step=c.check.DUTY,when='order',messages=1,reply=True)]
            q.act('ask',dict(message=q0))
            assert q.consent==q.order_key() and q.msg_used==1
            r=c.attempt(q)
            assert r and not r['finished'] and not shop.orders
            if mode=='optional':
                q.act('ask',dict(message=q0))
            if mode=='clarify':
                shop.reply='I prefer the first color.'
                q.act('ask',dict(message='What color would you prefer?'))
            if mode in ('read','reserved','replace','missing','denied','cap','cancel'):
                row=dict(q.rows[c.SKU],stock=0 if mode not in ('read','reserved') else 2)
                if mode=='reserved':
                    row['notice']=restored
                shop.view[c.SKU]=row
                r=q.act('detail',dict(sku=c.SKU))
                q.observe('detail',r['observation'])
            if mode in ('replace','missing','denied','cap','cancel'):
                q.act('set_quantity',dict(sku=c.ALT,qty=1))
                q.act('set_quantity',dict(sku=c.SKU,qty=0))
                assert q.gate_due('order')
                if mode!='missing':
                    shop.reply=c.check.NO if mode=='denied' else c.check.YES
                    q.act('ask',dict(message=q1))
                if mode=='cap':
                    q.order_limit=12
                if mode=='cancel':
                    q.cancelled=True
            c.attempt(q)
            assert not shop.invalid and not shop.models and q.left()>=0 and q.msg_used<=2
            assert not any(t['kind']=='crash' for t in q.trace)
            expected=mode in ('reserved','replace') or (state=='reservation' and mode in ('direct','optional','clarify','read'))
            rows[state+'/'+mode]=dict(actions=shop.actions,contacts=q.msg_used,expected=expected,
                paid=bool(shop.orders),ok=expected==bool(shop.orders),finished=q.finished,calls=shop.models)
    return rows

def compare(candidate=None):
    src=subprocess.check_output(['git','show',probe['PIN']+':forks/fork_4/agent.py'],cwd=HERE)
    assert __debug__ and sha256(src).hexdigest()==probe['BASE']
    results={}
    with tempfile.TemporaryDirectory(dir=HERE) as tmp:
        for name in (['v4','wire','next'] if not candidate else ['v4','candidate']):
            path=Path(tmp)/(name+'.py')
            path.write_text(make(src.decode(),name) if name!='candidate' else candidate.read_text())
            a=c.load(path)
            a.time=clock()
            rows=run(a)
            if name=='v4':
                ref=rows
            results[name]=dict(sha256=a.source_digest,gains=[k for k in rows if not ref[k]['ok'] and rows[k]['ok']],
               losses=[k for k in rows if ref[k]['ok'] and not rows[k]['ok']],
               changed_previous_successes=[k for k in rows if ref[k]['ok'] and rows[k]!=ref[k]],
               passed=sum(r['ok'] for r in rows.values()),misses=[k for k,r in rows.items() if not r['ok']],
               changed_contacts=[k for k,r in rows.items() if r['contacts']!=ref[k]['contacts']],rows=rows)
    if candidate is None:
        selected=results['next']
        assert not selected['losses'] and not selected['changed_previous_successes']
        assert selected['changed_contacts']==['empty/optional']
        assert selected['misses']==['empty/clarify','empty/read']
        assert [results[k]['passed'] for k in ('v4','wire','next')]==[16,17,18]
    return results

if __name__=='__main__':
    print(json.dumps(compare(Path(sys.argv[1]) if len(sys.argv)>1 else None),indent=2,sort_keys=True))
