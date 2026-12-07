import sys, json, collections
sys.path.insert(0, '/tmp/claude-1000/s/299790369037/scratchpad/r17-adjudication/multi-work')
from common import *
pat = sys.argv[1]; cat = sys.argv[2] if len(sys.argv) > 2 and sys.argv[2] else None
lim = int(sys.argv[3]) if len(sys.argv) > 3 else 100
showseq = len(sys.argv) > 4
O = oracle()
def sh(s):
    out=[]
    for x in s:
        name, _, arg = x.partition(':')
        try: a = json.loads(arg)
        except Exception: a = arg
        if isinstance(a, dict) and a:
            v = list(a.values())[0]
            out.append(name + '(' + str(v)[:40] + ')')
        else: out.append(name)
    return out
n=0
for r in load_rows():
    if pat not in r['node'] or (cat and r['cat'] != cat): continue
    n+=1
    if n>lim: continue
    nk = r['node'][len('pytest::'):]
    oc = [(v['harness'], v['verdict']['category']) for v in O.get(nk, [])]
    print('#', r['node'].split('::',2)[-1][:200], r['index'], r['cat'][:12], (r['file'] or '').split('/')[-1], r['outcomes']['control'][:4] if r['outcomes']['control'] else None, '->', r['outcomes']['current'], r['diff_keys'], oc)
    if r.get('order'): print('  ORDER', norm_order(r['order']['a']), '->', norm_order(r['order']['b']))
    if 'res' in r: print('  steps', r['res']['steps'], 'inf', r['res']['inf'])
    if showseq and 'seq_a' in r:
        print('  A', sh(r['seq_a'])); print('  B', sh(r['seq_b']))
    if showseq and 'dlg_a' in r: print('  DLG A', r['dlg_a']); print('  DLG B', r['dlg_b'])
    if showseq and 'world_keys' in r: print('  W', json.dumps(r['world_a'])[:300], '->', json.dumps(r['world_b'])[:300])
print('matched', n)
