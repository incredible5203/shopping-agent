"""Record the earliest changed state, then require identical effects to the uninstrumented trial."""
from pathlib import Path
import runpy,sys,json,lzma
J=Path(__file__).resolve().parent
T=runpy.run_path(str(J/'trials-Codex.py'))
A,G,H,D,pack,sha,read=[T[k]for k in ('A','G','H','D','pack','sha','read')]
fields='msg_used mandate pay_term term_turn delivery_turn delivery_term eta cart_rule cart_pause resumed_at held_grant pending_write count_lock cart_seen_at cart_at checkout_quote_pending total_due duty_limit'.split()
def trace(pair,m,c):
    cls=pair[0].Loom
    state=lambda ep:json.loads(pack({k:vars(ep)[k]for k in fields if k in vars(ep)}))
    hooks={}
    rows=[]
    def record(name,fn):
        def logged(ep,*args,**kw):
            b=state(ep)
            key=ep.step
            val=fn(ep,*args,**kw)
            a=state(ep)
            if name in ('note_reply','purchase_hold') or a!=b:
                row=dict(method=name,step=key,before=b,after=a)
                if name=='purchase_hold':row['decision']=val
                if name=='act':row['tool']=args[0]
                rows.append(row)
            return val
        return logged
    for name in ('record_spending','note_reply','purchase_hold','act'):
        hooks[name]=getattr(cls,name)
        setattr(cls,name,record(name,hooks[name]))
    try:
        r=H['visit'](m,pair,c)
        return r,rows
    finally:
        for name,fn in hooks.items():setattr(cls,name,fn)
def collect(q):
    arms=('base97','words','renew','joint','loose')
    pairs={n:H['load'](str(q/f'arms/{n}.py'))for n in arms}
    raw={n:D['unpack'](q/f'{n}.0.xz')for n in arms}
    groups=G['decks']()
    out={}
    for n in ('language','early','staged'):
        seen=set()
        for k in sorted(raw['base97'][n]):
            m,c=groups[n][k]
            label=(c['script'],c.get('policy',''))
            if label in seen:continue
            seen.add(label)
            example=dict(key=k,request=c['request'],answers=c['answers'],expected=c['expected'],allowed=c.get('allowed'),arms={})
            for a,p in pairs.items():
                r,steps=trace(p,m,c)
                assert r==raw[a][n][k]
                example['arms'][a]=dict(result=r['result'],actions=[i['role']for i in r['actions']],
                    faults=sorted(G['errors'](c,r)),timing=G['timing'](c,r),steps=steps)
            out[n+'/'+label[0]+'/'+label[1]]=example
    return out
if __name__=='__main__':
    q=Path(sys.argv[1])
    rows=collect(q)
    raw=lzma.compress(pack(rows),preset=3)
    (J/'path-Codex.json.xz').write_bytes(raw)
    summary={}
    for k,item in rows.items():
        def brief(a):
            run=item['arms'][a]
            return dict(faults=run['faults'],paid=run['result']['paid'],edits=len(run['result']['writes']),
                        when=run['timing'],turns=[[v['after'].get(x)for x in ('msg_used','delivery_turn','pay_term','cart_rule','cart_pause')]for v in run['steps']if v['method']=='note_reply'])
        summary[k]={a:brief(a)for a in ('base97','joint')}
    (J/'path-Codex.json').write_text(json.dumps(dict(archive=sha(raw),cases=summary),sort_keys=True,indent=1)+'\n')
    print(len(rows))
