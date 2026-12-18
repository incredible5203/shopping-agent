"""A listing summary and a later detail may expose different dictionaries."""
from pathlib import Path
import runpy,sys,json
from collections import Counter
sys.path.insert(0,str(Path(__file__).resolve().parent))
from anatomy21 import ARM,v
api=runpy.run_path(str(v.HERE.parent/'v3-plan/choice/probe.py'))

def case(a,source,full,summary,fresh,limit):
    q,w=api['seed'](a,require=False,steps=10,messages=0)
    q.max_steps=limit
    k=api['ITEM']
    q.request=q.view['query']='Order one from category "mugs" with "finish" exactly "matte".'
    q.roles.update(search='browse',compare='contrast')
    q.schemas['browse']=api['check'].tool('browse',query='string')['function']['parameters']
    q.schemas['contrast']=api['check'].tool('contrast',sku='string')['function']['parameters']
    cb=w.respond
    def respond(path,body):
        r=cb(path,body)
        name=body['action']['name']
        if name in ('browse','inspect','contrast'):
            row=dict(sku=k,title='Mug',category='mugs',price=9,stock=2)
            fields={'shape':'tall','capacity':'240 ml'}
            if name=='browse':
                if summary=='wrong':fields['finish']='gloss'
                row['properties']=fields
            else:
                fields['finish']='matte' if fresh else 'gloss'
                row[full]=fields
            r.data['observation']=row if name=='inspect' else dict(results=[row])
        return r
    w.respond=respond
    for name,args in [('browse',dict(query='mugs')),(source,dict(sku=k))]:
        o=q.act(name,args)
        q.observe(name,o['observation'])
    q.act('checkout',{})
    if not q.finished:q.act('decline',{})
    bought=any(t=='checkout' for t,args in w.wire)
    assert w.model==0 and q.finished and len(w.wire)==3
    return dict(wire=w.wire,bought=bought,valid=bought and fresh,wrong=bought and not fresh,
                field=getattr(q,'named_rows',{}).get(k))

def run():
    report={}
    for code in ('base','ERNSWC','ERNSJ',ARM):
        a=api['load'](v.write(code))
        a.time=api['Clock']()
        rows={}
        totals=Counter()
        if code=='base':base=rows
        for source in ('inspect','contrast'):
            for full in ('properties','specifications'):
                for summary in ('omitted','wrong'):
                    for fresh in (True,False):
                        for limit in (3,8):
                            key='/'.join(map(str,(source,full,summary,fresh,limit)))
                            x=rows[key]=case(a,source,full,summary,fresh,limit)
                            b=base[key]
                            totals.update(n=1,valid=x['valid'],wrong=x['wrong'],lost=b['valid'] and not x['valid'],
                                          added=not b['wrong'] and x['wrong'])
        report[code]=dict(totals=totals,rows=rows,sha256=a.source_digest)
    return report

if __name__=='__main__':print(json.dumps(run(),sort_keys=True))
