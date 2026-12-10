"""Where a Sasu-line episode's model cost goes, and why it grows with the basket.

From the given paid runs (fork_2 slots only, by `plan.json`):
1. per call kind and model, by basket size: calls per episode, input, cached, output and reasoning tokens per call,
   cost per call and per episode (each episode's own trace);
2. the heavy final cart check's prompt, cut at its section headers (characters per section), by basket size (the
   recorded requests);
3. what the check's "better" listings did when the pick rule was cheapest: how often the final order took one, and
   whether it was cheaper than the cart line of its aisle it replaced (replica catalogue prices);
4. per basket, how many of its goals ask for the cheapest (goal texts), against the brief's single pick rule.

Usage: python3 -I basket_cost.py CATALOGUE_JSONL_GZ TASKS_JSON_GZ EVAL_DIR [EVAL_DIR ...]
"""
import collections
import gzip
import json
import re
import sys
from pathlib import Path

HEADS = ['REQUEST:', 'REQUIREMENTS IN FORCE:', 'CART', "RECORDS OF THE CART'S LISTINGS:", 'POINTS TO SETTLE:',
         "AURA'S CODE CHECKS", 'OTHER LISTINGS SEEN']
CHEAPEST = re.compile(r'cheapest|lowest price|least expensive', re.I)


def episodes(folders):
    for folder in folders:
        if not (folder / 'plan.json').exists() or not (folder / 'episodes.jsonl').exists():
            continue
        slots = {s for s, (p, _) in json.load(open(folder / 'plan.json'))['artifacts'].items() if p == 'forks/fork_2/agent.py'}
        for line in open(folder / 'episodes.jsonl'):
            e = json.loads(line)
            path = folder / 'events' / f"{e['slot']}-{e['task']}.json"
            if e['slot'] in slots and path.exists():
                yield folder, e, json.load(open(path))


def main():
    cat = {}
    for line in gzip.open(sys.argv[1]):
        r = json.loads(line)
        d = r.get('detail') or r.get('row') or {}
        cat[r['id']] = (d.get('aisle_name'), d.get('price'))
    tasks = json.load(gzip.open(sys.argv[2]))
    folders = [Path(p) for p in sys.argv[3:]]

    agg = collections.defaultdict(lambda: collections.defaultdict(float))
    eps = collections.Counter()
    taken = collections.Counter()
    for folder, e, trace in episodes(folders):
        k = len(e['task'].split('+'))
        eps[k] += 1
        calls = next((x for x in reversed(trace) if isinstance(x, dict) and x.get('kind') == 'calls'), {}).get('model') or []
        for c in calls:
            a = agg[(k, c.get('call'), (c.get('model') or '').split('/')[-1])]
            a['n'] += 1
            for f in ('in', 'cached', 'out', 'thought', 'usd'):
                a[f] += c.get(f) if isinstance(c.get(f), (int, float)) else 0
        brief = next((x['brief'] for x in trace if isinstance(x, dict) and x.get('kind') == 'brief'), {})
        if (brief.get('pick') or 'any') != 'cheapest':
            continue
        final = {l['id'] for o in (e.get('orders') or [])[-1:] for l in o.get('lines') or []}
        for x in trace:
            if not isinstance(x, dict) or x.get('kind') != 'check' or not isinstance(x.get('got'), dict):
                continue
            taken['cheapest-pick checks'] += 1
            if x['got'].get('ok') is not False:
                continue
            taken['ok=false'] += 1
            for bid in (str(i) for i in x['got'].get('better') or []):
                if bid not in final:
                    continue
                aisle, price = cat.get(bid, (None, None))
                lines = [c for c in x.get('cart') or [] if cat.get(c, (None,))[0] == aisle]
                if not lines:
                    taken['final order took a better listing: no cart line of its aisle'] += 1
                    continue
                cheaper = price is not None and cat[lines[0]][1] is not None and price < cat[lines[0]][1]
                taken['final order took a better listing: ' + ('cheaper than the line' if cheaper else 'not cheaper (the line failed a requirement)')] += 1

    print('1. Cost by call kind (episodes by basket size: ' + ', '.join(f'{k}-item {n}' for k, n in sorted(eps.items())) + ')')
    for key in sorted(agg, key=lambda key: (key[0], -agg[key]['usd'])):
        a, k = agg[key], key[0]
        if a['usd'] / eps[k] < 0.0003:
            continue
        n = a['n']
        print(f"  {k}-item {key[1]:13} {key[2]:18} calls/ep {n / eps[k]:4.1f}  in {a['in'] / n:6.0f}  cached {a['cached'] / n:6.0f}  "
              f"out {a['out'] / n:5.0f}  thought {a['thought'] / n:5.0f}  usd/call {a['usd'] / n:.4f}  usd/ep {a['usd'] / eps[k]:.4f}")

    parts = collections.defaultdict(collections.Counter)
    prompts = collections.Counter()
    for folder in folders:
        log = folder / 'calls.jsonl.gz'
        if not log.exists() or not (folder / 'plan.json').exists():
            continue
        slots = {s for s, (p, _) in json.load(open(folder / 'plan.json'))['artifacts'].items() if p == 'forks/fork_2/agent.py'}
        for line in gzip.open(log):
            row = json.loads(line)
            q = row.get('request')
            if row['episode'].split(':')[0] not in slots or not isinstance(q, dict) or 'sonnet' not in str(q.get('model')):
                continue
            text = ''.join(m.get('content') if isinstance(m.get('content'), str) else json.dumps(m.get('content')) for m in q.get('messages') or [])
            if not text.startswith('You are the last check'):
                continue
            k = len(row['episode'].split(':', 1)[1].split('+'))
            prompts[k] += 1
            cuts = sorted((text.find('\n\n' + h), h) for h in HEADS if text.find('\n\n' + h) >= 0)
            start, label = 0, 'instructions'
            for pos, h in cuts:
                parts[k][label] += pos - start
                start, label = pos, h
            parts[k][label] += len(text) - start
    print('2. Heavy final check prompt, characters per section')
    for k in sorted(prompts):
        total = sum(parts[k].values())
        print(f'  {k}-item: {prompts[k]} prompts, mean {total / prompts[k]:.0f} chars; ' +
              '; '.join(f'{label} {v / prompts[k]:.0f} ({v / total:.0%})' for label, v in parts[k].most_common()))

    print('3. The check under a cheapest pick rule')
    for key, n in taken.items():
        print(f'  {key}: {n}')

    print('4. Goals asking for the cheapest, per basket (the brief holds one pick rule for the basket)')
    seen = set()
    for folder in folders:
        if not (folder / 'plan.json').exists():
            continue
        for _, basket in json.load(open(folder / 'plan.json'))['jobs']:
            if '+' not in basket or basket in seen:
                continue
            seen.add(basket)
            parts_ = basket.split('+')
            says = sum(1 for t in parts_ if CHEAPEST.search(tasks[t]['goal_text']))
            print(f'  {basket[:40]}...: {says} of {len(parts_)} goals')


if __name__ == '__main__':
    main()
