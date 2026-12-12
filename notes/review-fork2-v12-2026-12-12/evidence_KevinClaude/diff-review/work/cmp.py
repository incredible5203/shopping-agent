import json, collections, sys
D='/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/diff-review/work/'
v12=json.load(open(D+'out_v12.json')); v8=json.load(open(D+'out_v8.json')); src=json.load(open(D+'out_src.json'))
key=lambda r:(r['process'],r['items'],r['limit'],r['dialect'],r['single'],r['pattern'])
A={key(r):r for r in v12}; B={key(r):r for r in v8}; S={key(r):r for r in src}
# 1. v12 vs srcequiv
diff=[k for k in A if A[k]['text']!=S[k]['text']]
print('v12 vs srcequiv: differing schedules', len(diff), 'of', len(A))
c=collections.Counter((k[0],k[1],k[2]) for k in diff)
for k,v in sorted(c.items()): print('   ',k,v)
seen=set()
for k in diff:
    t=(k[0],k[1],k[2])
    if t in seen: continue
    seen.add(t)
    print('  EX',k,'\n     v12:',A[k]['text'] or '(none)','free0',A[k]['free0'],'reserve',A[k]['reserve'],'\n     src:',S[k]['text'] or '(none)','free0',S[k]['free0'],'reserve',S[k]['reserve'])
