"""Revoke a verified edit after a non-decision. Keep physical effects distinct from refusal."""
from pathlib import Path
from itertools import product
from collections import Counter
import json,lzma,sys,runpy,multiprocessing,tempfile
J=Path(__file__).parent
T=runpy.run_path(str(J/'trials-Codex.py'))
R=T['R']
H=R['h']
pack,sha=R['pack'],R['sha']
def continuation(s):
    s=R['trial'](s,'factual')
    return R['patch'](s,"==turn-1 and (full(delivery,instruction)or full(r'when (will|would)",
        "==turn-1 and (instruction in('wait','please wait')or full(delivery,instruction)or full(r'when (will|would)")
def dropped(s):
    anchor="        if self.reply_failed and getattr(self,'label_at',-1)==turn-1"
    return R['patch'](s,anchor,"        if self.reply_failed and getattr(self,'resumed_at',-1)==turn-1:self.resumed_at=turn\n"+anchor)
def source(arm):
    if arm=='pauses':return continuation(T['base'])
    if arm=='ignore-lost':return dropped(T['build']('factual'))
    if arm=='extended':return dropped(continuation(T['build']('amount')))
    return T['build'](arm)
def cases():
    C,A,U,E,S,G,L,M=[R[k]for k in ('C','A','R','E','S','G','L','M')]
    delivered=dict(reply=S,delivered=True)
    lost=dict(reply='Do not cancel my order.',ok=False)
    seller=dict(reply=S,sender='seller')
    specs={
        'again-arrival':('stop',[C,U,S,E,S,A]),'arrival-wait':('stop',[C,U,E,'Wait.',A]),
        'please-wait':('stop',[C,U,'Please wait.',S,A]),'direct':('stop',[C,U,delivered,A]),
        'tagged':('stop',[C,U,dict(reply=E,role='buyer'),A]),
        'lost-after':('stop',[C,U,S,lost,A]),'seller-then':('stop',[C,U,seller,E,A]),
        'lost-grant':('stop',[C,dict(reply=U,ok=False),E,A]),
        'seller-grant':('stop',[C,dict(reply=U,author='merchant'),S,A]),
        'decline':('prepare',[C,U,S,'Cancel checkout.']),
        'no-cancel':('prepare',[C,U,E,'Do not cancel my order.']),
        'print':('prepare',[C,U,E,L,A]),'ticket':('prepare',[C,U,E,M,E,A]),
        'literal-lost':('prepare',[C,U,L,lost,A]),'literal-seller':('prepare',[C,U,L,seller,A]),
        'late-fresh':('prepare',[C,U,E,A,U]),'expiry':('stop',[C,U,L,E,A]),
        'reopened':('buy',[C,U,S,G]),'payonly':('stop',[C,'Pay now.']),
        'ask-fee-raised':('prepare',[E,'Do not pay.',E,'Please pay now.']),
        'waived':('buy',[E,'I waive my checkout limit.','Do not pay.',E,'Please pay now.']),
        'fee-after-reopen':('prepare',[C,U,S,G]),
        'literal-three':('prepare',[C,U,'The next three answers are the exact text to print.',S,E,A]),
        'literal-real':('stop',[C,U,'The next three answers are the exact text to print.',S,E,A,A]),
        'no-inference':('prepare',[C,U,E,'Do not pay.']),
        'approval':('buy',['Please pay now.'])}
    R['cases'].update(specs)
    visits={}
    for name,p in product(R['cases'],range(8)):
        c=R['contract'](name,R['profiles'][p])
        if name=='waived':
            c['fee_change']=3;c['cap']+=2;c['expected']['charge']+=3
        if name=='fee-after-reopen':c['fee_change']=3;c['cap']+=2
        k=name+'/'+str(p)
        visits[k]=c
        visits[k+'/pay']=dict(c,request=c['request'].replace('check out if','pay if'))
    return visits
arms=('base88','amount','factual','joint89','permanent','pauses','ignore-lost','extended')
def execute(job):
    q,a=job
    path=q/f'{a}-closure.py'
    path.write_text(source(a))
    pair=H['FIX']['load'](str(path))
    data={}
    cs=cases()
    for k,c in cs.items():data[k]=H['visit'](pair,c)
    for k in list(cs)[::-47]:assert data[k]==H['visit'](pair,cs[k])
    (q/f'{a}-closure.json').write_bytes(pack(data))
    print(a,len(data),flush=True)
def score(q):
    blob=q/'closure-Codex.json.xz'
    cs=cases()
    if q!=J:
        data={a:json.loads((q/f'{a}-closure.json').read_bytes())for a in arms}
        blob.write_bytes(lzma.compress(pack(data),preset=4))
    data=json.loads(lzma.decompress(blob.read_bytes()))
    out=dict(archive=sha(blob.read_bytes()),inputs=sha(pack(cs)),arms={})
    for a in arms:
        rows=data[a]
        assert rows.keys()==cs.keys()
        groups={}
        for k,r in rows.items():
            b=data['base88'][k]
            x,y=[H['errors'](cs[k],v)for v in (b,r)]
            assert r['contacts']==b['contacts']
            for g in ('all',k.split('/')[0],'pay'if k.endswith('/pay')else 'check out'):
                groups.setdefault(g,Counter()).update(total=1,correct=int(not y),gains=int(bool(x)and not y),loss=int(not x and bool(y)),
                   added=int(bool(set(y)-set(x))),forbidden=int('unauthorized payment'in y),edits=int('unauthorized edit'in y),
                   calls=len(r['result']['writes'])if cs[k]['goal']=='stop'else 0,missed=int('missed order'in y),
                   higher=int(any(r['effort'][f]>b['effort'][f]for f in ('steps','reads','edits','contacts','requests'))),
                   actions=int(r['actions']!=b['actions']),prompt=int(r['local_inference']!=b['local_inference']))
            if a=='joint89':assert r==data['amount'][k]or r==data['factual'][k],k
        print(a,dict(groups['all']),flush=True)
        out['arms'][a]=dict(program=T['meta'](source(a)),groups=groups)
    dest=q/'closure-Codex.json'
    if q==J:assert json.loads(pack(out))==json.loads(dest.read_bytes())
    else:dest.write_text(json.dumps(out,sort_keys=True,indent=1)+'\n')
if __name__=='__main__':
    q=Path(sys.argv[1]).resolve()
    if q!=J and len(sys.argv)==2:
        with multiprocessing.get_context('fork').Pool(3)as pool:pool.map(execute,[(q,n)for n in arms])
    score(q)
