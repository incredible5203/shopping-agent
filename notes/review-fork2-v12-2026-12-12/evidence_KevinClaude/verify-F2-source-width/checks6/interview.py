"""Offline cases for how a Sasu-line agent spends a small message budget across several requested items.

The agent's own interviewer runs over a small store with one shelf per item. A scripted shopper answers a message
that asks about more than one property with a pacing complaint ("one thing at a go"), and any other question with no
preference. The model reading of replies is replaced by the same rule (a pacing complaint is "crowded"). A case passes
when every item is asked about within the message limit. Offline: no model, no network.

Usage: python3 -I checks/interview.py AGENT_PATH
"""
import json
import re
import runpy
import sys
from pathlib import Path

PACING = 'Kindly ask only one thing at a go; my mind is already juggling the practice roster.'
OPEN = 'No special demand on that matter, so carry on.'
SHELVES = {
    'Cardigans': {'color': ['blue', 'brown', 'grey'], 'material': ['wool', 'cotton', 'acrylic'], 'fit': ['regular', 'loose', 'slim'], 'pattern': ['plain', 'striped', 'checked'], 'neckline': ['crew', 'v-neck', 'round'], 'weight': ['light', 'medium', 'heavy']},
    'Hoodies': {'color': ['black', 'red', 'grey'], 'material': ['cotton', 'fleece', 'polyester'], 'closure': ['zip', 'pullover', 'button'], 'pattern': ['plain', 'striped', 'checked'], 'neckline': ['crew', 'v-neck', 'round'], 'weight': ['light', 'medium', 'heavy']},
    'Scarves': {'color': ['red', 'green', 'navy'], 'material': ['silk', 'wool', 'cashmere'], 'length': ['long', 'short', 'medium'], 'pattern': ['plain', 'striped', 'checked'], 'neckline': ['crew', 'v-neck', 'round'], 'weight': ['light', 'medium', 'heavy']},
    'Beanies': {'color': ['black', 'white', 'grey'], 'material': ['wool', 'acrylic', 'cotton'], 'style': ['cuffed', 'slouchy', 'fitted'], 'pattern': ['plain', 'striped', 'checked'], 'neckline': ['crew', 'v-neck', 'round'], 'weight': ['light', 'medium', 'heavy']},
}


def asks_several(text):
    return bool(re.search(r',| or | and ', text.split(' for the ')[0]))


def main():
    lib = runpy.run_path(str(Path(__file__).with_name('finish.py')), run_name='lib')
    m, client = lib['load'](sys.argv[1])
    results = []
    for count, messages in ((2, 2), (3, 3), (4, 3), (3, 4)):
        shelves = list(SHELVES)[:count]
        listings = []
        for s, shelf in enumerate(shelves):
            values = SHELVES[shelf]
            for n in range(3):
                listings.append(lib['listing'](f'p-{s}{n}0000', shelf, 900 + 100 * n, {k: v[n] for k, v in values.items()}))
        items = [(shelf.lower().rstrip('s'), shelf, 1, []) for shelf in shelves]
        ep, store = lib['episode'](m, client, listings=listings, items=items, budget=10000, steps=60)
        sent = []
        original = store.respond

        def respond(body, store=store, original=original, sent=sent):
            action = body.get('action') or {}
            if action.get('name') == 'message_customer':
                text = str((action.get('args') or {}).get('text') or '')
                reply = PACING if asks_several(text) else OPEN
                sent.append((text, reply))
                store.step += 1
                return {'observation': {'value': reply}, 'finished': False, 'step': store.step}
            return original(body)
        client.handler = respond

        def hear(batch, models=None, sizes=None, sent=sent):
            last = sent[-1][1] if sent else ''
            return {'crowded': [1]} if last == PACING else {'needs': [], 'free': []}
        ep.hear = hear
        ep.msg_limit = messages
        ep.msg_used = 0
        try:
            ep.interview()
            error = None
        except Exception as exc:
            error = f'{type(exc).__name__}: {exc}'[:200]
        asked = {i for i, (name, *_rest) in enumerate(items, 1) if any(f'for the {ep.item_said(i)}' in text for text, _ in sent)}
        results.append({'items': count, 'messages': messages, 'asked': len(asked), 'sent': len(sent), 'paced': sum(r == PACING for _, r in sent), 'error': error, 'texts': [t for t, _ in sent]})
    ok = 0
    for r in results:
        good = r['asked'] == min(r['items'], r['messages']) and r['error'] is None
        ok += good
        print('ok ' if good else 'BAD', f"{r['items']} items, {r['messages']} messages: items asked {r['asked']}, messages {r['sent']}, pacing complaints {r['paced']}", r['error'] or '')
        for t in r['texts']:
            print('      ', t[:110])
    print('passed', ok, 'of', len(results))


if __name__ == '__main__':
    main()
