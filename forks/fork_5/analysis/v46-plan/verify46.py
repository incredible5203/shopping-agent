"""Verify the frozen input, all arm comparisons and plan tables without regenerating by default."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial46 import *
import panels45 as prior, map46, orders46, cases46, terms46
FREE='CREDPJHAV'
ARM=FREE+'Q'
BUILD='af2febe87755efa51ebc3025dbe6eac02f6a5bf6'
FREEZE='5e0ec510b7cc9e1825d49bfcf8ec46ca050ed9d3'
SELECTED='75e861e5f7ba974e1e00048bea9e7752c625e96ee88ef64b4df852a52ef9392b'

def emit(name,data):
    if '--record' in sys.argv:write(name,data)
    if name.endswith('.json'):assert read(name)==data,name
    else:assert (HERE/name).read_text()==data,name

def static():
    for path in rel.SOURCES:assert rel.git(FREEZE,F/path)==BASE.encode()
    assert rel.git(FREEZE,F/'agent_v45.json')==(F/'agent_v45.json').read_bytes()
    assert rel.read('../../agent_v45.json')['build_commit']==BUILD and rel.git(BUILD,F/'agent.py')==BASE.encode()
    assert sha(trial(ARM).encode())==SELECTED and read('sizes.json')==check()
    d,text=map46.build()
    assert packed('dependencies.json.xz')==json.loads(json.dumps(d)) and text==(HERE/'related.csv').read_text()
    assert len(d['functions'])==1138
    return dict(functions=len(d['functions']),fields=len(d['fields']),entries=len(rows('related.csv')),methods=len({r['method'] for r in rows('related.csv')}))

def groups():
    t=read('inherited-'+ARM+'.json')
    b=rel.read('agent-tests.json')['groups']
    assert t.keys()==b.keys() and len(t)==243 and b==rel.read('dist-tests.json')['groups']
    comp=t['compare']
    assert comp['control']==dict(sha256=rel.SHA,bytes=rel.SIZE,build=BUILD)
    assert comp['sha256']==SELECTED and comp['bytes']==len(trial(ARM).encode()) and comp['trial']==ARM
    assert comp['peers']==rel.read('audit.json')['peers'] and comp['reachable']==1138
    hist=t['history']
    assert hist['checks']==b['history']['checks'] and hist['verified'] and hist['records']==32
    ordinary=set(t)-{'history','compare'}
    norm={k for k in ordinary if t[k].get('normalized')}
    recorded={k for k in ordinary if b[k].get('normalized')}

    assert all(t[k]['equal'] for k in ordinary) and len(recorded)==22
    assert norm==recorded,(norm-recorded,recorded-norm)
    assert not comp['new_matches'] and comp['changed']==['Interview.hear_answer','Runtime.note_seen']
    return dict(exact=len(ordinary)-len(norm),normalized=sorted(norm),exceptions=hist['checks']['strict_failures'],
                changed=comp['changed'],peers=comp['peers'],history=hist['records'])

def outcome(x):return x['end'],x['lines'],x['amount']
def first(x,y):
    for i,(l,r) in enumerate(itertools.zip_longest(x['models'],y['models']),1):
        if l!=r:return i,(l or ['end'])[0],(r or ['end'])[0]
    return 0,'',''
def check_actions(r,seq):
    assert r['actions']==sha(json.dumps(seq,sort_keys=True).encode())[:20]
    assert [next(iter(a.values())) for k,a in seq if k=='ShopperMessage']==[q for q in (r['first'],r['second']) if q]
    assert sum(k in ('DeclineOrder','SubmitOrder') for k,a in seq)<=1
    if r['end']=='order':
        ident,=json.loads(r['lines'])
        assert json.loads(r['lines'])=={ident:1}
        assert [a for k,a in seq if k=='ItemStash']==[dict(FullBasketLines=[dict(id=ident,item_count=1)])]
        assert seq[-1]==['SubmitOrder',{}]
    elif r['end']=='decline':assert seq[-1][0]=='DeclineOrder'
    else:assert r['end']=='open' and all(k not in ('DeclineOrder','SubmitOrder') for k,a in seq)

def purchases():
    data=rows(O.parent/'v39-plan/after-v38/purchase.csv')
    assert len(data)==1680
    bins=defaultdict(list)
    for r in data:
        tag,answer,family,budget,lines,change=r['case'].split('/')
        for axis,key in [('all','all'),('path','price' if r['early_choice'] else 'other'),('lines',lines),('variant',tag),
                         ('comparison',str(bool(r['unknown']))),('opening',r['ranked']),('permission',answer),('steps',budget),
                         ('cross','/'.join((r['group'],tag,lines,budget,answer)))]:
            bins[axis,key].append(r)
    out=[]
    for (k,v),rs in sorted(bins.items()):
        wrong=[r for r in rs if r['result']=='wrong']
        out.append(dict(axis=k,value=v,n=len(rs),correct=sum(r['result']=='correct' for r in rs),wrong=len(wrong),
             held=sum(r['result']=='held' for r in rs),miss=sum(r['result']=='miss' for r in rs),
             wrong_unknown=sum(bool(r['unknown']) for r in wrong),wrong_early_conflict=sum(bool(r['early_conflicts']) for r in wrong),
             wrong_late=sum(bool(r['late_checks']) for r in wrong),wrong_edit=sum(int(r['bad_edit']) for r in wrong),
             wrong_contact=sum(int(r['bad_contact']) for r in wrong),incomplete_correct=sum(int(r['incomplete']) for r in rs if r['result']=='correct'),
             incomplete_wrong=sum(int(r['incomplete']) for r in wrong)))
    assert out[0]['wrong']==416 and out[0]['correct']==604 and out[0]['incomplete_correct']==4 and out[0]['incomplete_wrong']==16
    emit('basket.csv',table(out))
    return out[0]


def wrong(x):return int(x['end']=='order' and not x['grade'])
def delta(x,y,k):return y[k]-x[k]
def count(a,axis,value,pairs):
    def n(f):return sum(f(b,y) for b,y in pairs)
    row=dict(arm=a,axis=axis,value=value,n=len(pairs),changed=n(lambda b,y:b!=y),
             actions=n(lambda b,y:b['actions']!=y['actions']),base=n(lambda b,y:b['grade']),target=n(lambda b,y:y['grade']),
             gained=n(lambda b,y:b['grade']<y['grade']),lost=n(lambda b,y:b['grade']>y['grade']),
             wrong=n(lambda b,y:wrong(y)),new_wrong=n(lambda b,y:wrong(y)>wrong(b)),removed=n(lambda b,y:wrong(y)<wrong(b)),
             bought=n(lambda b,y:y['end']=='order'),declined=n(lambda b,y:y['end']=='decline'),open=n(lambda b,y:y['end']=='open'),
             observed=n(lambda b,y:y['observed']),retried=n(lambda b,y:bool(y['second'])))
    for k in ('contacts','calls','steps','micro'):
        row[k]=n(lambda b,y:delta(b,y,k))
        row['max_'+k]=max(y[k] for b,y in pairs)
    return row
def facts(z):
    return [s for e in z['events'] for s in e.get('active',[])]
def effect(group,i,b,y):
    ix,l,h=first(b,y)
    return dict(group=group,id=i,panel=b.get('panel',''),kind=b.get('kind',''),fault=b.get('fault',b.get('reader','')),
        product=b.get('product',''),field=b.get('field',''),style=b.get('style',''),first=b['first'],reply=b['answer1'],
        old=b['second'],current=y['second'],answer=y['answer2'],before=facts(b),after=facts(y),
        previous=b['end'],outcome=y['end'],base=b['grade'],target=y['grade'],before_amount=b['amount'],amount=y['amount'],
        model_change=ix,old_request=l,new_request=h,**{k:delta(b,y,k) for k in ('contacts','calls','steps','micro')})
def compare():
    data=packed('orders.json.xz')
    design=list(orders46.cases())
    assert len(set(design))==len(design)==496 and set(data)==set(ARMS) and data['B']==data['X']
    assert data['CREDPJH']==data['CREDPJ']
    assert data[FREE]==data['CREDPJHA']
    totals=[];both=[];study=[];misses=[]
    for a in ARMS:
        bins=defaultdict(list)
        for i,(c,x,z) in enumerate(zip(design,data['B'],data[a],strict=True)):
            panel,j,flip,price,kind,mode,style,steps,latency=c
            noun,field,v,bad=orders46.PRODUCTS[j]
            b,y=x['result'],z['result']
            assert (y['panel'],y['product'],y['position'],y['price'],y['kind'],y['fault'],y['style'],y['steps_allowed'],y['latency'])==(panel,noun,flip+1,price,kind,mode,style,steps,latency)
            assert y['steps']==len(z['tools'])<=steps and y['contacts']<=2 and y['micro']<=48855
            check_actions(y,z['tools'])
            assert y['grade']==int(y['end']=='order' and y['amount']==(1200 if price=='low' else 2200))
            assert y['first']==b['first'] and y['answer1']==b['answer1']
            for key,tag in [('all','all'),('panel',panel),('kind',kind),('price',price),('fault',mode),('position',flip+1),('style',style),
             ('steps',steps),('product',noun),('latency',latency),('detail',f'{panel}/{kind}/{price}/{mode}/{flip+1}')]:
                bins[key,str(tag)].append((b,y))
            if a!=ARM:continue
            assert wrong(y)<=wrong(b)
            if y['grade']<b['grade']:assert kind in ('multi','check') and y['end']=='decline'
            if panel=='context':assert x==z
            if panel=='core' and y['grade'] and y['observed']:
                assert field+': '+v in facts(y)
            if panel=='scope' and kind not in ('named2','per','multi','check'):assert x==z
            if kind in ('multi','check'):assert y['end']=='decline' and not y['second']
            if z!=x:
                assert b['first']
                common=next((k for k,(u,w) in enumerate(itertools.zip_longest(x['tools'],z['tools'])) if u!=w),len(z['tools']))
                firsttool=next(k for k,(op,args) in enumerate(z['tools']) if op=='ShopperMessage')
                assert common>firsttool
                assert z['readings'][:1]==x['readings'][:1] or kind in ('multi','check')
                study.append(dict(**effect('new',i,b,y),position=flip+1,price=price,common=common,first_message_step=firsttool+1))
            if not y['grade']:
                misses.append(dict(id=i,panel=panel,kind=kind,position=flip+1,steps=steps,latency=latency,style=style,price=price,
                    outcome=y['end'],amount=y['amount'],first=y['first'],reply=y['answer1'],retry=y['second'],answer=y['answer2'],stored=facts(y)))
        totals.append(count(a,'all','all',bins['all','all']))
        both.extend(count(a,k,v,rs) for (k,v),rs in sorted(bins.items()) if k!='all' and (k!='detail' or a in ('B',ARM)))
    assert len(misses)==111==496-totals[-1]['target'] and totals[-1]['lost']==4 and totals[-1]['new_wrong']==0
    visits=read('visits.json')
    assert set(visits)=={'B',ARM} and visits['B']==visits[ARM] and sum(map(len,visits[ARM]))==120
    emit('totals.csv',table(totals))
    emit('breakdown.csv',table(both))
    emit('changes.csv',table(study))
    emit('residual.csv',table(misses))
    return dict(arms=len(ARMS),base=totals[0],selected=totals[-1],misses=len(misses),changed=len(study),visits=120)

def contrast():
    d=packed('contrast.json.xz')
    out=[]
    assert len(d)==16 and d[ARM]==d[FREE]
    for a,v in sorted(d.items()):
        for k,r in v.items():
            assert len(r)==dict(conflict=96,timing=252)[k]
            pairs=list(zip(d['B'][k],r,strict=True))
            for axis in ('all','target','fault','steps_allowed','latency','cue'):
                for tag in sorted({str(x.get(axis,axis)) for x,y in pairs}):
                    ps=[(x,y) for x,y in pairs if str(x.get(axis,axis))==tag]
                    out.append(dict(panel=k,**count(a,axis,tag,ps)))
    emit('contrast.csv',table(out))
    return [r for r in out if r['axis']=='all' and r['arm'] in ('B',ARM)]

def messages():
    raw=packed('states.json.xz')
    selected=raw[ARM]
    assert len(raw)==16 and selected==raw['CREDPJ']
    out=[];counts=[];terms=packed('terms.json.xz')
    assert set(terms)=={'B','CREDP','CREDPJ','CREDPJH','CREDPJHA',FREE,ARM}
    for k,fn,n in [('conflicts',cases46.conflicts,537),('requests',cases46.requests,800),
                   ('procedures',cases46.procedures,1024),('terms',terms46.design,1296)]:
        design=list(fn())
        assert len(design)==n
        data=terms if k=='terms' else {a:d[k] for a,d in raw.items()}
        for a,v in sorted(data.items()):
            changed=0;bad=0;missed=0
            for i,(c,x,y) in enumerate(zip(design,data['B'],v,strict=True)):
                diff=x!=y
                if k=='conflicts':
                    family,phase,field,value,item,tag,words,ok=c
                    if a==ARM and ok:
                        assert x['active']==[field+': silk'] and y['active']==[field+': '+value]
                        assert set(j for j in y if x[j]!=y[j])=={'active','added'}
                if k=='requests':
                    cue,words,flip,state,carrier=c
                    ok=(cue in ('separate','named','per') or cue=='split' and flip==1) and state=='clean' and carrier in ('value','raw','reply','answer')
                    if a==ARM and ok:
                        assert y['queue']=="[(1, ['fabric'], False)]" and not y['active'] and not y['free'] and y['remaining']==1
                if k=='procedures':
                    tag,carrier,value,state=c
                    ok=tag in ('unsure','unknown','check','reword') and carrier in ('string','reply','answer','value','nested')
                    if a==ARM and ok:
                        assert y['duty'] and x['paid'] and not y['paid'] and y['silent']==x['silent']
                if k=='terms':
                    term,phase,state,kind=c
                    ok=term in ('empty','new','duplicate') and state=='clean' and kind!='conditional'
                    if a==ARM and ok:
                        if kind=='conflict':assert y['active']==['fabric: wool']
                        else:assert y['queue']=="[(1, ['fabric'], False)]"
                changed+=diff
                bad+=int(diff and not ok)
                missed+=int(ok and not diff)
                if a==ARM:assert diff==ok,(k,c,x,y)
                if a==ARM or (diff and not ok):
                    out.append(dict(arm=a,panel=k,id=i,case=repr(c),expected_change=int(ok),changed=int(diff),before=json.dumps(x,sort_keys=True),after=json.dumps(y,sort_keys=True)))
            counts.append(dict(arm=a,panel=k,n=n,changed=changed,unexpected=bad,unrecovered=missed))
    assert [r['changed'] for r in counts if r['arm']==ARM]==[120,28,80,21]
    assert next(r['unexpected'] for r in counts if r['arm']=='CREDPJ' and r['panel']=='terms')==4
    emit('evidence.csv',table(out))
    emit('controls.csv',table(counts))
    return [r for r in counts if r['arm']==ARM]

def visible():
    data=rows('visible.csv')
    public=rows(I/'visible.csv')
    assert len(data)==len(public)==2998
    for b,x in zip(public,data,strict=True):
        assert all(x[k]==b[k] for k in ('race','world','episode','step','category','digest','form','after'))
        assert x['required']=='0' and x['B1']==x[ARM+'1'] and not x['B2']
        assert x['CREDP2']==x[ARM+'2']
    tags=['B1','B2','R2','E2',ARM+'1',ARM+'2','WJ2']
    out=[]
    for axis in ['all','race','category','world']:
        for tag in sorted({r.get(axis,'all') for r in data}):
            rs=[r for r in data if r.get(axis,'all')==tag]
            out.append(dict(axis=axis,value=tag,n=len(rs),**{k:sum(bool(r[k]) for r in rs) for k in tags}))
    assert [out[0][k] for k in ('B1','B2',ARM+'2','WJ2')]==[25,0,10,321]
    emit('coverage.csv',table(out))
    return out[0]

def same_prompt():
    log=rows('visible.csv')
    lookup={(r['race'],r['episode'],r['step']):r for r in log}
    assert len(lookup)==len(log)
    pairs=[]
    for r in rows(O.parent/'v44-plan/repeated.csv'):
        if r['group']!='across question':continue
        b=lookup[r['race'],r['earlier'],r['start']]
        y=lookup[r['race'],r['later'],r['end']]
        assert r['world']==b['world']==y['world'] and b['category']==r['old'] and y['category']==r['new']
        assert r['old_question']==r['question']
        assert int(r['different'])==(b['digest']!=y['digest'])
        pairs.append(dict(**r,first_digest=b['digest'],second_digest=y['digest'],first_match=int(bool(b[ARM+'2'])),second_match=int(bool(y[ARM+'2']))))
    assert len(pairs)==885
    ties=sum(r['different']=='0' for r in pairs)
    changed=sum(r['same_category']=='0' for r in pairs)
    assert ties==380 and changed==19
    emit('pairs.csv',table(pairs))
    cue=[r for r in log if r['category']=='one_at_a_time']
    assert len(cue)==516 and len({r['digest'] for r in cue})==62
    assert len({r['digest'] for r in cue if r[ARM+'2']})==1
    assert all(r['category']=='one_at_a_time' for r in log if r[ARM+'2'])
    return dict(pairs=len(pairs),identical=ties,changed_class=changed,wording=len(pairs)-ties-changed,
                after=dict(Counter(r['category'] for r in log if r['after']=='1')),split_forms=62,
                broad=dict(Counter(r['category'] for r in log if r['WJ2'])),change_detection=sum(x['first_match']!=x['second_match'] for x in pairs))
def limited():
    data=rows('limited.csv')
    arms=('B','CREDPJHA',FREE)
    base={a:[r for r in data if r['arm']==a] for a in arms}
    d=packed('contrast.json.xz')
    out=[]
    for a,v in base.items():
        assert len(v)==160
        for tag in ('1','2'):
            for mode in ('blank','conflict'):
                rs=[(b,x) for b,x in zip(base['B'],v,strict=True) if b['distinct']==tag and b['fault']==mode]
                out.append(dict(arm=a,choices=tag,reader=mode,n=len(rs),target=sum(int(x['grade']) for b,x in rs),
                    lost=sum(b['grade']>x['grade'] for b,x in rs),gained=sum(b['grade']<x['grade'] for b,x in rs),
                    contacts=sum(int(x['contacts'])-int(b['contacts']) for b,x in rs)))
        matched=[x for x in v if x['steps'] in ('14','19','30')]
        assert all(x['actions']==r['actions'] and int(x['grade'])==r['grade'] for x,r in zip(matched,d[a]['conflict'],strict=True))
    for b,x,y in zip(*(base[a] for a in arms),strict=True):
        assert b['visible']==x['visible']==y['visible']
        assert y['actions']==(b if b['distinct']=='1' else x)['actions']
        assert y['grade']>=b['grade']
    emit('depth.csv',table(out))
    return out

def unpack(z):
    if not isinstance(z,dict):return {}
    r=z.get('record',z)
    return r.get('result',r)
def preservation():
    before=prior.expected()
    want=prior.digests(before)
    assert want==rel.read('agent-panels.json')['groups']==rel.read('dist-panels.json')['groups']
    assert len(want)==62 and sum(x['records'] for x in want.values())==21052
    studies=[];changes=[];details=[];diff=[];uncertain=[]
    panels={'turns','parsed','conflict','cost','fresh','further','new/products','new/language','new/stop','stop/orders','late/orders'}
    texts=rows(O.parent/'v41-plan/wording.csv')
    cues=rows(O.parent/'v42-plan/cues.csv')
    upstream=rows(O.parent/'v43-plan/cases.csv')
    def fingerprint(x):return sha(json.dumps(x,sort_keys=True).encode())
    for arm in ('CREDP','CREDPJ','CREDPJH','CREDPJHA',FREE,ARM):
        after=packed('other-'+arm+'.json.xz')
        assert set(after)==set(before)
        for k,b in before.items():
            n=want[k]['records']
            a=after[k]
            if isinstance(b,dict):assert b.keys()==a.keys()
            else:assert len(b)==len(a)==n
            entry=dict(arm=arm,group=k,n=n,identical=n,changed=0,scored='',base='',target='',wins='',losses='',new_wrong='',prevented='',contacts='',calls='',steps='',micro='')
            studies.append(entry)
            if k.startswith('basket/'):
                assert b==a
                continue
            assert len(b)==n
            pairs=[]
            for j,r in b.items() if isinstance(b,dict) else enumerate(b):
                v=a[j]
                u,w=unpack(r),unpack(v)
                if k in panels:
                    assert u.get('score',1)==w.get('score',1)
                    if u.get('score',1):pairs.append((u,w))
                if r==v:continue
                entry['identical']-=1
                entry['changed']+=1
                if k in ('phrases','new cues'):
                    t=(texts if k=='phrases' else cues)[j]
                    intended=int(t.get('split',t.get('positive')))
                    uncertain.append(dict(arm=arm,group=k,id=j,category=t['group'],expected=intended,before=r,after=v,text=t.get('reply',t.get('text'))))
                    if arm==ARM:assert int(v)==intended
                if arm!=ARM:continue
                diff.append(dict(group=k,id=j,base=fingerprint(r),target=fingerprint(v)))
                if k in panels:
                    assert u['first']==w['first'] and u['answer1']==w['answer1']
                    changes.append(dict(**effect(k,j,u,w),scored=int(u.get('score',1))))
                    if u.get('score',1) and (u['grade']>w['grade'] or wrong(w)>wrong(u)):
                        assert (k=='late/orders' and u['kind'] in ('defer','multi') and w['end']=='decline') or (k in ('turns','further') and u['panel']=='other need'),(k,j)
                else:
                    if k=='new/cases':
                        tag=upstream[j]
                        assert tag['panel']=='reader' and tag['tag']=='fact' and tag['valid']=='0'
                        assert w['active']==[tag['field']+': '+tag['value']]
                    details.append(dict(group=k,id=j,before=json.dumps(r,sort_keys=True),after=json.dumps(v,sort_keys=True)))
            if pairs:
                entry.update(scored=len(pairs),base=sum(u['grade'] for u,w in pairs),target=sum(w['grade'] for u,w in pairs),
                    wins=sum(u['grade']<w['grade'] for u,w in pairs),losses=sum(u['grade']>w['grade'] for u,w in pairs),
                    new_wrong=sum(wrong(w)>wrong(u) for u,w in pairs),prevented=sum(wrong(w)<wrong(u) for u,w in pairs),
                    **{tag:sum(delta(u,w,tag) for u,w in pairs) for tag in ('contacts','calls','steps','micro')})
            assert entry['identical']+entry['changed']==n
    assert len(diff)==622==len(changes)+len(details)
    assert all(not r['new_wrong'] and (not r['losses'] or r['group']=='late/orders' and r['losses']==8) for r in studies if r['arm']==ARM)
    assert before['further']==after['further']
    assert len(diff)==sum(r['changed'] for r in studies if r['arm']==ARM)
    assert before['conflict']==packed('contrast.json.xz')['B']['conflict'] and before['cost']==packed('contrast.json.xz')['B']['timing']
    assert after['conflict']==packed('contrast.json.xz')[ARM]['conflict'] and after['cost']==packed('contrast.json.xz')[ARM]['timing']
    emit('replay.csv',table(studies))
    emit('effects.csv',table(changes))
    emit('trace.csv',table(details))
    emit('ambiguous.csv',table(uncertain))
    emit('differences.csv',table(diff))
    return dict(identical=21052-len(diff),changed=len(diff),affected=[r for r in studies if r['arm']==ARM and r['changed']])
def questions():
    v=packed('other-'+ARM+'.json.xz')['parsed']
    b=prior.expected()['parsed']
    path={r['id']:r['path'] for r in rows(I/'questions.csv')}
    assert len(v)==len(b)==276 and set(path)=={j for j,x in b.items() if not x['grade']}
    out=[]
    for j,k in path.items():
        x,y=b[j],v[j]
        out.append(dict(path=k,**effect('parsed',j,x,y)))
    assert not any(x['grade']>v[j]['grade'] for j,x in b.items())
    emit('questions.csv',table(out))
    return {k:dict(n=len(rs),recovered=sum(r['target'] for r in rs),wrong=sum(r['outcome']=='order' and not r['target'] for r in rs),
            held=sum(r['outcome']=='decline' for r in rs)) for k,rs in
            ((t,[r for r in out if r['path']==t]) for t in sorted(set(path.values())))}

def twins():
    raw=packed('twins.json.xz')
    counts=[];out=[]
    for name in ('B',FREE,'keep'):
        arm=ARM if name=='keep' else name
        assert raw[name]['sha256']==sha(trial(arm).encode())
        data=raw[name]['records']
        assert len(data)==96
        a=b=0
        for i,(l,r) in enumerate(data):
            u,v=l['result'],r['result']
            assert l['prefix']==r['prefix'] and (u['first'],u['answer1'],u['second'])==(v['first'],v['answer1'],v['second'])
            assert u['panel']=='core' and v['panel']=='other need'
            a+=u['grade']
            b+=v['grade']
            out.append(dict(arm=arm,id=i,prefix=l['prefix'],product=u['product'],style=u['style'],order=u['requested_first'],reader=u['reader'],
                cue=u['policy'],first=u['first'],answer=u['answer1'],retry=u['second'],asked_target=u['grade'],asked_reply=u['answer2'],
                asked_end=u['end'],color_target=v['grade'],color_reply=v['answer2'],color_end=v['end']))
        counts.append(dict(arm=arm,stated=a,color=b))
    assert [(r['stated'],r['color']) for r in counts]==[(40,24),(80,8),(64,24)]
    emit('twins.csv',table(out))
    return counts

def verify():
    assert __debug__ and Path.cwd()==rel.ROOT
    info=dict(freeze=FREEZE,build=BUILD,control=rel.SHA,selected=ARM,sha256=SELECTED,mapping=static(),
        comparisons=compare(),messages=messages(),other=preservation(),visible=visible(),questions=questions(),
        basket=purchases(),contrast=contrast(),pairs=same_prompt(),limited=limited(),twins=twins(),prior=groups())
    info['inputs']={str(f.relative_to(F)):sha(f.read_bytes()) for f in HERE.glob('*') if f.is_file() and f.name not in ('summary.json','README.md')}
    emit('summary.json',info)
    print('Verified',ARM,SELECTED,info['mapping'],info['other']['identical'])
if __name__=='__main__':verify()
