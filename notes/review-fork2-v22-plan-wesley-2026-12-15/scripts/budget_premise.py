"""Decision 7.3's premise on recorded replica episodes: how often an order the replica judged correct cost more than the
budget the agent itself had read.

For the review of the v22 plan draft. Decision 7.3 proposes "never order over a known cap", on every route through one
purchase check (P); a known cap includes "the request's budget" as the agent reads it. v20's plan rejected declining
on that reading because "the budget reading can be wrong on baskets" (the v18 review's F2). So the premise to test is
that the agent's own budget reading is never below a correct order's total.

Every run folder under the roots given is read (episodes.jsonl, events/<slot>-<task>.json; read only). An episode is
counted when its trace holds the brief entry (fork_2's trace format) with a numeric total budget, and it placed an
order. For each: the order's charged total (the replica's own record), the budget the brief read, its unit and scope,
the number of items, and the replica's verdict. Printed: per kind of episode (one item, basket), orders; orders above
the read budget; of those, how many the replica judged correct; and examples with their units, by the agent line that
ran them (read from each run folder's plan.json). For the scope "each" the total is not comparable with the budget (see
the printed note).

usage: python3 -I -B budget_premise.py ROOT [ROOT ...]
"""
import collections
import glob
import json
import os
import sys
from multiprocessing import Pool

sys.dont_write_bytecode = True


def line_of(path):
    """The agent line a run's artifact belongs to, read from its path in plan.json."""
    p = str(path)
    if '/control/' in p or '/arms/control_' in p:
        return 'the source (sasu_v8 and its control arms)'
    if p.startswith('forks/fork_3/'):
        return 'fork_3'
    if 'xing' in p.lower():
        return 'XING'
    if p.startswith('forks/fork_2/') or '/arms/' in p:
        return 'fork_2 (its versions and trial arms)'
    return 'other'


def folder(run):
    out = []
    try:
        arts = json.load(open(os.path.join(run, 'plan.json'))).get('artifacts') or {}
    except (OSError, ValueError):
        arts = {}
    path = os.path.join(run, 'episodes.jsonl')
    try:
        lines = open(path).read().splitlines()
    except OSError:
        return out
    for line in lines:
        try:
            r = json.loads(line)
        except ValueError:
            continue
        orders = r.get('orders') or []
        if not orders:
            continue
        ev_path = os.path.join(run, 'events', f"{r.get('slot')}-{r.get('task')}.json")
        if not os.path.exists(ev_path):
            continue
        try:
            trace = json.load(open(ev_path))
        except ValueError:
            continue
        brief = next((e.get('brief') for e in trace if isinstance(e, dict) and e.get('kind') == 'brief' and isinstance(e.get('brief'), dict)), None)
        if not brief:
            continue
        budget = brief.get('budget')
        if not isinstance(budget, (int, float)) or isinstance(budget, bool) or budget <= 0:
            continue
        charged = orders[-1].get('charged')
        if not isinstance(charged, (int, float)):
            continue
        verdict = r.get('verdict') or {}
        art = arts.get(r.get('slot'))
        agent = line_of(art[0] if isinstance(art, list) and art else art)
        out.append(dict(run=os.path.basename(run), agent=agent, task=r.get('task'), items=len(brief.get('items') or []), budget=float(budget),
                        unit=str(brief.get('budget_unit')), scope=str(brief.get('budget_scope')), charged=float(charged),
                        correct=bool(verdict.get('correct')), category=str(verdict.get('category'))))
    return out


def main():
    runs = sorted({os.path.dirname(p) for root in sys.argv[1:] for p in glob.glob(os.path.join(root, '**', 'episodes.jsonl'), recursive=True)})
    with Pool(12) as pool:
        rows = [x for part in pool.imap_unordered(folder, runs, chunksize=8) for x in part]
    print(f'run folders read {len(runs)}; episodes with a brief budget and an order {len(rows)}')
    c = collections.Counter()
    examples = collections.defaultdict(list)
    for x in rows:
        kind = 'one item' if x['items'] <= 1 else 'basket'
        scope = x['scope'] if x['scope'] in ('total', 'each') else 'other'
        key = (x['agent'], kind, scope)
        c[key + ('orders',)] += 1
        c[key + ('correct orders',)] += x['correct']
        if x['charged'] > x['budget'] + 1e-6:
            c[key + ('over the read budget',)] += 1
            c[key + ('over the read budget, judged correct',)] += x['correct']
            if x['correct'] and len(examples[key]) < 6:
                examples[key].append(x)
    print('(budget scope "each": the order total is compared with a per-item budget, so the "above" counts of those rows'
          ' are not violations; per-line prices are not in the episode record. R1 found no race request with "each".)')
    for key in sorted({k[:3] for k in c}):
        print(f'{key[0]}; {key[1]}, budget scope {key[2]}: orders {c[key + ("orders",)]}; judged correct {c[key + ("correct orders",)]}; '
              f'above the budget the agent read {c[key + ("over the read budget",)]}; of those judged correct '
              f'{c[key + ("over the read budget, judged correct",)]}')
        for x in examples[key]:
            print(f'      e.g. {x["run"]} {x["task"][:40]}: read budget {x["budget"]:g} {x["unit"]}, charged {x["charged"]:g}, items {x["items"]}')
    units = collections.Counter(x['unit'] for x in rows)
    print('budget units as read:', dict(units.most_common(8)))


if __name__ == '__main__':
    main()
