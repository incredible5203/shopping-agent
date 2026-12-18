"""Independent paired displays. Retain the deliberately out-of-scope misses."""
from collections import Counter
import json
from pathlib import Path
import sys
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
from compare19 import ARM,v
sys.path.insert(0,str(v.HERE.parent/'v18-build'))
import shopper as s

ATTR='I have a black {} desk fan for 43 NZD! Do you want it?'
GIFT='The black desk fan costs 43 NZD and comes with a free travel case. Would you like it?'
CASES={
    'true':('steel',ATTR.format('steel'),True,{}),
    'finish':('steel',ATTR.format('matte'),True,dict(finish='matte')),
    'shape':('steel',ATTR.format('round'),True,dict(shape='round')),
    'metal':('aluminium',ATTR.format('metal'),True,{}),
    'spelling':('aluminum',ATTR.format('aluminium'),True,{}),
    'stainless':('stainless steel',ATTR.format('steel'),True,{}),
    'ceramic':('ceramic',ATTR.format('ceramic'),True,{}),
    'incompatible':('stainless steel',ATTR.format('ceramic'),False,{}),
    'reverse':('ceramic',ATTR.format('aluminum'),False,{}),
    'gift':('steel',GIFT,False,{}),
    'included':('steel',GIFT,True,dict(included=['travel case at no additional cost'])),
    'question':('steel','The black desk fan costs 43 NZD. Would you like a free case?',True,{}),
    'correction':('steel','The black desk fan is steel, not ceramic. It costs 43 NZD. Do you want it?',True,{}),
    'other_material':('wood',ATTR.format('plastic'),False,{}),
    'extra_detail':('steel','The black desk fan costs 43 NZD and includes free shipping. Do you want it?',False,{}),
    'unstated_currency':('ceramic',ATTR.format('steel'),False,dict(currency=None)),
}


def run():
    report={}
    for arm in ('base','X','M','A','AM',ARM):
        a=s.api['load'](v.write(arm))
        rows={}
        totals=Counter()
        if arm=='base':
            base=rows
        for tag,(material,text,valid,extra) in CASES.items():
            for cap in (4,7):
                for messages in (1,3):
                    key=f'{tag}/{cap}/{messages}'
                    q=s.Shop(a,messages=messages,limit=cap,choice=s.GO)
                    q.query=q.query.replace('mug','desk fan')
                    q.proof=q.duties[0]['step']=q.proof.replace('mug','desk fan')
                    q.rows[0].update(s.FAN,material=material)
                    q.rows[0].update(extra)
                    if extra.get('currency','NZD') is None:
                        del q.rows[0]['currency']
                    with patch.dict(q.infer.__globals__,DISPLAY=text):
                        r=q.run()
                    assert round(r['usd']*1e6)==r['requests']*150
                    x=rows[key]=dict(valid=valid,sent=text in q.questions,bought=r['bought'],complete=r['finished'],
                                      calls=r['requests'],wire=s.digest(q.wire),edit=bool(q.cart))
                    b=base[key]
                    totals.update(n=1,supported=valid and x['bought'],unsupported=not valid and x['bought'],
                        lost=valid and b['bought'] and not x['bought'],bad_text=not valid and x['sent'],
                        complete=x['complete'],edits=not valid and x['edit'],changed=x['wire']!=b['wire'],
                        new_unsafe=not valid and x['bought'] and not b['bought'],
                        extra=max(0,x['calls']-b['calls']),saved=max(0,b['calls']-x['calls']))
        report[arm]=dict(totals=totals,rows=rows,**v.c.info(v.variant(arm)))
    return dict(arms=report,inputs=s.digest([CASES,s.FAN,s.GO]))


if __name__=='__main__':
    print(json.dumps(run(),sort_keys=True,indent=2))
