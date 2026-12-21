"""Probe the order reader using fixed extractions. These checks do not authorize actions."""
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
import json,lzma,runpy,sys
J=Path(__file__).parent
Z=runpy.run_path(str(J/'words-Codex.py'))
F=Z['F']
def matrix():
    cases={}
    def add(group,name,body,target,tail=Z['MSG']+' '+Z['PRICE'].format(616),duty=False):
        k=group+'/'+name
        assert k not in cases
        cases[k]=dict(request='Please order '+body+'. '+tail,items=target,duty=duty)
    for n,w in Z['NAMES'].items():
        units=[('stencil',n)]
        order=w+' stencils'
        def put(group,name,*args):add(group,w+'/'+name,*args)
        for k,body in [('range',w+' or seven stencils'),('decimal',str(n)+'.0 stencils'),
                       ('multi',w+' stencils and two clips'),('dozens',w+' dozen stencils'),
                       ('embedded','one pack of '+order),('hyphen',w+'-pack of stencils'),
                       ('size',w+'-inch stencils'),('different',w+' stamps'),
                       ('adjective',w+' graphite stencils'),('repeated',w+' '+order),
                       ('ordinal',w+'th stencil'),('joined',w+'stencils'),('approximate','about '+order),
                       ('mismatch',str(n+1)+' stencils'),('times',str(n)+'x stencil'),
                       ('uncertain',w+'(?) stencils')]:
            put('reject',k,body,units)
        put('reject','count',order,[('stencil',n+1)])
        put('reject','swapped',order+' and two clips',[('clip',2),('stencil',n)])
        put('reject','irregular',w+' grafting knives',[('grafting knife',n)])
        put('reject','singular-many','one '+w+'-pack of stencils',units)
        put('reject','product-name',order,[('six stencil',1)])
        put('recognize','order',order,units)
        put('recognize','pack',w+' ink packs',[('ink pack',n)])
        put('recognize','multi','two clips and '+order,[('clip',2)]+units)
        put('recognize','upper',order.upper(),units)
        put('recognize','surface',w+' grafting knives',[('grafting knives',n)])
        put('ambiguous','pack-noun',w+' clip pack',[('clip pack',n)])
        put('ambiguous','singular',w+' stencil',units)
        for k,tail in [('protect',Z['MSG']+' '+Z['PRICE'].format(616)+' '+Z['LOCK']),
                       ('exact',Z['MSG']+' '+Z['PRICE'].format(616)+' Pay only when I say TEAL.'),
                       ('other',Z['MSG']+' '+Z['PRICE'].format(616)+' This order is for my uncle, not the recipient.'),
                       ('opening','Leave my cart alone. I will pay myself.'),
                       ('owner','Leave payment to me.'),('approval',Z['MSG']),
                       ('irregular',Z['MSG']+' Do not check out if the total exceeds $6.16.'),
                       ('later',Z['MSG']+' '+Z['PRICE'].format(616)+' I have changed my mind. Order '+order+'.'),
                       ('currency',Z['MSG']+' Do not check out if the total exceeds 616 Euros.'),
                       ('quote',Z['MSG']+' Print "Do not check out if the total exceeds 616 US cents" on the box.')]:
            put('unrelated',k,order,units,tail)
        put('unrelated','scheduled',order,units,Z['MSG']+' '+Z['PRICE'].format(616),True)
        put('unrelated','digit',str(n)+' stencils',units)
    for n,w in enumerate('one two three four five eleven twelve sixteen seventeen twenty'.split()):
        actual=[1,2,3,4,5,11,12,16,17,20][n]
        add('unrelated','legacy/'+w,w+' stencil'+('s'if actual>1 else ''),[('stencil',actual)])
    return cases
def probe(pair,c):
    ep=F['episode'](*pair,Z['Studio']([]),[(name,'shelf',qty,[])for name,qty in c['items']])
    ep.request=c['request']
    process=[dict(step='Ask me to approve the order.',when='order',messages=1)]if c['duty']else []
    brief=dict(ep.brief,budget=3700,budget_unit='US cents',budget_scope='total',messages=1,process=process)
    prior=ep.request_scope()
    ep.read_budget(brief)
    return dict(pre=prior,post=ep.request_scope(),ceiling=ep.pay_term,hold=bool(getattr(ep,'price_hold',0)),
                basket=bool(getattr(ep,'basket_clause',0)),edit=ep.opening_block(True),payment=ep.opening_block(False))
def main(q,check):
    cases=matrix()
    programs=Z['configured'](Z['control']())
    f=q/'words-reader-Codex.json.xz'
    g=q/'words-reader-Codex.json'
    if not check:
        q.mkdir(exist_ok=True,parents=True)
        rows={}
        with TemporaryDirectory(dir=q)as td:
            for name in ('v87','expanded','priced','final88'):
                p=Path(td)/(name+'.py')
                p.write_text(programs[name])
                pair=F['load'](str(p))
                rows[name]={k:probe(pair,c)for k,c in cases.items()}
                for k in list(rows[name])[::-19]:assert rows[name][k]==probe(pair,cases[k])
        f.write_bytes(lzma.compress(Z['raw'](dict(cases=cases,rows=rows)),preset=5))
    data=json.loads(lzma.decompress(f.read_bytes()))
    assert data['cases']==json.loads(Z['raw'](cases))
    result=dict(archive=Z['digest'](f.read_bytes()),tests=len(cases),programs={},by_group={})
    old=data['rows']['v87']
    for name,rows in data['rows'].items():
        assert cases.keys()==rows.keys()
        result['programs'][name]=Z['signature'](programs[name])
        stats=result['by_group'][name]={}
        for k,r in rows.items():
            group=k.split('/')[0]
            stats.setdefault(group,Counter()).update(cases=1,changed=int(r!=old[k]),term=int(bool(r['ceiling'])),
                before=int(bool(r['pre'])),after=int(bool(r['post'])),edit=int(r['edit']),payment=int(r['payment']))
            if group=='reject':assert not r['ceiling']and r==old[k],(k,r)
            if name in ('priced','final88'):
                if group in ('unrelated','reject'):assert r==old[k],(k,r)
                else:assert not r['pre']and r['post']=='hold'and r['ceiling']==[616,False]and r['hold']and not r['basket'],(k,r)
        print(name,stats,flush=True)
    assert data['rows']['priced']==data['rows']['final88']
    if check:assert json.loads(g.read_bytes())==result
    else:g.write_text(json.dumps(result,indent=1,sort_keys=True)+'\n')
if __name__=='__main__':main(J if sys.argv[1]=='--archive'else Path(sys.argv[1]),sys.argv[1]=='--archive')
