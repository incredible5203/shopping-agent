"""Count, per replica run, the held-back properties the shopper revealed during the interview.

A held-back property is a task's hidden need in the qualifying replica data. It counts as revealed when one of the
run's recorded answers (the agent's `ask` trace events) is one of the record's reveal wordings for it, or names the
property together with a firm-requirement word. This reads the interview alone, apart from what was bought, which is
what I1's replica is built to judge (plan gate 4, "the held-back reveal rate").

Usage: python3 -I checks/held_back_reveals.py RUN_DIR [RUN_DIR ...]   (run directories under forks/fork_2/eval)
"""
import gzip
import json
import os
import sys

DATA = os.path.join(os.path.dirname(__file__), '..', '..', '..', 'notes', 'qualifying-replica', 'data', 'tasks.json.gz')
FIRM = ('only', 'firm', 'fixed', 'locked', 'ruled out', 'settled', 'nothing else', 'stick')


def reveal_texts(task):
    out = {}
    for need in task.get('hidden_needs') or []:
        texts = set(need.get('reveals') or {}) | {need.get('reveal') or ''}
        out[need['field']] = {t for t in texts if t}
    return out


def main():
    tasks = json.load(gzip.open(DATA))
    for run in sys.argv[1:]:
        got = held = 0
        marks = []
        for tid, task in sorted(tasks.items()):
            needs = reveal_texts(task)
            path = os.path.join(run, 'events', f'X0-{tid}.json')
            if not needs or not os.path.exists(path):
                continue
            answers = [e.get('a') or '' for e in json.load(open(path)) if e.get('kind') == 'ask']
            for field, texts in needs.items():
                hit = any(a in texts or (field in a.lower() and any(w in a for w in FIRM)) for a in answers)
                held += 1
                got += hit
                marks.append(f"{tid}:{field}={'Y' if hit else '-'}")
        print(f'{os.path.basename(run.rstrip("/")):34s} revealed {got}/{held}  ' + ' '.join(marks))


if __name__ == '__main__':
    main()
