import sys; sys.path.insert(0, "/tmp/claude-1001/s/316611170844/scratchpad/cw/beh")
"""Replies the dialect-free reader classes as generic although their text is rare (< SPREAD tasks) and names a task property.
Usage: python3 -I -B misclass.py RUNS.pkl"""
import collections, random
from common import *
for path in sys.argv[1:]:
    runs, by_task, vocab, spread, held, shape, accepted = prepare(path)
    c = collections.Counter(); ex = collections.defaultdict(set)
    for r in runs:
        for (m, rep), k in zip(r['pairs'], r['classes']):
            if k in ('no preference', 'pacing', 'confused') and spread.get(S.key(rep), 0) < S.SPREAD and S.named(rep, vocab[r['task']]):
                c[(r['agent'] if r['agent'] in AG else 'other', k)] += 1
                ex[k].add(rep[:140])
    print('==', path, dict(c))
    for k, v in ex.items():
        print('  ', k, len(v))
        for x in sorted(v)[:12]:
            print('      ', x)
