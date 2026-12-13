"""Endings without a purchase, and right listings given up, in a race (agent_v2 plan, D, the ending stage).

Reads the public race feedback harvested by notes/qualifying-replica/collect.py (kept outside the repository). Nothing
downloaded is executed.

**Accepted listings.** A task's accepted listings are the ones in the final cart of any order in the field that passed.
That is a lower bound: a listing no agent ordered can still be right.

**Declines.** Every ending without a purchase is counted by agent:
- whether it passed;
- whether some agent in the field passed the task with an order (a "solvable" task);
- on a solvable task, whether the agent had seen, opened and carted an accepted listing before it ended.

**Silent drops.** A cart change that removes an accepted listing, with no world note (a stock, price or budget event)
between the two carts, and the listing not back in the final cart. Counted by agent and by how the episode ended.

Usage: python3 -I decline_probe.py RAW_DIR [--agents NAME ...]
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
import event_probe as E  # noqa: E402

READS = re.compile(r'cart|stash|bag|basket|trolley|selection', re.I)


def load(raw):
    selection = json.load(open(raw + '/race-selection.json'))['agents']
    episodes = []
    for agent in selection:
        doc = json.load(gzip.open(f"{raw}/race/{agent['race_id']}/{agent['agent_version_id']}/problems.json.gz"))
        for group in (doc.get('body') or {}).get('generated_results') or []:
            for item in (group.get('items') or {}).get('items') or []:
                eid = item.get('episode_result_id')
                paths = glob.glob(f"{raw}/feedback/{eid[:2]}/{eid}.json.gz") if eid else []
                if not paths:
                    continue
                body = json.load(gzip.open(paths[0]))['body']
                calls = [(s['step_index'], c, bool(s.get('shopper_message'))) for s in body.get('interaction') or [] for c in s.get('calls') or []]
                episodes.append((agent['agent_name'], body, calls))
    return episodes


def carts(calls):
    """The held cart after each call that changed it: [(step, frozenset of listing ids)]."""
    states = []
    for k in range(len(calls)):
        held = frozenset(i for i, q in E.cart_until(calls[:k + 1]).items() if q > 0)
        if not states or states[-1][1] != held:
            states.append((calls[k][0], held))
    return states


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('raw')
    ap.add_argument('--agents', nargs='*', default=[])
    args = ap.parse_args()
    episodes = load(args.raw)
    accepted = collections.defaultdict(set)
    passed_any = set()
    for _, body, calls in episodes:
        if body['passed']:
            passed_any.add(body['task_id'])
        if body['passed'] and body['termination_code'] == 'placed_order':
            accepted[body['task_id']] |= {i for i, q in E.cart_until(calls).items() if q > 0}
    declines = [(n, b) for n, b, _ in episodes if b['termination_code'] == 'declined']
    right = sum(b['passed'] for _, b in declines)
    print(f'episodes {len(episodes)}, declines {len(declines)}, of which passed {right}; '
          f'tasks {len({b["task_id"] for _, b, _ in episodes})}, with a passing order {len(accepted)}, passed by anyone {len(passed_any)}')
    for agent in args.agents:
        mine = [(b, c) for n, b, c in episodes if n == agent]
        print(f'\n== {agent}: {len(mine)} episodes')
        tally = collections.Counter()
        for b, calls in mine:
            if b['termination_code'] != 'declined':
                continue
            task = b['task_id']
            where = ('passed' if b['passed'] else 'lost') + ', ' + ('task with a passing order' if accepted[task] else
                                                                     'task passed only by declining' if task in passed_any else 'task nobody passed')
            tally[where] += 1
        for k, v in tally.most_common():
            print(f'  declines: {v:3d}  {k}')
        print('  declines lost on a task with a passing order:')
        for b, calls in mine:
            acc = accepted[b['task_id']]
            if b['termination_code'] != 'declined' or b['passed'] or not acc:
                continue
            seen = {p for _, c, _ in calls for p in acc if p in json.dumps(c.get('observation'))}
            opened = {p for _, c, _ in calls for p in acc if p in json.dumps(c.get('args') or {}) and not READS.search(c.get('tool_name') or '')}
            carted = {p for _, h in carts(calls) for p in h & acc}
            print(f"    {b['task_id']} steps {b['step_count']:3d}  accepted {len(acc)}  seen {len(seen)}  opened {len(opened)}  carted {len(carted)}")
        drops = collections.Counter()
        for b, calls in mine:
            acc = accepted[b['task_id']]
            if not acc:
                continue
            states = carts(calls)
            notes = [i for i, c, _ in calls if E.notes_of(c.get('observation'))]
            final = states[-1][1] if states else frozenset()
            dropped = set()
            for (s1, h1), (s2, h2) in zip(states, states[1:]):
                dropped |= {p for p in (h1 - h2) & acc if not any(s1 <= n <= s2 for n in notes)}
            if dropped - final:
                drops[b['termination_code'] + (', passed' if b['passed'] else ', ' + str(b['failure_category']))] += 1
        print(f'  episodes on tasks with a passing order: {sum(1 for b, _ in mine if accepted[b["task_id"]])}; '
              f'with a silent drop of an accepted listing: {sum(drops.values())}  ' + ', '.join(f'{k} {v}' for k, v in drops.most_common()))


if __name__ == '__main__':
    main()
