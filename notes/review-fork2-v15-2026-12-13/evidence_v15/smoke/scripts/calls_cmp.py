# Compare model-call request bodies, call by call, for one episode between two runs.
import json, sys, hashlib
EV = '/work/_tensor/oro/private/oro/forks/fork_2/eval/'
def load(run, ep):
    out = []
    for l in open(EV + run + '/calls.jsonl'):
        r = json.loads(l)
        if r['episode'] == ep:
            out.append(r)
    return out
def h(x):
    return hashlib.sha256(json.dumps(x, sort_keys=True).encode()).hexdigest()[:10]
def part(r):
    m = r['request'].get('messages', [])
    return m
if __name__ == '__main__':
    a, b, ep = sys.argv[1], sys.argv[2], sys.argv[3]
    A, B = load(a, ep), load(b, ep)
    print(a, len(A), 'calls;', b, len(B), 'calls')
    for i in range(max(len(A), len(B))):
        ra = A[i] if i < len(A) else None
        rb = B[i] if i < len(B) else None
        def desc(r):
            if r is None: return '-'
            req = r['request']
            first = req['messages'][0]['content'] if req.get('messages') else ''
            if isinstance(first, list): first = json.dumps(first)
            return '%s req=%s resp=%s first=%r' % (r['model'].split('/')[-1], h(req), h(r.get('response')), first[:70])
        same_req = ra and rb and h(ra['request']) == h(rb['request'])
        same_resp = ra and rb and h(ra.get('response')) == h(rb.get('response'))
        print(i + 1, 'REQ=' if same_req else 'REQ!', 'RESP=' if same_resp else 'RESP!')
        print('   A', desc(ra)); print('   B', desc(rb))
