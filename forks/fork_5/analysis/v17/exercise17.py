"""Evaluate the distribution through the retained drivers, without invoking a live model."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import build17 as b
from build17 import HERE,source,sha,plan
from core17 import lab,patch,normalize,encode,read,saved as old,json,lzma,verify15,deepcopy
import measure17 as measure,proof17

ARM='JKDXNF'
RETAINED=(*lab.RETAINED,*lab.DIRECTED,'fresh','new','bounds','isolate','contract','proof')
GROUPS=(*RETAINED,'independent')

def run(name,code):
    if name=='independent':
        import hold17
        return hold17.check(code)
    if name=='proof':
        with patch.object(proof17,'variant',lambda _:code):
            return proof17.witness(ARM)
    assert name in RETAINED
    with patch.object(plan,'variant',lambda _:code):
        return plan.collect(name,ARM)

def saved(name):
    return json.loads(lzma.decompress((HERE/(name+'.json.xz')).read_bytes()))

def evidence(records):
    for k in RETAINED:assert records[k]==old(ARM+'-'+k),k
    assert records['stress']==lab.saved('stress')
    summary=read('summary.json')
    assert summary['selected']==ARM and summary['source'][ARM]==dict(sha256=b.SHA,bytes=b.SIZE)
    assert verify15.earlier(deepcopy(records['history']))==summary['regressions'][ARM]['history']
    result,table=measure.ledger(ARM)
    assert table==(HERE.parent/'v17-plan/effects.csv').read_text()
    assert {g:d[ARM] for g,d in result.items()}==summary['paired'][ARM]
    assert all(not d[ARM]['loss'] and not d[ARM]['new_wrong'] for d in result.values())
    totals={arm:{k:sum(len(v[k]) if isinstance(v[k],list) else v[k] for v in summary['paired'][arm].values())
                     for k in ('cases','correct','wrong','missed','purchases','necessary','saved_wrong','recovered','blocked')}
            for arm in ('v16',ARM)}
    assert totals[ARM]['cases']==660 and totals[ARM]['wrong']==3 and totals[ARM]['correct']==486
    return dict(sha256=b.SHA,plan=b.PLAN,reference=b.PREVIOUS,selection=ARM,
                history=summary['regressions'][ARM]['history'],stress=2612,totals=totals,
                results=summary['paired'][ARM],held=records['independent']['scores'],
                digests={k:sha(encode(v).encode()) for k,v in records.items()})

def verify(target,full=False,write=False):
    code=source(target)
    records={name:saved(name) for name in GROUPS}
    if full:
        for name in GROUPS:
            assert normalize(run(name,code))==records[name],name
            print('Reproduced',name,flush=True)
    data=evidence(records)
    dest=HERE/'behavior.json'
    if write:
        assert target=='dist/agent.py'
        dest.write_text(encode(data))
    assert dest.read_text()==encode(data) and source(target)==code
    print('Verified',target,data['stress'],'stress decisions',data['history']['groups'],'groups',
          data['totals'][ARM]['cases'],'paired cases',data['held'],flush=True)

if __name__=='__main__':
    assert __debug__
    for name in sys.argv[1:]:
        target='dist/agent.py'
        if name=='record':
            verify(target,write=True)
            continue
        assert name in GROUPS
        code=source(target)
        data=normalize(run(name,code))
        assert source(target)==code
        if name in RETAINED:assert data==old(ARM+'-'+name),name
        (HERE/(name+'.json.xz')).write_bytes(lzma.compress(encode(data).encode(),preset=3))
        print('Executed',name,sha(code.encode()),flush=True)
