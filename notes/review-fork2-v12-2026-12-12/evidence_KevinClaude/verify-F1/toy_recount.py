import json, sys, collections
D = '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/diff-review/work/'
v12 = json.load(open(D + 'more_agent_v12.json'))
v8 = json.load(open(D + 'more_agent_v8.json'))
print('rows', len(v12), len(v8))
print('keys', sorted(v12[0].keys()))
def key(r):
    return (r['items'], r['limit'], r['dialect'], r['single'], r['process'], r['pattern'])
A = {key(r): r for r in v12}
B = {key(r): r for r in v8}
assert set(A) == set(B)
print('dialects', collections.Counter((r['dialect'], r['single']) for r in v12))
print('processes', collections.Counter(r['process'] for r in v12))
print('errors', sum(1 for r in v12 if r['error']), sum(1 for r in v8 if r['error']))
for dialect in ('open', 'pacing', 'one', 'all', 'pacnew'):
    for proc in ('none', 'approval', 'choose+approval'):
        ks = [k for k in A if k[2] == dialect and k[4] == proc and k[0] >= 2]
        if not ks: continue
        pa = sum(len(A[k]['revealed']) for k in ks); pb = sum(len(B[k]['revealed']) for k in ks)
        pts = sum(A[k]['points'] for k in ks)
        better = sum(len(A[k]['revealed']) > len(B[k]['revealed']) for k in ks)
        worse = sum(len(A[k]['revealed']) < len(B[k]['revealed']) for k in ks)
        ta = sum(len(A[k]['touched']) for k in ks) / len(ks); tb = sum(len(B[k]['touched']) for k in ks) / len(ks)
        sa = sum(A[k]['sent'] for k in ks); sb = sum(B[k]['sent'] for k in ks)
        print(f'{dialect:7s} {proc:16s} runs {len(ks)} points {pts} v12 {pa} v8 {pb}  v12 better {better} worse {worse}  touched/run v12 {ta:.2f} v8 {tb:.2f} sent v12 {sa} v8 {sb}')
