"""Reproduce the 50 decision families and 35 inherited comparisons in fresh processes."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
import json,sys,subprocess
sys.path.insert(0,str(Path(__file__).resolve().parent))
from anatomy28 import v,ARM,PIN
OLD=v.HERE.parent/'v27-plan/out'
def families():return v.c.read(OLD/'remaining27.json')['panels']
def jobs():
    s=v.c.read(OLD/'split27.json')['jobs']
    return sorted(families())+sorted(k for k in s if k.startswith('kept-'))

def one(key,paid):
    if key.startswith('kept-'):
        import carry28
        try:
            return carry28.run(key[5:],paid)
        except AssertionError as error:
            if key=='kept-payment15':
                compared=v.c.read(v.HERE/'out/check-preserve.json')
                frame=error.__traceback__
                while frame.tb_next:frame=frame.tb_next
                assert Path(frame.tb_frame.f_code.co_filename).name=='kept22.py'
                assert frame.tb_frame.f_locals['code']==ARM
                observed=compared['closure15'][ARM]
                assert error.args==((observed['digest'],578),) and observed['sha256']==PIN
                return dict(sha256=PIN,strict_pass=False,formerly=compared['closure15']['base']['digest'],
                            observed=observed['digest'],n=observed['n'],changed=sorted(observed['delta']))
            if key!='kept-challenge':raise
            # The original 153-row challenge must still reject the changed digest.
            compared=v.c.read(v.HERE/'out/challenge.json')
            new=compared[ARM]
            frame=error.__traceback__
            while frame.tb_next:frame=frame.tb_next
            assert Path(frame.tb_frame.f_code.co_filename).name=='kept22.py'
            assert frame.tb_frame.f_locals['code']==ARM
            assert error.args==((new['digest'],new['n']),) and new['sha256']==PIN
            return dict(sha256=PIN,strict_pass=False,formerly=compared['base']['digest'],
                        observed=new['digest'],n=new['n'],changed=sorted(new['changes']))
    import study28 as s
    previous=s.lab.original(key)
    old=v.c.read(OLD/(key+'.json'))
    previous.update(old['base' if key=='build-grants' else 'RAFZ']['changes'])
    d=s.run(key,[ARM])
    base=d['base'].pop('rows')
    assert base==previous,key
    assert sorted(k for k,r in base.items() if r.get('wrong'))==families()[key]['error_ids']
    errors={k for k,r in (base|d[ARM]['changes']).items() if r.get('wrong')}
    return dict(**d,remaining=sorted(errors))

def run(paid,n,selected):
    names=jobs()
    def task(key):
        with (v.LAB/('job-'+key+'.log')).open('wb') as log:
            proc=subprocess.run([sys.executable,'-IB',__file__,str(paid),'--one',key],stderr=log,stdout=subprocess.PIPE)
        print(key,proc.returncode,file=sys.stderr,flush=True)
        if proc.returncode:return key
        data=json.loads(proc.stdout)
        (v.LAB/('job-'+key+'.json')).write_bytes(proc.stdout)
    with ThreadPoolExecutor(max_workers=n) as pool:
        failed=list(filter(None,pool.map(task,[] if selected==['--collect'] else selected or names)))
        assert not failed,failed
    rows={k:v.c.read(v.LAB/('job-'+k+'.json')) for k in names}
    for key,d in rows.items():
        assert (d if key.startswith('kept-') else d[ARM])['sha256']==PIN
    return dict(sha256=PIN,control=v.PIN,jobs=rows)

if __name__=='__main__':
    paid=Path(sys.argv[1]).resolve()
    data=one(sys.argv[3],paid) if sys.argv[2]=='--one' else run(paid,int(sys.argv[2]),sys.argv[3:])
    print(json.dumps(data,sort_keys=True,default=sorted))
