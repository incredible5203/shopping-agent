"""General decision replay for D1, D2 and D3 over every recorded replica episode (agent_v5 plan, V3).

**Why.** Wesley's v4 review: D1-D3 were judged on rebuilt loss cases and controls only. The principle's judge is a
replay over all recorded episodes.

**What this replays.** Every fork_2 episode of the R20 replica runs (`eval/run*-replica`, runs 27 onwards):
- **the reading:** the episode's recorded `brief` (items, requirements, budget, pick);
- **the shopper's answers:** every recorded `ask` answer that is one of the task's hidden-need reveals adds that
  requirement, as the agent would have heard it;
- **the records read:** every listing id the episode's events name, loaded from the replica catalogue as fully read,
  with its stock state. This is an upper bound on what the agent had read, so D1 and D2 get more chances to act,
  right or wrong.

**The decisions.**
- **D1** on every episode that ended in an order under a cheapest pick: the agent's `pick_swap` on the ordered cart,
  repeated until it stops.
- **D2** on every episode that ended without a purchase: the agent's `proven_basket`.
- **D3**, reported only: whether `silent_hold` would fire on the ordered line, and the value it would search. Its
  search needs the store's search engine, which this replay does not have.

Each new order is labelled with the replica's labels for the task.

**The bar.** No decision turns an order labelled correct into one labelled otherwise. The number of wrong or declined
episodes turned into a correct order is reported.

Usage: python3 -I checks/d123_replay.py AGENT_PATH
"""
import collections
import glob
import json
import os
import re
import runpy
import sys
from pathlib import Path

HERE = Path('/work/_tensor/oro/private/oro/forks/fork_2/checks')
SETCART = '--setcart' in sys.argv
if SETCART: sys.argv.remove('--setcart')
PER = []
ROOT = HERE.parents[2]
LIB = runpy.run_path(str(HERE / 'finish.py'), run_name='lib')
sys.path.insert(0, str(ROOT / 'tests'))
import r20_replica_world as RW  # noqa: E402

IDS = re.compile(r'p-[0-9a-f]{12}')


def episodes():
    for d in sorted(glob.glob(str(HERE.parent / 'eval' / 'run*-replica'))):
        number = int(re.search(r'run(\d+)', d).group(1))
        if number < 27:
            continue
        if not os.path.exists(os.path.join(d, 'episodes.jsonl')):
            continue
        plan = json.load(open(os.path.join(d, 'plan.json')))
        slots = {s for s, (p, _) in plan['artifacts'].items() if 'fork_2' in p and 'control' not in p}
        results = {}
        for line in open(os.path.join(d, 'episodes.jsonl')):
            row = json.loads(line)
            results[(row['slot'], row['task'])] = row
        for f in sorted(glob.glob(os.path.join(d, 'events', '*.json'))):
            slot, task = os.path.basename(f)[:-5].split('-', 1)
            if slot in slots and (slot, task) in results:
                yield os.path.basename(d).split('-')[0], task, json.load(open(f)), results[(slot, task)]


def build(m, client, st, task, events):
    brief = next((e for e in events if isinstance(e, dict) and e.get('kind') == 'brief'), {}).get('brief') or {}
    items = [i for i in brief.get('items') or [] if isinstance(i, dict)]
    if len(items) != 1:
        return None, None
    musts = [str(x) for x in items[0].get('musts') or []]
    answers = [str(e.get('a') or '') for e in events if isinstance(e, dict) and e.get('kind') == 'ask']
    for need in st.tasks[task].get('hidden_needs') or []:
        if any(r and r in a for a in answers for r in (need.get('reveals') or {})):
            musts.append(f"{need['field']}: {need['value']}")
    seen = sorted(set(IDS.findall(json.dumps(events))))
    records = [st.catalogue[i]['detail'] for i in seen if (st.catalogue.get(i) or {}).get('detail')]
    if not records:
        return None, None
    listings = []
    for r in records:
        listing = LIB['listing'](r['id'], r.get('aisle_name') or '', r.get('price') or 0, r.get('facts') or {}, stock=r.get('stock_ok') is not False)
        listing['title'] = r.get('name') or listing['title']
        listings.append(listing)
    shelf = items[0].get('shelf') or ''
    budget = brief.get('budget') if isinstance(brief.get('budget'), (int, float)) else items[0].get('budget') if isinstance(items[0].get('budget'), (int, float)) else None
    pick = items[0].get('pick') or brief.get('pick') or 'any'
    ep, store = LIB['episode'](m, client, listings, [(str(items[0].get('name') or ''), shelf, int(items[0].get('quantity') or 1), musts)],
                               budget=budget, scope=brief.get('budget_scope') or 'total', pick=pick)
    ep.items[0].pick = pick
    return ep, store


def main():
    m, client = LIB['load'](sys.argv[1])
    st = RW.Store.get()
    moves = collections.Counter()
    bad, gains, d3 = [], [], collections.Counter()
    for run, task, events, result in episodes():
        if task not in st.tasks:
            continue
        labelled = {}
        for k, v in st.tasks[task]['labels']['orders'].items():
            lines = json.loads(k)
            if len(lines) == 1:
                labelled[lines[0][0]] = v.get('category')
        before = (result.get('verdict') or {}).get('category') or ('declined' if result.get('declines') else 'none')
        ordered = [l['id'] for o in result.get('orders') or [] for l in o.get('lines') or []]
        ep, store = build(m, client, st, task, events)
        if ep is None:
            moves['not replayed (no single-item reading or no record)'] += 1
            continue
        if ordered and len(set(ordered)) == 1 and ep.items[0].pick == 'cheapest' and ordered[0] in ep.full and not hasattr(ep, 'pick_swap'):
            moves['D1 retired: this agent has no pick_swap (v16 returned it to the source)'] += 1
            if SETCART:
                ep.set_cart({ordered[0]: ep.items[0].qty}, 0)
        elif ordered and len(set(ordered)) == 1 and ep.items[0].pick == 'cheapest' and ordered[0] in ep.full:
            ep.set_cart({ordered[0]: ep.items[0].qty}, 0)
            for _ in range(4):
                if not ep.pick_swap():
                    break
            now = [i for i, q in store.cart.items() if q > 0]
            after = labelled.get(now[0], 'unlabelled') if len(now) == 1 else 'no single line'
            if now != [ordered[0]]:
                moves[f'D1 swapped: {before} -> {after}'] += 1
                if before == 'correct' and after != 'correct':
                    bad.append((run, task, 'D1', ordered[0], now))
                if before != 'correct' and after == 'correct':
                    gains.append((run, task, 'D1', ordered[0], now))
            else:
                moves[f'D1 kept the line ({before})'] += 1
        if ordered and len(set(ordered)) == 1 and ordered[0] in ep.full:
            silent = [need for _, need in ep.needs_now() if ':' in need and not ep.need_holds(ordered[0], need, True) and ep.silent_on(ordered[0], need)]
            d3[f"D3 {'would search' if silent else 'would not fire'} on the ordered line ({before})"] += 1
            PER.append((run, task, 'D3', 'search' if silent else 'nofire', before, sorted(silent)))
        if not ordered:
            picks = ep.proven_basket()
            PER.append((run, task, 'D2', sorted(picks) if picks else None, before))
            if picks:
                after = labelled.get(next(iter(picks)), 'unlabelled') if len(picks) == 1 else 'several lines'
                moves[f'D2 basket for a {before} episode: {after}'] += 1
                if after == 'correct':
                    gains.append((run, task, 'D2', None, sorted(picks)))
                if before == 'correct' and after != 'correct':
                    bad.append((run, task, 'D2', None, sorted(picks)))
            else:
                moves[f'D2 no proven basket ({before})'] += 1
        elif not (ordered and len(set(ordered)) == 1 and ep.items[0].pick == 'cheapest'):
            moves[f'not a D1 or D2 case ({before})'] += 1
    for k, v in sorted(moves.items()):
        print(f'{v:4d}  {k}')
    for k, v in sorted(d3.items()):
        print(f'{v:4d}  {k}')
    print('turned into a correct order:', len(gains))
    for g in gains[:12]:
        print('   ', g)
    print('turned from correct into something else:', len(bad))
    for b in bad[:12]:
        print('   ', b)
    print('passed' if not bad else 'FAILED')
    for p in PER:
        print('PER', json.dumps(p))


if __name__ == '__main__':
    main()
