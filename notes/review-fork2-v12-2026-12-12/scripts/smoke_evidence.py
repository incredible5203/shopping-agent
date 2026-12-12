"""Recount archived replica outcomes and exact, item-routed disclosures. No model or world is run."""

from collections import Counter
import gzip
import json
from pathlib import Path


def count_reveals(tasks, ids, routes, answers):
    assert len(routes) == len(answers)
    revealed = 0
    known = 0
    for goal in ids:
        for need in tasks[goal].get('hidden_needs', []):
            texts = set(need.get('reveals') or {})
            if need.get('reveal'):
                texts.add(need['reveal'])
            known += 1
            if any(answer in texts and goal == target for answer, target in zip(answers, routes)):
                revealed += 1
    return revealed, known


def count_recordings(directory, rows):
    plans = {}
    briefs = set()
    with (directory / 'calls.jsonl').open() as stream:
        for call in map(json.loads, stream):
            choices = call['response'].get('choices') or []
            if not choices:
                continue
            body = choices[0]['message'].get('content') or ''
            if 'ATTRIBUTE KEYS SEEN:' in json.dumps(call['request']):
                data = json.loads(body.strip().removeprefix('```json').removesuffix('```'))
                plans[call['episode']] = data['ask']
            elif '"items"' in body and '"roles"' in body:
                data = json.loads(body)
                if len(data.get('items', [])) == 4 and data.get('messages') == 3 and 'roles' in data:
                    briefs.add(call['episode'])
    matched = 0
    for row in rows:
        path = directory / 'events' / f"X0-{row['task']}.json"
        events = json.loads(path.read_text())
        recorded = next(event['ask'] for event in events if event['kind'] == 'plan')
        if row['episode'] in briefs and plans.get(row['episode']) == recorded:
            matched += 1
    print(directory.name, 'has brief and matching plan for', matched, 'of', len(rows))


def main():
    root = Path(__file__).resolve().parents[3]
    with gzip.open(root / 'notes/qualifying-replica/data/tasks.json.gz', 'rt') as stream:
        tasks = json.load(stream)
    base = root / 'forks/fork_2/eval'
    reference = []
    for run in ('run56-f2v8-basket4-subject', 'run63-f2v11-basket4-subject',
                'run65-f2v12-basket4-subject', 'run64-f2v12-subject-replica'):
        directory = base / run
        with (directory / 'episodes.jsonl').open() as stream:
            rows = sorted(map(json.loads, stream), key=lambda row: row['task'])
        if 'basket4' in run:
            count_recordings(directory, rows)
            group_keys = [row['task'] for row in rows]
            reference = reference or group_keys
            assert group_keys == reference
        total = Counter()
        for number, row in enumerate(rows, start=1):
            events = json.loads((directory / 'events' / f"X0-{row['task']}.json").read_text())
            answers = [event['a'] for event in events if event['kind'] == 'ask']
            short = sum(e['kind'] == 'list_settled' and bool(e.get('short')) for e in events)
            calls = next(e['by_call'] for e in events if e['kind'] == 'calls')
            total['hear_calls'] += calls.get('hear', [0])[0]
            total.update('gate_' + e['stage'] for e in events if e['kind'] == 'gate')
            if 'basket4' in run:
                detail = row['verdict']['details'][0]
                ids, routes = detail['tasks'], detail['routed']
                results = [part['category'] for part in detail['parts']]
                if detail['declined']:
                    results = ['declined'] * len(ids)
            else:
                ids = [row['task']]
                routes = ids * len(answers)
                results = [row['verdict']['category']]
            revealed, known = count_reveals(tasks, ids, routes, answers)
            total.update(results)
            total.update(known=known, revealed=revealed, messages=len(answers), short_lists=short,
                         complete=int(row['verdict']['correct']))
            if 'basket4' in run:
                print(run, number, f'{revealed}/{known}', ', '.join(results))
        print(run, json.dumps(total, sort_keys=True))


if __name__ == '__main__':
    main()
