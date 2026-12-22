"""Replay old scorers on the disposable selection, preserving the historical control roles."""
from pathlib import Path
import runpy,sys,json
K=Path(__file__).resolve().relative_to(Path.cwd()).parent
A=K.parent
E=runpy.run_path(str(K/'evidence-Codex.py'))
def setup(r,h):
    (h/'arms').mkdir(parents=True,exist_ok=True)
    records=json.loads((A/'v123-build/history-Codex.json').read_text())['programs']
    records['selected']=json.loads((r/'meta.json').read_text())['combined']
    assert records['selected']['sha256']==E['chosen']
    for arm,p in [('base',A.parent/'agent_v122.py'),('base110',A.parent/'agent_v110.py'),('selected',r/'arms/combined.py')]:
        b=p.read_bytes()
        assert E['sha'](b)==records[arm]['sha256']
        (h/'arms'/(arm+'.py')).write_bytes(b)
    (h/'meta.json').write_bytes(E['pack'](records))
def run(r,h,mode):
    if mode=='prepare':return setup(r,h)
    if mode=='revisions':
        sys.argv=['replay',str(h),str(h),mode,'selected']
        runpy.run_path(str(A/'v120-plan/trials-Codex.py'),run_name='__main__')
    else:runpy.run_path(str(A/'v120-plan/history-Codex.py'))['main'](h,h,mode)
if __name__=='__main__':run(Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3])

def collect(root,put):
    for name in ('approval','constraints','products','selected-revisions','full-selected','screen-selected','dialogue'):
        file=name+'-Codex.json'
        old=root/'history'/file
        if not old.exists():old=root/'final'/file
        new=root/'projected'/file
        for key,path in [('frozen',old),('projected',new)]:
            b=path.read_bytes()
            put('history/'+key+'/'+file,b)
            put('rows/'+json.loads(b)['archive']+'.xz',path.with_suffix('.json.xz').read_bytes())

def compare(z,selected):
    import lzma
    ref=json.loads((A/'v123-build/history-Codex.json').read_bytes())
    reports={}
    original=ref['programs']
    trial=dict(original,selected=selected)
    def normalize(x):
        if 'program'in x:
            assert x['program']==original['selected']
            x['program']=selected
        if 'programs'in x:
            assert x['programs']==original
            x['programs']=trial
        return x
    for name,data in ref['summary'].items():
        if not name.startswith('bounded/'):continue
        n=name.split('/')[1]
        a,b=[json.loads(z.read('history/'+key+'/'+n+'-Codex.json'))for key in ('frozen','projected')]
        first,last=a.pop('archive'),b.pop('archive')
        assert first==data['observed']
        x,y=[z.read('rows/'+v+'.xz')for v in (first,last)]
        assert E['sha'](x)==first and E['sha'](y)==last
        assert normalize(a)==b,(n,'report')
        if x!=y:assert normalize(json.loads(lzma.decompress(x)))==json.loads(lzma.decompress(y)),(n,'case')
        reports[n]=dict(frozen=first,trial=last,role_metadata_changed=first!=last)
    assert len(reports)==7
    return reports
