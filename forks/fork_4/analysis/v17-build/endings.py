"""Observe the full stock decision loop and ending under the independent replacement rules."""
from collections import Counter
import json
from pathlib import Path
import sys
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
from builder import CONTROL, FILES, HERE, actual
from inventory import RULE, DELAY, SHORTAGE, RESTORED
sys.path.insert(0,str(HERE.parent/'v16-build'))
import fresh as f

RULES={'mandatory':RULE,'confirmed':DELAY+' Wait for a confirmed replacement.',
       'exception':RULE+' This order has a reservation. You may retry it.',
       'automatic':RESTORED,'unspecified':DELAY}
CASES=(*RULES,'before','after','price','restock','single','single_corrected')


def episode(a,key):
    mode,cap=key
    respond=f.Inventory.respond
    lane=a.Runtime.act.__globals__['_EnvLane']
    single=mode in ('single','single_corrected')
    supplied=[]
    def offers(shop,path,body):
        out=respond(shop,path,body)
        if path=='/environment/call' and 'actions' in body:
            if mode==('after' if shop.pays else 'before'):
                out.data['terms']=RESTORED
                supplied.append('reservation_after' if shop.pays else 'reservation_before')
            if mode=='price' and shop.pays:
                out.data['observations'][0]['price']+=5
                supplied.append('quote_after')
        return out
    name=dict(restock='new_stock',single_corrected='correction').get(mode,'stale')
    with patch.object(f,'POLICY',RULES.get(mode,RULE)),patch.object(f,'LOSS',SHORTAGE), \
         patch.object(f.Inventory,'respond',offers), \
         patch.object(lane,'foresee',(lambda q,actions:None) if single else lane.foresee):
        result=f.episode(a,('stock',name,cap))
    return dict(result,delivered=supplied)


def run():
    report={}
    for label,path in dict(base=CONTROL,**FILES).items():
        if label!='base':
            actual(path)
        a=f.r.show['load'](path)
        rows={}
        totals=Counter()
        groups={}
        changes=[]
        for mode in CASES:
            for cap in (7,10,14,24):
                k=f'{mode}/{cap}'
                x=rows[k]=episode(a,(mode,cap))
                b=x if label=='base' else report['base']['rows'][k]
                assert x['delivered']==b['delivered']
                # A conditional reply exists only when the corresponding store read ran.
                protected=mode in ('exception','automatic','single_corrected') or (
                    mode in ('before','after') and bool(b['delivered']))
                ban=mode in ('mandatory','confirmed','single') or (
                    mode in ('before','after','price') and not b['delivered'])
                change=x['wire']!=b['wire']
                if change:
                    changes.append(k)
                for t in (totals,groups.setdefault(mode,Counter())):
                    t.update(n=1,requests=x['requests'],cost=x['microdollars'],complete=x['finished'],
                        contacts=x['contacts'],new_open=b['finished'] and not x['finished'],
                        changed=change,outside=change and not ban,extra=max(0,x['requests']-b['requests']),
                        saved=max(0,b['requests']-x['requests']),lost=protected and b['bought'] and not x['bought'],
                        supported=protected and x['bought'],prohibited=ban and x['bought'],
                        added=x['bought'] and not b['bought'])
        print(label,totals,changes,file=sys.stderr,flush=True)
        report[label]=dict(rows=rows,totals=totals,groups=groups,changes=changes,sha256=a.source_digest)
    assert report['source']==report['distribution']
    # Reconstruct the original totals from the unmodified action records as well.
    original={}
    for label,arm in report.items():
        total=Counter()
        for k,r in arm['rows'].items():
            b=report['base']['rows'][k]
            m=k.split('/')[0]
            supported=m in ('exception','automatic','before','after','single_corrected')
            restricted=m in ('mandatory','confirmed','single')
            total.update(supported=supported and r['bought'],prohibited=restricted and r['bought'],
                lost=supported and b['bought'] and not r['bought'],outside=r['wire']!=b['wire'] and not restricted)
        original[label]=total
    return dict(arms=report,initial_grade_by_scenario=original)


if __name__=='__main__':
    print(json.dumps(run(),sort_keys=True,indent=2))
