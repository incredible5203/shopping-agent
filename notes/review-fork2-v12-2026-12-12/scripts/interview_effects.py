"""Run the fork's actual interview and recovery checkout with a fixed, accurate offline reader."""

import json
from pathlib import Path
import runpy

ROOT = Path(__file__).resolve().parents[3]
CHECKS = ROOT / 'forks/fork_2/checks'
fixture = runpy.run_path(str(CHECKS / 'finish.py'), run_name='lib')
width = runpy.run_path(str(CHECKS / 'source_width.py'), run_name='lib')
SHELVES = width['I']['SHELVES']
PACING = width['I']['PACING']


def run(agent, client, dialect, messages, item_count, point, *, choose=False, density=3, isolate=None):
    categories = list(SHELVES)[:item_count]
    items = [(cat.lower().rstrip('s'), cat, 1, []) for cat in categories]
    rows = []
    for pos, category in enumerate(categories):
        for index in range(density if pos == 0 else 3):
            facts = {name: values[index % 3] for name, values in SHELVES[category].items()}
            rows.append(fixture['listing'](f'p-{pos}{index:05}', category, 900 + index, facts))
    ep, store = fixture['episode'](agent, client, rows, items, budget=10000, steps=60)
    if isolate:
        # Isolate one change on a single v8 fixture. These two arms are diagnostic only.
        new, change = isolate
        methods = ('list_now', 'ask_next') if change == 'C1' else ('next_ask',)
        for method in methods:
            setattr(ep, method, getattr(new.Loom, method).__get__(ep))
    owner, key = point
    expected = SHELVES[categories[owner - 1]][key][1]
    brief = {'messages': messages, 'process': []}
    if choose:
        brief['process'].append({'step': 'Show me your two options and ask me to choose.',
                                 'messages': 1, 'when': 'choose'})
    ep.read_limits(brief)
    sent, ledger = [], []
    names = {ep.item_said(n): n for n in range(1, item_count + 1)}
    old = store.respond

    def respond(body):
        if body['action']['name'] != 'message_customer':
            return old(body)
        text = body['action']['args']['text']
        name, labels = width['named'](text)
        number = names[name]
        offered = [(number, label) for label in labels]
        if len(labels) > 1 and dialect == 'pace':
            answer = PACING
        elif (point in offered if dialect == 'only_point' else point == offered[0]):
            answer = f'The {key} should be {expected}.'
        else:
            answer = f'No preference on {labels[0]}.'
        sent.append((text, answer))
        ledger.append((number, labels))
        store.step += 1
        return {'observation': {'value': answer}, 'finished': False, 'step': store.step}

    def reader(kind, prompt, *args, **kwargs):
        if kind == 'plan':
            return {'ask': [{'item': 1, 'label': 'fit', 'hint': 'how it fits'},
                            {'item': 1, 'label': 'color'}, {'item': 1, 'label': 'material'}]}
        if kind != 'hear':
            return None
        number, labels = ledger[-1]
        answer = sent[-1][1]
        if answer == PACING:
            return {'crowded': [1]}
        if answer.startswith('No preference'):
            return {'free': [{'item': number, 'property': labels[0]}]}
        return {'needs': [{'item': owner, 'need': f'{key}: {expected}'}]}

    client.handler = respond
    ep.ask = reader
    ep.interview()
    lanes = {ep.item_said(n): list(ep.lanes[n]) for n in ep.lanes}
    result = {'dialect': dialect, 'messages': messages, 'items': item_count, 'point': point,
              'reserve': ep.reserve, 'density': density, 'questions': list(ledger),
              'told': [list(i.told) for i in ep.items], 'expected': expected,
              'used': [sorted(ep.lane_used[n]) for n in ep.lanes],
              'width_faults': len(width['judge'](sent, lanes, messages, None))}
    if not choose:
        ep.order_proven('offline interview follow-through')
        result['bought_value'] = [store.listings[i]['attributes'][key] for i in store.cart
                                  if store.listings[i]['category'] == categories[owner - 1]
                                  and store.ended and store.ended[0] == 'bought']
    return result


def main():
    forks = {v: fixture['load'](str(ROOT / f'forks/fork_2/agent_v{v}.py')) for v in (8, 12)}
    for version, change in ((8, None), (8, 'C1'), (8, 'C2'), (12, None)):
        agent, client = forks[version]
        isolate = (forks[12][0], change) if change else None

        def check(*args, **kwargs):
            result = run(agent, client, *args, isolate=isolate, **kwargs)
            print(json.dumps({'v': version, 'isolated': change, **result}))

        check('first', 3, 2, (1, 'color'))
        check('only_point', 3, 2, (1, 'color'))
        check('first', 3, 2, (1, 'fit'))
        check('first', 3, 1, (1, 'color'))
        check('pace', 2, 2, (2, 'color'))
        check('pace', 2, 2, (1, 'fit'))
        check('only_point', 2, 2, (2, 'closure'))
        check('first', 2, 2, (2, 'closure'))
        for density in (29, 30):
            check('first', 2, 2, (1, 'fit'), density=density)
        check('pace', 2, 2, (1, 'fit'), choose=True)


if __name__ == '__main__':
    main()
