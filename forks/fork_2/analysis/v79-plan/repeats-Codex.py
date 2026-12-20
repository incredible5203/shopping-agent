"""Attribute identical adjacent store actions to their callers without skipping or replaying a tool."""
from pathlib import Path
from collections import Counter
import json,sys,runpy
from hashlib import sha256
def summarize(rows,ref):
    labels=Counter()
    tools=Counter()
    reasons=Counter()
    answers=Counter()
    states=Counter()
    quotes=Counter()
    for key,calls in rows.items():
        current=ref[key]['acts']
        assert sorted(int(k)for k in calls)==[i for i in range(1,len(current))if current[i-1]==current[i]]
        for k,r in calls.items():
            assert current[int(k)][0]==r['tool']
            tools[r['tool']]+=1
            if r['tool']=='ListMyItems':
                quotes[json.dumps(r['quote'],sort_keys=True)]+=1
                assert r['first'] and r['first']==r['second']
                states[r['after'][-3]+' '+','.join(sorted(k for k,v in r['current'].items()if v))]+=1
            labels[' > '.join(r['after'])]+=1
            reasons[r['reason']]+=1
            answers['same'if r['first']==r['second']else 'different']+=1
    assert len(rows)==44 and tools=={'ListMyItems':170,'addItem':1,'RefuseOrder':2}
    return dict(quotes=dict(quotes),states=dict(states),tools=dict(tools),paths=dict(labels),holds=dict(reasons),answers=dict(answers))
def run(q):
    c=runpy.run_path('forks/fork_2/analysis/v74-plan/pack-Codex.py')
    h=c['h']
    c['use']('v78')
    m=h.load()
    quote=m.Loom.quote_lines
    def inspect(ep,name,body,held,write):
        if write:return quote(ep,name,body,held,write)
        d={}
        def observe(f,event,value):
            if event=='return' and f.f_code in (quote.__code__,m.Loom.receipt_cost.__code__):
                d[f.f_code.co_name]=[f.f_lineno,value is not None]
                if f.f_code is quote.__code__ and f.f_lineno==13750:
                    local=f.f_locals
                    line=local['line']
                    expected=held[local['ident']]
                    d['roles']=[ep.price_key,local['quantity'],line.get('item_count')==expected,
                                line.get('amount')!=expected]
        old=sys.getprofile()
        try:
            sys.setprofile(observe)
            return quote(ep,name,body,held,write)
        finally:
            sys.setprofile(old)
            quotes[len(h.Bus.current.sess.log)-1]=d
    m.Loom.quote_lines=inspect
    prior=h.Run.post
    def capture(self,path,body,timeout):
        if path!=h.simstore.CALL_PATH:return prior(self,path,body,timeout)
        ep=m._instances[-1]
        f=sys._getframe(1)
        stack=[]
        while f:
            if f.f_code.co_filename==h.SNAP:stack.append(f.f_code.co_name)
            f=f.f_back
        state=dict(quote=ep.checkout_quote_start is not None,pending=bool(ep.checkout_quote_pending),
                   unobserved=ep.cart_seen_at<ep.cart_at,items=bool(ep.checkout_pending),write=bool(ep.pending_write))
        start=len(self.sess.log)
        out=prior(self,path,body,timeout)
        obs=out.data.get('observation')if isinstance(out.data,dict)else None
        digest=sha256(json.dumps(obs,sort_keys=True).encode()).hexdigest()if obs is not None else None
        for i in range(start,len(self.sess.log)):
            steps[i]=(list(reversed(stack[:6])),digest,len(ep.trace),len(self.calls),state)
        return out
    h.Run.post=capture
    ref={r['scenario']+'/'+r['stub']:r for r in json.loads((q/'pack-nrac.json').read_bytes())}
    rows={}
    for key,r in ref.items():
        a=r['acts']
        dup=[i for i in range(1,len(a))if a[i-1]==a[i]]
        if not dup:continue
        steps={}
        quotes={}
        new=h.run(r['scenario'],r['stub'],mod=m)
        assert new['testable']and not new['_err']
        assert all(r[k]==new[k]for k in r if k!='acts')
        assert [[x['tool'],x['args']]for x in new['_bus'].sess.log]==a
        ep=new['_ep']
        pairs=rows[key]={}
        for i in dup:
            x,y=steps[i-1],steps[i]
            reasons=[t['why']for t in ep.trace[x[2]:y[2]]if t['kind']=='checkout_blocked']
            pairs[str(i)]=dict(tool=a[i][0],before=x[0],after=y[0],first=x[1],second=y[1],
                              current=y[4],quote=quotes.get(i),models=y[3]-x[3],reason=' / '.join(reasons))
        m._instances.clear()
    return dict(pairs=rows,summary=summarize(rows,ref))
if __name__=='__main__':
    print(json.dumps(run(Path(sys.argv[1]).parent),sort_keys=True,separators=(',',':')))
