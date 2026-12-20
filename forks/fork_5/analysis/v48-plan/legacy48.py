"""Independent candidate comparison. The historical ledger and checks remain unmodified."""
from pathlib import Path
import sys
from concurrent.futures import ProcessPoolExecutor,as_completed
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial48 import *
ARM=sys.argv[1]
src=trial(ARM)
rel.planning()
rel.prior.planning()
rel.prior.prior.planning()
rel.prior.prior.prior.planning()
rel.prior.prior.prior.prior.planning()
rel.prior.prior.prior.prior.prior.planning()
rel.prior.prior.prior.prior.prior.prior.planning()
rel.prior.prior.prior.prior.prior.prior.prior.prior.planning()
rel.prior.prior.prior.prior.prior.prior.prior.planning()
with patch.object(sys,'argv',['history',ARM]),patch.object(rel.prior.prior.prior.prior.prior.prior.prior.prior.planning().base,'trial',lambda a:src):
    import inherited as live
assert live.src==src and live.arm==ARM
def compare():
    comp=live.rel.t.c.language.base.plan.compare10
    pin=lambda:dict(sha256=rel.SHA,bytes=rel.SIZE,build=rel.read('../../agent_v47.json')['build_commit'])
    with patch.object(comp.t,'trial',lambda a:src),patch.object(comp,'FINAL',ARM),patch.object(
        comp.o,'pin',pin),patch.object(comp.o,'SOURCE',BASE.encode()),patch.object(
        comp.o,'SHA',rel.SHA),patch.object(comp.o,'read',lambda _:rel.read('audit.json')):
        return comp.compare()

def test(k):
    if k=='compare':return compare()
    try:d=live.check(k)
    except AssertionError as exc:
        # Keep the original assertion. Verify every row using the separate paired driver.
        assert k=='evidence37' and exc.args==(('XPSO','extra37','decimal/yes/0/4/one/revise'),),exc
        print('strict failure',k,str(exc),flush=True)
        return dict(equal=False,assertion=list(exc.args[0]))
    if k=='history':
        assert d['verified'] and d['checks']==rel.read('agent-tests.json')['groups'][k]['checks']
    elif not d.get('equal'):
        assert 'examples' in d
        print('strict mismatch',k,d['examples'][:120],flush=True)
    return d

if __name__=='__main__':
    assert __debug__ and Path.cwd()==rel.ROOT and len(src.encode())+89<900000
    order=live.rel.order()+list(live.rel.EXTRA)
    assert len(set(order))==len(order)==243
    # Start long groups early. Keep every expectation identical.
    order.insert(2,order.pop(order.index('review38')))
    order.insert(3,order.pop(order.index('judgment37')))
    if '--additional' in sys.argv:
        data={}
        order=['history','compare']
    elif '--finish' in sys.argv:
        prior=json.load(open(sys.argv[-1]))
        assert prior['base']==sha(BASE.encode()) and prior['source']==sha(src.encode())
        data=prior['groups']
        assert set(data)==set(order)-{'compare','history'} and all('equal' in x for x in data.values())
        order=['history','compare']
    else:
        data={}
        if '--ordinary' in sys.argv:order=[k for k in order if k not in ('history','compare')]
    if '--checkpoint' in sys.argv:
        cache=Path(sys.argv[-1])/sha(src.encode())
        cache.mkdir(exist_ok=True,parents=True)
        for k in order:
            path=cache/(k+'.json')
            if path.exists():data[k]=json.loads(path.read_bytes())
        order=[k for k in order if k not in data]
    with ProcessPoolExecutor(7) as pool:
        jobs={pool.submit(test,k):k for k in order}
        for job in as_completed(jobs):
            k=jobs[job]
            try:data[k]=job.result()
            except Exception:
                import traceback
                print(k,traceback.format_exc(),flush=True)
                continue
            if '--checkpoint' in sys.argv:
                p=cache/(k+'.json')
                p.with_suffix('.tmp').write_text(json.dumps(data[k]))
                p.with_suffix('.tmp').replace(p)
            print(k,'recorded',flush=True)
    if '--additional' in sys.argv:
        assert set(data)=={'history','compare'}
        write('additional-'+ARM+'.json',dict(base=sha(BASE.encode()),source=sha(src.encode()),groups=data))
        sys.exit(0)
    if '--ordinary' in sys.argv:
        assert len(data)==241
        write('ordinary-'+ARM+'.json',dict(base=sha(BASE.encode()),source=sha(src.encode()),groups=data))
        sys.exit(0)
    assert len(data)==243
    write('inherited-'+ARM+'.json',data)
