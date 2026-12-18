"""Remeasure the final combination against each pinned v27 observation or legacy driver."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import sys,json,subprocess
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
import final28 as f
from final28 import v,SELECT,TARGET,anatomy
def read(name):return v.c.read(v.HERE/'out'/(name+'.json'))
def one(name,paid):
    with patch.multiple(anatomy,ARM=SELECT,PIN=TARGET):
        if name.startswith('kept-'):
            import carry28
            try:return carry28.run(name[5:],paid)
            except AssertionError as error:
                if name not in ('kept-challenge','kept-payment15'):raise
                frame=error.__traceback__
                while frame.tb_next:frame=frame.tb_next
                assert Path(frame.tb_frame.f_code.co_filename).name=='kept22.py'
                assert frame.tb_frame.f_locals['code']==SELECT
                ref=(read('final-challenge') if name=='kept-challenge' else read('final-preserve')['closure15'])
                x=ref[SELECT]
                assert error.args==((x['digest'],x['n']),) and x['sha256']==TARGET
                return dict(sha256=TARGET,strict_pass=False,n=x['n'],formerly=ref['base']['digest'],
                            observed=x['digest'],changed=sorted(x.get('changes',x.get('delta'))))
        import study28 as s
        base=s.lab.original(name)
        base.update(v.c.read(v.HERE.parent/'v27-plan/out'/(name+'.json'))['base' if name=='build-grants' else 'RAFZ']['changes'])
        assert s.digest(base)==read('panels')['jobs'][name]['base']['digest']
        actual=json.loads(json.dumps(s.read(name,SELECT),default=sorted))
        return dict(sha256=TARGET,**s.compare(actual,base),
                    remaining=sorted(k for k,r in actual.items() if r.get('wrong')))

def run(paid,n,which):
    names=list(read('panels')['jobs'])
    def task(key):
        with (v.LAB/('again-'+key+'.log')).open('wb') as log:
            proc=subprocess.run([sys.executable,'-IB',__file__,str(paid),'--one',key],stderr=log,stdout=subprocess.PIPE)
        print(key,proc.returncode,file=sys.stderr,flush=True)
        if proc.returncode:return key
        data=json.loads(proc.stdout)
        assert data['sha256']==TARGET
        (v.LAB/('again-'+key+'.json')).write_bytes(proc.stdout)
    late=('kept-challenge','kept-payment15')
    with ThreadPoolExecutor(max_workers=n) as pool:
        failed=list(filter(None,pool.map(task,[] if which==['--collect'] else which or
                           [k for k in names if k not in late]+list(late))))
        assert not failed,failed
    rows={k:v.c.read(v.LAB/('again-'+k+'.json')) for k in names}
    assert len(rows)==85 and all(row['sha256']==TARGET for row in rows.values())
    return dict(control=v.PIN,sha256=TARGET,jobs=rows)
if __name__=='__main__':
    paid=Path(sys.argv[1]).resolve()
    data=one(sys.argv[3],paid) if sys.argv[2]=='--one' else run(paid,int(sys.argv[2]),sys.argv[3:])
    print(json.dumps(data,sort_keys=True,default=sorted))
