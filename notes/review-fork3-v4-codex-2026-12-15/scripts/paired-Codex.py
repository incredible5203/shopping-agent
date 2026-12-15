"""Recount paired outcomes from saved v3 and v4 J3/J4 folders, without model calls."""
from collections import Counter, defaultdict
from pathlib import Path
import gzip
import json
import re
import sys

with gzip.open('notes/qualifying-replica/data/tasks.json.gz', 'rt') as f:
    tasks = json.load(f)
cells = ('A', 'B', 'C', 'D', 'K2', 'K3', 'K4', 'K5')


def observed(folder, arm):
    records = {}
    for cell in cells:
        d = folder / f'{cell}-f3v{arm}-s0'
        checks = defaultdict(list)
        with (d / 'calls.jsonl').open() as f:
            for row in map(json.loads, f):
                head = row['request']['messages'][0]['content']
                if isinstance(head, list):
                    head = ''.join(v.get('text', '') for v in head)
                if not head.startswith('You are the last check before'):
                    continue
                try:
                    msg = row['response']['choices'][0]['message']['content'] or ''
                    decision = json.loads(msg[msg.index('{'):msg.rindex('}') + 1])
                except (ValueError, KeyError, TypeError):
                    continue
                if isinstance(decision, dict):
                    cart = head.partition('\nCART:\n')[2].partition('\n\n')[0]
                    if not cart:
                        units = {}
                    elif cart.startswith('{'):
                        units = {item['id']: item['qty'] for item in json.loads(cart)['lines_lines']}
                    else:
                        assert cart.startswith("lines by Cairn's record")
                        units = json.loads(cart[cart.index('{'):])
                    checks[row['episode']].append((decision.get('ok'), units))
        with (d / 'episodes.jsonl').open() as f:
            for row in map(json.loads, f):
                task, verdict = row['task'], row['verdict']
                key = cell, task
                assert key not in records
                world = json.loads((d / 'worlds' / f'X0-{task}.json').read_text())
                if '+' in task:
                    detail = verdict['details'][0]
                    labels = {p['task']: p['category'] for p in detail['parts']}
                    if not labels:
                        assert detail['declined']
                        labels = dict.fromkeys(task.split('+'), 'declined')
                else:
                    labels = {task: verdict['category']}
                assert set(labels) == set(task.split('+'))
                text = ' '.join(map(str, world['replies'])).lower()
                hidden = [n for n in tasks[task]['hidden_needs']] if '+' not in task else []
                hits = sum(any(re.search(r'\b' + re.escape(s.lower()) + r'\b', text)
                               for s in {need['value'], *need['value_variants']} if s) for need in hidden)
                reviews = checks[row['episode']]
                approved = matched = False
                if reviews and reviews[-1][0] is True and row['orders']:
                    approved = True
                    lines = row['orders'][-1]['lines']
                    matched = bool(lines) and len(lines) == len(reviews[-1][1]) and all(
                        reviews[-1][1].get(item['id']) == item['how_many'] for item in lines)
                records[key] = (bool(verdict['correct']), labels, (approved, matched), hits)
    assert len(records) == 153
    return records


old, new = (observed(Path(p), v) for v, p in enumerate(sys.argv[1:3], 3))
assert old.keys() == new.keys()
groups = {'singles': cells[:4], 'K2+K3': cells[4:6], 'K4+K5': cells[6:], 'baskets': cells[4:], 'all': cells}
for group in [*cells, *groups]:
    selected = groups.get(group, (group,))
    pairs = [(old[k], new[k]) for k in sorted(old) if k[0] in selected]
    summary = Counter()
    hidden, visible, outcomes = Counter(), Counter(), Counter()
    for (a, before, _, hits3), (b, after, judges, hits4) in pairs:
        summary.update(v3=a, v4=b, wins=b and not a, losses=a and not b,
                       v3goals=list(before.values()).count('correct'), v4goals=list(after.values()).count('correct'),
                       slots=len(after))
        if len(after) == 1 and group != 'all':
            summary.update(heard3=hits3, heard4=hits4)
        if len(after) > 1:
            summary['short_one'] += int(not b and list(after.values()).count('correct') == len(after)-1)
            summary['last_ok'] += int(judges[0])
            summary['last_ok_same_cart'] += int(judges[1])
            summary['last_ok_same_cart_incomplete'] += int(not b and judges[1])
        for t, label in after.items():
            (hidden if tasks[t]['hidden_needs'] else visible)[label] += 1
            if label != before[t]:
                outcomes[before[t] + ' to ' + label] += 1
    print(group, len(pairs), dict(summary))
    if group in ('singles', 'K2+K3', 'K4+K5', 'baskets'):
        print('  hidden', dict(hidden), 'other', dict(visible))
        print('  transitions', dict(sorted(outcomes.items())))
print('Per task v4. One letter per cell A B C D K2 K3 K4 K5. A dash means absent.')
print('C correct, N needs_not_found, R request_not_met, U unjudged, D declined, B not_the_best_option')
by_task = defaultdict(dict)
for (cell, basket), (ok, labels, checks, hits) in new.items():
    for t, label in labels.items():
        by_task[t][cell] = label
    if len(labels) == 1 and not ok and checks[1]:
        print('  single with final OK and no pass', cell, basket, labels[basket])
for t, seq in sorted(by_task.items()):
    code = ''.join({'correct': 'C', 'needs_not_found': 'N', 'request_not_met': 'R', 'unjudged': 'U',
                    'declined': 'D', 'not_the_best_option': 'B', None: '-'}.get(seq.get(c), '?') for c in cells)
    print(t, code + (' hidden' if tasks[t]['hidden_needs'] else ''))
