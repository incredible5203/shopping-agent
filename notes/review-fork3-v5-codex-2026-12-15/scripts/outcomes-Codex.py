"""Independent counts on the saved one-seed cells. Run from private/oro."""
from collections import Counter
import gzip
from hashlib import sha256
import json
from pathlib import Path
import statistics

runs = Path('../../local-runs')
roots = {0: runs / 'kevin-2026-12-14/f3v0', 4: runs / 'anthony-2026-12-15/f3v4',
         5: runs / 'anthony-2026-12-15/f3v5'}
with gzip.open('notes/qualifying-replica/data/tasks.json.gz', 'rt') as f:
    tasks = json.load(f)
cells = ('A', 'B', 'C', 'D', 'K2', 'K3', 'K4', 'K5')
groups = {'singles': cells[:4], 'K2+K3': cells[4:6], 'K4+K5': cells[6:],
          'baskets': cells[4:], 'all': cells}
jobs, variants = {}, {}


def object_in(text):
    try:
        return json.loads(text[text.index('{'):text.rindex('}') + 1])
    except ValueError:
        return {}


def read(v):
    data = {}
    evidence = Counter()
    long_plans = []
    digest = sha256(Path(f'forks/fork_3/agent_v{v}.py').read_bytes()).hexdigest()
    for cell in cells:
        folder = roots[v] / f'{cell}-f3v{v}-s0'
        plan = json.loads((folder / 'plan.json').read_text())
        assert plan['artifacts']['X0'][1] == digest
        assert jobs.setdefault(cell, plan['jobs']) == plan['jobs']
        last = {}
        with (folder / 'calls.jsonl').open() as f:
            for r in map(json.loads, f):
                head = r['request']['messages'][0]['content']
                if isinstance(head, list):
                    head = ''.join(v.get('text', '') for v in head)
                text = (((r.get('response') or {}).get('choices') or [{}])[0].get('message') or {}).get('content') or ''
                evidence['model_attempts'] += 1
                evidence['gate_prompts'] += 'STEPS DUE NOW:' in head
                if cell in groups['K4+K5'] and 'You choose the questions a shopping agent' in head[:200]:
                    long_plans.append(r['elapsed'])
                    evidence['nonempty_long_plans'] += bool(object_in(text).get('ask'))
                if cell.startswith('K') and head.startswith('You are the last check before'):
                    block = head.partition('\nCART:\n')[2].partition('\n\n')[0]
                    if block.startswith('{'):
                        units = {i['id']: i['qty'] for i in json.loads(block)['lines_lines']}
                    elif block.startswith("lines by Cairn's record"):
                        units = json.loads(block[block.index('{'):])
                    else:
                        units = {}
                    last[r['episode']] = units if object_in(text).get('ok') is True else {}
        for e in map(json.loads, (folder / 'episodes.jsonl').read_text().splitlines()):
            t = e['task']
            w = json.loads((folder / 'worlds' / f'X0-{t}.json').read_text())
            assert variants.setdefault((cell, t), w['variants']) == w['variants']
            cart = {}
            for action, obs in zip(w['canonical_calls'], w['canonical_observations'], strict=True):
                if action['name'] == 'put_quantity':
                    args = action['args']
                    i, units = args['article'], args.get('count_needed', 1)
                    assert args['verb_type'] in ('plus', 'discard')
                    cart[i] = max(0, cart.get(i, 0) + (units if args['verb_type'] == 'plus' else -units))
                    evidence['writes'] += 1
                    evidence['receipt_exact'] += obs == {'id': i, 'qty': cart[i]}
            verdict = e['verdict']
            if '+' in t:
                labels = {p['task']: p['category'] for p in verdict['details'][0]['parts']}
                if not labels:
                    assert verdict['details'][0]['declined']
                    labels = dict.fromkeys(t.split('+'), 'declined')
                targets = w['basket_verdict']['routed']
            else:
                labels = {t: verdict['category']}
                targets = [t] * len(w['replies'])
            assert set(labels) == set(t.split('+'))
            summary = Counter(passed=int(verdict['correct']), unjudged=int(verdict['category'] == 'unjudged'),
                              goals=len(labels), correct=list(labels.values()).count('correct'))
            if '+' in t:
                summary['one_short'] = int(summary['correct'] + 1 == len(labels))
                if not verdict['correct'] and e['orders']:
                    lines = e['orders'][-1]['lines']
                    summary['failed_same_approved_cart'] = int(bool(lines) and len(lines) == len(last.get(e['episode'], {}))
                        and all(last[e['episode']].get(i['id']) == i['how_many'] for i in lines))
            for goal, category in labels.items():
                needs = tasks[goal]['hidden_needs']
                if not needs:
                    continue
                replies = {r for r, dest in zip(w['replies'], targets, strict=True) if dest == goal}
                disclosed = sum(bool(replies & ((set(n.get('reveals') or {}) | {n.get('reveal') or ''}) - {''}))
                                for n in needs)
                summary.update(marked=1, marked_correct=category == 'correct', requirements=len(needs),
                               heard=disclosed, routed=bool(replies), needs_not_found=category == 'needs_not_found')
            assert (cell, t) not in data
            data[cell, t] = summary
    assert len(data) == 153 and len(long_plans) == 11
    print('v' + str(v), dict(evidence), 'K4/K5 plan seconds mean', round(statistics.mean(long_plans), 3))
    for group, selected in groups.items():
        total = Counter()
        for (c, _), counts in data.items():
            if c in selected:
                total.update(counts)
        print(group, dict(total))
    return data


all_data = {v: read(v) for v in roots}
new = all_data[5]
for v in (0, 4):
    old = all_data[v]
    assert old.keys() == new.keys()
    for group, selected in groups.items():
        pairs = [(old[k], new[k]) for k in old if k[0] in selected]
        gains = sum(b['passed'] > a['passed'] for a, b in pairs)
        losses = sum(b['passed'] < a['passed'] for a, b in pairs)
        print('v5 vs v' + str(v), group, 'gains', gains, 'losses', losses)
        if group == 'singles':
            judged = [(a, b) for a, b in pairs if not a['unjudged'] and not b['unjudged']]
            print('both judged', len(judged), 'passed before/after', sum(a['passed'] for a, _ in judged),
                  sum(b['passed'] for _, b in judged))
