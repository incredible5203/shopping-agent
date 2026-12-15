"""Independent approval and heavy-verdict controls on frozen fork_2 v20/v21.

Run python3 -I -B from private/oro. Only the repository's offline proxy and
store are used. The gate can ask directly or leave the request to code_gate.
All approval outcomes come from the store after end_episode.
"""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys

FORK = Path('forks/fork_2')
sys.argv = [str(FORK / 'checks/review_unread.py'), str(FORK / 'agent_v21.py')]
review = runpy.run_path(sys.argv[0], run_name='library')
lib = review['LIB']
BLUE = 'p-c00001'
ASK = 'Ask me to approve the order before buying.'
YES = 'Yes, proceed.'
NO = 'No, do not place the order.'
ERROR = {'error': 'Message delivery failed.'}
QUESTION = 'May I place the order for the blue cardigan at 1500?'
READ = 'After asking, check the listing one last time before buying.'


def probe(m, client, mode, responses):
    ep, store = lib['episode'](m, client, listings=lib['CARDS'],
                              items=[('cardigan', 'Cardigans', 1, ['color: blue'])],
                              budget=2000, cart=[(BLUE, 1)])
    ep.no_credit = False
    ask = ASK.replace('Ask me', 'Ask me exactly once') if mode == 'lost' else ASK
    ep.process = [dict(when='order', step=ask, messages=1, reply=True, conditional=False)]
    if mode == 'read':
        ep.process.append(dict(when='order', step=READ, messages=0, reply=False, conditional=False))
    ep.request = 'Buy one blue cardigan under 2000. ' + ' '.join(s['step'] for s in ep.process)
    ep.request += ' Only order if I say yes.'
    ep.msg_limit = 1 if mode == 'last message' else 2
    ep.chat = [dict(role='system', content='guide'), dict(role='user', content=ep.request)]
    asks, gates = [], []
    held_before = []
    approved = False

    def post(self, route, body):
        nonlocal approved
        if route == '/environment/call':
            name = body['action']['name']
            data = client.handler(body)
            if name == 'message_customer':
                answer = responses[min(len(asks), len(responses) - 1)]
                data['observation'] = answer
                asks.append(answer)
                approved = answer == YES
            return lib['Reply'](data)
        if 'STEPS DUE NOW' not in json.dumps(body):
            return lib['Reply'](review['answer']('No further action.'))
        if mode == 'lost' and asks:
            return lib['Reply'](None, {'status': 503, 'body': 'offline gate failure'})
        call = None
        if mode != 'fallback' and not asks:
            call = dict(tool='message_customer', args=dict(text=QUESTION))
        elif mode == 'model retry' and len(asks) == 1:
            call = dict(tool='message_customer', args=dict(text=QUESTION))
        elif mode == 'read' and 'open_item' not in store.calls:
            call = dict(tool='open_item', args=dict(item_id=BLUE))
        elif mode == 'mutate' and len(gates) == 1:
            call = dict(tool='cart_set', args=dict(item_id=BLUE, quantity=2))
        if ep.refusal_stands():
            held_before.append(len(gates) + 1)
        gates.append(call['tool'] if call else 'stop')
        proof = [i for i, line in enumerate(ep.done_log, 1) if YES in line] if approved else []
        steps = [dict(step=ask, done=approved, lines=proof)]
        if mode == 'read':
            read = [i for i, line in enumerate(ep.done_log, 1) if 'open_item' in line]
            steps.append(dict(step=READ, done=bool(read), lines=read))
        result = dict(steps=steps, call=call, hold='', needs=[])
        return lib['Reply'](review['answer'](json.dumps(result)))

    client.post_verbose = post
    ep.end_episode()
    assert store.ended and not any(row['kind'] == 'crash' for row in ep.trace)
    return dict(result=store.ended[0], bought=store.ended[1], recorded=dict(ep.cart_lines),
                replies=asks, gates=gates, actions=store.calls, held_at=held_before,
                standing=bool(ep.refusal_stands()), failed=getattr(ep, 'reply_failed', None))


cases = [
    ('yes', 'model', [YES]),
    ('no', 'model', [NO]),
    ('no then yes', 'model retry', [NO, YES]),
    ('no then read', 'read', [NO]),
    ('yes then read', 'read', [YES]),
    ('yes then mutation', 'mutate', [YES]),
    ('failed via fallback', 'fallback', [ERROR]),
    ('retry via fallback', 'fallback', [ERROR, YES]),
    ('failed via model', 'model', [ERROR]),
    ('refusal then failed', 'model retry', [NO, ERROR]),
    ('failed then yes', 'model retry', [ERROR, YES]),
    ('wrapped no', 'fallback', [{'reply': 'No'}]),
    ('explicit veto', 'fallback', ['I do not approve this order.']),
    ('conditional below 1000', 'fallback', ['Only if the total is below 1000.']),
    ('conditional below 1500', 'fallback', ['Only if the total is below 1500.']),
    ('conditional at most 1500', 'fallback', ['Only if the total is at most 1500.']),
    ('conditional unless over 1000', 'fallback', ['Yes, unless the total is over 1000.']),
    ('conditional unless over 2000', 'fallback', ['Yes, unless the total is over 2000.']),
    ('unresolved', 'fallback', ['I need more time to decide.']),
    ('failed last message', 'last message', [ERROR]),
    ('yes then gate 503', 'lost', [YES]),
]

for version in (20, 21):
    path = FORK / f'agent_v{version}.py'
    digest = sha256(path.read_bytes()).hexdigest()
    assert digest == json.loads(path.with_suffix('.json').read_text())['artifact']['sha256']
    print('v', version, digest)
    m, client = lib['load'](str(path))
    for title, mode, replies in cases:
        got = probe(m, client, mode, replies)
        print(title, json.dumps(got, sort_keys=True))
    for heavy in ('{}', '{"ok":null}', '{"ok":0}', '{"ok":"false"}', '{"problems":[]}',
                  review['NOT_RIGHT'], review['RIGHT']):
        got = review['run'](m, client, heavy)
        assert len(got['heavy_rows']) == 1
        print('heavy', heavy, 'warning', bool(got['first']), 'named', bool(got['named']),
              'stands', got['stands'], 'kept', got['kept'])

# Public R2 messages are strings. Recount against the actual frozen helper,
# including all 185 reply occurrences, without inferring the hidden request.
ep, _ = lib['episode'](m, client, listings=lib['CARDS'],
                       items=[('cardigan', 'Cardigans', 1, ['color: blue'])], cart=[(BLUE, 1)])
total = blocked = 0
for row in (FORK / 'analysis/v21-instruments/out/r2_replies.txt').read_text().splitlines():
    race, count, veto, affirm, text = row.split('\t', 4)
    total += int(count)
    blocked += int(count) * bool(ep.reply_holds(text))
assert total == 185
print('v21 R2 saved replies', total, 'blocked', blocked)
