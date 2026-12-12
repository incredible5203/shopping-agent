"""Audit recorded checks and routed disclosures, then compare the earlier contract witnesses."""
from collections import Counter
import contextlib
import gzip
import io
import json
from pathlib import Path
import runpy
import sys
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[3]
OLD = ROOT / 'notes/review-fork2-v12-2026-12-12/scripts'
reveals = runpy.run_path(str(OLD / 'smoke_evidence.py'))['count_reveals']


def review(k, tasks):
    directory = next((ROOT / 'forks/fork_2/eval').glob(f'run{k}-*'))
    rows = sorted(map(json.loads, (directory / 'episodes.jsonl').read_text().splitlines()),
                  key=lambda r: r['task'])
    total = Counter()
    for number, row in enumerate(rows, 1):
        events = json.loads((directory / 'events' / f"X0-{row['task']}.json").read_text())
        answers = [e['a'] for e in events if e['kind'] == 'ask']
        if k % 2:
            detail = row['verdict']['details'][0]
            ids, routes = detail['tasks'], detail['routed']
            labels = [p['category'] for p in detail['parts']] or ['declined'] * len(ids)
        else:
            ids = [row['task']]
            routes = ids * len(answers)
            labels = [row['verdict']['category']]
        heard, known = reveals(tasks, ids, routes, answers)
        total.update(labels)
        total.update(heard=heard, known=known, questions=len(answers), complete=int(row['verdict']['correct']))
        order = {item['id'] for item in row['orders'][-1]['lines']} if row['orders'] else set()
        checks = [((e.get('got') or {}).get('ok'), set(e.get('cart', [])) == order)
                  for e in events if e['kind'] == 'check']
        if known or not row['verdict']['correct'] or any(ok is False for ok, _ in checks):
            print(k, number, labels, (heard, known), 'check and final IDs', checks,
                  'overrules', sum(e['kind'] == 'check_overruled' for e in events))
    print(k, dict(total))


def labelled_endings():
    # Keep the six ordinary cases. Only three of them have a pass criterion.
    case = ROOT / 'forks/fork_2/checks/no_wrong_decline.py'
    for version in (12, 13):
        argv = [str(case), str(ROOT / f'forks/fork_2/agent_v{version}.py')]
        with patch.object(sys, 'argv', argv):
            run = runpy.run_path(str(case))['main']
            run.__globals__['settled_cases'] = lambda *args: []
            stream = io.StringIO()
            with contextlib.redirect_stdout(stream):
                run()
        lines = stream.getvalue().splitlines()
        print('ordinary cases on v' + str(version), [line.split()[0] for line in lines[:-1]], lines[-1])


def inherited():
    run = runpy.run_path(str(OLD / 'inherited_checks.py'))['run']
    records = []
    for version in (12, 13):
        stream = io.StringIO()
        with contextlib.redirect_stdout(stream):
            run(version)
        records.append([json.loads(s) for s in stream.getvalue().splitlines()[1:]])
    assert len(records[0]) == len(records[1]) == 26
    for before, after in zip(*records):
        print('same' if before == after else ('changed from ' + str(before)), after)


if __name__ == '__main__':
    with gzip.open(ROOT / 'notes/qualifying-replica/data/tasks.json.gz', 'rt') as source:
        tasks = json.load(source)
    for k in range(64, 68):
        review(k, tasks)
    labelled_endings()
    inherited()
