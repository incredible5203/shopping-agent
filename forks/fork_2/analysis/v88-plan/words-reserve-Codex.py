"""Resolve grouped reads and check what happens with limited room before the ending."""
from pathlib import Path
from itertools import product
from tempfile import TemporaryDirectory
from collections import Counter
import runpy,lzma,json,sys
J=Path(__file__).parent
Z=runpy.run_path(str(J/'words-Codex.py'))
class BatchStudio(Z['Studio']):
    def respond(self,body):
        if not hasattr(self,'groups'):self.groups=[]
        if 'actions'in body:
            calls=body['actions']
            assert len(calls)==2 and all(a['name']=='open_item'for a in calls)
            self.groups.append(calls)
            BatchStudio.batch_calls+=1
            seen=[self.respond(dict(action=a))['observation']for a in calls]
            return dict(observations=seen,finished=False,step=self.step)
        if body['action']['name']=='open_item':
            self.step+=1
            key=body['action']['args']['item_id']
            self.calls.append('open '+key)
            return dict(observation=self.listings[key].copy(),finished=False,step=self.step)
        return super().respond(body)
def cases():
    table=Z['contracts']()
    out={}
    for topic,n,ending,spelling,room,mode in product(('price/over','price/double','price/tie','held/waiver','held/tie'),(6,10),('direct','finish'),('digit','word'),(1,2,3,7,21),('batch','serial')):
        k=f'{topic}/{n}/mixed/{ending}/{spelling}'
        out[f'{k}/{room}/{mode}']=(k,2+len(table[k]['answers'])+room,mode=='batch')
    return out,table
def test(pair,inputs,table):
    rows={}
    for k,(key,steps,grouped)in inputs.items():
        BatchStudio.batch_calls=0
        row=Z['visit'](pair,table[key],BatchStudio,steps,grouped)
        assert not any(c in ('None','open_item')for c in row['calls'])
        rows[k]=dict(row,batches=BatchStudio.batch_calls)
        assert grouped or not BatchStudio.batch_calls
    return rows
def data(q,check):
    f=q/'words-reserve-Codex.json.xz'
    g=q/'words-reserve-Codex.json'
    inputs,table=cases()
    programs=Z['configured'](Z['control']())
    names=('v87','final88')
    if not check:
        q.mkdir(exist_ok=True,parents=True)
        rows={}
        with TemporaryDirectory(dir=q)as td:
            for name in names:
                src=Path(td)/(name+'.py')
                src.write_text(programs[name])
                pair=Z['F']['load'](str(src))
                rows[name]=test(pair,inputs,table)
                sample={k:inputs[k]for k in list(inputs)[::-19]}
                assert test(pair,sample,table)=={k:rows[name][k]for k in sample}
                print(name,len(rows[name]),sum(bool(x['errors'])for x in rows[name].values()),flush=True)
        f.write_bytes(lzma.compress(Z['raw'](dict(inputs=inputs,rows=rows)),preset=5))
    archive=json.loads(lzma.decompress(f.read_bytes()))
    assert archive['inputs']==json.loads(Z['raw'](inputs))
    report=dict(archive=Z['digest'](f.read_bytes()),programs={n:Z['signature'](programs[n])for n in names},results={})
    old=archive['rows']['v87']
    for name in names:
        rows=archive['rows'][name]
        assert rows.keys()==old.keys()==inputs.keys()
        for k,r in rows.items():
            if k.endswith('batch'):
                assert dict(r,batches=0)==rows[k.removesuffix('batch')+'serial']
            if r['effort']['steps']>old[k]['effort']['steps']:
                assert old[k]['errors']==['unauthorized charge']and not r['errors']
        if name=='final88':assert not any(r['errors']for r in rows.values())
        stats=Z['account'](rows,old)
        per_room={}
        for room in (1,2,3,7,21):
            obs={k:r for k,r in rows.items()if k.split('/')[-2]==str(room)}
            per_room[room]=dict(Z['account'](obs,old),more_by=Counter(
                r['effort']['steps']-old[k]['effort']['steps']for k,r in obs.items()if r['effort']['steps']>old[k]['effort']['steps']))
        batches=sum(r['batches']for r in rows.values())
        assert batches>0
        report['results'][name]=dict(total=stats,batches=batches,by_room=per_room)
        print(name,stats,flush=True)
    if check:assert json.loads(g.read_bytes())==json.loads(Z['raw'](report))
    else:g.write_text(json.dumps(report,indent=1,sort_keys=True)+'\n')
if __name__=='__main__':data(J if sys.argv[1]=='--archive'else Path(sys.argv[1]),sys.argv[1]=='--archive')
