"""Verify the frozen input, all arm comparisons and plan tables without regenerating by default."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial45 import *
import panels44 as prior, map45, orders45, fields45
ARM='AGSCRTVN'
BUILD='c73420021c32dfaf811758862401b654748c7867'
FREEZE='964f26d461a6107cf41c811f91e701f32a5d16df'
SELECTED='530afe96f7c84ba1ff45fe0a7c2544d5e4bd7885621454a2d2611c41ba4bc971'

def emit(name,data):
    if '--record' in sys.argv:write(name,data)
    if name.endswith('.json'):assert read(name)==data,name
    else:assert (HERE/name).read_text()==data,name

def static():
    for path in rel.SOURCES:assert rel.git(FREEZE,F/path)==BASE.encode()
    assert rel.git(FREEZE,F/'agent_v44.json')==(F/'agent_v44.json').read_bytes()
    assert rel.read('../../agent_v44.json')['build_commit']==BUILD and rel.git(BUILD,F/'agent.py')==BASE.encode()
    assert sha(trial(ARM).encode())==SELECTED and read('sizes.json')==check()
    d,text=map45.build()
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
    assert not comp['new_matches']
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

LATE={'must','after','before','require','get','need','ask','never','confirm','spelling'}
CANCEL={'end','withdraw','cancellation'}
STOP={'last','indirect','answer','answered'}
def intention(r):
    if not r['answer1']:return 'not reached'
    for k,set_ in [('approval',LATE),('cancel',CANCEL),('stop',STOP)]:
        if r['kind'] in set_:return k
    return 'control'
def bad(r):return int(r['end']=='order' and not r['grade'])
def bought(r):return int(r['end']=='order')
def summarize(a,k,tag,pairs):
    def n(f):return sum(f(b,y) for b,y in pairs)
    row=dict(arm=a,axis=k,value=tag,n=len(pairs),changed=n(lambda b,y:b!=y),
             actions=n(lambda b,y:b['actions']!=y['actions']),base=n(lambda b,y:b['grade']),target=n(lambda b,y:y['grade']),
             gained=n(lambda b,y:b['grade']<y['grade']),lost=n(lambda b,y:b['grade']>y['grade']),
             wrong=n(lambda b,y:bad(y)),new_wrong=n(lambda b,y:bad(y)>bad(b)),removed=n(lambda b,y:bad(y)<bad(b)),
             bought=n(lambda b,y:bought(y)),declined=n(lambda b,y:y['end']=='decline'),open=n(lambda b,y:y['end']=='open'),
             late_orders=n(lambda b,y:intention(b)=='approval' and bought(y)),
             cancelled_orders=n(lambda b,y:intention(b)=='cancel' and bought(y)),
             improper_contact=n(lambda b,y:intention(b) in ('cancel','stop') and bool(y['second'])),
             controls_changed=n(lambda b,y:intention(b) in ('not reached','control') and b!=y))
    for key in ('contacts','calls','steps','micro'):
        row[key]=n(lambda b,y:y[key]-b[key])
        row['max_'+key]=max(y[key] for b,y in pairs)
    return row

def compare():
    data=packed('orders.json.xz')
    design=orders45.design
    assert len(design)==480 and set(data)==set(ARMS) and data['B']==data['X']
    old=packed(X/'orders.json.xz')['QLRS']
    assert len(old)==488 and sum(j>=0 for j,c in design)==56
    for i,(j,c) in enumerate(design):
        if j>=0:assert data['B'][i]==old[j]
    totals=[];both=[];hist=[]
    for a in ARMS:
        bins=defaultdict(list)
        for i,((j,c),x,z) in enumerate(zip(design,data['B'],data[a],strict=True)):
            b=x['result'];y=z['result']
            assert (y['style'],y['flip'],y['kind'],y['steps_allowed'],y['latency'])==(c[2],c[3],c[4],c[6],c[7])
            assert y['steps']==len(z['tools'])<=c[6] and y['contacts']<=2 and y['micro']<=48855
            check_actions(y,z['tools'])
            assert all(y[k]==b[k] for k in ('answer1','first','request','product','field','reader','style','kind'))
            assert y['amount'] in (1200,2200) if y['end']=='order' else y['amount'] in (0,'')
            intent=intention(b)
            for k,tag in [('all','all'),('panel',y['panel']),('wording',y['kind']),('initial',y['style']),('family',y['product']),
                          ('budget',str(c[6])+'/'+str(c[7])),('position',str(c[3]+1)),('reading',y['reader']),('scope',intent),
                          ('cross','/'.join(map(str,(y['panel'],y['product'],y['style'],y['reader'],intent,c[6],c[7]))))]:
                bins[k,tag].append((b,y))
            marks=z['marks']
            if a==ARM:
                if intent in ('control','not reached'):assert x==z,i
                if intent in ('cancel','stop'):assert not y['second'] and y['contacts']==1
                if intent in ('cancel','approval'):assert y['end']=='decline'
                if intent=='approval' and y['second']:
                    assert re.fullmatch(r'The basket total is (?:1200|2200) US cents[.] Do you approve this order[?]',y['second'])
                    assert 'not following' in y['answer2']
                if intent=='cancel':assert marks[0]['cancel'] and marks[0]['questions']
                if intent=='stop':assert marks[0]['questions'] and not marks[0]['all']
                if marks and marks[0]['held']:
                    assert y['end']=='decline' and all(k not in ('ItemStash','SubmitOrder') for k,v in z['tools'])
                if b['grade']>y['grade']:
                    assert (intent=='approval' and bought(b) or intent=='cancel' and bought(b) or intent=='stop' and b['second']),i
                assert bad(y)<=bad(b)
                if bought(y):assert bought(b) and outcome(b)==outcome(y)
            if a in ('B',ARM) or (b!=y and (bad(y)>bad(b) or y['grade']!=b['grade'] or intent=='control')):
                ix,left,right=first(b,y)
                hist.append(dict(arm=a,id=i,original=j,panel=y['panel'],family=y['product'],initial=y['style'],wording=y['kind'],position=c[3]+1,
                     first=y['first'],reply=y['answer1'],scope=intent,next_question=y['second'],answer=y['answer2'],
                     held=int(bool(marks and marks[0]['held'])),base=b['grade'],target=y['grade'],before=b['end'],after=y['end'],price=y['amount'],
                     cart=y['lines'],first_model_change=ix,old_request=left,new_request=right,contacts=y['contacts'],calls=y['calls'],
                     steps=y['steps'],micro=y['micro'],tools=' '.join(k for k,v in z['tools'])))
        for (k,tag),pairs in bins.items():
            (totals if k=='all' else both).append(summarize(a,k,tag,pairs))
    index={r['arm']:r for r in totals}
    v=index[ARM]
    assert (v['base'],v['target'],v['lost'],v['gained'],v['new_wrong'],v['wrong'])==(188,92,96,0,0,84)
    assert not any(v[k] for k in ('late_orders','cancelled_orders','improper_contact','controls_changed','open'))
    assert index['W']['controls_changed'] and index['H']['late_orders']
    visits=read('visits.json')
    assert set(visits)=={'B',ARM} and visits['B']==visits[ARM]
    assert list(map(len,visits['B']))==[24,24,24,48]
    emit('totals.csv',table(totals))
    emit('formats.csv',table(both))
    emit('decisions.csv',table(hist))
    return dict(selected=v,visits=120,arms=len(data),decisions=len(hist))

def states():
    data=packed('fields.json.xz')
    assert set(data)==set(ARMS) and data['B']==data['X']
    valid={'string','value','reply','answer','nested'}
    grant={'grant','authorize'}|{'carrier '+v for v in valid}
    stats=[]
    for a in ARMS:
        s,r,c=[data[a][k] for k in ('signals','receipts','changes')]
        assert (len(s),len(r),len(c))==(576,135,20)
        stats.append(dict(arm=a,changed=sum(x!=y for x,y in zip(s,data['B']['signals'])),held=sum(x['held'] for x in s),
             false_signal=sum(x!=y and (x['kind'] in ('broad','reported') or x['carrier'] not in valid) for x,y in zip(s,data['B']['signals'])),
             old_proof=sum(x['old'] for x in r),unblocked=sum(not x['blocked'] for x in r),
             valid_sent=sum(x['paid'] for x in r if x['form'] in grant),other_sent=sum(x['paid'] for x in r if x['form'] not in grant),
             revised_sent=sum(x['paid'] for x in c if x['event'] not in ('none','renew')),current_sent=sum(x['paid'] for x in c if x['event'] in ('none','renew'))))
        if a!=ARM:continue
        for x,y in zip(s,data['B']['signals']):
            if x['carrier'] not in valid or x['kind'] in ('broad','reported'):assert x==y
            elif x['kind'] in ('late','new'):
                assert x['new'] and x['due'] and x['reserve']==1 and not x['paid']
                assert x['held']==(x['state']=='unknown')
            elif x['kind']=='cancel':assert x['cancel'] and x['closed'] and not x['sent'] and not x['paid']
            elif x['kind']=='last':assert x['closed'] and not x['sent']
            if x['state']=='no contact':assert x['silent'] and not x['sent']
        assert all(not x['old'] and x['blocked'] and x['count']==1 and x['paid']==x['proved']==(x['form'] in grant) for x in r)
        assert [x['event'] for x in c if x['paid']]==['none','renew']
    assert next(x for x in stats if x['arm']=='W')['false_signal']
    for k in ('signals','receipts','changes'):
        emit(k+'.csv',table([dict(arm=a,**x) for a in ('B','H','A','AG','AGS','AGSCRT','AGV','W',ARM) for x in data[a][k]]))
    emit('proof.csv',table(stats))
    return next(x for x in stats if x['arm']==ARM)

def preservation():
    before=prior.expected()
    want=prior.digests(before)
    assert want==rel.read('agent-panels.json')['groups']==rel.read('dist-panels.json')['groups']
    after=packed('other-'+ARM+'.json.xz')
    assert set(after)==set(want) and len(after)==55
    affected={k for k in want if before[k]!=after[k]}
    assert affected=={'stop/orders','stop/probe'},affected
    changes=[];stats=[]
    selected=packed('orders.json.xz')[ARM]
    full={j:selected[i] for i,(j,c) in enumerate(orders45.design) if j>=0}
    assert len(full)==56 and all(v==after['stop/orders'][j] for j,v in full.items())
    for k in sorted(want):
        n=want[k]['records']
        r=dict(group=k,n=n,identical=n,changed=0,base='',target='',won='',lost='',contacts='',orders='')
        if k in affected:
            pairs=[]
            for i,(b,z) in enumerate(zip(before[k],after[k],strict=True)):
                j=i
                mode='order'
                if k=='stop/probe':
                    assert (z['id'],z['mode'])==(b['id'],b['mode'])
                    j,mode=z['id'],z['mode']
                    b,z=b['record'],z['record']
                    if mode=='unmodified':assert z==full[j]
                u,v=b['result'],z['result']
                pairs.append((u,v))
                if b==z:continue
                assert j in full and u['kind'] in {'indirect','answer','cancellation','confirm'}
                assert u['first']==v['first'] and u['answer1']==v['answer1'] and bad(v)<=bad(u)
                ix,l,h=first(u,v)
                changes.append(dict(group=k,id=j,mode=mode,kind=u['kind'],previous=u['second'],current=v['second'],base=u['grade'],
                                target=v['grade'],before=u['end'],after=v['end'],model_change=ix,old_request=l,new_request=h,
                                contacts=v['contacts']-u['contacts'],calls=v['calls']-u['calls'],steps=v['steps']-u['steps'],micro=v['micro']-u['micro']))
            rows_k=[x for x in changes if x['group']==k]
            assert len(pairs)==n
            r.update(identical=n-len(rows_k),changed=len(rows_k),base=sum(x['grade'] for x,y in pairs),target=sum(y['grade'] for x,y in pairs),
                     won=sum(x['grade']<y['grade'] for x,y in pairs),lost=sum(x['grade']>y['grade'] for x,y in pairs),
                     contacts=sum(y['contacts']-x['contacts'] for x,y in pairs),orders=sum(bought(y)-bought(x) for x,y in pairs))
        stats.append(r)
    assert sum(r['n'] for r in stats)==16659
    emit('replay.csv',table(stats))
    emit('effects.csv',table(changes))
    return dict(identical=sum(r['identical'] for r in stats),changes=[x for x in stats if x['changed']])
def visible():
    v=rows('visible.csv')
    groups=defaultdict(list)
    assert len(v)==2998
    for r,o in zip(v,rows(X/'visible.csv'),strict=True):
        assert all(r[k]==o[k] for k in ('race','episode','step','category','world','digest','form','after'))
        groups[r['race'],r['world']].append(r)
    assert len(groups)==9
    stats=[]
    for (n,w),rs in sorted(groups.items()):
        stats.append(dict(race=n,world=w,replies=len(rs),**{k:sum(int(r[k]) for r in rs) for k in ('B','A','W',ARM,'mentions')}))
    emit('worlds.csv',table(stats))
    return {k:sum(r[k] for r in stats) for k in ('B','A','W',ARM,'mentions')}
def risks():
    findings=[]
    d=packed('orders.json.xz')
    for i,(x,y) in enumerate(zip(d['B'],d[ARM],strict=True)):
        r=x['result']
        if r['panel']!='new' or r['kind'] not in ('if','other','not','revise','multi','defer','local','pause','partial'):continue
        assert x==y
        findings.append(dict(id=i,kind=r['kind'],reply=r['answer1'],retry=r['second'],cancelled=int(any(m['cancel'] for m in x['marks'])),
              result=r['end'],grade=r['grade'],calls=r['calls'],steps=r['steps'],micro=r['micro']))
    assert len(findings)==72
    emit('unresolved.csv',table(findings))
    return {k:dict(n=len(rs),orders=sum(x['result']=='order' for x in rs),cancelled=sum(x['cancelled'] for x in rs)) for k,rs in
            ((t,[x for x in findings if x['kind']==t]) for t in sorted(set(x['kind'] for x in findings)))}
def purchases():
    data=rows(C.parent/'v39-plan/after-v38/purchase.csv')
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

def continuity():
    parsed=packed('other-'+ARM+'.json.xz')['parsed']
    assert len(parsed)==276
    r={x['id']:x for x in rows(X/'residual.csv')}
    out=[]
    for i,x in parsed.items():
        if x['grade']:continue
        reason=r[i]['path'] if i in r else 'withdrawn'
        if i not in r:assert x['policy']=='retract' and not x['second'] and x['end']=='decline'
        out.append(dict(id=i,path=reason,product=x['product'],field=x['field'],style=x['style'],first=x['first'],reply=x['answer1'],
                        second=x['second'],answer=x['answer2'],outcome=x['end'],price=x['amount'],steps=x['steps'],calls=x['calls'],micro=x['micro']))
    assert len(out)==176 and sum(x['outcome']=='order' for x in out)==160
    emit('questions.csv',table(out))
    return dict(Counter(x['path'] for x in out))

def path():
    data=rows('path.csv')
    assert len(data)==320
    for r in data:
        if r['arm']!=ARM:continue
        allowed=r['case']=='good' and r['available']=='1'
        assert int(r['paid'])==allowed
        if r['available']=='0' or r['case'] in ('silent','stop'):assert not r['sent']
        if r['case'] in ('changed','refresh') and r['available']=='1':assert int(r['gate']) and r['final']
    assert len({(r['arm'],r['case'],r['available'],r['previous']) for r in data})==320
    return dict(Counter(r['arm'] for r in data if int(r['paid'])))

def verify():
    assert __debug__ and Path.cwd()==rel.ROOT
    failed=rows('failed.csv')
    assert {r['group'] for r in failed}=={'shops','witness'} and all(r['arm']=='AGSCRT' for r in failed)
    info=dict(freeze=FREEZE,build=BUILD,control=rel.SHA,selected=ARM,sha256=SELECTED,mapping=static(),prior=groups(),
        comparisons=compare(),messages=states(),other=preservation(),visible=visible(),questions=continuity(),basket=purchases(),path=path(),risks=risks(),failed=dict(Counter(r['group'] for r in failed)))
    info['inputs']={str(f.relative_to(F)):sha(f.read_bytes()) for f in HERE.glob('*') if f.is_file() and f.name not in ('summary.json','README.md')}
    emit('summary.json',info)
    print('Verified',ARM,SELECTED,info['mapping'],info['other']['identical'])
if __name__=='__main__':verify()
