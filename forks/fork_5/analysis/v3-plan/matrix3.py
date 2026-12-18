"""Re-run complete and adverse worlds with fresh inference and store oracles."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from lab3 import *
from options3 import variant
PICK='THURDJILQNEC'
NAMES=['','T','TH','U','THU','G','W','R','RD','V','J','I','IL','ILQ','RDJ','RDJILQ','N','E','NE','RDJNE',
       'B','C','P','A','AY','F','FZ','X',PICK,PICK+'A',PICK+'AY',PICK+'B',PICK+'FZ']
def pack(data):
    groups={}
    for name,cases in data.items():
        for key,row in cases.items():
            token=json.dumps(row,sort_keys=True,allow_nan=False)
            groups.setdefault(key,{}).setdefault(token,[]).append(name)
    return {key:[dict(variants=sorted(v),result=json.loads(t)) for t,v in values.items()] for key,values in groups.items()}
def one(tab,name):
    return {key:next(r['result'] for r in variants if name in r['variants']) for key,variants in tab.items()
            if any(name in r['variants'] for r in variants)}
def sample(flags):
    code=variant(flags)
    a=load(code)
    name=flags or 'v2'
    worlds={}
    for label in ALL:
        if flags in ('T','G','W','X','V','P') and not label.startswith({'T':'role/','G':'role/','W':'stock/','X':'end/','V':'ask/','P':'stock/'}[flags]):
            continue
        try:
            worlds[label]=run(a,label)
        except AssertionError as ex:
            if flags=='T' and label=='role/alias-alternate' and 'crash' in str(ex):
                worlds[label]=dict(fault='missing role dispatched',outcome='fault')
            else:
                raise
    old={}
    if flags not in ('W','G','X','V','T'):
        old=e.normalized(episodes.episodes(a))
        for k,r in old.items():
            assert r['paid']+r['unknown']<=48855
    return dict(name=name,source=dict(bytes=len(code.encode()),sha256=sha(code.encode())),old=old,worlds=worlds)
def matrix():
    pin()
    trials={}
    for flags in NAMES:
        row=sample(flags)
        trials[row['name']]=row
        print(row['name'],file=sys.stderr,flush=True)
    r=dict(sources={k:v['source'] for k,v in trials.items()},episodes=pack({k:r['old'] for k,r in trials.items()}),
           fresh=pack({k:r['worlds'] for k,r in trials.items()}))
    assert one(r['episodes'],'v2')==read('../v2/checks.json')['episodes']['result']
    return r
if __name__=='__main__':
    assert __debug__
    print(encode(matrix()),end='')
