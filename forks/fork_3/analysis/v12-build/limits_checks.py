"""Public local controls. Run with python3 -IB limits_checks.py agent.py SHA256."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
PANEL = ROOT/'v11-review/limits/check.py'
assert __debug__ and sha256(PANEL.read_bytes()).hexdigest() == 'bbff5597b6b453c9c06b27e5586d2edebe984ebb421d6d341cb56d4b40d2b065'
panel = runpy.run_path(str(PANEL))
for name, pin in panel['INPUTS'].items():
    assert sha256((ROOT/name).read_bytes()).hexdigest() == pin
reader = runpy.run_path(str(ROOT/'v10-review/limits.py'))


def run(path, pin):
    assert sha256(path.read_bytes()).hexdigest() == pin
    f = reader['load'](path, pin)
    m = f['m']
    checks = []

    def record(label, buy, calls, **info):
        assert calls.count('order')<=1
        checks.append(dict(case=label, buy=buy, calls=calls, passed=('order' in calls)==buy, **info))

    for row in panel['cases']():
        result = panel['measure'](reader, f, row)
        for route,wire in result['wire'].items():
            record('registered '+route+' '+row['case'],row['buy'], wire.split(',') if wire else [])

    for client in ('main', 'interview'):
        for row in panel['cases']():
            if 'reply' not in row:
                continue
            s,store = reader['scripted'](f,row['query'],row['budget'],{})
            engine = s if client=='main' else s.km_engine()
            s.max_steps = s.step + 10
            store.store['ask'] = (dict(reply=row['reply']), False)
            answer = engine.send([(1,'',panel['QUESTION'])],1)
            assert answer and answer[0][2]==row['reply'] and store.actions==['ask']
            engine.take_heard(dict(budget=row['scalar']),[])
            s.max_steps = s.step+1
            s.act('order',{})
            record(client+' '+row['case'],row['buy'],store.actions)

    def cart(text, budget=30):
        return reader['scripted'](f,text,budget,{})

    def checkout(label, buy, s, store):
        before = (dict(s.cart_lines),dict(vars(s).get('amendments',{})),vars(s).get('approved_sig'))
        why = s.buy_faults()
        assert before == (dict(s.cart_lines),dict(vars(s).get('amendments',{})),vars(s).get('approved_sig'))
        s.act('order',{})
        record(label,buy,store.actions,diagnostic=why)

    for cap in (20,21):
        s,store=cart(panel['PAIR']+f'Do not spend more than {cap} cents.')
        checkout(f'plain prohibitive total {cap}',cap>=21,s,store)
        s,store=cart(panel['PAIR']+f'Do not spend more than {cap-10} cents on the blue cup.')
        checkout(f'prohibitive subset {cap-10}',cap>=21,s,store)
        instruction = f'Do not spend more than {cap} US cents in total.'
        for reply in (False,True):
            if reply:
                s,store=panel['prepare'](reader,f,dict(query=panel['PAIR']+'My total budget is 23 US cents.',
                                                       budget=23, scalar=23, reply=instruction))
            else:
                s,store=cart(panel['PAIR']+instruction)
            checkout(f'negated overage {cap} reply={reply}',cap>=21,s,store)
    for budget in (20,22):
        for color in ('blue','red',None):
            msg = 'If the cup is blue, my new budget is 19 US cents in total.'
            s,store=panel['prepare'](reader,f,dict(query=panel['PAIR']+f'My total budget is {budget} US cents.',
                                                   budget=budget,scalar=30,reply=msg))
            s.items[1].musts=[]
            s.rows['C200']['properties']=dict(color=color) if color else {}
            checkout(f'conditional reduction {budget} {color}',budget>=21 and color=='red',s,store)
    for note in (False,True):
        s,store=cart(panel['PAIR']+'My budget is 20 cents.',20)
        if note:
            s.ask_json=lambda *a: dict(kind='change',budget=21)
            s.take_note(['Please change the budget as discussed.'])
        else:
            s.take_heard(dict(budget=21),[])
        checkout(f'ungrounded increase note={note}',False,s,store)
        assert s.budget==20

    for cap in (20, 21, 22):
        for names in ('the bowl and cup', 'the bowl and the cup'):
            text = f'Buy a red bowl, blue cup and white dish. For {names} combined, spend at most {cap} US cents. My total budget is 30 US cents.'
            s,store = cart(text)
            s.items.append(m.Item('dish','dish',1,['color: white']))
            s.cart_lines['D300']=1
            s.full['D300']=s.rows['D300']=dict(sku='D300',category='dish',price=9,stock=True,properties=dict(color='white',size='large'))
            s.seen_order.append('D300')
            checkout(names+' '+str(cap),cap>=21,s,store)

    for marker in ('blue','red','unknown','metadata','multiple','pronoun'):
        for change in (False,True):
            pred = 'it is blue' if marker=='pronoun' else 'the cup is blue'+(' and the bowl is green' if marker=='multiple' else '')
            row = dict(query=panel['PAIR']+'My total budget is 20 US cents.', budget=20, scalar=21,
                       reply=f'If {pred}, I can afford 21 US cents.')
            s,store = panel['prepare'](reader,f,row)
            if marker in ('unknown','metadata'):
                del s.rows['C200']['properties']['color']
                if marker=='metadata':
                    s.rows['C200']['metadata'] = dict(label='blue')
            if marker=='red':
                s.rows['C200']['properties']['color']='red'
            if change:
                s.full['C201']=s.rows['C201']=dict(s.rows['C200'],sku='C201',properties=dict(color='red',size='large'))
                s.cart_lines['C201']=s.cart_lines.pop('C200')
            checkout(f'predicate {marker} replaced={change}',marker=='blue' and not change,s,store)

    for cap in (10,11):
        for reversed_order in (False,True):
            # Two requirements, each compatible with either category label. Only
            # one matching can satisfy the requested capacities and local cap.
            s,store = cart(f'Buy a bowl with capacity at least 400 ml and a bowl with capacity at least 500 ml. For the 500 ml bowl spend at most {cap} US cents.')
            for item,minimum in zip(s.items,(400,500)):
                item.name=item.shelf='bowl'
                item.musts=[f'capacity: at least {minimum} ml']
            for row,ml in zip(s.rows.values(),(450,550)):
                row['category']='bowl'
                row['properties']['capacity']=str(ml)+' ml'
            if reversed_order:
                s.items.reverse()
            checkout(f'numeric owners {cap} reversed={reversed_order}',cap==11,s,store)

    for price in (10,11):
        s,store=cart('Buy a bowl with capacity at least 400 ml and a bowl with capacity at most 600 ml. Spend at most 20 US cents in total.',20)
        for i,op in enumerate(('at least 400 ml','at most 600 ml')):
            s.items[i].name=s.items[i].shelf='bowl'
            s.items[i].musts=['capacity: '+op]
        s.rows['B100'].update(price=price,stock=2)
        s.rows['B100']['properties']['capacity']='500 ml'
        s.cart_lines={'B100':2}
        checkout(f'shared {price}',price==10,s,store)

    for qty in (1,2):
        s,store=cart('Buy two identical bowls. Spend at most 20 US cents in total.',20)
        s.items[1]=m.Item('bowl','bowl',1,['color: red'])
        s.rows['B100']['stock']=2
        s.cart_lines={'B100':qty}
        checkout(f'identical {qty}',qty==2,s,store)
    for cap in (20,21):
        s,store=cart(f'Buy two bowls. You may split the bowls across two listings. For the bowls spend at most {cap} US cents.')
        s.items=s.items[:1]
        s.items[0].qty=2
        s.rows['C200'].update(category='bowl',properties=dict(color='red',size='medium'))
        checkout(f'split {cap}',cap==21,s,store)

    assert sha256(path.read_bytes()).hexdigest()==pin
    return dict(sha256=pin, passed=sum(r['passed'] for r in checks), count=len(checks),
                failures=[r['case'] for r in checks if not r['passed']], checks=checks)


if __name__=='__main__':
    with tempfile.TemporaryDirectory() as work:
        tempfile.tempdir=work
        result=run(Path(sys.argv[1]).resolve(),sys.argv[2])
    print(json.dumps(result,sort_keys=True))
    sys.exit(int(bool(result['failures'])))
