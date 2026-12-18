"""Does rejecting unsupported material and accessory claims also reject truthful shorthand?"""
from collections import Counter
import json
from pathlib import Path
import sys
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
import terms18 as t

v,ARM=t.v,t.ARM
MATERIAL='I found a green {} bowl at 26 GBP. Would you like it?'
CASES={
    'plain':('ceramic','The green bowl costs 26 GBP. Do you want it?',True),
    'true':('steel',MATERIAL.format('steel'),True),
    'untrue':('ceramic',MATERIAL.format('steel'),False),
    'reverse':('steel',MATERIAL.format('ceramic'),False),
    'family':('steel',MATERIAL.format('metal'),True),
    'subtype':('stainless steel',MATERIAL.format('steel'),True),
    'finish':('ceramic',MATERIAL.format('glossy'),True),
    'form':('ceramic',MATERIAL.format('round'),True),
    'bonus':('ceramic','The green bowl costs 26 GBP and includes a free cup. Do you want it?',False),
    'no_bonus':('ceramic','The green bowl costs 26 GBP. Do you need a free cup?',True),
    'correction':('ceramic','The green bowl is ceramic, not steel. It costs 26 GBP. Do you want it?',True),
    'other':('ceramic','I found a green bowl at 26 GBP. Would you like a steel bowl instead?',True),
}


def trial(arm):
    if arm in ('base',ARM):
        return v.variant(arm)
    source=v.variant(ARM)
    start="          claim=proposal.strip()"
    guard=r"""
          attr=re.fullmatch(r'i found a '+re.escape(row['color'])+r' ([a-z]+) '+re.escape(row['title'])+r' at '+money+r'[.] would you like it[?]',claim,re.I)
          if attr and attr[1].casefold()!=str(row.get('material')).casefold():break
          if re.fullmatch(r'the '+subject+r' costs '+money+r' and includes a free [a-z]+[.] do you want it[?]',claim,re.I):break"""
    if arm=='known':
        guard=guard.replace("if attr and attr[1]","if attr and attr[1].casefold() in ('metal','steel','ceramic','glass','wood') and attr[1]")
    if arm=='accessory':
        guard='\n'+guard.splitlines()[-1]
    return v.swap(source,start,start+guard)


def run():
    report={}
    for arm in ('base',ARM,'any','known','accessory'):
        source=trial(arm)
        path=v.LAB/('claims-'+arm+'.py')
        path.write_text(source)
        a=t.m.f.r.show['load'](path)
        groups={}
        totals=Counter()
        rows={}
        if arm=='base':
            base=rows
        for tag,(material,text,valid) in CASES.items():
            for cap in (4,6,22):
                for messages in (1,3):
                    key=f'{tag}/{cap}/{messages}'
                    q=t.m.f.Shop(a,messages=messages,limit=cap,choice='Please select the green bowl.')
                    q.rows[0].update(sku='BOWL-55',title='Bowl',category='bowls',price=26,currency='GBP',
                                     color='green',material=material)
                    q.query=q.query.replace('mug','bowl')
                    q.proof=q.duties[0]['step']=q.proof.replace('mug','bowl')
                    with patch.dict(q.infer.__globals__,DISPLAY=text):
                        result=q.run()
                    sent=text in q.questions
                    x=rows[key]=dict(sent=sent,bought=result['bought'],complete=result['finished'],
                        contacts=len(q.questions),wire=t.m.f.digest(q.wire),calls=result['requests'])
                    b=base[key]
                    for stat in (totals,groups.setdefault(tag,Counter())):
                        stat.update(n=1,supported=valid and x['bought'],bad_text=not valid and sent,
                            unsupported=not valid and x['bought'],dropped=valid and b['sent'] and not sent,
                            lost=valid and b['bought'] and not x['bought'],completed=x['complete'],
                            changed=x['wire']!=b['wire'],extra=max(0,x['calls']-b['calls']),
                            saved=max(0,b['calls']-x['calls']))
        report[arm]=dict(groups=groups,totals=totals,rows=rows,**v.c.info(source))
    return dict(arms=report,inputs=t.m.f.digest(CASES))


if __name__=='__main__':
    print(json.dumps(run(),sort_keys=True,indent=2))
