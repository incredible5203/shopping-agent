"""The source's question-width rule (fork_2 v12 plan, C1 and C2), checked offline on the interviewer.

The agent's own interviewer runs over interview.py's small store (one shelf per item, three properties per shelf).
The model reading of replies is replaced by a rule: a pacing complaint is "crowded", anything else states nothing.
Two shoppers:
- **open:** every reply is a no-preference reply;
- **pacing first:** the first question that names more than one property gets a pacing complaint, every other reply
  is a no-preference reply.

The source's rule (`control/agent_v8.py` `list_now`, `next_ask`, `ask_next`, read as code):
1. Until a pacing complaint, a question names two or more properties whenever its item has two or more properties
   not yet named.
2. After a pacing complaint, the next question is about the same item and names one property, and every later
   question names one property.
3. No run sends more messages than its limit, and nothing raises an error.

v8 fails rule 1 in several-item cases (P-D asks one property per question there); v12 must pass every case.
Offline: no model, no network.

Usage: python3 -I checks/source_width.py AGENT_PATH
"""
import re
import runpy
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
I = runpy.run_path(str(HERE.with_name('interview.py')), run_name='lib')
QUESTION = re.compile(r'^What (.+?) would you like for the (.+?)(?:, for example .*)?\?$')


def named(text):
    hit = QUESTION.match(text.strip())
    if not hit:
        return None, []
    return hit.group(2), [p.strip() for p in re.split(r',\s*|\s+or\s+', hit.group(1)) if p.strip()]


def run(lib, m, client, count, messages, shopper):
    shelves = list(I['SHELVES'])[:count]
    listings = []
    for s, shelf in enumerate(shelves):
        values = I['SHELVES'][shelf]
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
            paced = shopper == 'pacing first' and I['asks_several'](text) and not any(r == I['PACING'] for _, r in sent)
            reply = I['PACING'] if paced else I['OPEN']
            sent.append((text, reply))
            store.step += 1
            return {'observation': {'value': reply}, 'finished': False, 'step': store.step}
        return original(body)
    client.handler = respond

    def hear(batch, models=None, sizes=None, sent=sent):
        last = sent[-1][1] if sent else ''
        return {'crowded': [1]} if last == I['PACING'] else {'needs': [], 'free': []}
    ep.hear = hear
    ep.msg_limit = messages
    ep.msg_used = 0
    error = None
    try:
        ep.interview()
    except Exception as exc:
        error = f'{type(exc).__name__}: {exc}'[:200]
    lanes = {ep.item_said(n): list(ep.lanes.get(n) or []) for n in ep.lanes}
    return sent, lanes, error


def judge(sent, lanes, messages, error):
    faults = []
    if error:
        faults.append(error)
    if len(sent) > messages:
        faults.append(f'{len(sent)} messages over a limit of {messages}')
    asked = {}
    paced_at = None
    for i, (text, reply) in enumerate(sent):
        item, props = named(text)
        if item is None:
            faults.append(f'not a property question: {text[:80]}')
            continue
        left = [p for p in lanes.get(item, []) if p not in asked.get(item, set())]
        if paced_at is None:
            if len(left) >= 2 and len(props) < 2:
                faults.append(f'rule 1: one property with {len(left)} unasked: {text[:80]}')
        else:
            if len(props) != 1:
                faults.append(f'rule 2: more than one property after a pacing complaint: {text[:80]}')
            if i == paced_at + 1 and item != named(sent[paced_at][0])[0]:
                faults.append(f'rule 2: the question after a pacing complaint is about another item: {text[:80]}')
        asked.setdefault(item, set()).update(props)
        if reply == I['PACING'] and paced_at is None:
            paced_at = i
    return faults


def main():
    lib = runpy.run_path(str(HERE.with_name('finish.py')), run_name='lib')
    m, client = lib['load'](sys.argv[1])
    cases = [(count, messages, shopper) for shopper in ('open', 'pacing first')
             for count, messages in ((1, 3), (2, 2), (3, 3), (4, 3), (4, 4))]
    passed = 0
    for count, messages, shopper in cases:
        sent, lanes, error = run(lib, m, client, count, messages, shopper)
        faults = judge(sent, lanes, messages, error)
        passed += not faults
        print('ok ' if not faults else 'BAD', f'{count} items, {messages} messages, {shopper}: {len(sent)} sent')
        for text, reply in sent:
            print('      ', text[:100], '->', 'pacing' if reply == I['PACING'] else 'no preference')
        for fault in faults:
            print('    fault:', fault)
    print('passed', passed, 'of', len(cases))


if __name__ == '__main__':
    main()
