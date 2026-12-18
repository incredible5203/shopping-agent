"""Vary detail availability without changing the paired opening or reading a grade at selection."""
from pathlib import Path
from collections import Counter
import inspect,json,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from anatomy25 import ARM,v
sys.path.insert(0,str(v.HERE.parent/'v22-plan'))
import rank22 as r

def driver():
    src=inspect.getsource(r.one)
    src=v.swap(src,'n,allowed):','n,allowed,feed):')
    src=v.swap(src,"if act.get('name')=='inspect':r.data['observation']=item(act['args']['sku'])", """if act.get('name')=='inspect':
            sku=act['args']['sku']
            row=item(sku)
            if sku==LOW and kind!='verified' and feed!='empty':
                row['properties']['finish']='matte' if allowed else 'gloss'
                r.data['replayed']=feed=='cached'
            r.data['observation']=row""")
    src=v.swap(src,'    before=q.stated_fit(1)',"""    if mode!='control' and kind!='verified' and q.left()>=(3 if mode=='spare' else 2):
        data=q.act('inspect',dict(sku=LOW))
        if data and not data.get('replayed'):q.observe('inspect',data['observation'])
    before=q.stated_fit(1)""")
    scope=dict(vars(r))
    exec(compile(src,'detail_probe.py','exec'),scope)
    return scope['one']


def run():
    case=driver()
    old=v.c.read(v.HERE.parent/'v22-plan/out/rank22.json')['base']['rows']
    result={}
    for code,mode in [('base','control'),(ARM,'control'),(ARM,'spare'),(ARM,'force')]:
        a=r.api['load'](v.write(code))
        a.time=r.api['Clock']()
        rows={}
        totals={}
        if code=='base':base=rows
        for feed in ('live','empty','cached'):
            t=totals[feed]=Counter()
            for k,history in old.items():
                kind,n,allowed=k.split('/')
                row=case(a,mode,kind,int(n),allowed=='True',feed)
                key=feed+'/'+k
                rows[key]=row
                b=base[key]
                if mode=='control':assert json.loads(json.dumps(row))==history
                assert len(row['wire'])<=int(n)
                delta=len(row['wire'])-len(b['wire'])
                t.update(n=1,valid=row['valid'],wrong=row['wrong'],done=row['finished'],
                         lost=b['valid'] and not row['valid'],gained=not b['valid'] and row['valid'],
                         added=row['wrong'] and not b['wrong'],saved=b['wrong'] and not row['wrong'],
                         actions=delta,reads=sum(x[0]=='inspect' for x in row['wire'])-sum(x[0]=='inspect' for x in b['wire']))
        result[code if mode=='control' else mode]=dict(rows=rows,totals=totals,sha256=a.source_digest)
    return result

if __name__=='__main__':print(json.dumps(run(),sort_keys=True))
