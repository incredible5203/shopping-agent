"""V1c's race-51 evidence in full: the harm and rescue rows of the builder's decline replay (decline_replay.py writes
every row to decline_replay51_{ver}.pkl; its printout stops at 40). Rows only in v16 or only in v17.
The pickles are read with an unpickler that admits only collections.Counter, so no other code can run.
Run: python3 -I -B v1c_rows_race51.py <dir holding decline_replay51_v16.pkl and decline_replay51_v17.pkl>"""
import collections, os, pickle, sys


class Safe(pickle.Unpickler):
    def find_class(self, module, name):
        if (module, name) == ('collections', 'Counter'):
            return collections.Counter
        raise pickle.UnpicklingError(f'refused {module}.{name}')


def rows(path):
    d = Safe(open(path, 'rb')).load()
    return {(lab, tuple(info), (res[0], tuple(res[1])) if isinstance(res, tuple) else res) for lab, info, res in d['rows']}, d['counts']


a, ca = rows(os.path.join(sys.argv[1], 'decline_replay51_v16.pkl'))
b, cb = rows(os.path.join(sys.argv[1], 'decline_replay51_v17.pkl'))
print('v16 at the steps the runs had:', dict(ca[0]), '| v17:', dict(cb[0]))
for tag, s in (('only in v16', a - b), ('only in v17', b - a)):
    print(tag, len(s))
    for r in sorted(s):
        print('   ', r)
