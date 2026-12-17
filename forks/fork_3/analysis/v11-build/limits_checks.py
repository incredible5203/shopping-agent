"""Public spending controls. All store and model responses are local scripts."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
ROUTES = ('act','run_calls','finish')


def test(path, pin, output):
    assert sha256(path.read_bytes()).hexdigest() == pin
    review = runpy.run_path(str(ROOT/'v10-review/limits.py'))
    f = review['load'](path, pin)
    m = f['m']
    checks = []

    def record(label, want, result, **detail):
        checks.append(dict(case=label, expected=want, actual=result, passed=want==result, **detail))

    for case, request, cap, want, opts in review['cases']():
        for route in ROUTES:
            observed = review['observe'](f, request, cap, opts, route)
            record(f'{case} {route}', want, observed['ordered'], wire=observed)
    assert len(checks) == 42 * 3

    for a, b, allowed in [
        ('The total must not exceed 21 US cents', 'the cup must be under 11 US cents', False),
        ('The total must not exceed 21 US cents', 'the cup must be at most 11 US cents', True),
        ('For the cup spend at most 11 US cents', 'the whole order must be under 21 US cents', False),
        ('For the cup spend at most 11 US cents', 'the whole order must not exceed 21 US cents', True),
        ('The total must be under 21 US cents', 'my total cap is 21 cents', False),
        ('My total budget is 20 cents', 'the total must not exceed 21 cents', False),
        ('My total budget is 21 cents', 'spend 2 minutes comparing the offers', True),
    ]:
        for first, last in [(a,b),(b,a)]:
            for separator in [', with ', ' and ', '. ']:
                text = review['PAIR'] + first + separator + last + '.'
                s, store = review['scripted'](f, text, None, {})
                s.act('order', {})
                record(text, allowed, store.actions==['order'], terms=list(m._terms(s, text)), actions=store.actions)
    for charge,allow in [(0,True),(1,False)]:
        s, _ = review['scripted'](f, 'My budget is zero US cents.', 0, {})
        s.rows['B100']['price'] = 0
        s.rows['C200']['price'] = charge
        record('zero budget, price '+str(charge),allow,not s.price_limit())
    for swap in [False,True]:
        for first,second,allowed,distinct in [(10,11,True,True),(11,10,False,True),(10,11,True,False),(11,10,False,False)]:
            req = f'Buy a red bowl and a blue bowl. For the red bowl spend at most {first} cents. For the blue bowl spend at most {second} cents.'
            s, store = review['scripted'](f, req, 21, {})
            s.items[0].name='red bowl' if distinct else 'bowl'
            s.items[1].name='blue bowl' if distinct else 'bowl'
            s.items[1].shelf='bowl'
            s.rows['C200']['category']='bowl'
            if swap:
                s.items.reverse()
                s.cart_lines=dict(reversed(list(s.cart_lines.items())))
            s.act('order',{})
            record(f'variants {swap} {first}-{second} labelled={distinct}', allowed, store.actions==['order'],
                   actions=store.actions, terms=list(m._terms(s,req)), reason=s.price_limit())
    for each,allowed in [(True,True),(False,False)]:
        text = 'For the cup spend at most '+ ('7 cents each.' if each else '11 cents.')
        s,store=review['scripted'](f,text,30,{})
        s.rows['C200']['price']=6
        s.items[1].qty=2
        s.cart_lines['C200']=2
        s.act('order',{})
        record('quantity extension each='+str(each),allowed,store.actions==['order'],actions=store.actions)
    for text,expected in [('My new budget is 11 US cents each.',True),('My new budget is 10 US cents each.',False)]:
        s,store=review['scripted'](f,'My limit is 10 US cents each.',10,dict(each=True,reply=text))
        s.act('order',{})
        record('replace global unit limit '+text,expected,'order' in store.actions,actions=store.actions)
    for kind in (m.Cairn,m.KmAsk):
        for route in ('take_heard','take_note'):
            for reply,reported,expected in [('My new budget is 25 cents.', 20,25), ('The total is 30 cents.',30,20), ('No change to the budget.', 30,20), ('The new limit is 0 in total.', 30,0), ('Keep the blue one.',30,20), ('My new budget is 19 cents.',35,19),
                    ('I can spend up to the amount of 34 now.',34,34),
                    ('My finances changed. It is 15 and not a penny more.',15,15),
                    ('I can spend up to the amount of 34 now.',37,20),
                    ('25',25,20), ('It can weigh 25 grams.',25,20),
                    ('I can spend up to the amount of 25 minutes searching.',25,20),
                    ('I might pay 25 or 30.',30,20), ('The amount on my invoice is 25.',25,20)]:
                s=f['basket']()
                engine=kind({'environment': {'binding': {}, 'policy_view':
                               dict(query='My budget is 20 cents.', tools=s.tools, max_steps=40)}})
                engine.items,engine.budget=s.items,20
                engine.brief.update(budget_unit='US cents', budget_scope='total')
                if route=='take_note':
                    engine.ask_json=lambda *args: dict(kind='change',budget=reported)
                    engine.take_note([reply])
                else:
                    m._update_limits(engine,reply)
                    engine.take_heard(dict(budget=reported), [])
                if reply.startswith('The new limit is'):
                    record(f'{kind.__name__} {route} integral revision', 'int', type(engine.budget).__name__)
                record(f'{kind.__name__} {route} {reply}',expected,engine.budget,
                       edits=list(vars(engine).get('amendments',{}).items()))
    # Independent one-goal crossover plus a two-goal non-interference check.
    # A red bowl costs 10 cents, the two cups cost 6 cents each; the total is 22.
    # A correct match to the blue cup must neither charge the bowl nor count one unit.
    for scope, amount, each in [('both blue cups',12,False),('each blue cup',6,True)]:
        for delta in (-1,0):
            cap=amount+delta
            request=f'Buy a red bowl and two blue cups. The maximum for {scope} is {cap} cents. Spend at most 22 cents in total.'
            for route in ROUTES:
                s,store=review['scripted'](f,request,22,{})
                s.rows['C200']['price']=6
                s.items[1].qty=s.cart_lines['C200']=2
                terms=dict(m._terms(s,request))
                if route=='act':
                    s.act('order',{})
                elif route=='run_calls':
                    s.run_calls([dict(id='end',function=dict(name='order',arguments='{}'))])
                else:
                    s.finish(again=False)
                passed=terms.get((2,each))==(cap,False) and store.actions.count('order')==int(delta==0)
                record(f'bound target {scope} {cap} {route}',True,passed,
                       terms=list(terms.items()),actions=store.actions,expected_orders=int(delta==0))
    probe=runpy.run_path(str(ROOT/'v11-build/independent/probe.py'))
    module,digest=probe['load'](path)
    assert digest==pin
    for positive in (True,False):
        observation=probe['run'](module,'line_scope',positive)
        record('independent line_scope '+str(positive),[],observation['flags'],wire=observation)
    failures=[c['case'] for c in checks if not c['passed']]
    print('paired routes', sum(c['passed'] for c in checks[:126]), '/126, extra',sum(c['passed'] for c in checks[126:]),'/',len(checks)-126,failures[:10])
    with output.open('x') as out:
        json.dump(dict(sha256=pin,checks=checks,failures=failures),out,indent=2,allow_nan=False)
        out.write('\n')
    return int(bool(failures))


if __name__ == '__main__':
    if not __debug__:
        sys.exit('Enable assertions')
    with tempfile.TemporaryDirectory() as work:
        tempfile.tempdir = work
        sys.exit(test(Path(sys.argv[1]).resolve(),sys.argv[2],Path(sys.argv[3])))
