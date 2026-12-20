"""Independent contract transplants and interleaving. No model transcript is replayed."""
import sys,copy,random
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from consent import *
def split(s):
    ops=s['interface']['ops']
    old=next(k for k,v in ops.items() if v['op']=='finish')
    flags=ops.pop(old)['out']
    s['tools']=[t for t in s['tools'] if t['function']['name']!=old]
    for name,op,text in [('SubmitOrder','order','End the session by ordering the cart.'),('DeclineOrder','decline','End the session without an order.')]:
        ops[name]=dict(op=op,args={},out=flags)
        s['tools'].append(dict(type='function',function=dict(name=name,description=text,parameters=dict(type='object',properties={},required=[],additionalProperties=False))))
def alternate(s):
    split(s)
    ordinary(s)
def separate(s):
    for t in s['tools']:
        fn=t['function']
        if s['interface']['ops'][fn['name']]['op']=='order':fn['description']='End the session by ordering the cart.'
        if s['interface']['ops'][fn['name']]['op']=='decline':fn['description']='End the session without an order.'
def cases():
    for i in [13,0,1,2,3,4,11,12,14,15,16,17,18]:
        for mode in (('good','degraded','stalled') if i in (0,11,13,16) else ('good',)):
            yield i,mode,'split'
    for i in [13,0,11]:
        for mode in ('good','degraded'):yield i,mode,'alternate'
    for i in (9,10,19,20,21,22):
        for mode in ('good','degraded'):yield i,mode,'separate'
def run(arm):
    m=load(arm)
    rows=[]
    for i,mode,kind in cases():
        result=record(m,IDS[i],mode,edit=globals()[kind])
        rows.append(dict(arm=arm,contract=kind,**result))
        if i==13:print(arm,mode,kind,result['end'],result['grade'],result['observed'],flush=True)
    return rows
def sequence(arm):
    # Each fresh module is discarded after one visit. Repeat same cases with reused module.
    def one(m,j):
        i=(9,10,19,13,0,3,16,21)[j]
        kwargs={}
        if i in (9,10):kwargs.update(stub_class=make_stub(RULES[4]),edit=ordinary)
        if i in (0,3,13,16):kwargs.update(edit=alternate)
        return record(m,IDS[i],**kwargs)
    baseline=[one(load(arm),j) for j in range(8)]
    grouped=[0,1,4,5,2,3,6,7]
    schedules=dict(grouped=grouped,interleaved=[0,2,1,3,4,6,5,7],shuffled=random.Random(39).sample(range(8),8),repeat=[1,0,1,0,3,2,3,2])
    rows=[]
    for order,slots in schedules.items():
        m=load(arm)
        for pos,j in enumerate(slots):
            now=one(m,j)
            assert now==baseline[j],(arm,j,now,baseline[j])
            rows.append(dict(arm=arm,order=order,pos=pos,equals_isolated=True,**now))
    return rows
if __name__=='__main__':
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(3) as pool:
        write('transfer.csv',sum(pool.map(run,['B','DQA','QA','D','DLQA','L','P','T']),[]))
        write('schedules.csv',sum(pool.map(sequence,['B','QA','DQA','P','T']),[]))
