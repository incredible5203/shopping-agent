"""Verify the frozen input, all arm comparisons and plan tables without regenerating by default."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial43 import *
import panels42 as prior, map43, cases43, products43, language43
import cold43
ARM='TRVJ'
BUILD='ca9c838e1c11f2a32576ce3f53e0ea64be522532'
FREEZE='2d234a2e658442d871467aebbb09c981bd098499'
SELECTED='07b5236888e329824aa44dbf35a8d1e48a92f02e146497871f7448c3a3579c5b'

def emit(name,data):
    if '--record' in sys.argv:write(name,data)
    if name.endswith('.json'):assert read(name)==data,name
    else:assert (HERE/name).read_text()==data,name

def static():
    for path in rel.SOURCES:assert rel.git(FREEZE,F/path)==BASE.encode()
    assert rel.git(FREEZE,F/'agent_v42.json')==(F/'agent_v42.json').read_bytes()
    assert rel.read('../../agent_v42.json')['build_commit']==BUILD and rel.git(BUILD,F/'agent.py')==BASE.encode()
    assert sha(trial(ARM).encode())==SELECTED and read('sizes.json')==check()
    d,text=map43.build()
    assert packed('dependencies.json.xz')==json.loads(json.dumps(d)) and text==(HERE/'related.csv').read_text()
    assert len(d['functions'])==1138
    return dict(functions=len(d['functions']),fields=len(d['fields']),entries=len(rows('related.csv')),methods=len({r['method'] for r in rows('related.csv')}))

def groups():
    t=read('inherited-'+ARM+'.json')
    b=rel.read('agent-tests.json')['groups']
    assert t.keys()==b.keys() and len(t)==243 and b==rel.read('dist-tests.json')['groups']
    comp=t['compare']
    assert comp['control']==dict(sha256=rel.SHA,bytes=rel.SIZE,build=BUILD)
    assert comp['changed']==['Interview._state','Interview.hear_answer','Interview.send'] and not comp['new_matches']
    assert comp['sha256']==SELECTED and comp['bytes']==len(trial(ARM).encode()) and comp['trial']==ARM
    assert comp['peers']==rel.read('audit.json')['peers'] and comp['reachable']==1138
    hist=t['history']
    assert hist['checks']==b['history']['checks'] and hist['verified'] and hist['records']==32
    ordinary=set(t)-{'history','compare'}
    norm={k for k in ordinary if t[k].get('normalized')}
    for k in ordinary:
        assert t[k]['equal']
        if k in norm:
            assert b[k]['normalized'] and t[k]['expected']==b[k]['expected']
            assert t[k]['actual']['records']==b[k]['actual']['records']
        else:assert t[k]==b[k],k
    assert len(norm)==20
    return dict(groups=len(t),normalized=len(norm),identical=len(ordinary)-len(norm),history=hist['checks'],comparison=comp)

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

def evaluate():
    saved=packed('reading.json.xz')
    capture=prior.expected()
    assert saved['B/turns']==capture['turns'] and saved['B/parsed']==capture['parsed']==saved['X/parsed']
    def view(table):return {a:rs for k,rs in saved.items() for a,p in [k.split('/')] if p==table}
    products=packed('products.json.xz')
    language=packed('language.json.xz')
    assert set(products)==set(ARMS) and products['B']==products['X']
    assert len(products['B'])==len(list(products43.designs()))==300
    assert len(language['B'])==len(list(language43.designs()))==432
    assert set(language)==set('B J R V RV RVJ T TJ TR TV TRV TRVJ N'.split())
    visits=read('visits.json')
    assert set(visits)=={'B','Q','TRV','PRV',ARM} and all(v==visits['B'] for v in visits.values())
    panels=dict(parsed=view('parsed'),turns=view('turns'),products=products,language=language)
    assert set(view('turns'))==set(view('trace'))=={'B','TRV',ARM}
    assert set(view('parsed'))==set('B TRV TRVJ X A D K P Q T R V J RVJ N'.split())
    totals=[]
    details=[]
    changes=[]
    for panel,data in panels.items():
        base=data['B']
        for arm in sorted(data):
            after=data[arm]
            assert len(after)==len(base)
            stats=defaultdict(Counter)
            for i in (base.keys() if isinstance(base,dict) else range(len(base))):
                x,y=base[i],after[i]
                assert x['first']==y['first'] and x['answer1']==y['answer1']
                for r in (x,y):
                    assert r['steps']<=r['steps_allowed'] and r['contacts']==bool(r['first'])+bool(r['second'])<=2
                    assert r['micro']<=48855
                    if r['grade'] and r.get('score',1):assert r['amount']==(1200 if r['panel']=='already correct' else 2200)
                    if 'tools' in r:
                        check_actions(r,r['tools'])
                        assert sum(a=='SubmitOrder' for a,_ in r['tools'])==int(r['end']=='order')
                label=x['panel']
                mode=x.get('mode',x['reader'])
                wrong=lambda r:r['end']=='order' and not r['grade']
                enabled=x.get('score',1)
                diff=outcome(x)!=outcome(y)
                record=dict(n=1,scored=enabled,before=x['grade']*enabled,after=y['grade']*enabled,
                    won=int(x['grade']<y['grade'])*enabled,lost=int(x['grade']>y['grade'])*enabled,
                    new_wrong=int(wrong(y) and not wrong(x))*enabled,wrong_switch=int(wrong(y) and wrong(x) and diff)*enabled,
                    wrong=int(wrong(y))*enabled,open=int(y['end']=='open'),new_open=int(y['end']=='open' and x['end']!='open'),
                    different=int(diff),actions=int(x['actions']!=y['actions']),facts=int(active(x)!=active(y)),
                    contacts=y['contacts']-x['contacts'],calls=y['calls']-x['calls'],steps=y['steps']-x['steps'],micro=y['micro']-x['micro'])
                for key in [(label,mode,x['product']),('all','all','all')]:
                    c=stats[key]
                    c.update(record)
                    for k in ('micro','steps','calls','contacts'):c['maximum_'+k]=max(c['maximum_'+k],y[k])
                if x!=y and (arm in ('Q','K','N','TRV',ARM) or record['lost'] or record['new_wrong']):
                    n,l,h=first(x,y)
                    changes.append(dict(panel=panel,id=i,arm=arm,group=label,reader=mode,product=x['product'],style=x['style'],
                        form=x.get('form',x['policy']),first_model=n,old_stage=l,new_stage=h,old_contacts=x['contacts'],new_contacts=y['contacts'],
                        old_active=repr(active(x)),new_active=repr(active(y)),old_lines=x['lines'],new_lines=y['lines'],old_amount=x['amount'],new_amount=y['amount'],
                        **record))
                if arm==ARM:
                    assert not (record['lost'] or record['new_wrong'] or record['wrong_switch'] or record['new_open']),(panel,i,record)
                    assert y['contacts']<=x['contacts'] and (not y['second'] or (x['second'],x['answer2'])==(y['second'],y['answer2'])),(panel,i)
                    if not enabled or (panel=='products' and label=='scope'):assert x==y,(panel,i)
            for (p,q,f),c in sorted(stats.items()):
                if p=='all':totals.append(dict(panel=panel,arm=arm,**c))
                else:details.append(dict(panel=panel,arm=arm,group=p,reader=q,product=f,**c))
    paths=[]
    for arm in ('B',ARM):
        for i,x in sorted(saved[arm+'/parsed'].items(),key=lambda z:int(z[0])):
            steps=[e for e in x['events'] if e['step']=='hear_answer']
            k=('correct' if x['grade'] else 'disclosed' if x['observed'] else 'not disclosed')+' / '+str(x['contacts'])
            paths.append(dict(arm=arm,id=i,group=k,panel=x['panel'],field=x['field'],style=x['style'],cue=x['policy'],
                reader=x['reader'],first=x['requested_first'],contacts=x['contacts'],disclosed=int(x['observed']),
                read=repr([e['kind'] for e in steps]),labels=repr([e['labels'] for e in steps]),
                stored=repr(active(x)),end=x['end'],amount=x['amount'],correct=x['grade']))
    emit('decisions.csv',table(paths))
    counts={a:dict(Counter(x['group'] for x in paths if x['arm']==a)) for a in ('B',ARM)}
    assert counts['B']=={'correct / 2':85,'disclosed / 1':16,'disclosed / 2':2,'not disclosed / 0':8,
                          'not disclosed / 1':127,'not disclosed / 2':38}
    wins={r['id'] for r in changes if r['arm']==ARM and r['panel']=='parsed' and r['won']}
    unresolved=[]
    for i,r in sorted(saved[ARM+'/parsed'].items(),key=lambda z:int(z[0])):
        if r['grade']:continue
        assert not r['observed'] and saved['B/parsed'][i]==r
        events=[e for e in r['events'] if e['step']=='hear_answer']
        cause='no delivery' if not r['first'] else 'list closed' if not r['second'] else 'approval' if 'approve' in r['second'] else 'color retry'
        if cause=='color retry':assert r['second'].startswith('What color ') and not r['requested_first']
        if cause=='approval':assert r['end']=='decline'
        if cause=='list closed':assert [e['kind'] for e in events]==['lost']
        unresolved.append(dict(id=i,path=cause,style=r['style'],case=r['panel'],product=r['product'],field=r['field'],position=1 if r['requested_first'] else 2,
            first=r['first'],reply=r['answer1'],policy=r['policy'],reader=r['reader'],step_limit=r['steps_allowed'],latency=r['latency'],next=r['second'],
            response=r['answer2'],kinds=repr([e['kind'] for e in events]),done=repr([e['done'] for e in events]),result=r['end']))
    assert Counter(r['path'] for r in unresolved)=={'no delivery':8,'list closed':127,'approval':4,'color retry':34}
    assert Counter(r['policy'] for r in unresolved if r['path']=='color retry')['retract']==3
    assert sum(x['path']=='list closed' and x['position']==2 for x in unresolved)==88
    assert sum(x['result']=='order' for x in unresolved)==169
    emit('unresolved.csv',table(unresolved))
    assert wins=={r['id'] for r in paths if r['arm']=='B' and r['group'].startswith('disclosed /')}
    for a,d in view('trace').items():
        assert set(d)==wins
        for i,seq in d.items():
            row=saved[a+'/parsed'][i]
            check_actions(row,seq)
            assert sum(k=='SubmitOrder' for k,v in seq)==1 and row['amount']==(1200 if a=='B' else 2200)
    assert [r['id'] for r in changes if r['arm']=='Q' and r['panel']=='products' and r['lost']]==[136]
    assert sum(x!=y for x,y in zip(language['B'],language['N']) if not x['score'])==240
    emit('totals.csv',table(totals))
    emit('by-product.csv',table(details))
    emit('changes.csv',table(changes))
    chosen={x['panel']:[x[k] for k in ('before','after','won','lost')] for x in totals if x['arm']==ARM}
    assert chosen==dict(parsed=[85,103,18,0],turns=[323,323,0,0],products=[95,200,105,0],language=[24,120,96,0]),chosen
    return dict(chosen=chosen,counts=counts,visits=sum(map(len,visits['B'].values())),changes=len(changes))

def transitions():
    emit('cold.csv',table(cold43.build()))
    designs=list(cases43.designs())
    assert (HERE/'cases.csv').read_text()==table(designs)
    data=packed('cases.json.xz')
    assert set(data)==set(ARMS) and len(designs)==519 and data['B']==data['X']
    report=[]
    for arm in ARMS:
        counts=defaultdict(Counter)
        for d,x,y in zip(designs,data['B'],data[arm],strict=True):
            target=[d['field']+': '+d['value']]
            good=d['valid']
            hit=int(good and y['active']==target)
            added=int(not good and y['active']!=x['active'])
            for k in ('all',d['panel']):
                counts[k].update(n=1,eligible=good,read=hit,unsupported=added,changed=int(x!=y))
            if arm==ARM:
                if good:assert hit,(d,y)
                else:assert x==y,(d,x,y)
        for k,r in counts.items():report.append(dict(arm=arm,panel=k,**r))
    emit('signals.csv',table(report))
    overview={x['arm']:x for x in report if x['panel']=='all'}
    assert overview[ARM]['read']==overview[ARM]['eligible']==122 and overview['B']['read']==6
    assert overview['N']['unsupported']==297
    return overview[ARM]

def public():
    # Keep one row per visible property. Distinguish exchanges, properties and exact reply text.
    data=rows('visible.csv')
    keys=['B','Q','TRV',ARM,'N']
    fields=lambda x:tuple(x[k] for k in ('race','world','episode','step','digest'))
    prior={fields(r):r for r in rows(E/'public.csv')}
    forms={fields(r):r for r in rows(E/'forms.csv')}
    assert len(prior)==2998
    for r in data:
        t=prior[fields(r)]
        assert all(r[k]==t[k] for k in ('form','category','after'))
    assert len(data)==3781 and len({fields(x) for x in data})==2173
    summary=[]
    for name in ('after','all plain','two fields'):
        for category in ('all','disclosure','confused','indifferent','ack','one_at_a_time'):
            subset=[r for r in data if (category=='all' or r['category']==category) and
                (int(r['after']) if name=='after' else r['form']==('plain' if name=='all plain' else 'listed'))]
            if not subset:continue
            val=lambda k,n=1:sum(int(r[k])>=n for r in subset)
            summary.append(dict(panel=name,category=category,n=len(subset),details=val('details'),exact=val('distinct'),contrast=val('distinct',2),
                   nearby=val('nearby'),literal=val('literal'),matched=val('matched'),ambiguous=val('matched',2),echo=val('echo'),**{a:val(a) for a in keys}))
    assert table(summary)==(HERE/'public.csv').read_text()
    assert sum(int(x[ARM]) for x in data)==1 and not any(int(x[ARM]) for x in data if x['category']!='disclosure' or int(x['after']))
    worlds=[]
    for z in rows('../v41-plan/worlds.csv'):
        pool=[x for x in data if x['world']==z['world'] and x['race']==z['race']]
        after=[x for x in pool if int(x['after'])]
        need=[x for x in after if x['category']=='disclosure']
        assert len(after)==int(z['first']) and len(need)==int(z['first_fact'])
        listed=[x for x in pool if x['form']=='listed']
        assert len(listed)%2==0
        worlds.append(dict(race=z['race'],world=z['world'],replies=z['all_replies'],plain=len(pool)-len(listed),lists=len(listed)//2,
            after=len(after),disclosed=len(need),unique=len({x['digest'] for x in need}),details=sum(bool(int(x['details'])) for x in need),
            exact=sum(bool(int(x['distinct'])) for x in need),contrast=sum(int(x['distinct'])>=2 for x in need),
            literal=sum(bool(int(x['matched'])) for x in need),**{k:sum(int(forms[fields(x)][k]) for x in need) for k in ('digit','measure','bound','page','relation')},
            coverage=sum(int(x[ARM]) for x in pool),after_coverage=sum(int(x[ARM]) for x in need),
            naive_nonfacts=sum(int(x['N']) for x in pool if x['category']!='disclosure')))
    assert len(worlds)==9 and sum(x['disclosed'] for x in worlds)==68
    emit('worlds.csv',table(worlds))
    return dict(observed=len(prior),fields=len(data),worlds=len(worlds),groups=summary)

def preservation():
    before=prior.expected()
    want=prior.digests(before)
    assert want==rel.read('agent-panels.json')['groups']==rel.read('dist-panels.json')['groups']
    other=packed('other-'+ARM+'.json.xz')
    assert set(other)==set(want)-{'turns','parsed'}
    assert {k for k in other if other[k]!=before[k]}=={'actions/parsed'}
    key='actions/parsed'
    saved=packed('reading.json.xz')
    assert set(other[key])==set(before[key])
    changed={i for i in other[key] if other[key][i]!=before[key][i]}
    assert changed=={'335','371'}
    for i,seq in other[key].items():
        check_actions(saved[ARM+'/parsed'][i],seq)
        if i in changed:
            assert seq==saved[ARM+'/trace'][i] and before[key][i]==saved['B/trace'][i]
    count=sum(want[k]['records'] for k in other)
    assert count==9576
    return dict(groups=len(other),unchanged=count-len(changed),changed={key:sorted(changed)})

def paired_orders():
    # Match the exact task apart from one controlled dimension. No order inference from marginal rates.
    data=rows('../v39-plan/after-v38/purchase.csv')
    by={(r['group'],*r['case'].split('/')):r for r in data}
    assert len(by)==len(data)==1680
    trial_data=packed('../v40-plan/cart.json.xz')
    out=[]
    failed=[]
    for label,index,low,high in [('family',3,'0','1'),('step margin',4,'4','10'),('lines',5,'one','pair'),
                                  ('reply',2,'open','yes'),('stop',2,'yes','no')]:
        buckets=defaultdict(Counter)
        for k,r in by.items():
            if k[index]!=low:continue
            u=(*k[:index],high,*k[index+1:])
            if u not in by:continue
            q=by[u]
            left,right=r['result'],q['result']
            if left!='wrong' and right=='wrong':
                failed.append(dict(factor=label,group=k[0],tag=k[1],before=r['case'],after=q['case'],previous=left,
                      incomplete=q['incomplete'],early=q['early_conflicts'],late=q['late_checks'],first=q['first_id']))
            for g in (k[0],'all'):
                c=buckets[g]
                c.update(pairs=1,wrong_before=int(left=='wrong'),wrong_after=int(right=='wrong'),
                         both_wrong=int(left==right=='wrong'),both_correct=int(left==right=='correct'),
                         into_wrong=int(left!='wrong' and right=='wrong'),out_of_wrong=int(left=='wrong' and right!='wrong'),
                         corrected=int(left=='wrong' and right=='correct'),regressed=int(left=='correct' and right=='wrong'),
                         bad_proof_before=int(r['incomplete']),bad_proof_after=int(q['incomplete']),
                         into_miss=int(left=='wrong' and right=='miss'),held_after=int(right=='held'))
        for g,c in sorted(buckets.items()):out.append(dict(factor=label,group=g,source=low,target=high,**c))
    emit('pairs.csv',table(out))
    assert Counter((r['factor'],r['tag'],r['previous']) for r in failed)=={(k,t,z):8 for k,z,tags in [
        ('step margin','miss',['decimal','partial','stale']),('lines','correct',['hidden','pendingHidden','zeroCost'])] for t in tags}
    emit('risk.csv',table(failed))
    mechanisms=defaultdict(Counter)
    for (group,tag,answer,flip,steps,lines,policy),r in by.items():
        key=r['case']
        base=trial_data['B/'+group][key]
        assert base['after']==r['result'] and int(base['unproven'])==int(r['incomplete'])
        if r['result']!='wrong':continue
        assert r['ranked']=='0' and r['cart_blocks']=='0' and r['bad_edit']=='1' and r['terminal']=='pay'
        signal='both' if r['direct'] and r['nested'] else 'direct' if r['direct'] else 'nested' if r['nested'] else 'none'
        assert (signal=='none')==bool(not r['early_conflicts'])
        choice='price' if r['early_choice'] else 'proposal'
        c=mechanisms[signal,choice,lines]
        c.update(wrong=1,unknown=int(bool(r['unknown'])),incomplete=int(r['incomplete']),bad_contact=int(r['bad_contact']))
        for a in ('F','IEF','NIEF'):
            res=trial_data[a+'/'+group][key]
            c[a+'_won']+=int(res['after']=='correct')
            c[a+'_miss']+=int(res['after']=='miss')
            c[a+'_switch']+=int(res['after']=='wrong' and res['new']!=base['new'])
    emit('orders.csv',table([dict(signal=g,choice=k,lines=p,**c) for (g,k,p),c in sorted(mechanisms.items())]))
    totals=sum(mechanisms.values(),Counter())
    assert [totals[k] for k in ('wrong','unknown','incomplete','F_won','F_miss','NIEF_won','NIEF_switch')]==[416,392,16,0,120,86,134]
    assert sum(c['wrong'] for (g,k,l),c in mechanisms.items() if g!='none')==248
    assert sum(c['wrong'] for (g,k,l),c in mechanisms.items() if k=='price')==196
    assert sum(int(x['incomplete']) for x in data)==20
    return dict(pairs=[r for r in out if r['group']=='all'],wrong=dict(totals))

def withdrawal():
    import stop43
    data=packed('stop.json.xz')
    cases=list(stop43.designs())
    assert len(cases)==96 and set(data)==set(stop43.MODES)
    assert data['B']==data[ARM] and data['stop']==data['joint'] and data['pause']==data['joint pause']
    out=[]
    for arm in stop43.MODES:
        buckets=defaultdict(Counter)
        for (i,style,flip,kind),x,y in zip(cases,data['B'],data[arm],strict=True):
            assert (y['style'],y['flip'],y['kind'])==(style,flip,kind)
            assert x['first']==y['first'] and x['answer1']==y['answer1']
            assert y['steps']<=y['steps_allowed'] and y['micro']<=48855
            global_stop=kind.startswith('stop')
            if style=='no contact':
                assert x==y and not y['contacts']
            elif global_stop:
                assert x['contacts']==2 and y['contacts']==(2 if arm in ('B',ARM) else 1)
                if style=='approval':assert y['end']=='decline'
                else:assert y['end']=='order'
            elif arm!='wide':assert x==y
            c=buckets[style,kind]
            c.update(n=1,delivered=int(bool(y['first'])),second=int(bool(y['second'])),
                after_stop=int(global_stop and bool(y['second'])),changed=int(x!=y),changed_actions=int(x['actions']!=y['actions']),
                order=int(y['end']=='order'),decline=int(y['end']=='decline'),target=y['grade'],
                lost_target=int(x['grade']>y['grade']),added_wrong=int(x['grade']>y['grade'] and y['end']=='order'),
                calls=y['calls']-x['calls'],steps=y['steps']-x['steps'],micro=y['micro']-x['micro'])
        for (style,kind),c in sorted(buckets.items()):out.append(dict(arm=arm,style=style,kind=kind,**c))
    emit('withdrawal.csv',table(out))
    sums={a:[sum(r[k] for r in out if r['arm']==a) for k in ('second','after_stop','target','lost_target','added_wrong')] for a in data}
    assert sums['B']==[64,24,16,0,0] and sums['wide']==[8,0,2,14,14]
    assert sums['pause']==sums['stop']==[40,0,10,6,6]
    return sums

def verify():
    assert __debug__ and Path.cwd()==rel.ROOT
    info=dict(freeze=FREEZE,build=BUILD,control=rel.SHA,selected=ARM,sha256=SELECTED,mapping=static(),prior=groups(),
        comparisons=evaluate(),messages=transitions(),other=preservation(),purchases=paired_orders(),visible=public(),withdrawal=withdrawal())
    info['inputs']={str(f.relative_to(F)):sha(f.read_bytes()) for f in HERE.glob('*') if f.is_file() and f.name not in ('summary.json','README.md')}
    emit('summary.json',info)
    print('Verified',ARM,SELECTED,info['mapping'],info['other']['unchanged'])
if __name__=='__main__':verify()
