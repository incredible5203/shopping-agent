import sys, json
sys.path.insert(0, '/tmp/claude-1000/s/299790369037/scratchpad/r17-adjudication/multi-work')
from common import *
pat = sys.argv[1]; cat = sys.argv[2] if len(sys.argv) > 2 else None
lim = int(sys.argv[3]) if len(sys.argv) > 3 else 3
O = oracle()
n = 0
for r in load_rows():
    if pat not in r['node'] or (cat and r['cat'] != cat): continue
    n += 1
    if n > lim: continue
    print('=' * 100); print(r['node'], r['index'], r['cat'], r['file'], r['outcomes'], r['diff_keys'])
    if r.get('order'): print(' ORDER A', norm_order(r['order']['a'])); print(' ORDER B', norm_order(r['order']['b']))
    if 'res' in r: print(' RES', r['res'])
    if 'world_keys' in r: print(' WORLD a', json.dumps(r['world_a'])[:600]); print(' WORLD b', json.dumps(r['world_b'])[:600])
    if 'dlg_a' in r: print(' DLG A', r['dlg_a']); print(' DLG B', r['dlg_b'])
    if 'seq_a' in r: print(' SEQ A', r['seq_a']); print(' SEQ B', r['seq_b'])
    for k in ('terminal', 'exceptions', 'env_events', 'events', 'finished'):
        if k in r: print(' ', k.upper(), json.dumps(r[k])[:800])
    nk = r['node'][len('pytest::'):]
    for v in O.get(nk, []): print(' ORACLE', v['harness'], v['verdict']['category'], v['verdict'].get('details'), json.dumps(v['orders'])[:300], json.dumps(v['declines'])[:200], v['steps'])
print('matched', n)
