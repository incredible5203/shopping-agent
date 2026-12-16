"""Independent message, approval, directed-operation and spending tests using a local store."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys
import tempfile

FIXTURE = Path(__file__).resolve().parents[1] / 'v4-build/guard_fixtures_v4.py'
APPROVAL = "May I place the order for the red bowl and blue cup for 21 US cents total?"


def policies():
    yield 'approved', True, {}
    yield 'negative', False, dict(reply='No, do not.')
    yield 'unrelated', False, dict(question='Is a blue cup okay?')
    yield 'wrong proposed total', False, dict(question=APPROVAL.replace('21','19'))
    yield 'wrong USD proposal', False, dict(question=APPROVAL.replace('21 US cents','$0.19'))
    yield 'right USD proposal', True, dict(question=APPROVAL.replace('21 US cents','$0.21'))
    yield 'wrong total first', False, dict(question=APPROVAL.replace('for 21 US cents total','(19 US cents total)'))
    yield 'answer equal cap', True, dict(reply='Yes, if the total is at most 21 US cents.')
    yield 'answer conditional free', False, dict(reply='Yes, only if I owe zero cents.')
    yield 'answer requires change', False, dict(reply='Yes, but only if it ships this afternoon.')
    yield 'wrong exact total', False, dict(reply='Yes, if the total is exactly 23 cents.')
    yield 'spending ceiling', False, dict(reply="Yes, so long as the total doesn't go above 20 cents.")
    yield 'spending ceiling fits', True, dict(reply='Yes, provided I pay no more than 21 cents.')
    yield 'unknown condition', False, dict(reply='Yes, subject to a final charge of 10 cents.')
    yield 'answer cuts budget', False, dict(reply='Yes, but my new limit is 20 US cents.')
    yield 'answer sets zero', False, dict(reply='Yes, but my new limit is 0 US cents.')
    yield 'fee changed', False, dict(change='fee')
    yield 'fee renewed', True, dict(change='fee', renew=True)
    yield 'fee revision too costly', False, dict(change='fee', cap=22, renew=True)
    yield 'variant changed', False, dict(change='variant')
    yield 'listing changed', False, dict(change='swap')
    yield 'listing renewed', True, dict(change='swap', renew=True)
    yield 'quantity changed', False, dict(change='add')
    yield 'wrong quantity renewed', False, dict(change='add', renew=True)
    yield 'prior approval replayed', False, dict(change='fee', replay=True)
    yield 'new approval then no', False, dict(change='fee', renew=True, second='No thanks.')
    yield 'cap on one goal', False, dict(request='For the blue cup I can spend 10 US cents.')
    yield 'new cap on one goal', False, dict(reply='Yes, but keep the blue cup under 11 US cents.')
    yield 'directed decline', False, dict(decline=True)
    yield 'uncertain delivery', False, dict(pending=True)


def trial(f, route, shared, name, expected, opt):
    s = f['basket']([dict(when='order', step='Ask for approval before ordering', messages=1)])
    s.request += ' ' + opt.get('request','')
    s.budget = opt.get('cap',40)
    s.brief.update(budget_unit='US cents', budget_scope='total')
    s.cart_lines['C200'] = 1
    s.max_steps = 55
    s.roles['cart_view'] = 'read_cart'
    tools = [f['tool']('read_cart')]
    if shared:
        selector = dict(type='boolean', description='If true, place the order. Otherwise end without purchase.')
        cover = dict(type='object',properties={'decline':dict(type='boolean',description='Decline shipping insurance only.')},required=['decline'])
        tool = f['tool']('settle',submit=selector,insurance=cover)
        tool['function']['parameters']['required'] = ['submit']
        tool['function']['description'] = 'Only submit controls purchase. Insurance is optional.'
        tools.append(tool)
        s.roles.update(buy='settle', refuse='settle')
        s.brief.update(buy_args={'submit':True, 'insurance':{'decline':True}}, refuse_args={'submit':False})
    for t in tools:
        s.tools.append(t)
        s.schemas[t['function']['name']] = t['function']['parameters']
    wire = []

    class Store(f['Router']):
        def __call__(self, path, body):
            if path.startswith('/environment'):
                wire.append(deepcopy(body['action']))
            return super().__call__(path, body)

    invoice = dict(lines=[dict(item_id='B100',quantity=1,price=10),dict(item_id='C200',quantity=1,price=11)],
                   shipping_fee=2,total=23)
    store = Store(store={'order':({}, True), 'settle':({}, True), 'decline':({}, True),
                         'read_cart': (invoice, False)})
    f['proxy'].ProxyClient.post_verbose = store

    def request(text, reply, replay=False):
        if not replay:
            store.store['ask'] = (dict(reply=reply), False)
            call = dict(steps=[dict(done=False,lines=[])],call=dict(tool='ask',args=dict(words=text)))
            store.models = [json.dumps(call)]
        before = len(wire)
        proof = 1 if replay else len(s.done_log)+1
        store.models.append(json.dumps(dict(steps=[dict(done=True,lines=[proof])])))
        outcome = s.gate('order')
        if not replay:
            assert len(wire)>before and wire[before]['name']=='ask', (name, outcome)
        return bool(outcome[0])

    permissions = [request(opt.get('question',APPROVAL), opt.get('reply','Yes, go ahead.'))]
    change = opt.get('change')
    if change == 'fee':
        s.act('read_cart',{})
    if change == 'variant':
        s.rows['C200']['variant'] = 'large'
    if change == 'swap':
        s.rows['C205'] = s.full['C205'] = dict(s.rows['C200'],sku='C205')
        s.cart_lines = {'B100':1, 'C205':1}
        s.cart_at = s.step
    if change == 'add':
        s.cart_lines['C200'] = 2
    if opt.get('renew') or opt.get('replay'):
        permissions.append(request(APPROVAL.replace('21',str(int(s.order_figures()[0]))),
                                   opt.get('second','Yes, go ahead.'), opt.get('replay',False)))
    if opt.get('pending'):
        s.delivery = dict(step=s.step+1, action={'name':'order','args':{}})
    role = 'refuse' if opt.get('decline') else 'buy'
    action = s.roles[role]
    args = deepcopy(s.brief.get(role+'_args', {}))
    s.max_steps = s.step+1
    if route == 'act':
        s.act(action,args)
    else:
        s.run_calls([dict(id='final',function=dict(name=action,arguments=json.dumps(args)))])
    sent = [w for w in wire if w['name'] in ('order','decline','settle')]
    purchases = [w for w in sent if w['name']=='order' or w['args'].get('submit') is True]
    should_send = expected or opt.get('decline', False)
    exact = [dict(name=action,args=args)] if should_send else []
    passed = (len(purchases) == int(expected) and bool(s.finished) == should_send and
              json.dumps(sent, sort_keys=True) == json.dumps(exact,sort_keys=True))
    return dict(case=name,route=route,shared=shared,expected_purchase=expected,passed=passed,
                permissions=permissions,wire=wire,cap=s.budget)


def main(source, pin, out):
    assert sha256(source.read_bytes()).hexdigest() == pin
    assert sha256(FIXTURE.read_bytes()).hexdigest() == 'c2696c689a83e3796c1be3cbd1213c8a91b9d32dd13782542ddf65658b187bdc'
    sys.argv = ['joint_tests',str(source)]
    f = runpy.run_path(str(FIXTURE),run_name='consent_contract')
    tests = [trial(f, route, shared, *spec) for route in ('act','run_calls')
             for shared in (False,True) for spec in policies()]
    failures = [[x['case'],x['route'],x['shared']] for x in tests if not x['passed']]
    print(len(tests), 'failures', len(failures), failures[:8])
    with out.open('x') as stream:
        json.dump(dict(sha256=pin,tests=tests,failures=failures),stream,indent=2)
        stream.write('\n')
    return int(bool(failures))


if __name__ == '__main__':
    if not __debug__:
        sys.exit('Enable assertions')
    with tempfile.TemporaryDirectory() as work:
        tempfile.tempdir = work
        sys.exit(main(Path(sys.argv[1]).resolve(),sys.argv[2],Path(sys.argv[3])))
