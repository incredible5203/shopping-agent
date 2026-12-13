# Print a unified diff of the text of call N in episode E between run A and run B (message contents, flattened).
import json, sys, difflib
EV = '/work/_tensor/oro/private/oro/forks/fork_2/eval/'
def load(run, ep):
    return [json.loads(l) for l in open(EV + run + '/calls.jsonl') if json.loads(l)['episode'] == ep]
def flat(req):
    out = []
    for m in req.get('messages', []):
        c = m['content']
        if isinstance(c, list):
            c = '\n'.join(x.get('text', json.dumps(x)) for x in c)
        out.append('### ' + m['role'])
        out.extend(str(c).split('\n'))
    return out
a, b, ep, na, nb = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]), int(sys.argv[5])
A, B = load(a, ep)[na - 1], load(b, ep)[nb - 1]
for l in difflib.unified_diff(flat(A['request']), flat(B['request']), a, b, n=1, lineterm=''):
    print(l)
print('=== response A'); print(json.dumps(A.get('response'))[:3000])
print('=== response B'); print(json.dumps(B.get('response'))[:3000])
