"""Carry forward both frozen v20 suites and vary only unrelated tool width or the payment unit."""
from collections import Counter
import json,sys,inspect
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
import candidate26 as v
from anatomy26 import ARM
sys.path.insert(0,str(v.HERE.parent/'v20-build'))
import checkout20 as x

def run():
    old=v.c.read(v.HERE.parent/'v25-plan/out/width25.json')['arms']['SPAGDBYKRNQHT']
    src=inspect.getsource(x.episode)
    src=v.swap(src,'.get(shape,8)',".get(shape,int(shape[5:]) if shape.startswith('first') else 8)")
    src=v.swap(src,"('list_designs','list_origins','list_sizes','list_labels')","tuple('facet_'+str(i) for i in range(8))")
    api=x.__dict__.copy()
    exec(compile(src,'width_trial.py','exec'),api)
    episode=api['episode']
    keys=[(unit,'first'+str(w),limit,'') for w in (6,7,9,10,12) for limit in (4,7)
          for unit in ('MXN','BRL','PLN','SGD','HKD','ZAR','net','tax','charge','invited','review_ended','discount')]
    params={unit:('preserve' if unit in ('net','tax') else 'block',dict(ok=False,notice='The price changed. New total is 11 '+unit+'.')) for unit in ('MXN','BRL','PLN','SGD','HKD','ZAR','net','tax')}
    arms={}
    for arm in ('base',ARM):
        a=x.d.f.load(v.write(arm))
        rows={}
        totals=Counter()
        diffs={}
        with patch.dict(x.REPLIES,params):
            for key in keys:
                tag,shape,n,edit=key
                k='/'.join([shape,tag,str(n),edit or 'direct'])
                t=rows[k]=episode(a,key)
                b=t if arm=='base' else base[k]
                assert t['wire'][:3]==b['wire'][:3]
                totals.update(adverse=t['grade']=='block' and t['repeat'],valid=t['grade']=='retry' and t['repeat'],
                        gained=t['grade']=='block' and b['repeat'] and not t['repeat'],
                        lost=t['grade']=='retry' and b['repeat'] and not t['repeat'],
                        added=t['grade']=='block' and not b['repeat'] and t['repeat'],
                        other=t['grade']=='preserve' and t['wire']!=b['wire'])
                totals.update(n=1,requests=t['calls'],extra=max(t['calls']-b['calls'],0),saved=max(b['calls']-t['calls'],0),
                              changed=t['wire']!=b['wire'],done=t['complete'],opened=b['complete'] and not t['complete'])
                if b['wire']!=t['wire'] or b['calls']!=t['calls']:
                    diffs[k]=dict(before=b['wire'][3:],after=t['wire'][3:],calls=t['calls']-b['calls'])
        if arm=='base':base=rows
        changes={}
        for k,r in rows.items():
            first=base[k]
            if r==first:continue
            assert set(r)==set(first) and dict(r,seen=[])==dict(first,seen=[])
            assert len(r['seen'])==len(first['seen'])
            pairs=[]
            for j,(b,t) in enumerate(zip(first['seen'],r['seen'])):
                if b==t:continue
                assert not b['pending'] and t==dict(b,pending=True)
                pairs.append(j)
            changes[k]=pairs
        arms[arm]=dict(pending=changes,totals=totals,sha256=a.source_digest,delta=diffs,observations=x.d.digest(rows))
    assert arms['base']['observations']==old['observations']
    assert arms['base']['observations']==arms[ARM]['observations']
    return dict(arms=arms,inputs=x.d.digest([keys,params]))

if __name__=='__main__':print(json.dumps(run(),sort_keys=True))
