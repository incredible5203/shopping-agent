"""Fifty paired families and the unchanged inherited loaders, each in its own process."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch
import json,sys,subprocess
sys.path.insert(0,str(Path(__file__).resolve().parent))
import candidate29 as v
ARM='KVFRCAQ'
PIN='fa4496553bf241d0c21c2691178f5d75bb81fd8a9f1474813aad7f998cd6d6f9'
LAST=v.HERE.parent/'v28-plan'
def read(key):return v.c.read(LAST/'out'/(key+'.json'))
def one(key,paid):
    assert v.c.info(v.variant(ARM))['sha256']==PIN
    ref=read('final-panels85')['jobs'][key]
    assert ref['sha256']==v.PIN
    if key.startswith('kept-'):
        sys.path.insert(0,str(LAST))
        import carry28 as c
        with patch.multiple(c,v=v,ARM=ARM,PIN=PIN):
            try:return c.run(key[5:],paid)
            except AssertionError as error:
                if key not in ('kept-challenge','kept-payment15'):raise
                f=error.__traceback__
                while f.tb_next:f=f.tb_next
                assert Path(f.tb_frame.f_code.co_filename).name=='kept22.py'
                assert f.tb_frame.f_locals['code']==ARM
                assert error.args==((ref['observed'],ref['n']),),error.args
                return dict(sha256=PIN,strict_pass=False,n=ref['n'],observed=ref['observed'],matched_v28=True)
    import study29 as s
    data=s.run(key,[ARM])
    base=data['base'].pop('rows')
    assert s.digest(base)==ref['digest'],key
    trial=data[ARM]
    return dict(control=v.PIN,sha256=PIN,**{k:trial[k] for k in ('totals','changes','digest')},
               before=data['base']['totals'],before_digest=s.digest(base),
               remaining=sorted(k for k,r in (base|trial['changes']).items() if r.get('wrong')))

def run(paid,n,which):
    names=list(read('final-panels85')['jobs'])
    def task(key):
        with (v.LAB/('job-'+key+'.log')).open('wb') as log:
            proc=subprocess.run([sys.executable,'-IB',__file__,str(paid),'--one',key],stderr=log,stdout=subprocess.PIPE)
        print(key,proc.returncode,file=sys.stderr,flush=True)
        if proc.returncode:return key
        data=json.loads(proc.stdout)
        assert data['sha256']==PIN
        (v.LAB/('job-'+key+'.json')).write_bytes(proc.stdout)
    with ThreadPoolExecutor(max_workers=n) as pool:
        failed=list(filter(None,pool.map(task,[] if which==['--collect'] else which or sorted(names,key=lambda x:not x.startswith('kept-')))))
        assert not failed,failed
    rows={k:v.c.read(v.LAB/('job-'+k+'.json')) for k in names}
    assert len(rows)==85 and all(row['sha256']==PIN for row in rows.values())
    return dict(control=v.PIN,sha256=PIN,jobs=rows)
if __name__=='__main__':
    paid=Path(sys.argv[1]).resolve()
    data=one(sys.argv[3],paid) if sys.argv[2]=='--one' else run(paid,int(sys.argv[2]),sys.argv[3:])
    print(json.dumps(data,sort_keys=True,default=sorted))
