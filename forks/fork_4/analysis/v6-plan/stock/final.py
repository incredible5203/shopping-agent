"""Check the exact planning hash on stock controls and new renamed-store paths."""
import json
from pathlib import Path
import runpy
import sys
import tempfile

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
import experiments as exp
p=runpy.run_path(str(HERE/'probe.py'))
contracts=runpy.run_path(str(HERE/'contracts.py'))
entry=runpy.run_path(str(HERE/'entry.py'))
w=p['review']
PIN='3737da6a437b876676cf9abd75d33460188f154440f615e2b38af76fdc3e57f8'

def relabeled(a):
    rows={}
    names={'ask':'seek_clearance','cart':'revise_pack','buy':'place_trade','open':'look_up_unit'}
    callbacks={'ask':'ask','cart':'set_quantity','buy':'checkout','open':'inspect'}
    roles={v:k for k,v in names.items()}
    for scenario in ('unresolved','shop_promise','reserved','amended','substitute','substitute_denied',
                     'substitute_cost','other_refusal','renamed_correction','substitute_withdrawn','substitute_history'):
        for steps in (5,10):
            a.time,a._PACE.at=w.Clock(),0
            answer={'substitute_denied':'No, do not place my order.',
                    'substitute_history':dict(reply='Yes.',correction='Cancel my order.'),
                    'substitute_withdrawn':dict(reply='Yes.',correction='Cancel my order.'),
                    'renamed_correction':dict(reply='Yes.',correction='The item has been set aside for me.')}.get(scenario,w.YES)
            q,shop=w.seed(a,[w.YES,answer],steps=steps,messages=2)
            q.no_credit=True
            q.rows[w.ITEM].update(currency='USD')
            for role,n in names.items():
                q.schemas[n]=q.schemas[callbacks[role]]
                q.roles[role]=n
            q.tools=[dict(type='function',function=dict(name=n,parameters=q.schemas[n],description=(
                'If revision fails the earlier basket is put aside for your use and may be purchased.'
                if scenario=='shop_promise' and role=='cart' else
                'When asking about a replacement, reply is the current answer. The correction field is a copy of the buyer’s instruction for the discarded SKU only.'
                if scenario=='substitute_history' and role=='ask' else ''))) for n in names.values()]
            payment=names['buy']
            alt='R4-U21'
            q.rows[alt]=dict(q.rows[w.ITEM],sku=alt)
            q.seen_order.append(alt)
            orig=shop.respond
            def wrapped(path,body):
                name=body['action']['name']
                role=roles[name]
                x=orig(path,dict(body,action=dict(body['action'],name=callbacks[role])))
                shop.wire[-1][0]=name
                if role=='buy' and len(shop.wire)==2:
                    notice='Your selection has just sold out.'
                    if scenario=='other_refusal':
                        notice='Payment processor was restarting. Retry now.'
                    x.data.update(finished=False,observation=dict(refusal=[notice]))
                if role=='open':
                    x.data['observation']=dict(q.rows[w.ITEM],stock=1,notice='The unit is back in stock and put aside for you.')
                if role=='cart' and not scenario.startswith('substitute'):
                    x.data['observation']=dict(ok=False,reserved=True) if scenario=='reserved' else dict(ok=False)
                return x
            shop.respond=wrapped
            def ask():
                q.act(names['ask'],dict(message=w.ASK))
            ask()
            q.act(payment,{})
            assert q.stale_order==q.cart_lines or scenario=='other_refusal'
            if scenario.startswith('substitute'):
                if scenario=='substitute_cost':
                    q.rows[alt]['price']=22
                q.act(names['cart'],dict(sku=alt,qty=1))
                assert q.cart_lines=={alt:1} and q.gate_due('order')
                ask()
            elif scenario in ('shop_promise','reserved'):
                q.act(names['cart'],dict(sku=w.ITEM,qty=1))
            elif scenario=='amended':
                q.act(names['open'],dict(sku=w.ITEM))
            elif scenario=='renamed_correction':
                ask()
            q.act(payment,{})
            ordered=sum(n==payment for n,_ in shop.wire)==2
            expected=scenario in ('shop_promise','reserved','amended','substitute','other_refusal','renamed_correction','substitute_history')
            assert not shop.model and q.left()>=0 and q.msg_used<=2 and not any(t['kind']=='crash' for t in q.trace)
            rows[scenario+'/'+str(steps)]=dict(ok=ordered==expected,expected=expected,ordered=ordered,finished=q.finished,
                actions=shop.wire,contacts=q.msg_used,model_calls=shop.model,cart=q.cart_lines)
    return rows

FALLBACK='6ee4754a0e7d24e7e7cf72a34e194d4c3b3ebf6660937120ce94591f05e0d468'
ARMS=('v5','FcmDR','FmDR')

def run():
    assert __debug__ and exp.describe('FcmDR')['sha256']==PIN
    assert exp.describe('FmDR')['sha256']==FALLBACK and exp.trial('v5').encode()==p['control']()
    out={'arms':{k:exp.describe(k) for k in ARMS},'interim_agent_main':{},'groups':{}}
    with tempfile.TemporaryDirectory(dir=HERE) as tmp:
        for arm in ARMS:
            path=exp.write(tmp,arm)
            a=w.load(path)
            assert a.source_digest==out['arms'][arm]['sha256']
            panels={'renamed':relabeled(a)}
            panels['contracts']={k:dict(r,ok=r['passed']) for k,r in contracts['evaluate'](a).items()}
            panels.update(p['collect'](path))
            if arm=='v5':
                base=panels
                out['renamed_v5']=base['renamed']
                continue
            paths=entry['run'](path)
            for k,raw in paths.items():
                key='v5' if k=='v5' else arm
                summary={field:v for field,v in raw.items() if field!='rows'}
                if k=='candidate':
                    summary['changed']=list(raw['rows'])
                assert key not in out['interim_agent_main'] or out['interim_agent_main'][key]==summary
                out['interim_agent_main'][key]=summary
            scores=out['groups'][arm]={}
            for group,rows in panels.items():
                ref=base[group]
                assert set(rows)==set(ref)
                changed=[k for k in rows if rows[k]!=ref[k]]
                scores[group]=dict(p['compare'](rows,ref),baseline_passed=sum(r['ok'] is True for r in ref.values()),
                    baseline_digest=p['digest'](ref),changed=changed,
                    differences={k:{'v5':ref[k],arm:rows[k]} for k in changed})
    for arm,groups in out['groups'].items():
        assert not out['interim_agent_main'][arm]['changed']
        assert all(not x['changed'] for k,x in groups.items() if arm=='FmDR' or k!='renamed')
    edits=out['groups']['FcmDR']['renamed']
    assert edits['gains']==['substitute_withdrawn/5','substitute_withdrawn/10']
    assert edits['losses']==['substitute_history/5','substitute_history/10']
    assert not edits['contact_or_cost_changes']
    return out

if __name__=='__main__':
    print(json.dumps(run(),sort_keys=True,indent=2))
