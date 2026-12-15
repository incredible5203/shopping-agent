"""Recount the held-back points heard in basket worlds: the replica's `hearing()` (ask_rule) counts a point heard only
when the reply's kind is `hidden_need`, but SubjectShopper labels any reply drawn from the recorded replies
`recorded`, reveals included. This counts a point heard when a routed reply is one of the point's recorded reveal
texts (`reveal` or a key of `reveals`), and compares with the reported field. Reads saved worlds only.

usage: python3 -I -B replica-i3-heard-recount-anthony.py RUN_GLOB
"""
import collections
import glob
import json
import sys

sys.path.insert(0, '/work/_tensor/oro/private/oro/tests')
import r20_replica_world as RW  # noqa: E402

store = RW.Store.get()
rows = collections.Counter()
for path in sorted(glob.glob(sys.argv[1])):
    d = json.load(open(path))
    bv = d.get('basket_verdict') or {}
    routed = d.get('routed') or []
    kinds = {r['message_index']: r['kind'] for r in d.get('shopper_log') or []}
    for p in bv.get('parts') or []:
        if not p.get('points'):
            continue
        needs = store.tasks[p['task']].get('hidden_needs') or []
        replies = [(i, d['replies'][i]) for i, t in enumerate(routed) if t == p['task'] and i < len(d.get('replies') or [])]
        strict = sum(any(r in (set(n.get('reveals') or {}) | {n.get('reveal')}) for _, r in replies) for n in needs)
        rows['goals with points'] += 1
        rows['points'] += p['points']
        rows['asked (reported)'] += p.get('asked', 0)
        rows['heard (reported, kind hidden_need)'] += p.get('heard', 0)
        rows['heard (a routed reply is a reveal text)'] += strict
        rows['of them labelled recorded'] += sum(any(r in (set(n.get('reveals') or {}) | {n.get('reveal')}) and kinds.get(i) == 'recorded'
                                                     for i, r in replies) for n in needs)
for k, v in rows.items():
    print(f'{k}: {v}')
