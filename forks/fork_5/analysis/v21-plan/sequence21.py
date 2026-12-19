"""Launch independent episodes in grouped, reversed and alternating order on a reused module."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial21 import *
import trace19, shops, cases17
from itertools import zip_longest

SECTIONS=(
 ('store/standard/straight','store/separate/no-contact','store/combined/pending','store/neutral/reverse'),
 ('goods/table/shared/both','goods/parts/shared/swap','goods/table/mixed/opposite','goods/clothing/mixed/named'),
 ('offer/pair/reverse/high','offer/legacy/expired/sold','offer/decide/locked/live','offer/legacy/negative/live'),
 ('money/decide/automatic/prefix/live','money/pair/reserved/immediate/live',
  'money/legacy/driver/later/live','money/pair/automatic/zero2/live'),
 ('reserve/decide/stock/post/priced','reserve/pair/price/post/sold',
  'reserve/legacy/price/post/priced','reserve/pair/stock/post/sold'))
def one(a,key):
    kind,rest=key.split('/',1)
    if kind=='store':row=shops.one(a,rest)
    if kind=='goods':row=products20.one(a,*rest.split('/'))
    if kind=='offer':row=refresh20.entry(a,'offers',refresh20.Live,rest)
    if kind=='reserve':row=locks21.entry(a,rest)
    if kind=='money':
        with patch.dict(fee20.TERMS,{**fee21.BILLED,**fee21.FREE}):
            row=refresh20.entry(a,'cost',fee20.Billed,rest)
    assert row['paid']<=48855 and len(row['terminal'])<=1
    return normalize(row)
def schedule(code):
    grouped=sum(SECTIONS,())
    interleaved=sum(zip(*SECTIONS),())
    plans=dict(grouped=grouped,reverse=grouped[::-1],interleaved=interleaved,
        uneven=interleaved[:5]+grouped[:4]*3+interleaved[5:]+grouped[-4:])
    alone={k:one(ex.load(code),k) for k in grouped}
    timeline={}
    for lane,keys in plans.items():
        a=ex.load(code)
        rows=[one(a,k) for k in keys]
        assert all(r==alone[k] for r,k in zip(rows,keys)),(lane,[k for k,r in zip(keys,rows) if alone[k]!=r])
        timeline[lane]=dict(order=keys,steps=sum(v['steps'] for v in rows),
            micro=sum(v['paid'] for v in rows),pending=sum(not v['end'] and bool(v['terminal']) for v in rows))
    return normalize(dict(alone=alone,plans=timeline))

def traces(arm):
    code=variant(arm)
    a=ex.load(code)
    changed=read('data/'+arm+'/compare.json.xz')['changed']
    result={}
    with patch.object(trace19,'WATCH',set(changed)):
        for key in ('goods/table/mixed/opposite','money/decide/automatic/prefix/live',
                    'reserve/pair/price/post/sold','reserve/decide/stock/post/priced',
                    'reserve/legacy/price/post/priced','store/standard/straight'):
            result[key]=trace19.trace(lambda:one(a,key),'agent_main')
        result['answer']=trace19.trace(lambda:cases17.episode(a,'plain',('Indigo if free.','indigo','red','indigo',[]),'T'),'fixture')
        result['shelf']=trace19.trace(lambda:trial20.profile20.sample(a,'kitchen','single','sparse','other'),'fixture')
    visited=set().union(*(row['events'] for row in result.values()))
    assert visited==set(changed),set(changed)-visited
    return normalize(result)
if __name__=='__main__':
    assert __debug__ and Path.cwd()==ROOT
    for arm in sys.argv[1:]:
        if arm=='--record':continue
        for key,fn in [('sequence',lambda:schedule(variant(arm))),('events',lambda:traces(arm))]:
            if key=='events' and arm=='v20':continue
            dest='data/'+arm+'/'+key+'.json.xz'
            result=fn()
            if '--record' in sys.argv:save(dest,result)
            assert read(dest)==result
            print(arm,key,len(result),flush=True)
