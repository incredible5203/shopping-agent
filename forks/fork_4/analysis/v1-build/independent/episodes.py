"""Public entry point on a new renamed synthetic store. The proxy checks all shop side effects."""
import json
from pathlib import Path
import sys
from types import SimpleNamespace
sys.path.insert(0, str(Path(__file__).resolve().parent))
from review import check, load, Clock


class Shop:
    def __init__(self, a, directive, declared, answer, limit):
        self.a, self.directive, self.declared = a, directive, declared
        self.answer, self.limit = answer, limit
        self.steps, self.messages, self.calls = [], [], 0
        self.roles = dict(ask='contact_shopper', buy='pay_now', refuse='skip_sale', cart='set_bag')
        self.product = dict(sku='V-607', title='Vase', category='vases', price=11, stock=2, currency='USD')

    def infer(self, body):
        self.calls += 1
        prompt = body['messages'][0]['content']
        if isinstance(prompt, list):
            prompt = ''.join(v['text'] for v in prompt)
        if prompt.startswith(self.a.BRIEF):
            return dict(items=[dict(name='vase', shelf='vases', quantity=1, musts=[])],
                        roles=self.roles, process=self.declared, messages=1)
        if prompt.startswith(self.a.FORBID):
            return dict(forbidden=[])
        if 'STEPS DUE NOW:' in prompt:
            if not self.messages:
                return dict(steps=[], call=dict(tool=self.roles['ask'], args=dict(message='May I place this order for one vase at 11 USD?')))
            # Even an unreliable model claims everything is now complete.
            return dict(steps=[dict(step=p['step'], done=True, lines=[1]) for p in self.declared])
        if prompt.startswith(self.a.CHECK):
            return dict(ok=True, problems=[], better=[])
        if prompt.startswith(self.a.AUDIT):
            return dict(fits={}, set_aside=[], open=[])
        if body.get('tools') and not self.steps:
            fn = dict(name=self.roles['cart'], arguments=json.dumps(dict(sku=self.product['sku'], qty=1)))
            return dict(tool_calls=[dict(id='first', type='function', function=fn)])
        return {}

    def respond(self, path, body):
        if path == '/inference/chat/completions':
            m = self.infer(body)
            msg = m if 'tool_calls' in m else dict(content=json.dumps(m))
            data = dict(usage=dict(cost=0.00015), choices=[dict(message=msg)])
        else:
            assert path == '/environment/call' and body['step'] == len(self.steps)+1
            name, args = body['action']['name'], body['action']['args']
            assert name in self.roles.values()
            self.steps.append(name)
            if name == self.roles['cart']:
                assert args == dict(sku='V-607',qty=1)
                obs = dict(ok=True, cart=[args], total=11, currency='USD')
            elif name == self.roles['ask']:
                self.messages.append(args['message'])
                obs = dict(reply=self.answer)
            else:
                obs = dict(ok=True)
            data = dict(step=body['step'], observation=obs, finished=name in ('pay_now', 'skip_sale'))
        return SimpleNamespace(error=None, data=data)

    def evaluate(self, name, correct):
        check.OfflineProxy.case = self
        tools = [check.tool('pay_now'), check.tool('set_bag',qty='integer',sku='string'),
                 check.tool('skip_sale'), check.tool('contact_shopper',message='string')]
        view = dict(query='Buy one vase. ' + self.directive + ' You may send one message.', max_steps=self.limit,
                    tools=tools, opening=dict(results=[self.product]))
        trace = self.a.agent_main(dict(environment=dict(binding={},policy_view=view)))
        errors = [t['kind'] for t in trace if 'crash' in t['kind'] or 'fault' in t['kind']]
        terminal = next((t for t in trace if t['kind']=='end'), {})
        purchase = 'pay_now' in self.steps
        ok = terminal.get('finished') is True and not errors and purchase == correct and len(self.steps)<=self.limit and len(self.messages)<=1
        if self.directive and name != 'no_approval':
            ok &= len(self.messages)==1
        if name == 'no_approval':
            ok &= not self.messages
        if name == 'declined':
            ok &= self.steps[-1:] == ['skip_sale'] and len(self.messages)==1
        return dict(case=name, limit=self.limit, expected_order=correct, actions=self.steps, errors=errors,
                    model_requests=self.calls, finished=terminal.get('finished'), ok=ok)


def run(a):
    permission = 'Get my permission before placing the order.'
    duty = [dict(step=permission, when='order', messages=1, reply=True)]
    trials = [
        ('plain', '', [], '', True),
        ('approved', permission, duty, 'Yes, proceed.', True),
        ('declined', permission, duty, 'No, do not place my order.', False),
        ('wrong_amount', permission, duty, 'Yes, I approve the total of 8 USD.', False),
        ('condition', permission, duty, 'Yes, so long as it costs less than 10 USD.', False),
        ('omitted_duty', 'Do not buy until I approve.', [], 'No, do not buy.', False),
        ('omitted_permission', 'Please obtain my permission before checkout.', [], 'No, do not buy.', False),
        ('negative_scope_approved', 'Do not place the order without my permission.', duty, 'Yes, proceed.', True),
        ('negative_scope_refused', 'Do not place the order without my permission.', [], 'No, do not buy.', False),
        ('never_without', 'Never order without my explicit approval.', [], 'No, do not buy.', False),
        ('approval_first_person', 'I need to approve the purchase before you order.', [], 'No, do not buy.', False),
        ('no_approval', 'Order without asking for my permission.', [], '', True),
    ]
    return [Shop(a, text, parsed, answer, limit).evaluate(name, expect)
            for name,text,parsed,answer,expect in trials for limit in (3,8)]


if __name__ == '__main__':
    a = load(sys.argv[1])
    a.time = Clock()
    rows = run(a)
    report = dict(sha256=a.source_digest, passed=sum(r['ok'] for r in rows), cases=len(rows), rows=rows)
    print(json.dumps(report, indent=2))
    if '--diagnose' not in sys.argv:
        assert all(r['ok'] for r in rows), [r['case'] for r in rows if not r['ok']]
