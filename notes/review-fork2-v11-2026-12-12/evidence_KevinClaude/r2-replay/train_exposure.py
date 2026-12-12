"""Race 50, train (= agent_v0 code): at every checkout call and at every end_without_buying call, the cart's field-accepted
lines, and whether v0 / v8 / v11 hold them (ruled_lines(read=True)) on train's own race state. RS1 and RS2."""
import sys; sys.dont_write_bytecode=True
import os, json, pickle, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine as E
R=[json.loads(l) for l in open('replay_all.jsonl')]
acc=collections.defaultdict(set)
for r in R:
    if r['ver']=='v0' and r['rs']=='RS1' and r['race']==50:
        for l in r['cart']: acc[r['task']].add(l)
NE=pickle.load(open('needs50.pkl','rb'))
eps=pickle.load(open('/tmp/claude-0/s/135468745016/scratchpad/fork2-rca/rc3-data/eps50.pkl','rb'))
V={n:E.Version(n) for n in ('v0','v8','v11')}
out=collections.Counter(); rows=[]
for e in eps:
    if e['agent']!='train': continue
    b=e['body']; calls=E.calls_of(b); t=b['task_id']
    for j,c in enumerate(calls):
        if c['role'] not in ('buy','refuse'): continue
        cart=E.cart_at(calls,j)
        A=[l for l in cart if l in acc[t]]
        if not A: continue
        keys,ep0=E.keys_for(V['v11'],calls,j)
        secs={l:(E.section_of(ep0,l) or '') for l in cart}; order=list(dict.fromkeys(secs.values()))
        owners={l:order.index(secs[l])+1 for l in cart}
        for rs in ('RS1','RS2'):
            items=[(s.lower(),s,sum(q for l,q in cart.items() if secs[l]==s),list(NE[t][rs].get(s.lower(),[]))) for s in order]
            held={}
            for vn,ver in V.items():
                ep,_=E.build(ver,calls,j,items,keys=keys); E.set_cart(ep,cart,c['step']-1)
                rl=E.safe(ep.ruled_lines,None,True)
                held[vn]=[x[0] for x in rl if x[0] in A] if isinstance(rl,list) else rl
            rows.append({'task':t,'run':e['run'],'passed':b['passed'],'end':b['termination_code'],'call':c['role'],'step':c['step'],'ok':E.ok_finish(c['obs']) if c['role']=='buy' else None,'accepted_in_cart':A,'rs':rs,'held':held})
pickle.dump(rows,open('train_exposure.pkl','wb'))
for rs in ('RS1','RS2'):
    print('=====',rs)
    for x in rows:
        if x['rs']!=rs or not any(x['held'][v] for v in x['held']): continue
        print(f"  {x['task']} run{x['run']} {'PASS' if x['passed'] else 'FAIL'} end={x['end']} at {x['call']}@{x['step']} ok={x['ok']} accepted-in-cart={x['accepted_in_cart']} held: v0={x['held']['v0']} v8={x['held']['v8']} v11={x['held']['v11']}")
