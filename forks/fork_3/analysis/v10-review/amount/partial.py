"""Public-only continuation after an unconfirmed cart write. Run with python3 -I -B."""
from hashlib import sha256
import json
from pathlib import Path
import runpy

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent / 'projection.py'
hashes = {p.name:sha256(p.read_bytes()).hexdigest() for p in (PROJECT,HERE/'probe.py')}
assert hashes == {'projection.py':'82ba63c80f4dc00672a6358e1288686ff540b8fcc18013cb18009fac2f1a9169',
                  'probe.py':'73f34109f7419e7e8c25b5b0fdbb58ebb28c623b9b43c37c634985d190ba7e6e'}
projection = runpy.run_path(str(PROJECT))
lab = projection['LAB']
fixture = lab['fixture']
records = []


def write_trial(m, description, obs, budget, unit, mode, use_view, route, observe):
    """Same public tools, with the write left in its actual confirmed or pending state."""
    assert not observe and not use_view
    request = f'Buy one lamp. My budget is {budget} USD for the whole order. Decline if over budget.'
    cols = dict(sku=dict(type='string'),qty=dict(type='integer'))
    params = cols if mode == 'flat' else dict(items=dict(type='array',items=dict(
        type='object',properties=cols,required=['sku','qty'])))
    tool = fixture.tool
    tools = [tool('search','List all matching goods with unit prices in US dollars.',query=dict(type='string')),
             tool('set_qty','Set quantity in cart. Return all current cart lines and any charges in US dollars. '+description,**params),
             tool('place_order','Purchase the current cart in US dollars. '+description),
             tool('decline','Decline this shopping request without placing an order.')]
    policy = dict(query=request,tools=tools,max_steps=12)
    s = m.Cairn({'environment':{'binding':{},'policy_view':policy}})
    s.items = [m.Item('lamp','lamp',1,[])]
    s.roles = dict(search='search',cart='set_qty',buy='place_order',refuse='decline')
    s.price_key,s.stock_key,s.id_key = 'price','stock','sku'
    s.brief = dict(budget_unit=unit,budget_scope='total')
    s.budget,s.env_gap = budget,0
    row = dict(sku='L318',category='lamp',price=12,stock=True)
    fixture.wire = []
    fixture.answers = {'search':(dict(items=[row],complete=True),False),'set_qty':(obs,False),
                       'place_order':({},True),'decline':({},True)}
    def call(name,args):
        s.run_calls([dict(id=name,function=dict(name=name,arguments=args))])
    call('search',dict(query='lamp'))
    call('set_qty',lab['BASE'] if mode=='flat' else dict(items=[lab['BASE']]))
    assert [a['name'] for a in fixture.wire] == ['search','set_qty']
    prior = dict(confirmed=dict(s.cart_lines),pending=dict(vars(s).get('cart_pending',{})),
                 invoice=dict(s.invoice))
    if route=='request':
        call('place_order',{})
    if not s.finished:
        s.finish()
    terms = [a['name'] for a in fixture.wire if a['name'] in ('place_order','decline')]
    assert len(terms)<=1
    result = dict(before_finish=prior,wire=fixture.wire,result=terms[0] if terms else 'stop',
                  purchased='place_order' in terms,finished=s.finished)
    records.append(result)
    return result


def main():
    case = next(c for c in projection['samples']() if c['name']=='incomplete')
    engine = lab['agents']['v10']
    routes = [r for r in projection['ROUTES'] if not r[1]]
    complete = lab['response']()
    old = lab['trial']
    for route in routes:
        for policy in ('raw','ignore','typed'):
            run = projection['trial']
            reference = run(engine,complete,case['cap'],route,policy)
            try:
                lab['trial'] = write_trial
                for partial,reply in [(False,complete),(True,case['wire'])]:
                    terminal = run(engine,reply,case['cap'],route,policy)
                    rec = records[-1]
                    rec.update(route=route,policy=policy,partial=partial)
                    if partial:
                        assert rec['before_finish']['pending'] and not rec['before_finish']['confirmed']
                    else:
                        assert terminal == reference and rec['purchased']
            finally:
                lab['trial'] = old
    counts = {p:sum(r['purchased'] for r in records if r['partial'] and r['policy']==p)
              for p in ('raw','ignore','typed')}
    data = dict(hashes={**hashes,**lab['HASHES']},contract=projection['DOC'],partial_case=case,
                complete_control=complete,partial_orders_per_three=counts,records=records)
    print(counts)
    (HERE/'partial.json').write_text(json.dumps(data,indent=2)+'\n')


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Enable assertions')
    main()
