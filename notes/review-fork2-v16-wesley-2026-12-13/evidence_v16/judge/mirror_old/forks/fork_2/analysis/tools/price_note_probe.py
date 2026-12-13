"""What a price note does to the listing it names, and which orders pass after it (agent_v2 plan, weaknesses of v2).

Reads the public race feedback harvested by notes/qualifying-replica/collect.py (kept outside the repository). Nothing
downloaded is executed.

**The note.** A world note about a price ("Higher than before, that price ... can you look again?") comes after a cart
action. In the practice world's code (read as text under D44), a mid-episode event applies its attribute overrides to
the first listing in the cart at that moment.

**What this reads.** For every episode with a price note:
- the listing in the cart when the note came (the "noted" listing);
- every price the episode's tool results showed for it, before and after the note;
- the listing finally ordered, the price it showed last, and the verdict.

Records are read structurally. A price is the value of a key named fee, price, unit_charge, unit_price, cost, charge,
sticker or price_cents, beside the listing's id. A row printed as text ("id: p-... | price: N") is also read.

Usage: python3 -I price_note_probe.py RAW_DIR [--tasks ...] [--agents ...]
"""
import argparse
import collections
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import decline_probe as D  # noqa: E402
import event_probe as E  # noqa: E402

PRICE_KEYS = ('fee', 'price', 'unit_charge', 'unit_price', 'cost', 'charge', 'sticker', 'price_cents')
ID_KEYS = ('id', 'catalog_product_id', 'product_id', 'item_id', 'listing_id')
TEXT_ROW = re.compile(r'id: (p-[0-9a-f]{12})\b.*?\| price: (\d+(?:\.\d+)?)')


def prices_in(node, out):
    """(listing id, price) pairs found in one tool result."""
    if isinstance(node, dict):
        ident = next((node[k] for k in ID_KEYS if isinstance(node.get(k), str) and node[k].startswith('p-')), None)
        price = next((node[k] for k in PRICE_KEYS if isinstance(node.get(k), (int, float)) and not isinstance(node.get(k), bool)), None)
        if ident and price is not None:
            out.append((ident, float(price)))
        for value in node.values():
            prices_in(value, out)
    elif isinstance(node, list):
        for value in node:
            prices_in(value, out)
    elif isinstance(node, str):
        out += [(m.group(1), float(m.group(2))) for m in TEXT_ROW.finditer(node)]
    return out


def timeline(calls):
    seen = collections.defaultdict(list)
    for step, call, _ in calls:
        for ident, price in prices_in(call.get('observation'), []):
            if not seen[ident] or seen[ident][-1][1] != price:
                seen[ident].append((step, price))
    return seen


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('raw')
    ap.add_argument('--tasks', nargs='*')
    ap.add_argument('--agents', nargs='*')
    args = ap.parse_args()
    episodes = D.load(args.raw)
    rows = []
    for name, body, calls in episodes:
        if args.tasks and body['task_id'] not in args.tasks:
            continue
        k = next((k for k, (_, c, _) in enumerate(calls) if any(E.KINDS[0][1].search(n) for n in E.notes_of(c.get('observation')))), None)
        if k is None:
            continue
        step = calls[k][0]
        held = [i for i, q in E.cart_until(calls[:k + 1]).items() if q > 0]
        final = [i for i, q in E.cart_until(calls).items() if q > 0] if body['termination_code'] == 'placed_order' else []
        seen = timeline(calls)
        noted = held[0] if held else None
        before = [p for s, p in seen.get(noted, []) if s < step] if noted else []
        after = [p for s, p in seen.get(noted, []) if s >= step] if noted else []
        rows.append({'agent': name, 'task': body['task_id'], 'verdict': body['failure_category'] or ('correct' if body['passed'] else body['termination_code']),
                     'end': body['termination_code'], 'noted': noted, 'before': before[-1:] , 'after': after[-1:],
                     'final': final, 'final_price': [seen[i][-1][1] if seen.get(i) else None for i in final],
                     'kept': bool(final) and noted in final})
    ratios = [r['after'][0] / r['before'][0] for r in rows if r['before'] and r['after'] and r['before'][0]]
    moves = collections.Counter('down' if x < 0.999 else 'up' if x > 1.001 else 'same' for x in ratios)
    print(f'episodes with a price note: {len(rows)}; the noted listing seen before and after: {len(ratios)}; '
          f'price moved {dict(moves)}; ratio after/before: min {min(ratios):.3f}, median {sorted(ratios)[len(ratios) // 2]:.3f}, max {max(ratios):.3f}' if ratios else 'no ratios')
    by_task = collections.defaultdict(list)
    for r in rows:
        by_task[r['task']].append(r)
    print('\nper task: ordered the noted listing (kept) or another (moved), by verdict')
    for task, rs in sorted(by_task.items()):
        c = collections.Counter(('kept' if r['kept'] else 'moved' if r['final'] else r['end']) + ' -> ' + r['verdict'] for r in rs)
        noted_ok = collections.Counter(r['noted'] for r in rs if r['verdict'] == 'correct')
        print(f'  {task} n={len(rs)}: ' + ', '.join(f'{k} {v}' for k, v in sorted(c.items())) +
              (f"; noted listing of the passing ones: {dict(noted_ok)}" if noted_ok else ''))
    if args.agents:
        print()
        for r in rows:
            if r['agent'] in args.agents:
                print('  ' + json.dumps(r))


if __name__ == '__main__':
    main()
