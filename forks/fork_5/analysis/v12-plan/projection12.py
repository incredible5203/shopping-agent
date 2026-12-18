"""Use the paid shop trace as fixed input only. Capture proposals before any dispatch."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import csv
from collections import Counter
from unittest.mock import patch
from control12 import base,check,HERE,CONTROL,pin,SHA
from panels12 import SELECTED
from trial12 import variant
import ledger11
import preserve7

def compare():
    c=base.plan.compare10
    with patch.object(c.t,'trial',lambda _:variant(SELECTED)),patch.object(c,'FINAL',SELECTED),patch.object(c.o,'pin',pin),patch.object(c.o,'SOURCE',CONTROL),patch.object(c.o,'SHA',SHA),patch.object(c.o,'read',lambda _:base.read('../v11/audit.json')):
        return c.compare()

def examine(a,c,t,record):
    q=base.p.setup(a,c)
    check.panel11.set_duty(a,c,q,'literal')
    before={}
    for shop,i,act,obs in base.p.replay(c,t):
        name=act['name']
        if name in ('find_goods','detail_product','contrast_products'):
            q.absorb(q.unspelled(name,obs))
        if name=='put_quantity' and shop.cart!=before:
            before=dict(shop.cart)
            q.cart_lines=dict(before)
            q.cart_at=i
            q.cart_view=None
        if name=='trolley_contents':
            q.cart_view=obs
            q.cart_seen_at=i
        if name=='contact_customer':
            if i==int(record['turn']):
                q.env.step=i-1
                q.msg_used=shop.messages-1
                text=act['args']['note_text']
                assert text==record['message']
                result={}
                for label in ('literal','generic'):
                    if label=='generic':
                        q.process[0]['step']=base.p.STEP
                    assert not q.basket_issue(q.order_view())
                    with patch.object(q,'say_once',lambda value,stage:value):
                        proposed=q.gate_message({'message':text},'order')
                    result[label]='held' if not proposed else 'unchanged' if proposed==text else 'simplified'
                return result
            q.bind_field(obs,('order',''))
    raise AssertionError(c['task'])

def study():
    records={r['task']:r for r in csv.DictReader((base.HERE/'questions.csv').read_text().splitlines())}
    agents={arm:check.load(variant(arm)) for arm in ('v11',SELECTED)}
    frozen=check.load(base.SOURCE.decode())
    data={}
    episodes={}
    for c,t in base.inputs():
        task=c['task']
        event, contacts=ledger11.inspect(frozen,c,t)
        episodes[task]=event
        if task in records:
            data[task]={arm:examine(a,c,t,records[task]) for arm,a in agents.items()}
    assert len(data)==137 and len(episodes)==540
    ref={r['task']:r for r in csv.DictReader((base.HERE/'events.csv').read_text().splitlines())}
    assert {k:{f:str(v) for f,v in r.items()} for k,r in episodes.items()}==ref
    by={}
    for g in sorted(set(r['group'] for r in episodes.values())):
        block=[r for r in episodes.values() if r['group']==g]
        by[g]=dict(n=len(block),late=sum(r['left']<=2 for r in block),
                   current=sum(r['read_current'] for r in block),
                   fit=sum(r['merchandise']=='correct_order' for r in block),
                   fit_once=sum(bool(r['first_fit']) for r in block),lost=sum(r['lost_fit'] for r in block),
                   after=sum(bool(r['changed_after_fit']) for r in block),
                   added_seen_bad=sum(bool(r['excluded_adds_read']) for r in block),
                   worked_after=sum(bool(r['search_after_fit']) for r in block),
                   used3=sum(r['messages']==3 for r in block),two=sum(r['messages']==2 for r in block))
    counts={arm:{label:dict(Counter(r[arm][label] for r in data.values())) for label in ('literal','generic')} for arm in agents}
    print(counts,by,flush=True)
    return dict(counts=counts,tasks=data,prior=by)

def independent_tail():
    # The strict early suite stops on a changed contact in v6. Execute its
    # remaining checks separately without replacing any actual history.
    code=variant(SELECTED)
    a=check.load(code)
    x=preserve7.x
    q=preserve7
    original=q.o.read('../v6/checks.json')
    checks=dict(boundaries=q.add.boundaries(a),attribution=q.s.ownership(a),revisions=q.s.changes(a))
    for k,data in checks.items():
        assert check.d.e.normalized(data)==original[k],k
    path=q.Memory(code)
    with patch.object(x,'load',lambda path:check.load(path.read_bytes().decode())):
        previous=x.preserved(path)
        expected={(r['task'],r['proposal']):r for r in x.records('branches.csv') if r['arm']==x.t.FINAL}
        fixed={r['task']:r for r in x.records('projection.csv')}
        proposals,changes={},{}
        for _,case,t in x.p.trials():
            key=case['task']
            for wording in ('plain','observed'):
                for swap in (False,True):
                    assert x.p.terminal(a,case,wording,swap)=='ready'
            if case['wording']=='plain':
                old=[fixed[key][x.t.FINAL+suffix] for suffix in ('_basket','_receipt')]
                new=list(x.matrix.project(a,case,t))
                if old!=new:
                    changes[key]=[old,new]
            for kind,ids in x.matrix.proposed(case):
                row=x.matrix.exercise(a,case,ids)
                seen=expected.pop((key,kind))
                assert all(str(val)==seen[k] for k,val in row.items()),(key,kind)
                proposals[key+'/'+kind]=row
        assert not expected and len(proposals)==1079
    ref=q.o.read('preserved.json')
    sha=base.sha(code.encode())
    ref['previous']['sha256']=ref['proposals']['sha256']=sha
    public=q.o.read('../v5/raw.json')
    public['client']['candidate']=sha
    ref['previous']['public_digest']=base.prior.digest(public)
    assert base.prior.digest(proposals)==ref['proposals']['records'] and previous==ref['previous']
    return dict(matched=len(proposals), changed_predicates=changes, digests={k:base.prior.digest(v) for k,v in dict(checks,previous=previous,proposals=proposals).items()})

if __name__=='__main__':
    assert __debug__
    for name,run in [('projection',study),('inventory',compare),('tail',independent_tail)]:
        data=run()
        (HERE/(name+'.json')).write_text(base.encode(data))
        print('Reproduced', name,flush=True)
