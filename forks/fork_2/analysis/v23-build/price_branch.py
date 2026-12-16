"""Reconstruct local AE store prefixes. No model responses are requested or consumed."""
import argparse, hashlib, json, os, runpy, sys, traceback
from pathlib import Path
from collections import Counter
os.environ['REPLICA_SHOPPER_SEED'] = '0'
fork = Path('forks/fork_2').resolve()
sys.path.insert(0,str(fork / 'analysis/v22-plan'))
from p2_judge import RW
FIX = runpy.run_path(str(fork/'analysis/v21-instruments/fixture_store.py'),run_name='fixture')
SHA='3eb3572b7d6ec76730a0ffa916c86b396a4196a082ca17a59668622ec105dda9'
BEFORE='14a07e575903c29e8f2b8f59e20b1f986a8b35100e24b5bac437a5046339fdbf'
CASES={
't-20fcb00ff0': (4028,14,'6d3c1465567c8870d49f5082a39f97bea8f91528793d7a99bd20a87de6b13914'),
't-4818b794cc': (662,18,'f94b24e5d495013b5b8bb96cf39e0d4bc33801f7d7789414684d3038619c1e5c'),
't-e0ee1dc390': (114,13,'8a2e097603d1d1d9db79f567b7088ede1033ead5ce8377ca3bba7207f3759248'),
't-cfa0144fb0': (982,38,'49c9cd1ffe41f74d5ef16c2178f64a6f1f484ac0b4169461edcb283c7fd58711'),
}
def digest(data):
    return hashlib.sha256(data).hexdigest()

def extract(run,task):
    name=f'X0-{task}.json'
    if (run/name).is_file():
        blob=(run/name).read_bytes()
    else:
        assert json.loads((run/'summary.json').read_text())['artifacts']['X0']==['forks/fork_2/agent.py',BEFORE]
        saved=json.loads((run/'worlds'/name).read_text())
        events=json.loads((run/'events'/name).read_text())
        brief=next(row['brief'] for row in events if row['kind']=='brief')
        blob=json.dumps(dict(saved=saved,brief=brief),ensure_ascii=False).encode()
    assert digest(blob)==CASES[task][2],task
    data=json.loads(blob)
    return data['saved'],data['brief']

def probe(agent, run, task, mode):
    module,client=agent
    saved,brief=extract(run,task)
    amount,expected_step,_=CASES[task]
    old = saved['orders'][0]
    assert old['step']==expected_step and old['charged']==amount and len(old['lines'])==1
    original = saved['canonical_calls']
    first = next(j+1 for j,row in enumerate(original) if row['name']=='submit_purchase')
    quote = max(j+1 for j,row in enumerate(original) if row['name']=='trolley_contents')
    assert all(row['name']!='contact_customer' for row in original[first:])
    world=RW.ReplicaWorld(task,search='observed',variants=tuple(saved['variants']))
    for j,call in enumerate(saved['calls'][:first],1):
        refused=world.respond({'step':j,'action':call})
    assert world.canonical_observations==saved['canonical_observations'][:first]
    assert world.checkout_event and refused['observation']['refusal'] and not world.orders
    old_id=world.trolley[0]['id']
    final_id=old['lines'][0]['id']
    assert (old_id!=final_id)==(expected_step==38)
    hit=[]
    def network_disabled(prompt):
        hit.append('inference')
        raise AssertionError('no inference')
    FIX['install'](client,world,network_disabled)
    ep=module.Loom(world.episode())
    ep.request=world.query
    ep.no_credit=True
    # Use only the original parsed task fields as initial fixture state.
    ep.brief=brief
    ep.roles={key:role for key,role in brief['roles'].items() if role in ep.schemas}
    assert not brief['lookups'] and not brief['fits'] and not brief['process']
    ep.read_items(brief)
    ep.read_limits(brief)
    ep.price_key='price'
    ep.stock_key='stock_ok'
    for call,seen in zip(world.calls,world.observations,strict=True):
        if call['name'] not in (ep.roles['buy'],ep.roles['ask'],ep.roles['refuse']):
            ep.absorb(ep.unspelled(call['name'],seen))
    ep.cart_lines={row['id']:row['qty'] for row in world.trolley if row['qty']>0}
    ep.cart_at=max(j+1 for j,row in enumerate(original[:first]) if row['name']=='put_quantity')
    ep.env.step=first
    ep.checkout_refused(refused,dispatched=True)
    assert ep.checkout_quote_pending and ep.budget==brief['budget']
    def apply(call, accepted=True):
        name,args=call['name'],call['args']
        reply=ep.act(name,args)
        assert reply is not None, (call,ep.step,ep.checkout_blocked)
        seen=reply['observation']
        if name==ep.roles['cart']:
            assert ep.note_cart(name,args,seen)==accepted,seen
        if accepted:
            ep.absorb(seen)
    def reject(item):
        def refused_change(args):
            assert args['article']==item and args['verb_type']=='plus'
            return {'error':'quantity unavailable'}
        world._put_quantity=refused_change
        apply(dict(name='put_quantity',args=dict(article=item,verb_type='plus',count_needed=1)),False)
    stop=expected_step-1
    if mode=='refused' and old_id!=final_id:
        stop=quote-2
    for j in range(first+1,stop+1):
        if j==quote:
            if mode=='missing':
                world._trolley_contents=lambda args: {'status':'unavailable'}
            if mode=='higher':
                assert len(world.trolley)==1
                world.trolley[0]['price']=ep.budget+1
        apply(saved['calls'][j-1])
    equal_until=min(quote-1,stop) if mode in ('missing','higher') else stop
    assert world.canonical_calls==original[:stop]
    assert world.canonical_observations[:equal_until]==saved['canonical_observations'][:equal_until]
    assert not world.orders
    if mode=='refused':
        if old_id==final_id:
            alt=next(i for i in ep.rows if i!=old_id)
            apply(dict(name='put_quantity',args=dict(article=old_id,verb_type='discard',count_needed=1)))
        else:
            alt=final_id
        reject(alt)
        assert not world.trolley and ep.failed_edits
    display=None
    if mode=='exact':
        prompt=ep.check_prompt(False,[final_id])[1]
        decision=json.loads(prompt.split('PAYMENT EVIDENCE FROM STORE TOOLS',1)[1].split('\n',2)[1])
        cart=json.loads(ep.cart_text())
        label=ep.total_label(ep.cart_total())
        assert decision['lines']=={final_id:dict(unit_price=amount,unit='US CENTS',quantity=1)}
        assert cart['total']==dict(amount=amount,unit='US CENTS')
        assert [(line['id'],line['qty'],line['price']) for line in cart['lines']]==[(final_id,1,amount)]
        assert label==f'{amount} US cents'
        display=dict(total_label=label,decision=decision['lines'],cart_total=cart['total'])
    before=len(world.calls)
    ep.act(ep.roles['buy'],ep.brief['buy_args'])
    orders=world.orders
    quotes=[row for row in ep.trace if row['kind']=='checkout_quote' and row.get('verified')]
    latest=quotes[-1] if quotes else {}
    new=world.canonical_calls[before:]
    sent=[row for row in new if row['name']=='submit_purchase']
    if mode=='exact':
        ok=(orders==[old] and world.canonical_calls==original and world.canonical_observations==saved['canonical_observations']
            and latest.get('step')==quote and latest.get('total')==amount and latest.get('basket')=={final_id:1})
    else:
        ok=(not orders and not sent and bool(ep.checkout_blocked))
        if mode=='higher':
            ok &= (latest.get('total')==ep.budget+1)
        if mode=='missing':
            ok &= bool(ep.checkout_quote_pending)
    assert not hit and not ep.model_rows and not world.harness_errors
    return dict(ok=ok,task=task,mode=mode,charge=amount,cap=ep.budget,first=first,quote=quote,old=old_id,final=final_id,
                verified=latest.get('total'),quote_step=latest.get('step'),guard=ep.checkout_blocked,orders=orders,
                steps=len(world.calls),tail=new,model_requests=len(hit),pending=ep.checkout_quote_pending,display=display)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source',type=Path)
    parser.add_argument('run',type=Path)
    args=parser.parse_args()
    assert digest(args.source.read_bytes())==SHA
    agent=FIX['load'](str(args.source.resolve()))
    print(json.dumps(dict(candidate=SHA,archive=BEFORE)),flush=True)
    totals=Counter()
    for mode in ('exact','missing','higher','refused'):
        for task in CASES:
            try: result=probe(agent,args.run,task,mode)
            except Exception:
                result=dict(ok=False,mode=mode,task=task,error=traceback.format_exc())
            totals[mode]+=int(result['ok'])
            print(json.dumps(result),flush=True)
    assert digest(args.source.read_bytes())==SHA
    print(json.dumps(dict(passed=totals,tests=16)))
    return int(sum(totals.values())!=16)
if __name__=='__main__':
    raise SystemExit(main())
