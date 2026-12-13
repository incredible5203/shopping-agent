"""Mid-episode events in a race and what agents did after them (agent_v2 plan, Phase 0, the ending stage).

Reads the public race feedback harvested by notes/qualifying-replica/collect.py (kept outside the repository). Nothing
downloaded is executed.

**An event** is a shopper note delivered by the world. It comes either as a refused finish (an observation carrying
`refusal`) or as a short list of sentences returned beside a tool's result (listing records are not notes). Each note is
read on its own, and the event's kind joins the kinds its notes name:
- stock: the item is gone or bought;
- price: a price went up or changed;
- budget: the spending limit changed;
- requirement: a wish dropped or changed;
- other.

**The response** is what the agent did after the first event, up to its finish:
- whether the cart it finished with differs from the cart it held at the event (the cart is rebuilt from the tool
  results, as in race_order_probe.py);
- whether it re-read a listing it held at the event;
- whether it sent the shopper a message;
- how it finished: an order or a decline.

Each kind is tabulated by response against the label, and agents named on the command line get their own table. For
price and budget notes, the pass rates with and without a re-read (the cart kept, then an order) are also compared
inside each task that has both responses: pooled rates mix easy and hard tasks.

Usage: python3 -I event_probe.py RAW_DIR [--agents NAME ...]
"""
import argparse
import collections
import glob
import gzip
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[4] / 'notes' / 'qualifying-replica'))
import membership as M  # noqa: E402
import race_order_probe as O  # noqa: E402

KINDS = [
    ('price', re.compile(r"price|dearer|cost(s)? more|cost crept|bigger sum|repriced|charging|ticket amount|went up|gone up|put .* up|pricing|cheaper when", re.I)),
    ('stock', re.compile(r"last one|last of|sold out|out of stock|gone\b|nothing left|none left|beaten us|snapped up|no longer (in stock|available)|ran out|run out|unavailable", re.I)),
    ('budget', re.compile(r"spend|budget|cents|¢|work to|tops|limit|afford", re.I)),
    ('requirement', re.compile(r"don't need|no longer need|drop|aside|rub .* off|let .* go|leave .* out|never mind|changed my mind|forget|scratch|off the (list|board)", re.I)),
]
FINISH = re.compile(r'order|finali|checkout|check_out|purchase|buy|settle|place', re.I)
DECLINE = re.compile(r'abstain|refuse|decline|give_?up|stand_?down|pass_request|no_purchase|without', re.I)


def kind_of(notes):
    """The kinds named by the notes, each note read on its own (a refused finish can carry several notes)."""
    kinds = set()
    for note in notes:
        kinds.add(next((name for name, pattern in KINDS if pattern.search(note)), 'other'))
    return '+'.join(sorted(kinds))


def notes_of(obs):
    if not isinstance(obs, dict):
        return []
    if isinstance(obs.get('refusal'), list):
        return [str(x) for x in obs['refusal']]
    if len(obs) == 2:
        for value in obs.values():
            if isinstance(value, list) and value and len(value) <= 3 and all(isinstance(x, str) and len(x) > 20 and ' ' in x and not re.search(r'p-[0-9a-f]{12}|\bid:', x) for x in value):
                return [str(x) for x in value]
    return []


def cart_until(calls):
    cart = {}
    for _, call, _ in calls:
        obs, args = call.get('observation'), call.get('args') or {}
        inner = obs.get('observation') if isinstance(obs, dict) and isinstance(obs.get('observation'), dict) else obs
        lines = M.cart_lines(inner) if isinstance(inner, dict) else None
        if lines is not None:
            cart = {i: q for i, q in lines}
            continue
        rows = O.whole_selection(args)
        if rows is not None and isinstance(inner, dict) and any(v is True for v in inner.values()):
            cart = {i: q for i, q in rows}
            continue
        update = O.line_update(inner)
        if update:
            cart[update[0]] = update[1]
    return cart


def load(raw):
    selection = json.load(open(raw + '/race-selection.json'))['agents']
    names = {a['agent_version_id']: a['agent_name'] for a in selection}
    out = []
    for agent in selection:
        doc = json.load(gzip.open(f"{raw}/race/{agent['race_id']}/{agent['agent_version_id']}/problems.json.gz"))
        for group in (doc.get('body') or {}).get('generated_results') or []:
            for item in (group.get('items') or {}).get('items') or []:
                eid = item.get('episode_result_id')
                paths = glob.glob(f"{raw}/feedback/{eid[:2]}/{eid}.json.gz") if eid else []
                if not paths:
                    continue
                body = json.load(gzip.open(paths[0]))['body']
                calls = [(step['step_index'], c, bool(step.get('shopper_message'))) for step in body.get('interaction') or [] for c in step.get('calls') or []]
                first = None
                for k, (index, call, _) in enumerate(calls):
                    notes = notes_of(call.get('observation'))
                    if notes:
                        first = (k, index, kind_of(notes), ' | '.join(notes)[:160], isinstance((call.get('observation') or {}).get('refusal'), list))
                        break
                record = {'agent': names[agent['agent_version_id']], 'task': body['task_id'],
                          'category': body.get('failure_category') or ('correct' if body['passed'] else None),
                          'end': body.get('termination_code'), 'event': None}
                if first:
                    k, index, kind, text, refused = first
                    after = calls[k + 1:]
                    before_cart = cart_until(calls[:k + 1])
                    final_cart = cart_until(calls)
                    held = {i for i, q in before_cart.items() if q > 0}
                    reread = any(re.search(r'p-[0-9a-f]{12}', json.dumps(c.get('args') or {})) and
                                 any(i in json.dumps(c.get('args') or {}) for i in held) and
                                 not re.search(r'cart|bag|stash|add|basket|trolley|keep|hold|put|order|final|checkout|buy|abstain|refuse', c.get('tool_name') or '', re.I)
                                 for _, c, _ in after)
                    tools = [c.get('tool_name') or '' for _, c, _ in after]
                    finishes = [t for t in tools if FINISH.search(t) or DECLINE.search(t)]
                    record['event'] = {'step': index, 'kind': kind, 'text': text, 'at_finish': refused,
                                       'cart_changed': {i for i, q in final_cart.items() if q > 0} != held,
                                       'reread': reread, 'messaged': any(m for _, _, m in after), 'steps_after': len(after),
                                       'finish_attempts': len(finishes)}
                out.append(record)
    return out


def response(e):
    ev = e['event']
    parts = ['re-picked' if ev['cart_changed'] else 'kept the cart', 're-read it' if ev['reread'] else 'no re-read',
             'asked the shopper' if ev['messaged'] else 'no message']
    return ', '.join(parts) + ', then ' + ('ordered' if e['end'] == 'placed_order' else 'declined' if e['end'] == 'declined' else 'did not finish')


def table(records, title):
    print(f'\n{title}')
    by = collections.defaultdict(collections.Counter)
    for e in records:
        if not e['event']:
            continue
        by[(e['event']['kind'], response(e))][e['category']] += 1
    for (kind, resp), c in sorted(by.items(), key=lambda x: (x[0][0], -sum(x[1].values()))):
        n = sum(c.values())
        print(f"  {kind:11s} {resp:72s} n={n:4d}  passed {c['correct'] / n:4.0%}  " + ', '.join(f'{k} {v}' for k, v in c.most_common() if k != 'correct'))


def within_task(records, kind='price'):
    """After a note of this kind, kept the cart and ordered: pass rate with and without re-reading a held listing,
    compared inside each task that has both responses (pooled rates mix easy and hard tasks)."""
    by = collections.defaultdict(lambda: {True: [0, 0], False: [0, 0]})
    pooled = {True: [0, 0], False: [0, 0]}
    for e in records:
        ev = e['event']
        if not ev or kind not in ev['kind'].split('+') or e['end'] != 'placed_order' or ev['cart_changed']:
            continue
        for d in (by[e['task']][ev['reread']], pooled[ev['reread']]):
            d[0] += 1
            d[1] += e['category'] == 'correct'
    diffs = [d[True][1] / d[True][0] - d[False][1] / d[False][0] for d in by.values() if d[True][0] and d[False][0]]
    rate = lambda d: f'{d[1]}/{d[0]}' + (f' ({d[1] / d[0]:.0%})' if d[0] else '')
    print(f'\nAfter a {kind} note, kept the cart and ordered: re-read {rate(pooled[True])}, no re-read {rate(pooled[False])}; '
          f'within {len(diffs)} tasks with both, mean difference (re-read minus not) '
          + (f'{sum(diffs) / len(diffs):+.1%}' if diffs else 'n/a'))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('raw')
    ap.add_argument('--agents', nargs='*', default=[])
    args = ap.parse_args()
    records = load(args.raw)
    with_event = [e for e in records if e['event']]
    print(f'episodes {len(records)}, with an event {len(with_event)}')
    kinds = collections.Counter(e['event']['kind'] for e in with_event)
    print('event kinds:', dict(kinds))
    examples = collections.defaultdict(list)
    for e in with_event:
        if len(examples[e['event']['kind']]) < 3:
            examples[e['event']['kind']].append(e['event']['text'])
    for kind, texts in examples.items():
        for text in texts:
            print(f'  {kind}: {text}')
    table(records, 'All agents: event kind, response, outcome')
    within_task(records, 'price')
    within_task(records, 'budget')
    for agent in args.agents:
        table([e for e in records if e['agent'] == agent], f'{agent}: event kind, response, outcome')


if __name__ == '__main__':
    main()
