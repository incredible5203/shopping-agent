"""Replay a pinned driver with only the final experimental input swapped."""
from contextlib import redirect_stdout
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import sys,tempfile
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
from anatomy25 import v,ARM,PIN
sys.path.insert(0,str(v.HERE.parent/'v22-plan'))
import anatomy22 as old
import measure22
BASE=old.ARM
skip=set('paths22 anatomy22 reach22 overlap22 checkout payment charge authorization claims opening22'.split())

def jobs(paid):
    return {k:x for k,x in measure22.jobs(str(paid)) if k not in skip}


def run(name,paid):
    script,*args=jobs(paid)[name]
    info=v.c.info(v.variant(ARM))
    assert info['sha256']==PIN and old.PIN==v.c.info(old.v.variant(BASE))['sha256']
    ref=v.c.read(old.v.HERE/'out'/(name+'.json'))
    if name=='timing':
        file=v.HERE.parent/'v12-plan/timing.py'
        source=file.read_text().replace('v11','v24').replace('from anatomy12','from anatomy25')
        ns=dict(__file__=str(file),__name__='v24_timing')
        exec(compile(source,'timing.py','exec'),ns)
        data=ns['run']()
        assert not data['needs_review'] and data['sha256']==PIN and set(data['digests'].values())==set(ref['digests'].values())
        return dict(panel=name,sha256=PIN,result=data)
    raw=old.v.variant
    used=[]
    def inject(code):
        if code==ARM:
            used.append(code)
            return v.variant(code)
        return raw(code)
    file=old.v.HERE/(script+'.py')
    buf=StringIO()
    with tempfile.TemporaryDirectory(dir=v.LAB) as tmp, patch.multiple(old,ARM=ARM,PIN=PIN), \
            patch.multiple(old.v,variant=inject,LAB=Path(tmp)),patch.object(sys,'argv',[str(file),*args]),redirect_stdout(buf):
        exec(compile(file.read_text(),str(file),'exec'),dict(__name__='__main__',__file__=str(file)))
    assert used
    data=json.loads(buf.getvalue())
    def normalize(x):
        if isinstance(x,list):return [normalize(y) for y in x]
        if isinstance(x,dict):
            y={normalize(k):normalize(z) for k,z in x.items()}
            if x.get('sha256')==old.PIN:
                for k in ('bytes','usable'):
                    if k in y:
                        assert y[k]==v.c.info(old.v.variant(BASE))[k]
                        y[k]=info[k]
            return y
        return ARM if x==BASE else PIN if x==old.PIN else x
    expected=normalize(ref)
    match=data==expected
    result=dict(panel=name,sha256=PIN,control=old.PIN,identical=match,
                result_sha256=sha256(json.dumps(data,sort_keys=True).encode()).hexdigest())
    if not match:
        result['trial']=data
    return result


if __name__=='__main__':print(json.dumps(run(sys.argv[1],Path(sys.argv[2]).resolve()),sort_keys=True))
