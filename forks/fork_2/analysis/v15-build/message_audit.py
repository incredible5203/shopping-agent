"""v15 gate (plan section 1, offline 4): a message audit of the recorded smoke runs.

For each episode of run64-run71, from its trace:
- the reserve v14 computes (choose + max(order, end)) and the reserve v15 computes (order only), from the brief's steps;
- the shopper messages the choose gate sent (`gate` events at the choose stage with a message call, and `code_gate`
  events at the choose stage);
- the interview questions asked (`ask` events) and the episode's verdict.

Usage: python3 -I message_audit.py   (from the repository root)
"""
import collections
import glob
import json

ROOT = 'forks/fork_2/eval'
RUNS = ['run64-f2v12-subject-replica', 'run65-f2v12-basket4-subject', 'run66-f2v13-subject-replica', 'run67-f2v13-basket4-subject',
        'run68-f2v14-subject-replica', 'run69-f2v14-basket4-subject', 'run70-f2v14-subject-replica-rerun', 'run71-f2v14-basket4-rerun']


def main():
    total = collections.Counter()
    rows = []
    for run in RUNS:
        verdicts = {}
        for line in open(f'{ROOT}/{run}/episodes.jsonl'):
            ep = json.loads(line)
            v = ep.get('verdict') or {}
            verdicts[ep['task']] = v.get('category') if isinstance(v, dict) else v
        for f in sorted(glob.glob(f'{ROOT}/{run}/events/*.json')):
            tr = json.load(open(f))
            tr = tr if isinstance(tr, list) else tr.get('trace') or []
            brief = next((e['brief'] for e in tr if e.get('kind') == 'brief'), {})
            steps = brief.get('process') or []
            most = {s: max([int(p.get('messages') or 0) for p in steps if p.get('when') == s] or [0]) for s in ('choose', 'order', 'end')}
            r14 = most['choose'] + max(most['order'], most['end'])
            r15 = most['order']
            gate_msgs = sum(1 for e in tr if e.get('kind') == 'gate' and e.get('stage') == 'choose' and isinstance(e.get('call'), dict)
                            and 'note' in json.dumps(e['call']).lower() or (e.get('kind') == 'code_gate' and e.get('stage') == 'choose'))
            asks = sum(1 for e in tr if e.get('kind') == 'ask')
            task = f.split('/')[-1][3:-5]
            total[(run[:5], 'episodes')] += 1
            if r14 != r15:
                total[(run[:5], 'reserve differs (v14 > v15)')] += 1
            if gate_msgs:
                total[(run[:5], 'episodes with a choose-gate message')] += 1
                total[(run[:5], 'choose-gate messages')] += gate_msgs
            if r14 != r15 or gate_msgs:
                rows.append((run[:5], task[:50], f'reserve {r14}->{r15}', f'gate msgs {gate_msgs}', f'asks {asks}', verdicts.get(task, '?')))
    for k, v in sorted(total.items()):
        print(f'{k[0]} {k[1]:40s} {v}')
    print()
    for r in rows:
        print('  ', ' | '.join(map(str, r)))


if __name__ == '__main__':
    main()
