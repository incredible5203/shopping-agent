"""Probe the approval boundary in Cairn.run and the isolated finish control.

From private/oro, pass the v3 file extracted from 9b48e488a as the argument.
Only the repository's offline fixture, frozen forks and local stub are used.
"""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys

FORK = Path('forks/fork_3')
FIXTURE = FORK / 'analysis/v4-build/guard_fixtures_v4.py'
V3 = Path(sys.argv[1])


def load(path, digest):
    assert sha256(path.read_bytes()).hexdigest() == digest
    sys.argv = [str(FIXTURE), str(path)]
    return runpy.run_path(str(FIXTURE), run_name='fixture')


def run(f, answer='no', steps=10, messages=1, room=0.003, isolated=False, reask=False):
    m = f['m']
    s = f['basket']([dict(when='order', step='Ask for approval before ordering', messages=1)])
    s.step = s.max_steps - steps
    s.cart_at = s.step - 1
    s.cart_lines['C200'] = 1
    s.msg_limit = messages
    s.asked = True
    s.cost = m.SPEND_CEILING - room
    # The fixture already supplies the parsed request, rows, cart and prior search.
    # No changes to run, work, turns, gate, finish or the spend guard.
    s.read_request = lambda: None
    s.first_moves = s.not_x_pass = lambda: ''
    text = {'yes': 'Yes, proceed.', 'no': 'No, do not place that order.',
            'change': 'No, the bowl must be small.'}[answer]
    decisions = []

    def model(body):
        if 'STEPS DUE NOW' not in str(body):
            return '{}'
        if not decisions or (reask and len(decisions) == 2):
            decisions.append('ask')
            return json.dumps(dict(steps=[dict(done=False, lines=[])],
                                   call=dict(tool='ask', args=dict(words='May I order this basket?'))))
        decisions.append(answer)
        hold = {'no': 'Shopper refused. Do not place the order.',
                'yes': '', 'change': 'Shopper asks for a small bowl, not large.'}[answer]
        needs = [dict(item=1, need='size: small')] if answer == 'change' else []
        return json.dumps(dict(steps=[dict(done=answer == 'yes', lines=[1])],
                               call=None, hold=hold, needs=needs))

    router = f['Router'](models=model, store={'ask': (dict(reply=text), False),
                                             'order': ({}, True), 'decline': ({}, True)})
    f['proxy'].ProxyClient.post_verbose = router
    if isolated:
        s.finish(again=False)
    else:
        s.run()
    assert s.finished and router.actions[-1] in ('order', 'decline')
    return dict(actions=router.actions, verdicts=decisions, gate_due=s.gate_due('order'),
                learned=s.items[0].told, spend_blocked=bool(s.__dict__.get('spend_out')),
                cart=s.cart_lines)


cases = {
    'approval control': dict(answer='yes'),
    'approval control with 2 actions': dict(answer='yes', steps=2),
    'isolated final refusal': dict(isolated=True),
    'refusal with 2 actions': dict(steps=2),
    'refusal with 10 actions': {},
    'refusal with 2 messages and repeated hold': dict(messages=2),
    'refusal with second question and second no': dict(messages=2, reask=True),
    'spend exhausted after the hold': dict(room=0.0014),
    'small bowl required while holding large': dict(answer='change'),
}
arms = {'v3': load(V3, '58bf45d20fe4239af129956cb902f4f2ea54ed7846aea414fae63ce99bea037d'),
        'v4': load(FORK / 'agent_v4.py', 'cc58443e38c2aeb04ab8c16e40a24b23357275cd1d69e8f9c52a15b2d78debed')}
for name, inputs in cases.items():
    print(json.dumps({'case': name, **{k: run(f, **inputs) for k, f in arms.items()}}))
