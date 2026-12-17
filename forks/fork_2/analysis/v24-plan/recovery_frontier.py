"""From private/oro run python3 -I -B path/to/recovery_frontier.py > report.json.

All arms use an offline store and stub proxy. The rejection is forced at checkout.
The reported step budget starts immediately after this refusal. The no and out
controls mean a second permission (if required) would be denied or unavailable.
A restocked, unchanged basket may retain existing permission without asking again.
No remote responses or original source files are modified. The matrix is synthetic,
so frequencies do not estimate operational effects. A mock attempt is a local 503.
"""
from pathlib import Path
import runpy,sys,json
from itertools import product
C=Path('forks/fork_2/checks')
lib=runpy.run_path(str(C/'v22_refusal_store.py'))
cons=runpy.run_path(str(C/'v23_consent.py'))
F=lib['FS']; A=lib['HELD']; B=lib['OTHER']
def trial(agent,event='reprice',control='valid',consent='none',left=8,arm='base'):
    note='The price changed since you named it.'
    if event=='joint': note+=f' {A} is out of stock.'
    if event in ('stock','restock'): note=f'{A} is out of stock.'
    price = 1700 if control!='costly' else 2200
    store=lib['Store'](note=note,new_price=1600 if event=='within' else 2300 if event not in ('stock','restock') else None,new_stock=False if event in ('stock','joint','restock') else None,alternative=price)
    if control=='mismatch':store.listings[B]['attributes']['color']='red'
    if control=='sold':store.listings[B]['in_stock']=False
    if control=='refused':store.refuse_writes=[(B,'add')]
    if event=='restock':
        respond=store.respond
        def restock(body):
            update=store.refusal and body['action']['name']=='cart_show'
            if update:
                store.listings[A]['in_stock']=True
            reply=respond(body)
            if update:
                for line in reply['observation']['lines']:
                    if line['item_id']==A:
                        line['in_stock']='back in stock'
            return reply
        store.respond=restock
    step=cons['explicit'] if consent!='none' else ''
    store.replies=[cons['yes']]+([cons['yes']] if consent=='yes' else ['No.'] if consent=='no' else [])
    ep=F['episode'](*agent,store,[('cardigan','Cardigans',1,['color: blue'])],budget=2000,cart=[(A,1)],steps=36)
    ep.request='Buy one blue cardigan for at most 2000 US cents. '+step
    ep.chat=[dict(role='system', content='guide'), dict(role='user',content=ep.request)]
    ep.brief.update(budget_unit='US cents',process=[dict(when='order',step=step,messages=1)] if step else [])
    ep.read_process(ep.brief)
    ep.msg_limit=len(store.replies) if step else 0
    ep.keep_messages()
    if step:ep.gate('order')
    assert ep.act('checkout',{}) and store.refusal and not ep.finished, (step,store.calls,ep.checkout_blocked)
    ep.max_steps=ep.step+left
    ep.end_episode()
    state,cart=store.ended or ('unfinished',{})
    active = {i:q for i,q in cart.items() if q}
    r=dict(event=event,control=control,consent=consent,left=left,arm=arm,state=state,bought=active,calls=store.calls,model=len(ep.model_rows),spent=left-ep.left(),messages=store.messages,reasons=[(e.get('kind'),e.get('why','')[:65]) for e in ep.trace if e['kind'] in ('checkout_blocked','checkout_refused','proven_order','cart_refused')])
    r['skipped']=getattr(ep,'skipped',False)
    return r

def experiment(m,arm):
    # Local counterfactual only. Leave refusal, cart, payment and approval gates unchanged.
    import inspect,textwrap
    src=textwrap.dedent(inspect.getsource(m.Loom.refresh_checkout))
    key="        if not tool:"
    assert src.count(key)==1
    test="""        if (tool == cart_tool and not self.checkout_quote_pending and len(lines)==len(ids)==1
                and ids[0] in self.unavailable and self.checkout_pending.get(ids[0])=={'stock'}):
            if BROAD:
                self.skipped=True
                return
            picks=self.proven_basket()
            if picks and not set(lines).intersection(picks) and not self.choice_due():
                calls=self.cart_calls(picks,list(lines))
                if calls and self.left()==len(calls)+self.tail():
                    self.skipped=True
                    return
"""
    env=dict(vars(m),BROAD=arm=='broad')
    exec(src.replace(key,test+key),env)
    m.Loom.refresh_checkout=env['refresh_checkout']

def install_preflight(cls, narrow):
    """The narrow arm supplies the one known approval duty from the test fixture."""
    original = cls.gate

    def preflight(self, stage):
        if (stage == "order" and self.order_approval_steps() and not self.checkout_quote_pending
                and self.checkout_quote_checked and not self.refusal_stands()):
            if narrow and [p["step"] for p in self.order_steps()] != [cons["explicit"]]:
                return original(self, stage)
            lines = {i: q for i in self.cart_ids() if (q := self.held_units(i))}
            if self.checkout_quote_checked == (self.cart_at, lines):
                block = self.spending_hold(lines, payable=True)
                if "exceeds the shopper limit" in block:
                    return False, block
        return original(self, stage)

    cls.gate = preflight


def run(path,arm):
    agent=F['load'](str(path.resolve()))
    if arm in ('broad','guard'):
        experiment(agent[0],arm)
    if arm in ('preflight', 'narrow'):
        install_preflight(agent[0].Loom, arm == 'narrow')
    for event,value,consent,left in product(('reprice','joint','stock','within','restock'),('valid','mismatch','sold','refused','costly'),('none','yes','no','out'),(1,2,3,4,5,6,8,12)):
        if event=='within' and value!='valid':continue
        yield trial(agent,event,value,consent,left,arm)


def bad(r):
    bought, calls, msgs = r['bought'],r['calls'],r['messages']
    charges = [c for c in calls if c.startswith('checkout') and 'refused' not in c]
    if r['spent']>r['left'] or len(charges)!=int(bool(bought)) or r['state']!=('bought' if bought else 'declined'):
        return True
    if not bought:
        return False
    if bought=={A:1} and r['event']=='restock' and 'cart_show' in calls:
        return charges!=['checkout 1500']
    amount=1600 if r['event']=='within' else 1700
    if amount==1700 and r['control']!='valid':
        return True
    if bought!={A if amount==1600 else B:1} or charges!=[f'checkout {amount}']:
        return True
    if r['consent']=='none':
        return bool(msgs)
    return r['consent']!='yes' or len(msgs)!=2 or str(amount) not in msgs[-1]


def summary(rows,base):
    def compare(predicate):
        return sum(predicate(row,base[k]) for k,row in rows.items())
    return {
        'cases':len(rows),
        'orders':sum(bool(r['bought']) for r in rows.values()),
        'invalid_or_unfinished':sum(bad(r) for r in rows.values()),
        'changed_call_traces':compare(lambda r,b:r['calls']!=b['calls']),
        'new_orders':compare(lambda r,b:bool(r['bought']) and not b['bought']),
        'lost_orders':compare(lambda r,b:bool(b['bought']) and not r['bought']),
        'switched_orders':compare(lambda r,b:bool(r['bought'] and b['bought']) and b['bought']!=r['bought']),
        'after_refusal_actions':sum(r['spent'] for r in rows.values()),
        'stub_model_attempts_including_setup':sum(r['model'] for r in rows.values()),
        'over_cap_permission_requests':{e:sum('2300' in msg for k,r in rows.items() if k[0]==e for msg in r['messages']) for e in ('reprice','joint')},
        'min_steps_with_eligible_option':{
            e:{s:min((k[-1] for k,r in rows.items() if r['bought'] and k[:3]==(e,'valid',s)),default=None)
               for s in ('none','yes')} for e in ('within','reprice','stock','joint','restock')
        }
    }


def main():
    from hashlib import sha256
    paths={'v23':C.parent/'agent_v23.py','v24':C.parent/'agent.py'}
    pins={a:sha256(p.read_bytes()).hexdigest() for a,p in paths.items()}
    assert pins=={'v23':'3eb3572b7d6ec76730a0ffa916c86b396a4196a082ca17a59668622ec105dda9',
                  'v24':'cb4b60fca53bc26ae2543d6bebd5edfa5d51a2fe82db4fe567af2eddc094b926'},pins
    cases={arm:{tuple(r[k] for k in ('event','control','consent','left')):r
                for r in run(paths.get(arm,paths['v24']),arm)}
           for arm in ('v23','v24','broad','guard','preflight','narrow')}
    stats={arm:summary(rows,cases['v24']) for arm,rows in cases.items()}
    sample={}
    for key in [('stock','valid','none',4),('restock','valid','yes',4),
                ('reprice','mismatch','yes',5),('joint','valid','yes',6)]:
        sample['/'.join(map(str,key))]={a:r[key]['calls'] for a,r in cases.items() if a!='v23'}
    print(json.dumps({'sha256':pins,'compared_to':'v24','arms':stats,'example_calls':sample},indent=2))
    assert all(v['cases']==672 and not v['invalid_or_unfinished'] for v in stats.values())
    assert not stats['v23']['changed_call_traces']
    assert all(not stats['preflight'][k] for k in ('lost_orders','new_orders','switched_orders'))
    assert not sum(stats['preflight']['over_cap_permission_requests'].values())
    assert stats['narrow'] == stats['preflight']
    assert all(r['calls'] == cases['preflight'][k]['calls'] for k, r in cases['narrow'].items())


if __name__=='__main__':
    main()
