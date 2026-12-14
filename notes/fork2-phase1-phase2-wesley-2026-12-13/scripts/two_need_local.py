"""The replica's task with two held-back needs: what each arm heard, and what the replica's verdict asks for.

The replica holds one task with two held-back needs (t-0040fbe66b: maximum download speed, network). Reads run
folders CELL-ARM-sSEED (cells A to D) under roots given as ROOT:ARM, whole episodes only.

  1. Per arm on that task: episodes that heard both needs, one, none; passed; episodes in which a reply restated a
     need already heard; and for the episodes that heard one, what became of the other: never named, named only
     behind the answered one in the same question, named behind a name that drew the heard need again, or named and
     met by another reply.
  2. All arms together: episodes passed by how many needs were heard, on the tasks with one need and on the task
     with two. In the races a run on a task with two or more held-back properties passes only when all are heard
     (reask_heard.py, part 4); the replica's verdict goes by the order alone.

usage: python3 -I -B two_need_local.py ROOT:ARM [ROOT:ARM ...]
"""
import collections
import glob
import json
import os
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, '/work/_tensor/oro/private/oro/tests')
import r20_replica_world as RW  # noqa: E402

STORE = RW.Store.get()
TWO = [t for t, task in STORE.tasks.items() if len(task.get('hidden_needs') or []) >= 2]
names = RW.SubjectShopper._names
reveals = RW.SubjectShopper._is_reveal
pooled = collections.defaultdict(collections.Counter)
seen = set()
print(f"tasks with two or more held-back needs in the replica: {TWO} of {len(STORE.tasks)} tasks; " + '; '.join(f"{t}: " + ', '.join(n['field'] for n in STORE.tasks[t]['hidden_needs']) for t in TWO))
print('\n1. per arm, the task with two needs')
print('   arm           episodes   heard both   one   none   passed (having heard both)   a reply restated a heard need   | of those that heard one, the other need was')
for spec in sys.argv[1:]:
    root, arm = spec.rsplit(':', 1)
    c, fates = collections.Counter(), collections.Counter()
    for run in sorted(glob.glob(f'{root.rstrip("/")}/[A-D]-{arm}-s[0-9]')):
        if not os.path.exists(run + '/episodes.jsonl'):
            continue
        refused = {json.loads(l).get('episode') for l in open(run + '/calls.jsonl') if json.loads(l).get('status') in (402, 403)}
        fresh_run = os.path.realpath(run) not in seen
        seen.add(os.path.realpath(run))
        for line in open(run + '/episodes.jsonl'):
            ep = json.loads(line)
            needs = STORE.tasks[ep['task']].get('hidden_needs') or []
            if not needs or ep['episode'] in refused or not (ep.get('cost_usd') or 0):
                continue
            w = json.load(open(f"{run}/worlds/{ep['slot']}-{ep['task']}.json"))
            ok = bool(ep['verdict'].get('correct'))
            heard, seq, repeat = [], [], 0
            for q, a in zip(w.get('messages') or [], w.get('replies') or []):
                marks = [(p, next((n['field'] for n in needs if names(p, n) != 'none'), None)) for p in RW.listed_properties(q)]
                said = [n['field'] for n in needs if reveals(a, n)]
                again = bool(said) and all(s in heard for s in said)
                repeat += again
                seq.append((marks, said, again))
                heard += [s for s in said if s not in heard]
            if fresh_run:
                key = ('two needs' if len(needs) >= 2 else 'one need', 'heard all' if len(heard) == len(needs) else ('heard some' if heard else 'heard none'))
                pooled[key]['episodes'] += 1
                pooled[key]['passed'] += ok
                pooled[key]['category: ' + str(ep['verdict'].get('category'))] += 1
            if len(needs) < 2:
                continue
            c['episodes'] += 1
            c[('none', 'one', 'both')[min(len(heard), 2)]] += 1
            c['passed'] += ok
            c['passed with both'] += ok and len(heard) == len(needs)
            c['repeat'] += repeat > 0
            if len(heard) == 1:
                other = next(n['field'] for n in needs if n['field'] != heard[0])
                named = [(i, k) for i, (marks, said, again) in enumerate(seq) for k, (p, field) in enumerate(marks) if field == other]
                if not named:
                    fates['never named'] += 1
                else:
                    i, k = named[-1]
                    marks, said, again = seq[i]
                    if said and not again and any(field == said[0] for p, field in marks[:k]):
                        fates['named behind the answered one, not again'] += 1
                    elif again and any(field == heard[0] for p, field in marks[:k]):
                        fates['named behind a name that drew the heard need again'] += 1
                    else:
                        fates['named, and met by another reply'] += 1
    if c['episodes']:
        print(f"   {spec.split('/')[-1]:12s} {c['episodes']:6d}     {c['both']:6d}    {c['one']:4d}   {c['none']:4d}    {c['passed']:4d} ({c['passed with both']:2d})                    {c['repeat']:4d}                         | "
              + ', '.join(f'{k} {v}' for k, v in fates.most_common()))
print('\n2. every run read, once each: episodes passed by needs heard')
for key in (('one need', 'heard all'), ('one need', 'heard none'), ('two needs', 'heard all'), ('two needs', 'heard some'), ('two needs', 'heard none')):
    c = pooled[key]
    if c['episodes']:
        cats = ', '.join(f"{k.split(': ')[1]} {v}" for k, v in c.most_common() if k.startswith('category') and 'correct' not in k and 'None' not in k)
        print(f"   {key[0]:10s} {key[1]:11s} episodes {c['episodes']:5d}   passed {c['passed']:5d} ({c['passed'] / c['episodes']:4.0%})   failed as: {cats}")
