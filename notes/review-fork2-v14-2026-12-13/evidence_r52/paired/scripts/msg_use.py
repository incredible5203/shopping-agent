"""Runs with non-property messages or unused messages, train vs sasu_v8, with the paired other agent's outcome.
Usage: msg_use.py RAW"""
import collections, os, sys
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import runs as R  # noqa: E402
P = R.P
runs = R.load(sys.argv[1])
by_task, vocab, held, shape, budget, accepted, passable, family = R.annotate(runs)
idx = collections.defaultdict(list)
for r in runs:
    idx[(r['agent'], r['task'])].append(r)
summary = collections.Counter()
for a, b in (('train', 'sasu_v8'), ('sasu_v8', 'train')):
    print(f'\n######## {a}')
    for r in sorted((r for r in runs if r['agent'] == a), key=lambda r: (r['task'], r['validator'])):
        other = [m for m, _ in r['pairs'] if not P.asked_properties(m)]
        unused = budget[r['task']] - len(r['pairs'])
        if not other and unused <= 0:
            continue
        kind = ('non-property message' if other else '') + (' unused message' if unused > 0 else '')
        summary[(a, kind.strip(), r['passed'])] += 1
        peer = ' '.join(('P' if x['passed'] else 'F') for x in idx[(b, r['task'])])
        print(f"-- {r['task']} {family[r['task']][:6]} {shape[r['task']]} {r['validator'][:6]} passed={r['passed']} {r['category']} budget={budget[r['task']]} used={len(r['pairs'])} {kind}; {b}: {peer}")
        for (m, rep), k in zip(r['pairs'], r['classes']):
            print(f"     {'Q' if P.asked_properties(m) else 'X'}: {m[:140]}  -> [{k}]")
print()
for k, v in sorted(summary.items()):
    print(k, v)
