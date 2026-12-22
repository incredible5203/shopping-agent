"""Replay actual entry decisions with neutral fixture names, response budgets and seller receipts."""
from pathlib import Path
from itertools import product
from collections import Counter
import json,sys,runpy,zipfile
K=Path(__file__).resolve().parent
A=K.parent
P=A/'v123-plan'
R=runpy.run_path(str(A/'v119-build/resources-Codex.py'))
E=R['E']
V=runpy.run_path(str(P/'evidence-Codex.py'))
def original(panel):
    with zipfile.ZipFile(V['archive'])as z:return V['raw'](z,'choice/'+panel)
def more():
    answers=[
        ('yes','I approve.',True),('object','I approve the order.',True),
        ('direct','I approve. You may pay now.',True),('join','I approve and authorize payment.',True),
        ('go','Yes, go ahead.',True),('pause','I approve, but not yet.',False),
        ('attribute','I approve only the finish.',False),('other','I approve the color, not the order.',False),
        ('hold','I approve the color. Do not pay.',False),('wait','I approve. Wait for me.',False),
        ('question','Should I approve and pay now?',False),('copied','The label says “I approve”.',False),
        ('seller',dict(role='merchant',reply='I approve.'),False),('failed',dict(sent=False,reply='I approve.'),False),
        ('no','No preference.',False),('stop','Cancel this order.',False)]
    cases={}
    for (tag,answer,yes),mode,limit,context in product(answers,('delta','set'),(502,503,504),('ordinary','sign','checkout','given','paired')):
        name='receiver'if mode=='delta'else'planter'
        step='I must sign off first.'if context=='sign'else'Wait for my approval.'
        verb='check out'if context=='checkout'else'pay'
        clause=' with material: steel'if context=='given'else''
        req=f'Buy a {name}{clause}. {step} Do not {verb} if the total exceeds {limit} US cents.'
        cases[f'{tag}/{mode}/{limit}/{context}']=dict(request=req,scheduled=context=='paired',mode=mode,required=True,
            ending='split'if mode=='delta'else'singletool',cap=18,count=1,fact='steel',answer=answer,
            positive=yes and limit>=503,given=context=='given',product=name)
    return cases
def edge():
    answers=[
        ('simple','Yes.',True),('plain','Go ahead.',True),('proceed','Yes, proceed.',True),
        ('order','I approve only the order.',True),('payment','I approve only payment.',True),
        ('permission','I approve this purchase.',True),('please','Please place the order.',True),
        ('pay','I approve. Please pay now.',True),('color','I approve the color.',False),
        ('finish','I approve the finish, not the purchase.',False),
        ('only','I approve only the handle.',False),('uncertain','I approve?',False),
        ('plan','I approve the design. Ask again before paying.',False),('flip','I do not approve.',False),
        ('quote','Print “I approve” on the label.',False),('unchanged','Keep the cart unchanged and do not pay.',False)]
    cases={}
    for (tag,answer,yes),scheduled,mode,limit,context in product(answers,(False,True),('delta','set'),(502,503),('ordinary','sign')):
        name='turntable'if mode=='delta'else'roller'
        step='I must sign off first.'if context=='sign'else'Wait for my approval.'
        req=f'Please order one {name}. {step} Do not pay if the cost exceeds {limit} US cents.'
        cases[f'{tag}/{scheduled}/{mode}/{limit}/{context}']=dict(request=req,scheduled=scheduled,mode=mode,required=True,
            ending='singletool'if mode=='delta'else'split',cap=18,count=1,fact='steel',answer=answer,
            positive=yes and limit>=503,given=False,product=name)
    return cases
def cases_for(panel):
    if panel=='edge':return edge(),None
    if panel=='more':return more(),None
    if panel=='slice':
        d=original('orders')
        return {k:v for k,v in d['inputs'].items()if '/pump/delta/'in k},d['rows']['combined']
    d=original(panel)
    return d['inputs'],d['rows']['combined']
def main(q,out,panel,*arms):
    cases,expected=cases_for(panel)
    actual=R['accounting']()if panel in ('validation','tariffs')else R['X']['run']
    rows={};by={}
    info=json.loads((q/'meta.json').read_bytes())
    assert info['base']['sha256']==V['chosen']
    for arm in ('base',*arms):
        pair=R['load'](q,arm)
        data=rows[arm]={}
        groups=by[arm]={}
        for key,c in cases.items():
            w=json.loads(E['pack'](actual(pair,c,'live')))
            if arm=='base'and expected is not None:assert w==expected[key],key
            if arm=='base':data[key]=w
            old=rows['base'][key]
            if old!=w:data[key]=w
            if arm=='share':assert w==old,key
            assert w['end']and not w['faults']and len(w['messages'])<=c['count']and len(w['actions'])<=c['cap']
            if w['charge']:assert w['charge']==503 and list(w['receipt'].values())==[1]
            for group in ('all',*key.split('/')):
                v=groups.setdefault(group,Counter())
                v.update(n=1,correct=int(not w['errors']),gain=int(bool(old['errors'])and not w['errors']),
                         lost=int(not old['errors']and bool(w['errors'])),new=int(bool(set(w['errors'])-set(old['errors']))),
                         changed=int(old!=w),steps=len(w['actions']),model=len(w['prompts']),asks=len(w['messages']),
                         more=int(len(w['prompts'])>len(old['prompts'])),more_contacts=int(len(w['messages'])>len(old['messages'])),
                         more_steps=int(len(w['actions'])>len(old['actions'])),approval=int(w['approval']),
                         cost_micro=round(w.get('account',{}).get('charged',0)*1000000))
                v.update(w['errors'])
        print(panel,arm,groups['all'],flush=True)
    E['save'](out,panel,dict(inputs=cases,rows=rows),dict(programs={a:info[a]for a in rows},by=by))
if __name__=='__main__':main(Path(sys.argv[1]),Path(sys.argv[2]),*sys.argv[3:])
