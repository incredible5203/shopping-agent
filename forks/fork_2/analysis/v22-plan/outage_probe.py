"""Compare v21's normal and explicitly invoked search after an offline outage."""

import argparse
import json
import runpy
import types
from pathlib import Path


FORK = Path(__file__).resolve().parents[2]
FIXTURE = runpy.run_path(str(FORK / 'analysis/v21-instruments/fixture_store.py'), run_name='lib')
LIB = FIXTURE['LIB']


def run(agent, search):
    module, client = FIXTURE['load'](str(agent))
    row = LIB['listing']('p-c00001', 'Cardigans', 1500, {'color': 'blue', 'material': 'wool'})
    store = FIXTURE['Store']([], replies=['Wool, please.'])
    ep = FIXTURE['episode'](module, client, store, [('cardigan', 'Cardigans', 1, ['color: blue', 'material: wool'])],
                            budget=2000, steps=14)
    store.listings[row['item_id']] = row
    original = store.respond
    calls = 0

    def post(self, path, body):
        nonlocal calls
        if path != '/environment/call':
            calls += 1
            return LIB['Reply'](None, {'status': 503, 'body': 'scripted outage after shopper reply'})
        if body['action']['name'] == 'search_items':
            store.step += 1
            store.calls.append('search_items')
            return LIB['Reply']({'observation': {'results': [row]}, 'finished': False, 'step': store.step})
        return LIB['Reply'](original(body))

    client.post_verbose = types.MethodType(post, client)
    ep.request = 'Buy one blue cardigan for up to 2000 in total.'
    ep.chat = [{'role': 'system', 'content': 'guide'}, {'role': 'user', 'content': ep.request}]
    ep.no_credit = False
    ep.msg_limit = 1
    assert ep.send([(1, 'material', 'Which material for the cardigan?')])
    ep.work(1, ep.limits.spend_hard)
    assert calls and ep.cost + ep.limits.light_room <= ep.limits.spend_hard
    before = len(store.calls)
    ep.code_pass()
    baseline = store.calls[before:]
    if search:
        assert ep.left() > ep.tail() + 2
        name = ep.roles['search']
        props = ep.schemas[name]['properties']
        query = next(key for key, spec in props.items() if spec.get('type') == 'string')
        result = ep.act(name, {query: 'cardigan'})
        assert result is not None
        ep.observe(name, result['observation'])
        assert ep.left() > ep.tail()
    ep.finish()
    return {'outage_calls': calls, 'code_pass_actions': baseline, 'search_enabled': search,
            **FIXTURE['outcome'](ep, store)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('agent', type=Path)
    args = parser.parse_args()
    for search in (False, True):
        print(json.dumps(run(args.agent.resolve(), search), sort_keys=True))


if __name__ == '__main__':
    main()
