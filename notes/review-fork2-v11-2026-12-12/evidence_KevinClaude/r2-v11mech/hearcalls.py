import json, glob, collections, sys, re
EV='/work/_tensor/oro/private/oro/forks/fork_2/eval'
runs = sys.argv[1:]
for run in runs:
    n=0; parts=collections.Counter()
    for line in open(f'{EV}/{run}/calls.jsonl'):
        c=json.loads(line)
        msgs=c['request']['messages']; txt=msgs[-1]['content'] if isinstance(msgs[-1]['content'],str) else json.dumps(msgs[-1]['content'])
        head=txt[:60]
        parts[head[:40]]+=1
    print(run, parts.most_common(40))
