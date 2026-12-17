"""Build the isolated checkout. The caller must supply a new destination."""
import argparse
from hashlib import sha256
from pathlib import Path
import runpy

ROOT=Path(__file__).resolve().parent
PARENT='2a7e0061b98e589f43812a4d013662f0c3dc6bceb3f1a04c624ee6f84d660ddc'
STEPS={'N':('common','consolidate'),'A':('amount','apply'),'B':('duty','apply'),'Q':('basket','quantity'),
       'C':('discovery','apply'),'D':('basket','objective'),'E':('requested','apply'),'R':('refresh','apply')}


def measure(s,label):
    raw=s.encode('utf-8')
    print(label,len(raw),sha256(raw).hexdigest(),flush=True)
    assert len(raw)<900000
    compile(s,label,'exec')
    return raw


def build(path,stage):
    raw=path.read_bytes()
    assert __debug__ and sha256(raw).hexdigest()==PARENT
    s=raw.decode()
    measure(s,'parent')
    s=runpy.run_path(str(ROOT/'common.py'))['apply'](s)
    data=measure(s,'common')
    if stage=='neutral':
        return data
    assert stage and stage==''.join(k for k in STEPS if k in stage)
    if 'R' in stage and 'Q' not in stage:
        raise ValueError('Refresh requires the quantity check')
    for k in stage:
        mod,fn=STEPS[k]
        s=runpy.run_path(str(ROOT/(mod+'.py')))[fn](s)
        data=measure(s,k)
    return data


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('parent',type=Path)
    p.add_argument('output',type=Path)
    p.add_argument('--stage',default='NABQCDER')
    a=p.parse_args()
    data=build(a.parent,a.stage)
    a.output.parent.mkdir(exist_ok=True,parents=True)
    with a.output.open('xb') as f:
        f.write(data)
