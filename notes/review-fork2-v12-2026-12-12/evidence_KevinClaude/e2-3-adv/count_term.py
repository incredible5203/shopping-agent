import sys; sys.dont_write_bytecode = True
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/e2-3-adv')
import ld, collections, pickle
from multiprocessing import Pool
R = int(sys.argv[1])
def slim(e):
    b = ld.body(R, e['eid'])
    if not b: return dict(e, b=None)
    inter = b.get('interaction') or []
    return dict(e, b=dict(task_id=b.get('task_id'), passed=b.get('passed'), term=b.get('termination_code'), steps=b.get('step_count'),
                          fail=b.get('failure_category'), n_inter=len(inter),
                          idx0=(inter[0].get('step_index') if inter else None), idxN=(inter[-1].get('step_index') if inter else None)))
if __name__ == '__main__':
    ix = ld.index(R)
    with Pool(12) as p: rows = p.map(slim, ix, chunksize=20)
    pickle.dump(rows, open(f'slim{R}.pkl', 'wb'))
    c = collections.Counter((r['b']['passed'] if r['b'] else None, r['b']['term'] if r['b'] else None) for r in rows)
    for k, v in sorted(c.items(), key=str): print(R, k, v)
    print('step_index first values', collections.Counter(r['b']['idx0'] for r in rows if r['b']).most_common(3))
    print('steps vs last idx', collections.Counter((r['b']['steps'] - (r['b']['idxN'] or 0)) for r in rows if r['b'] and r['b']['idxN'] is not None).most_common(5))
