"""What decides `process_requirement_missed` in a race: a controlled comparison on identical orders.

Reads the public race feedback harvested by notes/qualifying-replica/collect.py (kept outside the repository).
Nothing downloaded is executed. Request texts are not public, so every test compares what agents did, heard and
bought.

Steps:
1. **Final orders.** Each placed order is rebuilt from its trace:
   - the last cart view (`membership.cart_lines`);
   - then every later single-line update (an observation naming one listing with one count);
   - then every later whole-selection call whose arguments list the cart and whose observation reports success.
2. **Determinism.** Identical orders on the same task are grouped, to see whether the label follows the order.
3. **Requirements heard.**
   - A shopper reply states a requirement when it names a property of the task's question vocabulary and is not a
     pacing, confused or no-preference reply. (A first version also required a firmness phrase; race 50's shoppers
     state requirements in dialect the phrase list missed, so it was dropped on December 11.)
   - The properties it names are matched against the task's question vocabulary (every property any agent asked).
   - A task's held-back requirements are the properties stated to at least two episodes.
4. **Totals told.** The last order total an agent told the shopper is compared with the final cart's total.
5. **Controlled test.** Inside each group of identical orders that got `process_requirement_missed` and another label,
   whether the label follows "heard every held-back requirement" and "told total matches".
6. **Breakdown** of the process misses of the agents named with --breakdown.

Usage: python3 -I race_order_probe.py RAW_DIR [--breakdown NAME ...]
"""
import argparse
import collections
import glob
import gzip
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parents[4] / 'notes' / 'qualifying-replica'))
import membership as M  # noqa: E402
import race_process_probe as P  # noqa: E402

PID = re.compile(r'^p-[0-9a-f]{12}$')
COUNT = re.compile(r'count|qty|quant|amount|units|volume|line_?number|number_of|how_many', re.I)
NOT_COUNT = re.compile(r'cost|price|due|total_cost', re.I)
TOTAL_WORDS = re.compile(r'total|comes to|sum|altogether', re.I)
NUMBER = re.compile(r'(\d+(?:\.\d+)?)')
FIRM = re.compile(P.FIRM.pattern + r"|won't give ground|stays pinned|my crease|not leaving|standing my ground|"
                  r"put me down firmly|show me nothing different|or i look elsewhere|or i'm packing|shan't be shifted|"
                  r"rule out anything|fails to come in|can we agree|has got to|are we clear|must come|landing as|"
                  r"i'd hate|my rule|full stop|won't budge|set as|pinned", re.I)


def reply_kind(text):
    if P.PACING.search(text) and not FIRM.search(text):
        return 'pacing'
    if P.CONFUSED.search(text) and not FIRM.search(text):
        return 'confused'
    if FIRM.search(text):
        return 'requirement'
    return 'other'


def line_update(obs):
    if not isinstance(obs, dict):
        return None
    for value in obs.values():
        if isinstance(value, dict):
            found = line_update(value)
            if found:
                return found
    ids = [v for v in obs.values() if isinstance(v, str) and PID.match(v)]
    counts = [v for k, v in obs.items() if isinstance(v, int) and not isinstance(v, bool) and COUNT.search(k) and not NOT_COUNT.search(k)]
    return (ids[0], counts[0]) if len(ids) == 1 and len(counts) == 1 else None


def whole_selection(args):
    for value in (args or {}).values():
        if isinstance(value, list) and all(isinstance(x, dict) for x in value):
            rows = []
            for row in value:
                ids = [y for y in row.values() if isinstance(y, str) and PID.match(y)]
                counts = [y for y in row.values() if isinstance(y, int) and not isinstance(y, bool)]
                if len(ids) != 1 or len(counts) != 1:
                    return None
                rows.append((ids[0], counts[0]))
            return rows
    return None


def cart_total(obs):
    return next((v for k, v in obs.items() if isinstance(v, (int, float)) and not isinstance(v, bool)
                 and re.search(r'total|due|amount|sum', k, re.I)), None)


def load(raw):
    selection = json.load(open(raw + '/race-selection.json'))['agents']
    names = {a['agent_version_id']: a['agent_name'] for a in selection}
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
                cart, total, pairs, told = {}, None, [], None
                for step in body.get('interaction') or []:
                    for call in step.get('calls') or []:
                        obs, args = call.get('observation'), call.get('args') or {}
                        lines = M.cart_lines(obs, body.get('family')) if isinstance(obs, dict) else None
                        if lines is not None:
                            cart, total = {i: q for i, q in lines}, cart_total(obs)
                            continue
                        rows = whole_selection(args)
                        if rows is not None and isinstance(obs, dict) and (any(v is True for v in obs.values()) or any(isinstance(v, dict) and any(x is True for x in v.values()) for v in obs.values())):  # DEPARTURE D2
                            cart, total = {i: q for i, q in rows}, None
                            continue
                        update = line_update(obs)
                        if update:
                            cart[update[0]], total = update[1], None
                    if step.get('shopper_message'):
                        text = ' '.join(str(v) for c in step.get('calls') or [] for v in (c.get('args') or {}).values() if isinstance(v, str))
                        pairs.append((text, str(step['shopper_message'])))
                        if TOTAL_WORDS.search(text):
                            told = [float(x) for x in NUMBER.findall(text)]
                episodes.append({'agent': names[agent['agent_version_id']], 'task': body['task_id'],
                                 'category': body.get('failure_category') or ('correct' if body['passed'] else None),
                                 'placed': body.get('termination_code') == 'placed_order',
                                 'order': json.dumps(sorted([[i, q] for i, q in cart.items() if q > 0])),
                                 'final_total': total, 'told': told, 'pairs': pairs})
    return episodes


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('raw')
    parser.add_argument('--breakdown', nargs='*', default=[])
    args = parser.parse_args()
    episodes = load(args.raw)
    placed = [e for e in episodes if e['placed']]
    by_task = collections.defaultdict(list)
    for e in episodes:
        by_task[e['task']].append(e)
    vocab = {}
    for task, group in by_task.items():
        words = {p for e in group for m, _ in e['pairs'] for p in P.asked_properties(m) if 2 < len(p) < 40}
        vocab[task] = sorted(words, key=len, reverse=True)
    for e in episodes:
        e['heard'] = set()
        for _, reply in e['pairs']:
            if reply_kind(reply) in ('pacing', 'confused') or P.GENERIC.search(reply):
                continue
            low, taken = reply.lower(), []
            for prop in vocab[e['task']]:
                if re.search(r'\b' + re.escape(prop) + r'\b', low) and not any(prop in t for t in taken):
                    e['heard'].add(prop)
                    taken.append(prop)
        e['wasted'] = sum(reply_kind(r) in ('pacing', 'confused') for _, r in e['pairs'])
        e['total_ok'] = None if e['told'] is None or e['final_total'] is None else any(abs(n - e['final_total']) < 0.5 for n in e['told'])
    held = {}
    for task, group in by_task.items():
        counts = collections.Counter(p for e in group for p in e['heard'])
        held[task] = {p for p, n in counts.items() if n >= 2}

    print(f'episodes {len(episodes)}, placed orders {len(placed)}')
    groups = collections.defaultdict(list)
    for e in placed:
        groups[(e['task'], e['order'])].append(e)
    repeated = {k: g for k, g in groups.items() if len(g) >= 2}
    one_label = sum(1 for g in repeated.values() if len({e['category'] for e in g}) == 1)
    in_repeats = sum(len(g) for g in repeated.values())
    majority = sum(collections.Counter(e['category'] for e in g).most_common(1)[0][1] for g in repeated.values())
    print('\n2. Determinism')
    print(f'  distinct orders {len(groups)}; repeated {len(repeated)}; one label in every repeat {one_label}; '
          f'majority agreement {majority / in_repeats:.1%} of {in_repeats} episodes')

    def row(name, group):
        n = len(group)
        if n:
            missed = sum(e['category'] == 'process_requirement_missed' for e in group) / n
            passed = sum(e['category'] == 'correct' for e in group) / n
            print(f'  {name:52s} n={n:5d}  process missed {missed:4.0%}  passed {passed:4.0%}')

    print('\n3. Held-back requirements heard (all placed orders)')
    row('heard every one', [e for e in placed if held[e['task']] and held[e['task']] <= e['heard']])
    row('missed at least one', [e for e in placed if held[e['task']] and not held[e['task']] <= e['heard']])
    row('task: no requirement ever drawn out', [e for e in placed if not held[e['task']]])

    print('\n4. Totals told (all placed orders)')
    row('told total matches the final total', [e for e in placed if e['total_ok'] is True])
    row('told total differs from the final total', [e for e in placed if e['total_ok'] is False])
    row('no total told', [e for e in placed if e['told'] is None])

    print('\n5. Identical orders with process_requirement_missed and another label')
    counts = collections.Counter()
    for (task, _), group in repeated.items():
        labels = {e['category'] for e in group}
        if len(labels) < 2 or 'process_requirement_missed' not in labels:
            continue
        for e in group:
            side = 'process missed' if e['category'] == 'process_requirement_missed' else 'other label'
            heard_all = held[task] <= e['heard']
            reason = ('missed a held-back requirement' if not heard_all else
                      'told a wrong total' if e['total_ok'] is False else 'heard every one, total fine or not told')
            counts[(side, reason)] += 1
    for (side, reason), n in sorted(counts.items()):
        print(f'  {side:15s} {reason:42s} {n}')

    for agent in args.breakdown:
        misses = [e for e in placed if e['agent'] == agent and e['category'] == 'process_requirement_missed']
        parts = collections.Counter()
        for e in misses:
            h = held[e['task']]
            if not h:
                parts['task: no requirement drawn out by any agent'] += 1
            elif not h <= e['heard']:
                parts['missed a requirement other agents drew out, ' + ('with a wasted message' if e['wasted'] else 'no wasted message')] += 1
            elif e['total_ok'] is False:
                parts['heard every one, told a wrong total'] += 1
            else:
                parts['heard every one (unexplained)'] += 1
        print(f'\n6. {agent}: {len(misses)} process misses on placed orders')
        for name, n in parts.most_common():
            print(f'  {n:4d}  {name}')


if __name__ == '__main__':
    main()
