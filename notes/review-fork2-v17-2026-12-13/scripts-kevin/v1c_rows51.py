"""Kevin's check of the v17 reviews: the race-51 harm and rescue rows that differ between v16 and v17.

Reads the pickles `decline_replay.py` writes in a replay work directory (the builder's scratch r51 directory; not in
the repository), with an unpickler that admits only collections.Counter.
Usage: python3 -I -B v1c_rows51.py WORK_DIR
"""
import collections
import os
import pickle
import sys


class Safe(pickle.Unpickler):
    def find_class(self, module, name):
        if (module, name) == ('collections', 'Counter'):
            return collections.Counter
        raise pickle.UnpicklingError(f'{module}.{name} not admitted')


def rows(v):
    with open(os.path.join(sys.argv[1], f'decline_replay51_{v}.pkl'), 'rb') as f:
        return {(r[0], r[1]) for r in Safe(f).load()['rows']}


a, b = rows('v16'), rows('v17')
print(f'v16 rows {len(a)}, v17 rows {len(b)}')
print('only in v17:', sorted(b - a))
print('only in v16:', sorted(a - b))
