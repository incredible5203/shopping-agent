"""Fresh interfaces fixed after measuring the v18 build."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import build18 as b
from core18 import ex,normalize,cases17,patch
from measure18 import stats
from probes18 import ask

def run(code):
    a=ex.load(code)
    rows={}
    episode=cases17.episode
    def palette(agent,tag,case,*args,**kwargs):
        raw,first,second,reading,expected=case
        assert second=='mauve' and reading=='indigo'
        return episode(agent,tag,(raw,first,'indigo',reading,expected),*args,**kwargs)
    for tag,text,read,valid,mode in (
        ('ordinary',['finish'],'Indigo',True,'answer'),
        ('comma','For cards and labels, which finish do you prefer?','Indigo',True,'reply'),
        ('two',['finish','weight'],'Indigo',False,'value'),
        ('opposite','Which weight or finish do you want?','Indigo',False,'bare'),
        ('other','Which weight would you like?','Indigo',False,'reply'),
        ('another','Which finish would you like for the card with a weight label?','Indigo',True,'answer'),
        ('failed',['finish'],'Indigo',False,'status'),
        ('wrapped',['finish'],'Indigo',True,'nested'),
        ('respectful',['finish'],'Indigo please.',True,'value'),
        ('explicit',['finish','weight'],'Finish is indigo.',True,'reply')):
        with patch.object(cases17,'episode',palette):
            rows[tag]=ask(a,'Arbor & Field' if tag in ('comma','wrapped','respectful','explicit') else 'U',
                     'finish',text,read,'indigo',valid,mode)
    for tag,raw,x,y,reading,expected in (
        ('series','Lot 08.71.','lot','lot 08.71','lot',[2]),
        ('precision','Lot 08.71.','lot 08.710','lot 08.71','lot 08.71',[2]),
        ('reverse','3.75 cm.','cm 3.75','3.75 cm','cm',[2]),
        ('missing','Lot 08.71.','lot','lot 08.72','lot',[]),
        ('choice','No rose, only indigo.','rose','indigo','rose',[2]),
        ('excluded','No rose.','rose','indigo','no rose',[2]),
        ('mixed','No rose.','rose','indigo and rose','no rose',[]),
        ('cancel','Cancel please.','cancel','teal','cancel',[]),
        ('unknown','Only unknown.','unknown','teal','unknown',[]),
        ('shade','Deep pine.','pine','deep pine','pine',[2]),
        ('polite','Please deep pine.','pine','deep pine','pine',[2]),
        ('duplicate','Lot 08.71.','lot','lot 08.71','lot',[])):
        brand='Lake House' if tag in ('series','cancel','unknown','choice','excluded','reverse','polite') else 'U'
        rows[tag]=cases17.episode(a,tag,(raw,x,y,reading,expected),brand,change='mixed' if tag=='duplicate' else None)
    for tag in ('denied','stock','expensive','conflict','unread','shelf','other'):
        rows['protected/'+tag]=cases17.episode(a,tag,('Lot 08.71.','lot','lot 08.71','lot',[]),
                                      'Lake House',change=tag,read=False if tag=='unread' else 'full')
    return normalize(dict(sorted(rows.items())))

def check(code):
    groups={'v17':run(b.plan.SOURCE.decode()),'v18':run(code)}
    report={k:stats(groups['v17'],v,'additional') for k,v in groups.items()}
    for k,row in report.items():
        print(k,row['correct'],row['wrong'],row['loss'],row['new_wrong'],
              [i for i,v in groups[k].items() if not v['correct'] and not v['actual']],flush=True)
    return dict(scores=report,results=groups,transitions={k:transitions(s) for k,s in [('v17',b.plan.SOURCE.decode()),('v18',code)]})

def transitions(code):
    from core18 import probes15,stores,base,deepcopy
    a=ex.load(code)
    item=probes15.product('NB-52','satin')
    item['seller']='river'
    q=probes15.setup(a,[item,probes15.product('NB-77','matte')])
    kept=[]
    revisions=[]
    for msg in (dict(needs=[dict(item=1,need='finish: satin')]),
                dict(drop=[dict(item=1,property='finish')]),
                dict(needs=[dict(item=1,need='finish: matte')])):
        q.take_heard(msg,kept)
        revisions.append(dict(active=q.needs_now(),key=b.sha(q.gate_key('order')[1].encode()),
                              matches=[q.states_needs(i,1) for i in ('NB-52','NB-77')]))
    assert len({r['key'] for r in revisions})==3 and revisions[1]['active']==[]
    assert revisions[-1]['matches']==[False,True]
    q.order_view=lambda:({'NB-52':2},{'NB-52':7},14,'GBP',[])
    quotes={text:[q.consent_question(text),q.quote_matches(text,True)] for text in
          ('Do you approve this order at 14 GBP?','Do you approve this order at 14 EUR?',
           'Do you approve this order at 14.5 GBP?','Do you approve this order at 14 GBP for Lot 3.75?',
           'Do you approve this order at 14 GBP for NB-77?')}
    assert list(quotes.values())[0][1] and all(not row[1] for row in list(quotes.values())[1:])
    examples={}
    for state in ('withdrawn','unsupported','cleanup'):
        obj=stores.Store(a,'other-property')
        left,right=obj.view['opening']['results']
        left['attributes']['finish']='matte'
        right['attributes']['finish']='satin'
        obj.proposed=left['sku']
        if state!='unsupported':
            left['seller']='valley'
            right['seller']='ridge'
        if state=='cleanup':
            obj.view['query']+=' If you cannot buy, remove any lines you added before leaving.'
        orig=a.Loom.reconsider_edit
        def enter(agent,args):
            it=agent.items[0]
            it.musts=[]
            it.told=['seller: ridge']
            if state=='withdrawn':it.dropped=it.told.copy()
            return orig(agent,args)
        with patch.object(a.Loom,'reconsider_edit',enter):
            row=base.w.run(a,state,factory=lambda *args:obj)
        assert len(row['terminal'])==1 and row['steps']<=obj.view['max_steps']
        assert row['paid']+row['unknown']<=48855 and len(row['contacts'])<=1
        examples[state]=dict(cart=obj.actual,**{k:row[k] for k in ('outcome','terminal','actions','contacts','steps','paid')})
    return normalize(dict(revisions=revisions,quotes=quotes,stores=examples))
