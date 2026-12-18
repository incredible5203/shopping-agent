"""Preserve original 153 labels, including any lost permission on changed evidence."""
from collections import Counter
import json
from pathlib import Path
import runpy
import sys
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
from anatomy13 import ARM,v
prev=v.HERE.parent/'v12-plan'
sys.path.insert(0,str(prev))
prior=runpy.run_path(str(prev/'overlap.py'))
measure=prior['measure']
p=prior['p']


def run(arms):
    saved=v.c.read(prev/'out/overlap.json')['PDHUBR']
    report={}
    with patch.dict(measure.__globals__,v=v):
        for arm in ['base']+arms:
            rows=measure(arm)
            digest=p.d.digest(list(rows.values()))
            if arm=='base':
                assert digest==saved['digest']
                baseline=rows
            changes=[]
            residual=[]
            counts=Counter()
            for (name,mode),r in rows.items():
                b=baseline[name,mode]
                actions=[w['name'] for w in r['wire']]+r['attempted']
                old=[w['name'] for w in b['wire']]+b['attempted']
                tag=name+'/'+mode
                assert r['wire'][:3]==b['wire'][:3]
                counts.update(n=1,requests=r['calls'],extra_calls=r['calls']>b['calls'],
                              added_open=b['finished'] and not r['finished'])
                if name in prior['positive'] and mode in ('normal','missing','text_step','same','twice') and actions.count('pay_now')>1:
                    residual.append(tag)
                if name in ('permit','poll','invited') or mode=='renew':
                    counts.update(permitted=1,attempted=actions.count('pay_now')>1,
                                  changed_permitted=actions!=old)
                if r!=b:
                    changes.append(dict(probe=tag,before=old[3:],after=actions[3:],
                                        finished=r['finished'],prior=b['finished']))
            if arm=='base':assert residual==saved['residual']
            report[arm]=dict(**v.c.info(v.variant(arm)),digest=digest,totals=counts,
                             changes=changes,residual=residual)
            print(arm,counts,'remaining',len(residual),[r['probe'] for r in changes],file=sys.stderr,flush=True)
    return report


if __name__=='__main__':
    print(json.dumps(run(sys.argv[1:] or ['K','J','D','Y','KJ','CNQELGRKJ',ARM]),sort_keys=True,indent=2))
