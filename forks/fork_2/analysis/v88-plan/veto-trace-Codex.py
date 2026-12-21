"""Observe the added cap after each message and check the same rows against uninstrumented calls."""
from pathlib import Path
import runpy,sys,json,lzma
from hashlib import sha256
J=Path(__file__).parent
G=runpy.run_path(str(J/'veto-run-Codex.py'))
A=G['A']
def study(path,specs):
    pair=A['W']['FIX']['load'](str(path))
    cls=pair[0].Loom
    original=cls.note_reply
    samples=[]
    def record(self,*args,**kw):
        result=original(self,*args,**kw)
        turn=self.msg_used
        samples.append(dict(turn=turn,authority=self.mandate,cap=self.pay_term,failed=self.reply_failed,
            delivery=getattr(self,'delivery_turn',-1)==turn,shadow=getattr(self,'eta',{}).get(turn)))
        return result
    cls.note_reply=record
    obs={}
    for k,c in specs.items():
        samples.clear()
        row=A['W']['visit'](pair,c)
        obs[k]=(row,samples[:])
        assert len(samples)==len(c['turns'])
    return obs
def main(q,v,mode):
    source=v.read_text()
    assert __debug__ and sys.flags.isolated and sha256(source.encode()).hexdigest()==G['V']['PIN']
    out=q/'veto-trace-Codex.json'
    data=json.loads(lzma.decompress((q/'veto-interrupted-Codex.json.xz').read_bytes()))
    specs=G['inputs']('interrupted')
    labels=['pause adjacent exceed','veto immediate exceed','pause fee rise','veto repeated tie','pause waive both',
        'veto waive known sender','veto quote','pause updated strict','pause protected','veto reissued hard cap']
    chosen={label+'/delta/mixed/finish':specs[label+'/delta/mixed/finish']for label in labels}
    codes={arm:G['V']['variant'](source,arm)for arm in ('base','isolated')}
    if mode=='run':
        traces={}
        for arm,source in codes.items():
            path=q/'arms'/(arm+'.py')
            assert path.read_text()==source
            rows=study(path,chosen)
            for k,(row,states)in rows.items():
                reference=data['delta'].get(arm,{}).get(k,data['base'][k])
                assert json.loads(json.dumps(row))==reference
                traces.setdefault(k,dict(speech=[word for _,word in specs[k]['turns']]))[arm]=states
        out.write_text(json.dumps(traces,indent=1,sort_keys=True)+'\n')
    else:assert mode=='verify'
    traces=json.loads(out.read_bytes())
    assert traces.keys()==chosen.keys()
    for k,s in traces.items():
        assert s['speech']==[word for _,word in specs[k]['turns']]
        for arm in codes:
            reference=data['delta'].get(arm,{}).get(k,data['base'][k])
            for observed,stage in zip(s[arm],[st for st in reference['stages']if st['label']=='reply'],strict=True):
                assert (observed['turn'],observed['authority'],observed['cap'],observed['delivery'],observed['failed'])==(
                      stage['contacts'],stage['mandate'],stage['term'],stage['delivery_guard'],stage['reply_failed'])
    assert all(not row['shadow'] for s in traces.values()for row in s['base'])
    print('Matched',len(chosen),'paired histories',sha256(out.read_bytes()).hexdigest())
if __name__=='__main__':main(Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3])
