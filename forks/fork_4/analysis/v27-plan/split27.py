"""Remove only the changed approval veto and repeat the controls in fresh processes."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
import json,sys,subprocess,runpy
sys.path.insert(0,str(Path(__file__).resolve().parent))
import anatomy27 as audit
from anatomy27 import v,ARM,PIN
SELECT='RAF'
TARGET='ec474d6658ab4fb96af2c5dfbeb14dec18eb80a4b3081d812955ca0c007a7abf'

def one(name,paid):
    audit.ARM,audit.PIN=SELECT,TARGET
    assert v.c.info(v.variant(SELECT))['sha256']==TARGET
    if name.startswith('kept-') or name=='carry27':
        import carry27
        data=carry27.run(name[5:] if name.startswith('kept-') else 'timing',paid)
    elif name.startswith('fresh27-'):
        import fresh27
        data=fresh27.run(name[8:],[SELECT])[SELECT]
    elif name in ('anatomy27','transport27','approval27','coverage27','post27','branch27','paths27','reach27','owners27','dispatch27','preserve27','earlier27','scope27'):
        if name=='anatomy27':data=audit.graph(SELECT)
        else:
            options={'paths27':[str(paid)],'reach27':[str(paid)],'coverage27':['2'],'dispatch27':[SELECT],
                     'earlier27':[SELECT],'preserve27':[SELECT],'scope27':[SELECT]}
            file=v.HERE/(name+'.py')
            sys.argv=[str(file),*options.get(name,[])]
            runpy.run_path(str(file),run_name='__main__')
            return
    else:
        import probe27
        data=probe27.run(name,[SELECT])[SELECT]
    print(json.dumps(data,sort_keys=True,default=sorted))

def run(paid,n):
    import batch27
    jobs=list(dict(batch27.tasks(paid)))+['carry27','anatomy27','post27','approval27','coverage27','branch27',
        'paths27','reach27','transport27','owners27','dispatch27','earlier27','preserve27','scope27',
        'fresh27-approvals','fresh27-fabrics','fresh27-context','fresh27-events']
    def execute(name):
        with (v.LAB/('split-'+name+'.log')).open('wb') as log:
            raw=subprocess.check_output([sys.executable,'-IB',__file__,str(paid),'--one',name],stderr=log)
        actual=json.loads(raw)
        (v.LAB/('split-'+name+'.json')).write_bytes(raw)
        previous=v.c.read(v.HERE/'out'/(name+'.json'))
        if name in jobs[:85] and not name.startswith('kept-') or name.startswith('fresh27-'):
            previous=previous[ARM]
        def norm(y):
            if isinstance(y,dict):return {norm(k):norm(r) for k,r in y.items()}
            if isinstance(y,list):return [norm(r) for r in y]
            if isinstance(y,str):return y.replace(ARM,SELECT).replace(PIN,TARGET)
            return y
        expected=norm(previous)
        if isinstance(expected,dict) and expected.get('sha256')==TARGET and 'bytes' in expected:
            expected.update(v.c.info(v.variant(SELECT)))
        if name.startswith('kept-') and 'trial' in expected:
            arm=expected['trial'].get(SELECT,{})
            if 'bytes' in arm:arm.update(v.c.info(v.variant(SELECT)))
            expected['result_sha256']=sha256(json.dumps(expected['trial'],sort_keys=True).encode()).hexdigest()
        match=actual==expected
        record=dict(equal=match,sha256=sha256(json.dumps(actual,sort_keys=True).encode()).hexdigest())
        if not match:
            record['difference']=actual
        print(name,'same' if match else 'changed',file=sys.stderr,flush=True)
        return record
    with ThreadPoolExecutor(max_workers=n) as pool:
        result=dict(zip(jobs,pool.map(execute,jobs),strict=True))
    return dict(sha256=TARGET,reference=PIN,jobs=result)

if __name__=='__main__':
    paid=Path(sys.argv[1]).resolve()
    if sys.argv[2]=='--one':one(sys.argv[3],paid)
    else:print(json.dumps(run(paid,int(sys.argv[2])),sort_keys=True))
