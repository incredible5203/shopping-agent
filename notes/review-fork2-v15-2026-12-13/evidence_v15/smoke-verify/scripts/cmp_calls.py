import json,sys
a,b,task=sys.argv[1],sys.argv[2],sys.argv[3]
def load(run):
    out={}
    for l in open(run+'/calls.jsonl'):
        r=json.loads(l)
        if r['episode'].split(':',1)[1]==task: out[r['call']]=r
    return out
A,B=load(a),load(b)
def content(r):
    try: return r['response']['choices'][0]['message']
    except Exception: return r.get('response')
for i in sorted(set(A)|set(B)):
    ra,rb=A.get(i),B.get(i)
    if not ra or not rb: print(i,'missing', bool(ra), bool(rb)); continue
    req = json.dumps(ra['request'],sort_keys=True)==json.dumps(rb['request'],sort_keys=True)
    ca,cb=content(ra),content(rb)
    resp = json.dumps(ca,sort_keys=True)==json.dumps(cb,sort_keys=True)
    print(i, ra['model'].split('/')[-1], 'REQ'+('=' if req else '!'), 'RESP'+('=' if resp else '!'))
    if not req: break
