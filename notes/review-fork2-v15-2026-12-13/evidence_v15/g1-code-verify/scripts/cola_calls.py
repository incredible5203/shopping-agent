import json, sys, hashlib
sys.dont_write_bytecode = True
E='/work/_tensor/oro/private/oro/forks/fork_2/eval/'
runs=['run66-f2v13-subject-replica','run68-f2v14-subject-replica','run72-f2v15-subject-replica']
calls={}
for r in runs:
    rows=[json.loads(l) for l in open(E+r+'/calls.jsonl') if 't-6fd2a792df' in l]
    rows=[x for x in rows if x.get('episode','').endswith('t-6fd2a792df')]
    calls[r]=rows
    print(r, len(rows), 'keys', list(rows[0].keys()))
def h(x): return hashlib.sha256(json.dumps(x,sort_keys=True).encode()).hexdigest()[:10]
for i in range(max(len(v) for v in calls.values())):
    line=[]
    for r in runs:
        rows=calls[r]
        if i < len(rows):
            x=rows[i]
            msgs=x['request'].get('messages')
            first=(msgs[0]['content'] if msgs else '')
            first = first if isinstance(first,str) else json.dumps(first)
            resp = x.get('response')
            line.append(f"{x['call']}:{h(x['request'])}/{h(resp)}:{first[:40]!r}")
        else: line.append('-')
    print(i, ' | '.join(line))
