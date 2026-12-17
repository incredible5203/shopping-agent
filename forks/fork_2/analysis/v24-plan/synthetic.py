from pathlib import Path
import runpy,sys,json,contextlib,io
here=Path(__file__).parent
lib=runpy.run_path(str(here/'questions.py'))
F=lib['F'];ranking=lib['ranking']
sys.argv=['lead_choice.py',str(lib['source']),'--seeds','1']
with contextlib.redirect_stdout(io.StringIO()) as stream:
    fixtures=runpy.run_path(str(F/'analysis/v24-build/lead_choice.py'))
synthetic=fixtures['synthetic']
m=fixtures['m']
assert m.Loom.offer_choices.__globals__ is vars(m)
stats=[]
def probe(*a,**kw):
    if kw.get('key') and getattr(kw['key'],'__qualname__','').endswith('offer_choices.<locals>.rank'):
        orig=max(*a,**kw)
        after=ranking(*a,**kw)
        stats.append([orig,after])
    return ranking(*a,**kw)
forms=('can','bottle','carton')
original={row['case']:row for row in map(json.loads,stream.getvalue().splitlines()) if row.get('group')=='synthetic'}
for arm in ['built','coverage']:
 if arm=='coverage':m.max=probe
 outcomes=[]
 for title,values,params in [
    ('plural',('can','cans','can'),{}),
    ('glass',('glass','glasses','glass'),{}),
    ('series',('series','serie','series'),{}),
    ('size',('S','M','L'),dict(key='size type')),
    ('explicit size',('S','M','L'),dict(key='size type',duty='explicit',answer='M please.')),
    ('count',('1 can','2 cans','3 cans'),{}),
    ('sold',('can','cans','glass'),dict(stock=False)),
    ('insufficient',('can','cans','glass'),dict(stock=1,qty=2)),
    ('multi',forms,dict(multi=True)),
    ('no obligation',forms,dict(duty='')),
    ('missing values',('none','unknown','bottle'),dict(sparse=3)),
    ('rare count',forms,dict(sparse=3)),
    ('form response',forms,dict(sparse=3,answer='Bottle please.'))]:
    got=synthetic(values,**params)
    ref=original[title]
    ok=got['order']==('bought',ref['expected']) and len(got['question'])==int(title!='no obligation')
    same=got['question']==ref['question']
    if arm=='built':assert same and ok
    outcomes.append((ok,same))
    if not same:print(json.dumps(dict(arm=arm,case=title,ok=ok,question=got['question'],before=ref['question'],order=got['order'])))
 print(json.dumps(dict(arm=arm,total=len(outcomes),passed=sum(x for x,y in outcomes),same_prompt=sum(y for x,y in outcomes),rank_calls=len(stats))))
# Keep each shopper's response rule stable, including when a different topic is shown.
for arm in ['built','coverage']:
 if arm=='coverage':m.max=probe
 elif hasattr(m,'max'):del m.max
 results=[]
 for sparse in (2,3):
  for key,answer,expected in [('pack type','Single please.',f'p-j{sparse}'),('container type','Bottle please.','p-j2')]:
    prompt=synthetic(forms,sparse=sparse)['question'][0]
    reply=answer if 'What '+key+' would you like' in prompt else 'No preference.'
    result=synthetic(forms,sparse=sparse,answer=reply)
    assert result['question']==[prompt]
    good=result['order']==('bought',{expected:1})
    print(json.dumps(dict(reactive=True,arm=arm,sparse=sparse,key=key,question=prompt,reply=reply,order=result['order'],expected=expected,correct=good)))
    results.append(good)
 print(json.dumps(dict(reactive=True,arm=arm,correct=sum(results),cases=len(results))))
