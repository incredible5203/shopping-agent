"""Run the supplied bytes through the retained and new store drivers."""
from pathlib import Path
import sys,json,lzma
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
import build16 as b
from build16 import HERE,source,sha,plan
from core16 import buildtests,normalize,encode,read,saved as old
import verify16 as review,witness16

RETAINED=('history','stress','stores','controls','paths','holdout')
DIRECTED=('contexts','panel','hard','shapes','extra','edges','more')
GROUPS=(*RETAINED,*DIRECTED,'activation','fresh')
ARM='YVPT'

def run(name,code):
    if name in RETAINED:return buildtests.run(name,code)
    if name=='activation':return witness16.execute(code)
    if name=='fresh':
        import hold16
        return hold16.check(code)
    assert name in DIRECTED
    with patch.object(plan,'variant',lambda _:code):return plan.review(name,(ARM,))[ARM]

def saved(name):
    return json.loads(lzma.decompress((HERE/(name+'.json.xz')).read_bytes()))

def evidence(records):
    for k in RETAINED:assert records[k]==old(ARM+'-'+k),k
    for k in DIRECTED:assert records[k]==old('final-'+k)[ARM],k
    assert records['activation']==read('activation.json')[ARM]
    assert records['stress']==buildtests.saved('stress')
    summary=read('summary.json')
    results,effects=review.ledger()
    assert results==summary['experiments']
    assert effects==(review.HERE/'effects.csv').read_text()
    assert review.checks()==summary['seller']
    assert summary['selected']==ARM and summary['source'][ARM]==dict(sha256=b.SHA,bytes=b.SIZE)
    assert review.verify15.earlier(review.deepcopy(records['history']))==summary['regressions'][ARM]
    assert all(not data[ARM]['loss'] and not data[ARM]['new_wrong'] for data in results.values())
    return dict(sha256=b.SHA,plan=b.PLAN,reference=b.PREVIOUS,selection=ARM,
                history=summary['regressions'][ARM],stress=2612,measured=sum(data[ARM]['cases'] for data in results.values()),
                results={k:g[ARM] for k,g in results.items()},held=records['fresh']['scores'],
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
    print('Verified',target,data['stress'],'stress decisions',data['history']['groups'],'groups',data['measured'],'paired cases',flush=True)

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
        (HERE/(name+'.json.xz')).write_bytes(lzma.compress(encode(data).encode(),preset=3))
        print('Executed',name,sha(code.encode()),flush=True)
