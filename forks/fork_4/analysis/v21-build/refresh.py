"""Two detail snapshots, with stable SKU and independently varying category and field delivery."""
from collections import Counter
import json,sys,runpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import builder
import revision21 as rev
from revision21 import plan,v,LAB
api=runpy.run_path(str(v.HERE.parent/'v3-plan/choice/probe.py'))
KEY=api['ITEM']
SHAPES=('complete','partial','mixed','reverse','sparse','unrelated','stale','second_sku','null','malformed','null_category','price_only')

def trial(a,shape,via,limit,start):
    q,w=api['seed'](a,require=False,steps=10,messages=0)
    q.max_steps=limit
    q.request=q.view['query']='Buy one from category "mugs" with "Glasurgröße" exactly "Kühl Weiß".'
    q.roles.update(compare='contrast',offer='offer')
    for role in ('contrast','offer'):
        q.schemas[role]=api['check'].tool(role,sku='string')['function']['parameters']
    cb=w.respond
    pos=' KÜHL WEISS '
    neg='kühl weiß mit Muster'
    fresh=not start
    eligible=fresh if shape in ('complete','partial','mixed','reverse') else start
    if shape=='null':eligible=False
    graded=shape not in ('unrelated','null_category','malformed')
    def respond(path,body):
        r=cb(path,body)
        act=body.get('action') or {}
        if act.get('name') in ('inspect','contrast','offer'):
            first=body['step']==1
            sku=act['args']['sku']
            row=dict(sku=sku,title='Mug',price=9,stock=2)
            fields={'width':'4 cm','shape':'circular'}
            name='properties' if first else 'specifications'
            if first or shape=='complete':row['category']='mugs'
            if not first and shape=='unrelated':row['category']='carafes'
            if not first and shape=='null_category':row['category']=None
            if first or shape not in ('sparse','price_only'):
                fields['Glasurgröße']=pos if (start if first else fresh) else neg
            if not first and shape=='null':fields['Glasurgröße']=None
            if not first and shape=='malformed':fields['Glasurgröße']=['other']
            if not first and shape=='mixed':row['Glasurgröße']=fields.pop('Glasurgröße')
            if first and shape=='reverse':row['Glasurgröße']=fields.pop('Glasurgröße')
            if first or shape!='price_only':row[name]=fields
            r.data['observation']=dict(results=[row]) if act['name']=='contrast' else row
            r.data['replayed']=bool(not first and shape=='stale')
        return r
    w.respond=respond
    states=[]
    for name,sku in [('inspect',KEY),(via,'M-53182' if shape=='second_sku' else KEY)]:
        got=q.act(name,dict(sku=sku))
        q.observe(name,got['observation'])
        states.append(getattr(q,'named_rows',{}).get(KEY))
    q.act('checkout',{})
    if not q.finished:q.act('decline',{})
    bought=w.wire[-1][0]=='checkout'
    assert w.model==0 and q.finished and len(w.wire)==3
    return dict(graded=graded,expected=eligible if graded else None,bought=bought,observations=states,
                valid=graded and bought and eligible,wrong=graded and bought and not eligible,wire=w.wire)

def run(physical=False):
    paths={'v20':v.write('base',LAB),'selected':v.write(plan.ARM,LAB)}
    if physical:
        for label,path in builder.FILES.items():
            builder.actual(path)
            paths[label]=path
    else:
        for label,c,r in [('clean',True,False),('refresh',False,True),('both',True,True)]:
            path=LAB/(label+('-early' if '--early' in sys.argv else '')+'.py')
            path.write_text(rev.revised(c,r,guard='--early' not in sys.argv))
            paths[label]=path
    report={}
    for label,path in paths.items():
        a=api['load'](path)
        a.time=api['Clock']()
        rows={}
        totals=Counter()
        if label=='v20':baseline=rows
        if label=='selected':selected=rows
        for shape in SHAPES:
            for via in ('inspect','contrast','offer'):
                for limit in (3,7):
                    for start in (True,False):
                        key='/'.join(map(str,(shape,via,limit,start)))
                        r=rows[key]=trial(a,shape,via,limit,start)
                        b=baseline[key]
                        totals.update(n=1,valid=r['valid'],wrong=r['wrong'],graded=r['graded'],
                                      lost=b['valid'] and not r['valid'],added=not b['wrong'] and r['wrong'])
                        if label!='v20':
                            assert r['wire'][:2]==selected[key]['wire'][:2]
        report[label]=dict(sha256=a.source_digest,totals=totals,rows=rows)
    if physical:assert report['source']==report['distribution']
    else:
        assert report['selected']['rows']==report['clean']['rows']
        assert report['both']['rows']==report['refresh']['rows']
    return report

if __name__=='__main__':print(json.dumps(run('--physical' in sys.argv),sort_keys=True))
