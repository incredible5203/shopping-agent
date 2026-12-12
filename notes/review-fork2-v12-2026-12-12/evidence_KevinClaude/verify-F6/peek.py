import json, sys
W='/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/diff-review/work/'
a=json.load(open(W+'late_v8.json')); b=json.load(open(W+'late_v12.json'))
print(len(a), len(b))
key=lambda r:(r['process'],r['items'],r['limit'],r['dialect'],r['single'],r['pattern'])
A={key(r):r for r in a}; B={key(r):r for r in b}
print('over-limit v8',sum(r['sent']>r['limit'] for r in a),'v12',sum(r['sent']>r['limit'] for r in b))
print('errors', sum(bool(r['error']) for r in a), sum(bool(r['error']) for r in b))
for k in sorted(A):
    if k[0]!='approval' or k[2]!=4: continue
    ra, rb = A[k], B[k]
    la=[t for t in ra['trace'] if t in('late_ask','held_kept','held_unspent')]
    lb=[t for t in rb['trace'] if t in('late_ask','held_kept','held_unspent')]
    if la!=lb or ra['sched']!=rb['sched']:
        print(k, '\n  v8 ', la, ra['text'], '\n  v12', lb, rb['text'])
