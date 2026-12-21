"""Observe the amount, the independent hold and the spendable term without changing calls."""
from pathlib import Path
import runpy,sys,json
J=Path(__file__).parent
H=runpy.run_path(str(J/'ceiling-check-Codex.py'))
R=H['H']
A=R['A']
def run(pair,specs,reference):
    cls=pair[0].Loom
    previous=cls.note_reply
    samples=[]
    def record(self,*a,**kw):
        result=previous(self,*a,**kw)
        t=self.msg_used
        samples.append(dict(turn=t,mandate=self.mandate,cap=self.pay_term,failed=self.reply_failed,
            hold=getattr(self,'delivery_turn',-1)==t,held_term=getattr(self,'delivery_term',None),
            recent=getattr(self,'eta',{}).get(t)))
        return result
    cls.note_reply=record
    seen={}
    for k,s in specs.items():
        samples.clear()
        actual=A['W']['visit'](pair,s)
        assert R['norm'](actual)==reference[k]and len(samples)==len(s['turns'])
        seen[k]=samples[:]
    return seen
def main(q,v,mode):
    file=q/'ceiling-trace-Codex.json'
    if mode=='verify':old=H['read'](file)
    out={}
    for name,ids in [('words',['pay/single/arrival/waiver','pay/single/arrival/waiver-later',
        'checkout/mixed/veto/new-strict','checkout/mixed/veto/new-tie','pay/mixed/veto/current',
        'pay/mixed/veto/renew-waive','checkout/single/veto/literal-next','checkout/single/veto/lift-with-grant']),
        ('speech',['pay/single/plain/last','pay/single/plain/real','pay/single/received/real',
                   'checkout/mixed/desk/real','pay/mixed/held/paused','checkout/single/shopper/paused'])]:
        specs=R['specs'](name)
        subset={k:specs[k]for k in ids}
        d=H['R']['unpack'](q/f'ceiling-{name}-Codex.json.xz')
        programs=['base','patch','paired']+(['guarded','release','verified','suspended']if name=='speech'else[])
        for arm,text in R['sources'](v,programs).items():
            ref=d['base']|d['delta'].get(arm,{})
            if mode=='build':
                path=q/'arms'/(arm+'.py')
                assert path.read_text()==text
                states=run(A['W']['FIX']['load'](str(path)),subset,ref)
            for k,c in subset.items():
                obs=out.setdefault(k,dict(speech=c['turns'],wanted=c['expected']['paid']))
                r=ref[k]
                trace=states[k]if mode=='build'else old[k][arm]['states']
                for s,t in zip(trace,[s for s in r['stages']if s['label']=='reply'],strict=True):
                    assert R['norm']([s[f]for f in ('turn','mandate','cap','failed','hold','held_term')])==[t[f]for f in (
                      'contacts','mandate','term','reply_failed','delivery_guard','delivery_term')]
                obs[arm]=dict(states=trace,paid=r['actual']['paid'],errors=r['errors'])
    if mode=='build':file.write_text(json.dumps(out,indent=1,sort_keys=True)+'\n')
    else:assert R['norm'](out)==old
    print(len(out),'instrumented cases',H['sha'](file.read_bytes()),flush=True)
if __name__=='__main__':main(Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3])
