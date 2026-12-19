"""Paired resource, price and order contrasts. Each arm uses the same shopper driver."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from core22 import *
import json,lzma
import reserve22,prices22,conditional21
from ablate21 import study

def save(key,d):
    dest=HERE/key
    dest.parent.mkdir(parents=True,exist_ok=True)
    data=(d if isinstance(d,str) else encode(normalize(d))).encode()
    if key.endswith('.xz'):data=lzma.compress(data,preset=2)
    dest.write_bytes(data)
def read(key):
    data=(HERE/key).read_bytes()
    if key.endswith('.xz'):data=lzma.decompress(data)
    if key.endswith('.csv'):return data.decode()
    return json.loads(data)
def check(path,value,record):
    if record:save(path,value)
    assert read(path)==normalize(value)

def experiment(label,source):
    probe,arms=(reserve22,('impatient','wide','two','last','simple')) if label=='reserve' else (
        prices22,('digits','all','inclusive','strict','same'))
    data={'v21':probe.run(source)}
    summary={}
    if label=='prices':
        prior=conditional21.run(source)
        assert prior==runs.expected('condition')
        corrected=prices22.rescore(prior)
        summary['correction']=study(prior,corrected)
    for arm in arms:
        code=probe.apply(room(),arm)
        assert len(code.encode())<900000
        d=probe.run(code)
        data[arm]=d
        details=study(data['v21'],d)
        summary[arm]=dict(sha256=sha(code.encode()),bytes=len(code.encode()),fresh=details)
        if label=='prices':
            other=conditional21.run(code)
            summary[arm]['older']=study(corrected,prices22.rescore(other))
            data['condition-'+arm]=other
        print(label,arm,details['before'],details['after'],len(details['loss']),len(details['new_bad']),flush=True)
    return normalize(summary),normalize(data)

if __name__=='__main__':
    assert __debug__ and Path.cwd()==ROOT
    for label in ('prices','reserve'):
        if label not in sys.argv:continue
        source=b.source('agent.py' if '--pilot' in sys.argv else 'agent_v21.py')
        results,rows=experiment(label,source)
        if '--pilot' in sys.argv:continue
        for suffix,d in [('.json',results),('.json.xz',rows)]:check(label+'22'+suffix,d,'--record' in sys.argv)
