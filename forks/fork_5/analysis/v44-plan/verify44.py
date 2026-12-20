"""Verify the frozen input, all arm comparisons and plan tables without regenerating by default."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial44 import *
import panels43 as prior, map44, orders44, fields44, twins44, repeat44, locations44
ARM='QLRS'
BUILD='61aa96a4a7a04b55f2aa767417880a7dd6e18b15'
FREEZE='f4dd05b8bfeb401feaebea128ea93f2089773fdf'
SELECTED='c5fa490a9e9e6ca5d97a281d9ebed4276aa4baa517087b6c7613c6fdcf15958f'

def emit(name,data):
    if '--record' in sys.argv:write(name,data)
    if name.endswith('.json'):assert read(name)==data,name
    else:assert (HERE/name).read_text()==data,name

def static():
    for path in rel.SOURCES:assert rel.git(FREEZE,F/path)==BASE.encode()
    assert rel.git(FREEZE,F/'agent_v43.json')==(F/'agent_v43.json').read_bytes()
    assert rel.read('../../agent_v43.json')['build_commit']==BUILD and rel.git(BUILD,F/'agent.py')==BASE.encode()
    assert sha(trial(ARM).encode())==SELECTED and read('sizes.json')==check()
    d,text=map44.build()
    assert packed('dependencies.json.xz')==json.loads(json.dumps(d)) and text==(HERE/'related.csv').read_text()
    assert len(d['functions'])==1138
    return dict(functions=len(d['functions']),fields=len(d['fields']),entries=len(rows('related.csv')),methods=len({r['method'] for r in rows('related.csv')}))

def groups():
    t=read('inherited-'+ARM+'.json')
    b=rel.read('agent-tests.json')['groups']
    assert t.keys()==b.keys() and len(t)==243 and b==rel.read('dist-tests.json')['groups']
    comp=t['compare']
    assert comp['control']==dict(sha256=rel.SHA,bytes=rel.SIZE,build=BUILD)
    assert comp['changed']==['Ending.finish','Loom.turn_open','Request._state','Runtime.act','Runtime.dispatch_issue','Runtime.note_seen'] and not comp['new_matches']
    assert comp['sha256']==SELECTED and comp['bytes']==len(trial(ARM).encode()) and comp['trial']==ARM
    assert comp['peers']==rel.read('audit.json')['peers'] and comp['reachable']==1138
    hist=t['history']
    assert hist['checks']==b['history']['checks'] and hist['verified'] and hist['records']==32
    ordinary=set(t)-{'history','compare'}
    norm={k for k in ordinary if t[k].get('normalized')}
    recorded={k for k in ordinary if b[k].get('normalized')}
    assert len(recorded)==20 and norm==recorded|set(locations44.GROUPS)
    shifts={}
    for k in ordinary:
        assert t[k]['equal']
        if k in locations44.GROUPS:
            z=packed('delta-'+k+'.json.xz')
            digest=lambda v:dict(records=len(v),digest=sha(rel.encode(v).encode()))
            assert b[k]==dict(equal=True,**digest(z['before']))
            assert t[k]==dict(equal=True,normalized=True,expected=digest(z['before']),actual=digest(z['after']))
            shifts[k]=locations44.check_delta(k)
        elif k in norm:
            assert b[k]['normalized'] and t[k]['expected']==b[k]['expected']
            assert t[k]['actual']['records']==b[k]['actual']['records']
        else:assert t[k]==b[k],k
    assert len(norm)==22
    return dict(groups=len(t),line_checks=shifts,normalized=len(norm),identical=len(ordinary)-len(norm),history=hist['checks'],comparison=comp)

def active(x):
    return [e['active'] for e in x['events'] if 'active' in e]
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

STOPS={'stop','stop2','stop3','again','further','curly','messages','polite'}
MISSING={'direct','preference','indirect','approval','known'}
def halt(r):return bool(r['answer1']) and r['kind'] in STOPS
def bad(r):return int(r['end']=='order' and not r['grade'])
def violations(r):return int(halt(r) and r['contacts']>1)
def summarize(a,k,tag,pairs):
    def n(f):return sum(f(b,y) for b,y in pairs)
    row=dict(arm=a,axis=k,value=tag,n=len(pairs),stops=n(lambda b,y:halt(b)),before=n(lambda b,y:violations(b)),after=n(lambda b,y:violations(y)),
        blocked=n(lambda b,y:halt(b) and b['style'] in MISSING and y['end']=='decline'),
        missing_bought=n(lambda b,y:halt(b) and b['style'] in MISSING and y['end']=='order'),
        controls_changed=n(lambda b,y:not halt(b) and b!=y),base=n(lambda b,y:b['grade']),target=n(lambda b,y:y['grade']),
        gained=n(lambda b,y:b['grade']<y['grade']),lost=n(lambda b,y:b['grade']>y['grade']),
        lost_after_stop=n(lambda b,y:b['grade']>y['grade'] and violations(b)),
        wrong=n(lambda b,y:bad(y)),new_wrong=n(lambda b,y:bad(y)>bad(b)),removed=n(lambda b,y:bad(y)<bad(b)),
        open=n(lambda b,y:y['end']=='open'),changed=n(lambda b,y:b!=y),changed_actions=n(lambda b,y:b['actions']!=y['actions']))
    for key in ('contacts','calls','steps','micro'):
        row[key]=n(lambda b,y:y[key]-b[key])
        row['max_'+key]=max(y[key] for b,y in pairs)
    return row

def compare():
    data=packed('orders.json.xz')
    design=list(orders44.cases())
    assert len(design)==488 and set(data)==set(ARMS) and data['B']==data['X']
    assert [r['result'] for r in data['B'][:96]]==packed(Z/'stop.json.xz')['TRVJ']
    totals=[];both=[];hist=[]
    for a in ARMS:
        bins=defaultdict(list)
        for i,(c,x,z) in enumerate(zip(design,data['B'],data[a],strict=True)):
            b=x['result'];y=z['result']
            assert (y['style'],y['flip'],y['kind'],y['steps_allowed'],y['latency'])==(c[2],c[3],c[4],c[6],c[7])
            assert y['steps']==len(z['tools'])<=c[6] and y['contacts']<=2 and y['micro']<=48855
            check_actions(y,z['tools'])
            assert all(y[k]==b[k] for k in ('answer1','first','request','product','field','reader','style','kind'))
            assert y['amount'] in (1200,2200) if y['end']=='order' else y['amount'] in (0,'')
            for k,tag in [('all','all'),('panel',y['panel']),('wording',y['kind']),('initial',y['style']),('family',y['product']),
                          ('budget',str(c[6])+'/'+str(c[7])),('position',str(c[3]+1)),('reading',y['reader']),
                          ('cross','/'.join(map(str,(y['panel'],y['product'],y['style'],y['reader'],c[6],c[7]))))]:
                bins[k,tag].append((b,y))
            if a==ARM:
                if not halt(b):assert x==z,i
                else:
                    assert y['contacts']==1 and y['second']=='' and y['end']!='open'
                    notes=z['marks']
                    assert notes[0]['role']=='ask' and (notes[0]['all']!=notes[0]['questions'])
                    assert notes[0]['held']==(b['style'] in MISSING)
                    if notes[0]['held']:
                        assert y['end']=='decline' and not any(k in ('ItemStash','SubmitOrder') for k,v in z['tools'])
                    if b['style']=='permission only':assert y['end']=='decline'
                    if b['style'] in ('optional','revised','quote'):assert y['end']=='order' and y['amount']==1200
                if b['grade']>y['grade']:assert violations(b)
                if bad(y)>bad(b):assert violations(b) and b['style'] in ('optional','revised','quote')
                if c[0]=='settlement':assert b['grade']==y['grade']==1 and outcome(b)==outcome(y)
            if a in ('B',ARM) or (b!=y and (bad(y)>bad(b) or y['grade']!=b['grade'] or not halt(b))):
                ix,left,right=first(b,y)
                hist.append(dict(arm=a,id=i,panel=y['panel'],family=y['product'],initial=y['style'],wording=y['kind'],position=c[3]+1,
                     first=y['first'],reply=y['answer1'],next_question=y['second'],stop=int(halt(b)),violation=violations(y),
                     held=int(any(r['held'] for r in z['marks'])),base=b['grade'],target=y['grade'],before=b['end'],after=y['end'],
                     price=y['amount'],cart=y['lines'],first_model_change=ix,old_request=left,new_request=right,
                     contacts=y['contacts'],calls=y['calls'],steps=y['steps'],micro=y['micro'],tools=' '.join(k for k,v in z['tools'])))
        for (k,tag),pairs in sorted(bins.items()):
            r=summarize(a,k,tag,pairs)
            (totals if k=='all' else both).append(r)
    index={r['arm']:r for r in totals}
    v=index[ARM]
    assert (v['stops'],v['before'],v['after'],v['blocked'],v['missing_bought'],v['controls_changed'])==(228,212,0,144,0,0)
    assert (v['base'],v['target'],v['lost'],v['lost_after_stop'],v['new_wrong'],v['wrong'])==(200,130,70,70,18,166)
    assert index['N']['controls_changed'] and index['Q']['missing_bought']>0
    assert sum(r['result']['grade'] for r in data['QA'][440:])==24
    assert all(r['result']['end']=='order' for r in data[ARM] if r['result']['kind']=='confirm')
    visits=read('visits.json')
    assert set(visits)=={'B','Q','QL','QLRS'} and all(v==visits['B'] for v in visits.values())
    assert list(map(len,visits['B']))==[16,16,16,32]
    emit('totals.csv',table(totals))
    emit('formats.csv',table(both))
    emit('decisions.csv',table(hist))
    return dict(selected=v,visits=80,arms=len(data),decisions=len(hist))
def transitions():
    d=packed('fields.json.xz')
    assert set(d)==set(ARMS) and d['B']==d['X']
    valid={'string','value','answer','reply','nested'}
    summaries=[]
    for a in ARMS:
        tests=d[a]
        assert len(tests['states'])==512 and len(tests['duties'])==384
        for z in ('states','duties'):
            for kind in ('q','r','all','local'):
                rs=[r for r in tests[z] if r['kind']==kind]
                summaries.append(dict(arm=a,panel=z,kind=kind,n=len(rs),sent=sum(r['sent'] for r in rs),
                    blocked=sum(r.get('held',0) for r in rs),orders=sum(r.get('paid',0) for r in rs)))
    base=d['B']
    for b,r in zip(base['states'],d[ARM]['states'],strict=True):
        assert b['sent']==b['paid']==1 and r['refresh']==b['refresh']
        if r['carrier'] not in valid or r['kind']=='local':assert b==r
        else:
            assert r['sent']==0 and r['all']==(r['kind']=='all') and r['questions']==1-r['all']
            assert r['held']==(r['state'] in ('required','dropped','unrelated'))
            assert r['paid']==1-r['held']
    for b,r in zip(base['duties'],d[ARM]['duties'],strict=True):
        if r['kind']=='local':assert b==r
        else:
            assert r['sent']==(r['kind']!='all' and (r['duty'],r['action']) in [('total','quote'),('decline','notice')])
            assert r['order']=='unresolved shopper requirement'
            assert r['ending']==b['ending']
    emit('signals.csv',table(summaries))
    return dict(states=512,duties=384,held=sum(r['held'] for r in d[ARM]['states']),permitted=sum(r['sent'] for r in d[ARM]['duties'] if r['kind']!='local'))

def visible():
    v=rows('visible.csv')
    old=rows(Y.parent/'v42-plan/public.csv')
    assert len(v)==len(old)==2998
    groups=defaultdict(list)
    for r,h in zip(v,old,strict=True):
        for k in ('race','world','episode','step','category','digest','form','after'):assert r[k]==h[k]
        assert r['B']==r['Q']==r[ARM]==r['N']=='0'
        groups[r['race'],r['world']].append(r)
    prompts=rows('prompts.csv')
    for d,r in zip(prompts,v,strict=True):
        assert d['answer']==r['digest'] and all(d[k]==r[k] for k in ('race','world','episode','step','category'))
        for k in ('race','episode','step'):d[k]=int(d[k])
    pairs=repeat44.evaluate(prompts)
    assert len(pairs)==1009
    emit('repeated.csv',table(pairs))
    units=[r for r in pairs if r['group']=='across question']
    assert len(units)==885 and sum(r['different'] for r in units)==505
    assert sum(r['different']*r['same_category'] for r in units)==486
    assert len(groups)==9
    out=[]
    for (n,w),rs in sorted(groups.items()):
        out.append(dict(race=n,world=w,replies=len(rs),mentions=sum(int(r['mentions']) for r in rs),
            split=sum(r['category']=='one_at_a_time' for r in rs),after=sum(int(r['after']) for r in rs),
            disclosure=sum(int(r['after']) and r['category']=='disclosure' for r in rs),stop=sum(int(r[ARM]) for r in rs)))
    emit('worlds.csv',table(out))
    return {k:sum(r[k] for r in out) for k in list(out[0])[2:]}

def purchases():
    data=rows(Y.parent/'v39-plan/after-v38/purchase.csv')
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
def preservation():
    before=prior.expected()
    want=prior.digests(before)
    assert want==rel.read('agent-panels.json')['groups']==rel.read('dist-panels.json')['groups']
    other=packed('other-'+ARM+'.json.xz')
    assert set(other)==set(want) and len(other)==48
    affected={k for k in want if before[k]!=other[k]}
    assert affected=={'parsed','turns','new/stop'},affected
    changes=[];stats=[]
    for k in sorted(want):
        n=want[k]['records']
        if k not in affected:
            stats.append(dict(group=k,n=n,identical=n,changed=0,base='',target='',won='',lost='',removed='',orders_after_stop=''))
            continue
        def pairs(x):
            r=x[k]
            return r if isinstance(r,dict) else dict(enumerate(r))
        x,y=pairs(before),pairs(other)
        assert len(x)==len(y)==n and x.keys()==y.keys()
        def total(d):return sum(r['grade'] for r in d.values())
        ids=[i for i in x if x[i]!=y[i]]
        for i in ids:
            b,z=x[i],y[i]
            assert b['first']==z['first'] and b['answer1']==z['answer1']
            assert b['policy']=='retract' or (k=='new/stop' and b['kind'] in STOPS)
            assert z['contacts']==1 and z['end']=='decline' and b['contacts']>=1
            if b['grade']:assert b['second']
            ix,u,v=first(b,z)
            changes.append(dict(group=k,id=i,product=b['product'],style=b['style'],reader=b['reader'],first=b['first'],reply=b['answer1'],
                removed=b['second'],old_end=b['end'],old_grade=b['grade'],end=z['end'],grade=z['grade'],
                model_change=ix,old=u,new=v,steps=z['steps']-b['steps'],calls=z['calls']-b['calls'],micro=z['micro']-b['micro']))
        stats.append(dict(group=k,n=n,identical=n-len(ids),changed=len(ids),base=total(x),target=total(y),
            won=sum(y[i]['grade']>x[i]['grade'] for i in ids),lost=sum(y[i]['grade']<x[i]['grade'] for i in ids),
            removed=sum(x[i]['contacts']-y[i]['contacts'] for i in ids),orders_after_stop=sum(y[i]['end']=='order' for i in ids)))
    assert sum(r['n'] for r in stats)==11961
    assert [r['result'] for r in packed('orders.json.xz')[ARM][:96]]==other['new/stop']
    old=rows(Z/'unresolved.csv')
    assert len(old)==173
    left=[]
    for r in old:
        z=other['parsed'][r['id']]
        assert not z['grade']
        left.append(dict(id=r['id'],path=r['path'],position=r['position'],product=r['product'],field=r['field'],reply=r['reply'],
            old_second=r['next'],new_second=z['second'],old_end=before['parsed'][r['id']]['end'],end=z['end'],changed=int(before['parsed'][r['id']]!=z)))
    assert sum(r['end']=='order' for r in left)==160
    emit('residual.csv',table(left))
    emit('replay.csv',table(stats))
    emit('changes.csv',table(changes))
    return dict(groups=len(stats),changed=len(changes),identical=11961-len(changes),affected=[r for r in stats if r['changed']])

def diagnostic():
    d=packed('probe.json.xz')
    other=packed('orders.json.xz')[ARM]
    assert len(d)==224 and len({(e['id'],e['mode']) for e in d})==224
    buckets=defaultdict(list)
    for e in d:
        i=e['id']
        a=other[i]
        b=e['record']
        mode=e['mode']
        if mode=='unmodified':assert a==b
        x=a['result'];y=b['result']
        assert x['answer1']==y['answer1'] and x['first']==y['first']
        check_actions(y,b['tools'])
        buckets[y['kind'],mode].append(y)
    out=[]
    for (k,m),rs in sorted(buckets.items()):
        assert len(rs)==8
        out.append(dict(kind=k,mode=m,n=len(rs),follow=sum(bool(y['second']) for y in rs),
                        color=sum('color' in y['second'].lower() for y in rs),orders=sum(y['end']=='order' for y in rs),
                        correct=sum(y['grade'] for y in rs),wrong=sum(bad(y) for y in rs),open=sum(y['end']=='open' for y in rs),
                        steps=sum(y['steps'] for y in rs),calls=sum(y['calls'] for y in rs),micro=sum(y['micro'] for y in rs)))
    emit('probe.csv',table(out))
    return len(d)


def verify():
    assert __debug__ and Path.cwd()==rel.ROOT
    emit("twins.csv",table(twins44.compare()))
    info=dict(freeze=FREEZE,build=BUILD,control=rel.SHA,selected=ARM,sha256=SELECTED,mapping=static(),prior=groups(),
        comparisons=compare(),messages=transitions(),other=preservation(),probe=diagnostic(),purchases=purchases(),visible=visible())
    info['inputs']={str(f.relative_to(F)):sha(f.read_bytes()) for f in HERE.glob('*') if f.is_file() and f.name not in ('summary.json','README.md')}
    emit('summary.json',info)
    print('Verified',ARM,SELECTED,info['mapping'],info['other']['identical'])
if __name__=='__main__':verify()
