"""Instrument selected ordinary contacts and require identical uninstrumented v88 store results."""
from pathlib import Path
import runpy,sys,json
J=Path(__file__).parent
H=runpy.run_path(str(J/'amount-check-Codex.py'))
R=H['G']
G,A,sha,pack,norm=(R[k]for k in ('G','A','sha','pack','norm'))
def watch(pair,specs,reference):
    cls=pair[0].Loom
    original=cls.note_reply
    samples=[]
    def record(self,*args,**kwargs):
        result=original(self,*args,**kwargs)
        t=self.msg_used
        samples.append(dict(turn=t,mandate=self.mandate,cap=self.pay_term,failed=self.reply_failed,
            legacy=getattr(self,'delivery_turn',-1)==t,memory=getattr(self,'eta',{}).get(t)))
        return result
    cls.note_reply=record
    seen={}
    for k,s in specs.items():
        samples.clear()
        row=A['W']['visit'](pair,s)
        assert norm(row)==reference[k] and len(samples)==len(s['turns'])
        seen[k]=samples[:]
    return seen
def main(q,v,mode):
    s=v.read_text()
    assert sha(s.encode())==G['PIN'] and sys.flags.isolated and __debug__
    src=dict(base=s,patch=G['patch'](s),retained=G['retained'](s))
    file=q/'amount-trace-Codex.json'
    specs=R['inputs']('controls')
    labels=['pay/mixed/tracked/renew/late','pay/mixed/tracked/waiver/late','checkout/single/nested/renew/longer',
        'checkout/single/nested/waiver/longer','pay/mixed/received/waiver/immediate','pay/mixed/received/waiver/first',
        'checkout/single/plain/waiver/held-held','checkout/single/plain/waiver/confirmed-held',
        'pay/mixed/plain/renew/previous-waiver','pay/mixed/plain/renew/strict']
    selected={k:specs[k]for k in labels}
    data=R['unpack'](q/'amount-controls-Codex.json.xz')
    rows=data['base'].copy()
    traces={}
    for arm,text in src.items():
        if arm!='base':rows.update(data[arm])
        if mode=='build':
            path=q/f'arms/{arm}.py'
            assert path.read_text()==text
            observed=watch(A['W']['FIX']['load'](str(path)),selected,rows)
        else:
            assert mode=='verify'
            previous=json.loads(file.read_bytes())
        for k,c in selected.items():
            r=rows[k]
            item=traces.setdefault(k,dict(speech=[a for _,a in c['turns']],expected=c['expected']['paid']))
            state=observed[k]if mode=='build'else previous[k][arm]['states']
            for record,stage in zip(state,[s for s in r['stages']if s['label']=='reply'],strict=True):
                assert norm([record[x]for x in ('turn','mandate','cap','failed','legacy')])==[stage[x]for x in (
                    'contacts','mandate','term','reply_failed','delivery_guard')]
            item[arm]=dict(states=state,paid=r['actual']['paid'],errors=r['errors'])
    if mode=='build':file.write_text(json.dumps(traces,indent=1,sort_keys=True)+'\n')
    else:assert norm(traces)==previous
    print(len(labels),'matched triples',sha(file.read_bytes()),flush=True)
if __name__=='__main__':main(Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3])
