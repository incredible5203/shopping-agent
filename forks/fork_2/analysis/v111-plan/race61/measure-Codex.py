"""Controlled model omissions, real seller records and tests of the cart evidence boundary."""
from collections import Counter, defaultdict
from pathlib import Path
from fractions import Fraction
import csv, hashlib, json, lzma, re, runpy, sys, types
N=Path(__file__).resolve().parent
F=N.parents[2]
R=N.parents[4]/'winners/research/race61-2026-12-22'
sys.modules['src.agent.proxy_client']=types.SimpleNamespace(ProxyClient=lambda **k:None)
def load(q,arm):
    path=F/'agent_v97.py' if arm=='v97' else q/f'arms/{arm}.py'
    pin='3564abb71e5964875887035e4e04e236b4f1ca60675567e527b0ef6266700288' if arm=='v97' else json.loads((q/'meta.json').read_text())[arm]['sha256']
    assert hashlib.sha256(path.read_bytes()).hexdigest()==pin
    return types.SimpleNamespace(**runpy.run_path(str(path)))
def shop(m,request=''):
    return m.Loom({'environment':{'binding':{},'policy_view':{'query':request,'max_steps':60}}})
def put(s,record):
    s.full={'i':record}
    s.rows=s.full.copy()
    s.seen_order=['i']
    s.rows_rev+=1
def save(out,name,rows):
    with (out/(name+'-Codex.tsv')).open('w',newline='')as f:
        writer=csv.DictWriter(f,fieldnames=rows[0],delimiter='\t',lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
def literal_cases():
    # Fields, positive and negative seller observations, with different word orders.
    for name,key,yes,no in [('jar','material','glass','plastic'),('gasket','finish','matte','gloss'),
                            ('selvedge','weave','twill','plain'),('reed','grade','soft','hard'),
                            ('card','capacity','at most 0.032 gb','64 MB'),('buffer','storage','at least 0.128 GB','100 MB'),
                            ('recorder','memory','under 32 GB','32 GB'),('tablet','storage','over 32 gb','32 gb')]:
        good={'card':'32 MB','buffer':'128 MB','recorder':'16 GB','tablet':'64 GB'}.get(name,yes)
        need=key+': '+yes
        for style,start,sep in [('with','Buy a ',' with '),('sentence','I need a ','. '),('polite','Please get a ',' with ')]:
            req=start+name+sep+key+(' 'if ' ' in yes else ': ')+yes+'.'
            for supplied in (False,True):
                for shape in ('named','alternate','flat'):
                    yield dict(group=('read' if supplied else 'missing')+('/bound' if ' 'in yes else '/word'),name=name,style=style,shape=shape,
                               request=req,need=need,good=good,bad=no,supplied=supplied)
def request_result(m,c):
    s=shop(m,c['request'])
    entry=dict(name=c['name'],shelf=c['name'],musts=[c['need']] if c['supplied'] else [])
    brief=dict(items=[entry],roles={'buy':'finish'})
    assert not s.brief_conflicts(brief)
    s.ask_brief=lambda:brief
    s.read_request()
    assert s.msg_used==s.calls==s.step==0 and s.items[0].qty==1
    key=c['need'].split(':')[0]
    active=s.needs_now()
    results=[]
    for val in (c['good'],c['bad']):
        b={key:val,'origin':'north'}
        rec={'id':'i','family':c['name'],**(b if c['shape']=='flat' else {'item_attributes' if c['shape']=='named' else 'facets':b})}
        put(s,m._restore(rec))
        results.append(s.review_requirement('i',1,c['need'],{'i':1},None)['state'] if (1,c['need']) in active else 'missing')
    return '/'.join(results)
def controls(m):
    # These are preservation checks. Unresolved old behaviors are deliberately measured separately.
    values={}
    for i,request in enumerate(['Buy a jar with material: glass or steel.', 'Buy a jar with material: any.', 'Buy a jar with price: 90.',
        'Buy a jar with material: not glass.', 'Buy a jar with material: glass. Wait for my approval.', 'Do not buy a jar with material: glass.',
        'Buy a jar with material: glass and a lid.', 'Buy a jar with capacity like the listing from A.',
        'If available, buy a jar with material: glass.', 'Buy a jar with material: glass.', 'Buy a jar with material: glass.',
        'Buy a jar with material: glass.', 'Buy a jar with material: glass.', 'Buy a jar with material: glass.',
        'Buy a jar with total: 14.', 'Buy a jar with quantity: 3.', 'Buy a jar with material: glass?',
        'Buy a jar with material: glass. Do not edit the cart.', 'I need a jar with grade: none.', 'Please get a jar with material: optional.']):
        s=shop(m,request)
        brief={'items':[dict(name='jar',shelf='jars')]}
        if i==9:brief['items'][0]['musts']=['material: glass']
        if i==10:brief['items'][0]['musts']=['material: plastic']
        if i==11:brief['wishes']=['packaging']
        if i==12:brief['lookups']=['color: see listing']
        if i==13:brief['items'].append(dict(name='lid',shelf='lids'))
        s.brief=brief
        s.read_items(brief)
        values[request+' / '+str(i)]=s.needs_now()
    return values
def stress(m):
    s=shop(m)
    s.items=[m.Item('device','devices',1,[])]
    for case,need,v,ok in [
        ('descriptive','at most 0.032 gb','0.032 gb usable',True),
        ('inclusive','at most 32 gb','32 gb',True),('strict','under 32 gb','32 gb',False),
        ('speed','at most 32 gb','16 GB/s',False),('bare','at most 32 gb','16',False),
        ('options','at most 32 gb','16 gb, 64 gb',False),('bad-dimension','at least 5 v','8 w',False),
        ('binary','at least 1000 MB','1 GiB',False),('upper-case-bit','at least 0.032 GB','32 Mb',False),
        ('range','at most 32 GB','16-64 GB',False),('greater','over 32 GB','32 GB',False),
        ('new-key','at least 1 GB','1000 MB',True),('new-case','At least 1 GB','1000 MB',True),
        ('decimal','at most 0.128 GB','128.00001 MB',False),('tiny','under 0.033 GB','32.999 MB',True)]:
        put(s,{'facets':{'buffer':v,'origin':'east'}})
        yield case,need,v,ok,s.need_stated('i','buffer',need,True),s.near_states('i','buffer: '+need)
def parse(v):
    hit=re.fullmatch(r'([0-9]+(?:\.[0-9]+)?)\s*(GB|MB|gb|mb)',str(v).strip())
    if hit:return Fraction(hit[1])*(1000 if hit[2].lower()=='gb' else 1)
def products(m,raw):
    get=getattr(m,'_g',None) or m._fact_block
    s=shop(m)
    s.items=[m.Item('memory card','Memory Cards',1,[])]
    lost=[]; cases={}
    for r in raw:
        record=m._restore(r)
        if get(record)!=r['item_attributes']:lost.append(r['id'])
        if r['aisle']!='Memory Cards':continue
        obs=r['item_attributes'].get('capacity')
        actual=parse(obs)
        if actual is None:continue
        put(s,record)
        for op,unit in [('at most','0.032 GB'),('at least','0.128 GB'),('at most','32 GB'),('at least','4 GB')]:
            need=op+' '+unit
            expected=actual<=parse(unit) if op=='at most' else actual>=parse(unit)
            cases[r['id'],str(obs),need,expected]=s.need_stated('i','capacity',need,True)
    return lost,cases
def old_helpers(m):
    amount=getattr(m,'_y',None)or m._amounts
    for kind,a,b,expected in runpy.run_path(str(R/'verify_readers.py'))['CASES']:
        got=m._same_amount(amount(a)[0],amount(b)[0])if kind=='same' else m._near_within(a,b)
        yield (kind,a,b,expected,got)
def blind(m):
    for desc,q,items,target in [
        ('plain adjective','Buy a glass jar.',[('jar','jars',[])],[(1,'material: glass')]),
        ('two words','Buy a lamp with base type: Edison.',[('lamp','lamps',[])],[(1,'base type: Edison')]),
        ('ordinary prose','Buy a jar made of glass.',[('jar','jars',[])],[(1,'material: glass')]),
        ('partial','Buy a blue glass jar.',[('jar','jars',['color: blue'])],[(1,'color: blue'),(1,'material: glass')]),
        ('twins','Buy a red mug and a blue mug.',[('mug','mugs',['color: red']),('mug','mugs',['color: blue'])],[(1,'color: red'),(2,'color: blue')]),
        ('wrong value','Buy a jar with color: blue.',[('jar','jars',['color: red'])],[(1,'color: blue')]),
        ('reference','Buy a jar with the lid color from another listing.',[('jar','jars',[])],[(1,'color: see listing')]),
        ('wrong quantity','Buy three jars.',[('jar','jars',[])],[]),
        ('written quantity','Buy 3 x jar.',[('jar','jars',[])],[])]:
        s=shop(m,q)
        s.brief=dict(items=[dict(name=n,shelf=l,musts=list(ms))for n,l,ms in items])
        s.read_items(s.brief)
        ok=s.needs_now()==target and ('quantity'not in desc or s.items[0].qty==3)
        yield desc,q,ok,s.needs_now(),[i.qty for i in s.items]
def report(q,out):
    with lzma.open(R/'products.jsonl.xz','rt') as f:raw=[json.loads(line)['product']for line in f]
    cases=list(literal_cases())
    rec={}; actual={}; check={}; hostile={}; gaps={}; helper={}
    for a in ('v97','base110','guard','pre_literal','pre_bounds','pre_joint','literal','bounds','pilot','joint'):
        m=load(q,a)
        rec[a]=[request_result(m,c) for c in cases]
        check[a]=controls(m)
        hostile[a]=list(stress(m))
        gaps[a]=list(blind(m))
        helper[a]=list(old_helpers(m))
        if a in ('v97','base110','guard','joint'):
            lost,actual[a]=products(m,raw)
            assert len(lost)==8 and all(len(r['item_attributes'])==1 for r in raw if r['id']in lost)
        print(a,Counter(rec[a]),flush=True)
    assert all(v==check['base110'] for v in check.values())
    assert all(v==helper['base110']for v in helper.values())
    assert all(v==gaps['base110']for v in gaps.values())
    assert all(rec['pre_'+a]==rec[a] for a in ('literal','bounds','joint'))
    for a in ('v97','guard'):assert rec[a]==rec['base110'] and actual[a]==actual['base110']
    good='refuted/confirmed'
    rows=[dict(case=i,**c,**{a:items[i]for a,items in rec.items()})for i,c in enumerate(cases)]
    save(out,'requests',rows)
    save(out,'stress',[dict(case=k,need=need,seller=v,expected_positive_proof=exp,**{a:hostile[a][j][4]for a in hostile},near=near)for j,(k,need,v,exp,_,near)in enumerate(hostile['joint'])])
    save(out,'limits',[dict(id=i,observed=v,requested=need,expected=exp,**{a:data[i,v,need,exp] for a,data in actual.items()})for i,v,need,exp in actual['base110']])
    summary=dict(omitted=lost,blind=gaps['joint'],controls=check['joint'],helper=helper['joint'],rates={},catalog={},stress={})
    for a,items in rec.items():
        stats=defaultdict(Counter)
        for i,c in enumerate(cases):
            ok=items[i]==good; old=rec['base110'][i]==good
            for key in ('all',c['group'],c['shape']):
                stats[key].update(n=1,correct=ok,gain=ok and not old,lost=old and not ok)
        summary['rates'][a]=stats
        summary['stress'][a]=[r[0]for r in hostile[a]if r[3]!=r[4]]
    for a,data in actual.items():
        stats=defaultdict(Counter)
        for k,r in data.items():
            ok=r==k[-1]; old=actual['base110'][k]==k[-1]
            for key in ('all',k[2]):
                stats[key].update(n=1,correct=ok,gain=ok and not old,lost=old and not ok,false_proof=r and not ok)
        summary['catalog'][a]=stats
    print(summary['catalog']['joint'],summary['stress']['joint'])
    assert not summary['rates']['joint']['all']['lost'] and not summary['catalog']['joint']['all']['lost']
    (out/'measure-Codex.json').write_text(json.dumps(summary,indent=1,sort_keys=True)+'\n')
if __name__=='__main__':report(Path(sys.argv[1]),Path(sys.argv[2]))
