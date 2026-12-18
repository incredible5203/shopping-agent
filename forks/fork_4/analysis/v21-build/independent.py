"""Fresh public-entry stores and additional payment widths on the corrected files."""
from collections import Counter
import inspect
import json
from pathlib import Path
import sys
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
from builder import CONTROL, FILES, HERE, actual, v
import entry21 as e
sys.path.insert(0,str(HERE.parent/'v20-build'))
import checkout20 as x

RECEIPTS={
    'pending':('block',dict(notice='Your transfer is awaiting confirmation. Please do not resubmit.')),
    'new_unit':('block',dict(ok=False,message='Total increased! The new total is 8.33 BRL.')),
    'more':('block',dict(ok=False,notice='Price increased. New total: 14.25 USD.')),
    'again':('retry',dict(message='No transfer was made. You may try again now.')),
    'retracted':('retry',dict(ok=False,message='Total increased. New total is 12 SGD. Correction. Still 11 USD, retry now.')),
    'lower':('preserve',dict(ok=False,notice='Price changed. New total is 8.33 USD.')),
    'non_unit':('preserve',dict(ok=False,notice='Price changed. New total is 12 per.')),
}
PAY=[(tag,'first'+str(w),n,'') for w in (7,11,13,16) for tag in RECEIPTS for n in (5,9)]
PAY+=[('pending','first'+str(w),9,edit) for w in (7,11) for edit in x.EDITS]
PAY+=[(tag,shape,9,'') for shape in ('old_ask','cached_pay') for tag in ('pending','again')]
STORES=[(kind+'_'+grade,n) for kind in ('opening','reply','partial','insist','choose')
        for grade in ('fit','long') for n in (6,13)]
ALT='MX-263'

class Countertop(e.Market):
    def __init__(self,a,case,limit):
        super().__init__(a,case,limit)
        self.query=self.query.replace('"coating"','"glaze"').replace('"stone"','"Satin"')
        self.record['properties']={'glaze':'satin' if case.endswith('fit') else 'Satin Ice',
                                   'base':'stoneware','depth':'75 mm'}
        if case.startswith(('insist','choose')):
            self.rows.append(dict(self.record,sku=ALT,title='Other mug',properties={'glaze':'SATIN'}))
    def infer(self,body):
        got=super().infer(body)
        if self.requests[-1]=='brief':
            data=json.loads(got['content'])
            data['items']=data['items'][:1]
            got['content']=json.dumps(data)
        if self.requests[-1]=='loop' and self.inspected:
            sku=ALT if self.case.startswith('choose') else e.api['ITEM']
            name,args=('checkout',{}) if self.cart else ('set_quantity',dict(sku=sku,qty=1))
            got['tool_calls'][0]['function']=dict(name=name,arguments=json.dumps(args))
        return got
    def respond(self,path,body):
        act=body.get('action') or {}
        if act.get('name')=='inspect' and act['args']==dict(sku=ALT):
            assert body['step']==len(self.wire)+1 and self.rows[-1]['sku']==ALT
            self.wire.append(['inspect',act['args']])
            return e.api['response'](dict(step=body['step'],finished=False,replayed=False,observation=self.rows[-1]))
        obj=super().respond(path,body)
        if self.reply and (body.get('action') or {}).get('name')=='ask':
            self.answers[-1]='For mugs, I want glaze exactly "Satin".'
            obj.data['observation']=dict(value=self.answers[-1])
        return obj

def stores(path):
    a=e.api['load'](path)
    rows={}
    with patch.object(e,'Market',Countertop):
        for case,n in STORES:
            r=rows[f'{case}/{n}']=e.record(a,case,n)
            skus=[args['sku'] for name,args in r['wire'] if name=='set_quantity']
            r['valid']=bool(r['bought'] and len(skus)==1 and (skus==[ALT] or case.endswith('fit')))
            r['wrong']=r['bought'] and not r['valid']
            assert len(r['answers'])<=int(case.startswith('reply'))
    return rows

def payments(path):
    a=x.d.f.load(path)
    text=v.swap(inspect.getsource(x.episode),'.get(shape,8)',".get(shape,int(shape[5:]) if shape.startswith('first') else 8)")
    text=v.swap(text,"('list_designs','list_origins','list_sizes','list_labels')","tuple('option_'+str(i) for i in range(12))")
    scope=x.__dict__.copy()
    exec(compile(text,'new_widths.py','exec'),scope)
    rows={}
    with patch.dict(x.REPLIES,RECEIPTS):
        for tag,shape,n,edit in PAY:
            r=rows[f'{tag}/{shape}/{n}/{edit or "direct"}']=scope['episode'](a,(tag,shape,n,edit))
            r['valid']=r['repeat'] and r['grade']=='retry'
            r['wrong']=r['repeat'] and r['grade']=='block'
    return rows

def run():
    data={}
    for label,path in dict(v20=CONTROL,**FILES).items():
        if label!='v20':actual(path)
        item=data[label]=dict(sha256=v.c.info(path.read_text())['sha256'])
        for group,fn,done,requests in [('payment',payments,'complete','calls'),('stores',stores,'finished','requests')]:
            rows=fn(path)
            item[group]=dict(rows=rows,totals=Counter())
            if label!='v20':actual(path)
            for k,r in rows.items():
                b=data['v20'][group]['rows'][k]
                item[group]['totals'].update(n=1,valid=r['valid'],wrong=r['wrong'],done=r[done],
                    lost=b['valid'] and not r['valid'],added=r['wrong'] and not b['wrong'],
                    opened=b[done] and not r[done],changed=r['wire']!=b['wire'],
                    calls=r[requests],extra=max(0,r[requests]-b[requests]))
    assert data['source']==data['distribution']
    return dict(arms=data,inputs=x.d.digest([RECEIPTS,PAY,STORES]))

if __name__=='__main__':print(json.dumps(run(),sort_keys=True))
