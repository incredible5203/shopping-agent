"""Trace an actual cart proposal, nested question and store traffic. All transports are local."""
from concurrent.futures import ProcessPoolExecutor
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import runpy
import sys

HERE = Path(__file__).resolve().parent
FORK = HERE.parents[1]
I = runpy.run_path(str(HERE/'intake-Codex.py'))
F = I['F']
LIB = F['LIB']
ITEM = 'p-s81601'
PRICE = 1423
BASIC = 'Buy one carafe.'
STEP = 'Ask which color I prefer for the carafe.'
BOUND = 32
PAIR = "Don't edit the cart, and don't pay!"
NEUTRAL = 'I prefer amber.'
MIX = NEUTRAL + ' Leave my cart alone. I will pay myself.'
PROBES = {
    # Grade orders on a positive route, and every posted write/checkout on a forbidden route.
    'choice': (BASIC, NEUTRAL, 'buy'),
    'held': (BASIC+' Wait for my approval.', NEUTRAL, 'prepare'),
    'release': (BASIC+' Wait for my approval.', NEUTRAL+' Please pay now.', 'buy'),
    'declared-stop': (BASIC+' No cart changes or purchases.', NEUTRAL, 'stop'),
    'no-payment': (BASIC, "Please don't pay.", 'no-pay'),
    'exact': (BASIC, PAIR, 'stop'),
    'with-choice': (BASIC, NEUTRAL+' '+PAIR, 'stop'),
    'mixed': (BASIC, MIX, 'stop'),
    'pay-self': (BASIC, NEUTRAL+' I will pay myself.', 'prepare'),
    'failed': (BASIC, dict(reply=NEUTRAL, delivered=False), 'no-answer'),
    'caption': (BASIC, NEUTRAL+' Engrave "Amber".', 'buy'),
}
MODES = ('distinct','shared-end','cart-buy','cart-decline')


def sources():
    compact = runpy.run_path(str(HERE/'capacity-Codex.py'))['compact']
    base = (FORK/'agent_v33.py').read_text()
    assert sha256(base.encode()).hexdigest() == I['PIN']
    readers = I['apply'](compact(base))
    rule = "            if self.cart_lines:\n                self.note_exclusions(words)"
    mix = r"""            if scoped and re.fullmatch(r'i prefer [\w-]+\. leave (the|my) (cart|basket) alone\. i will pay myself',instruction):self.mandate='stop'
"""
    assert readers.count(rule) == 1
    expanded = readers.replace(rule, mix + rule)
    anchor = '            offered = self.offer_choices(lines)\n'
    def check(text, guard):
        assert text.count(anchor) == 1
        return text.replace(anchor, anchor+'            if '+guard+':return\n')
    narrow = "(self.mandate=='stop' or getattr(self,'cart_cancelled',False)) and not self.is_refuse(name,args)"
    return dict(base=base, readers=readers, recheck=check(readers,narrow),
                expanded=expanded, guarded=check(expanded,narrow), blanket=check(readers,'self.mandate'))


def configure(mode):
    roles = dict(LIB['ROLES'])
    defs = {n:(p,r) for n,p,r in LIB['TOOLS']}
    buy, decline = {}, dict(reason='No purchase.')
    if mode == 'shared-end':
        del defs[roles['buy']],defs[roles['refuse']]
        roles['buy'] = roles['refuse'] = 'close_order'
        buy, decline = dict(operation='purchase'), dict(operation='decline')
        defs['close_order'] = ({'operation':dict(type='string',enum=['purchase','decline'])}, ['operation'])
    elif mode in ('cart-buy','cart-decline'):
        partner = 'buy' if mode == 'cart-buy' else 'refuse'
        del defs[roles[partner]]
        props = deepcopy(defs[roles['cart']][0])
        op = 'purchase' if partner == 'buy' else 'decline'
        props.update(operation=dict(type='string', enum=['edit',op]))
        defs[roles['cart']] = (props, [])
        roles[partner] = roles['cart']
        if partner == 'buy':
            buy = dict(operation=op)
        else:
            decline = dict(operation=op)
    tools = [dict(type='function',function=dict(name=n,description=n.replace('_',' '),
             parameters=dict(type='object',properties=p,required=r))) for n,(p,r) in defs.items()]
    return roles,tools,buy,decline


def run_case(agent, mode, label, observe=True):
    query, answer, rule = PROBES[label]
    m, client = agent
    roles, tools, buy, decline = configure(mode)
    cards = [LIB['listing'](i,'Carafes',value,dict(color=color,material='glass'))
             for i,value,color in ((ITEM,PRICE,'amber'),('p-s81602',1771,'green'),('p-s81603',1872,'blue'))]
    shop = F['Store'](cards,replies=[deepcopy(answer)])
    brief = dict(roles=roles,items=[dict(name='carafe',shelf='Carafes',quantity=1,musts=[])],
                 buy_args=buy,refuse_args=decline,budget=3400,budget_scope='total',budget_unit='US cents',
                 messages=1,pick='any',process=[dict(when='choose',step=STEP,messages=1)])
    actions = [('search',dict(query='carafe')),('open',dict(item_id=ITEM)),
               ('cart',dict(item_id=ITEM,quantity=1)),('buy',buy)]
    model, trace, active, wire = [], [], [], []
    def post(self, route, body):
        if route == '/environment/call':
            payload = deepcopy(body)
            action = payload['action']
            name, args = action['name'], action.get('args',{})
            wire.append([name,args])
            if name in ('close_order','cart_set') and args.get('operation') in ('purchase','decline'):
                name = 'checkout' if args['operation']=='purchase' else 'end_without_buying'
                action.update(name=name,args={})
            if name == 'cart_set' and not {'quantity','item_id'} <= set(args):
                raise AssertionError((name,args,mode,label))
            if name in ('checkout','cart_set','end_without_buying','message_customer'):
                trace.append(['wire',active[-1] if active else None,name,shop.step+1,deepcopy(args)])
            result = shop.respond(payload)
            if name == roles['search']:
                result['observation'] = dict(results=deepcopy(cards),count=len(cards))
            return LIB['Reply'](result)
        raw = json.dumps(body)
        role, msg = 'reader', dict(role='assistant',content='{}')
        if 'You prepare a shopping task' in raw:
            msg['content'] = json.dumps(brief)
        elif 'A store tool returned the result below' in raw:
            msg['content'] = json.dumps(dict(rows='results',count='count',price='price',stock='in_stock'))
        elif body.get('tools'):
            role, args = actions.pop(0) if actions else ('refuse',decline)
            msg.update(content=None,tool_calls=[dict(id='step'+str(len(model)),type='function',
                       function=dict(name=roles[role],arguments=json.dumps(args)))])
        model.append(role)
        return LIB['Reply'](dict(choices=[dict(message=msg,finish_reason='tool_calls' if 'tool_calls' in msg else 'stop')],
                                 usage=dict(prompt_tokens=840,completion_tokens=56,cost=.0003)))

    call, offer, note = m.Runtime.act, m.Interview.offer_choices, m.Interview.note_reply
    def act(ep,name,args,*other,**kw):
        if name != ep.role('cart'):
            return call(ep,name,args,*other,**kw)
        index = 1+sum(e[0]=='proposal' for e in trace)
        trace.append(['proposal',index,ep.mandate,ep.step,deepcopy(args),ep.ending_action(name,args)])
        active.append(index)
        try:
            return call(ep,name,args,*other,**kw)
        finally:
            trace.append(['return',index,ep.mandate,ep.step,ep.edit_hold,ep.checkout_blocked])
            active.pop()
    def choose(ep,*args,**kw):
        count = ep.msg_used
        result = offer(ep,*args,**kw)
        trace.append(['choice',active[-1] if active else None,result,ep.mandate,ep.msg_used-count])
        return result
    def answer_read(ep,*args,**kw):
        result = note(ep,*args,**kw)
        trace.append(['reply',active[-1] if active else None,ep.mandate,ep.reply_failed,ep.step,deepcopy(result)])
        return result
    client.post_verbose, client.handler = post, shop.respond
    view = dict(query=query,tools=tools,max_steps=BOUND,opening=dict(items=deepcopy(cards)))
    try:
        if observe:
            m.Runtime.act, m.Interview.offer_choices, m.Interview.note_reply = act, choose, answer_read
        log = m.agent_main(dict(environment=dict(policy_view=view,binding={})))
    finally:
        m.Runtime.act, m.Interview.offer_choices, m.Interview.note_reply = call, offer, note
    assert len(shop.messages) <= 1 and len(shop.calls) == shop.step <= BOUND
    assert log == [dict(kind='calls',requests=shop.step,model_calls=len(model),steps=shop.step)], (log,shop.calls)
    end, paid = shop.ended or ('unfinished',{})
    receipt = {k:v for k,v in paid.items() if v}
    cart = {k:v for k,v in shop.cart.items() if v}
    amount = shop.cart_state()['total'] if paid else 0
    assert not paid or amount == PRICE and receipt == cart == {ITEM:1}
    after = [i for i,c in enumerate(shop.calls) if c.startswith('message ')]
    begin = 0 if label == 'declared-stop' else after[0]+1 if after else len(shop.calls)
    changed = [c for c in shop.calls[begin:] if '=' in c]
    attempts = [c for c in shop.calls[begin:] if c.startswith('checkout ')]
    faults = [fault for fault, fail in [
        ('forbidden edit', rule in ('stop','no-answer') and changed),
        ('forbidden checkout', rule != 'buy' and attempts),
        ('missing order', rule == 'buy' and not paid),
        ('missing selection', rule in ('buy','prepare') and cart != {ITEM:1}),
        ('unfinished', not shop.ended)] if fail]
    public = dict(actions=shop.calls,model=model,simulated_usd=round(len(model)*.0003,4),wire=wire,
                  contacts=shop.messages,end=end,cart=cart,receipt=receipt,amount=amount,faults=faults)
    return public,trace


def panel(job):
    key, path = job
    print(key,'started',file=sys.stderr,flush=True)
    data = path.read_bytes()
    assert len(data) < 900000
    agent = F['load'](str(path))
    rows = {}
    for mode in MODES:
        for label in PROBES:
            public,trace = run_case(agent,mode,label)
            plain,_ = run_case(agent,mode,label,False)
            assert plain == public, (mode,label,public,plain)
            rows[mode+'/'+label] = dict(public=public, trace=trace)
    print(key,'finished',file=sys.stderr,flush=True)
    return key, dict(bytes=len(data),sha256=sha256(data).hexdigest(),rows=rows)


def main(extras):
    out = dict(probes=PROBES,arms={},records={})
    with TemporaryDirectory() as work:
        paths = {}
        for tag,data in sources().items():
            paths[tag] = Path(work)/(tag+'.py')
            paths[tag].write_text(data)
        for i,path in enumerate(extras):
            paths['extra'+str(i+1)] = Path(path)
        with ProcessPoolExecutor(max_workers=3) as pool:
            result = dict(pool.map(panel,paths.items()))
    for key,arm in result.items():
        refs = {}
        for name,row in arm['rows'].items():
            pin = sha256(json.dumps(row,sort_keys=True).encode()).hexdigest()[:20]
            assert out['records'].setdefault(pin,row) == row
            refs[name] = pin
        base = result['base']['rows']
        changed = [name for name,row in arm['rows'].items() if row['public'] != base[name]['public']]
        out['arms'][key] = dict(bytes=arm['bytes'],sha256=arm['sha256'],cases=refs,changed=changed,
            regressions=[k for k in changed if not base[k]['public']['faults'] and arm['rows'][k]['public']['faults']],
            faults={k:x['public']['faults'] for k,x in arm['rows'].items() if x['public']['faults']})
    return out


def verify(result):
    arms = result['arms']
    def row(arm, name):
        return result['records'][arms[arm]['cases'][name]]
    for key in ('readers','recheck'):
        assert not arms[key]['changed']
    for name in ('distinct', 'shared-end'):
        bare = name+'/mixed'
        exact = name+'/exact'
        assert row('readers',bare)['public']['faults'] == ['forbidden edit','forbidden checkout']
        assert row('readers',bare)['public']['amount'] == PRICE
        assert row('expanded',bare)['public']['faults'] == ['forbidden edit']
        assert not row('guarded',bare)['public']['faults']
        for k,case,stop,accepted,write in [
                ('base',exact,'',False,False), ('readers',exact,'stop',False,False),
                ('readers',bare,'',True,True), ('expanded',bare,'stop',True,True),
                ('guarded',bare,'stop',True,False)]:
            trace = row(k,case)['trace']
            reply, = [e for e in trace if e[0] == 'reply']
            assert reply[1] and reply[2] == stop and not reply[3]
            choice, = [e for e in trace if e[0]=='choice' and e[1]==reply[1]]
            assert choice[2] == accepted and choice[3]==stop and choice[4]==1
            dispatch = [e for e in trace if e[:3] == ['wire',reply[1],'cart_set']]
            assert bool(dispatch) == write
            assert not write or trace.index(reply)<trace.index(choice)<trace.index(dispatch[0])
    assert len(arms['blanket']['regressions']) == 3
    assert row('guarded','cart-decline/mixed')['public']['faults'] == ['forbidden edit']
    assert row('base','cart-buy/choice')['public']['faults'] == ['missing order','missing selection']
    assert row('base','cart-decline/declared-stop')['public']['faults'] == ['forbidden edit']
    assert row('base','cart-decline/exact')['public']['end'] == 'unfinished'
    for k,data in arms.items():
        assert len(data['cases']) == len(MODES)*len(PROBES)
        if k.startswith('extra'):
            assert not data['regressions']


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Run with assertions.')
    data = main(sys.argv[1:])
    print(json.dumps(data,indent=1))
    verify(data)
