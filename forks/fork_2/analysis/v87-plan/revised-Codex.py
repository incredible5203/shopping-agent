"""Re-run the corrected renewal boundary with all isolated outcomes fixed in advance."""
from pathlib import Path
from hashlib import sha256
import sys,json,runpy,lzma
J=Path(__file__).parent
T=runpy.run_path(str(J/'trials-Codex.py'))
read=lambda p:json.loads(p.read_bytes())
def main(q):
    for arm in ('confirmed','verified'):
        assert (q/f'arms/{arm}.py').read_text()==T['build'](arm)
    source=(J/'cross-payment-Codex.py').read_text()
    source=source.replace("names=('slim','pay','edit','together')","names=('confirmed','verified')")
    source=source.replace("(('slim','pay'),('edit','together'))","(('confirmed','verified'),)")
    source=source.replace("('pay','together')","('verified',)").replace("Pool(4)","Pool(2)")
    source=source.replace('cross-payment-Codex.json','revised-payment-Codex.json')
    # Preserve a globally picklable worker for the ordinary store runner.
    ctx={'__file__':str(J/'cross-payment-Codex.py'),'__name__':'revised'}
    exec(compile(source,'payments','exec'),ctx)
    global worker
    worker=ctx['run']
    ctx['run']=dispatch
    ctx['main'](J,q/'arms',q)
    compare(q)
def dispatch(job):return worker(job)
def compare(q):
    before=read(J/'cross-payment-Codex.json')
    after=read(q/'revised-payment-Codex.json')
    def deltas(d,k,r):
        b=(d/f'{k}-payment-Codex.json.xz').read_bytes()
        assert sha256(b).hexdigest()==r['archive']
        return json.loads(lzma.decompress(b))
    old,new=deltas(J,'cross',before),deltas(q,'revised',after)
    assert set(before['suites'])==set(after['suites'])
    for a,b in [('edit','confirmed'),('together','verified')]:
        assert after['programs'][b]==T['meta'](T['build'](b))['sha256']
        for suite,metrics in before['suites'].items():
            assert metrics[a]==after['suites'][suite][b],(a,b,suite)
            assert old.get(suite+'-'+a)==new.get(suite+'-'+b),(a,b,suite)
    print('All four payment panels matched the prior effects, including adverse records.')
if __name__=='__main__':
    if sys.argv[1]=='--archive':compare(J)
    else:main(Path(sys.argv[1]))
