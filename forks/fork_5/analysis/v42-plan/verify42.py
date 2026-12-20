"""Verify the frozen input, all arm comparisons and plan tables without regenerating by default."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial42 import *
import panels41 as prior, map42, fresh42, answers42, cost42
ARM='G'
BUILD='ad9c766e039b0634f29564558e13bcbc8c445ba2'
FREEZE='1ea5f3083d5e9e3a7cab24fcd66bd767e89dfd14'
SELECTED='45d1de10aa3116124bc8347d03662f047979fc68079a2bd5818e4fc514299a37'

def emit(name,data):
    if '--record' in sys.argv:write(name,data)
    if name.endswith('.json'):assert read(name)==data,name
    else:assert (HERE/name).read_text()==data,name

def static():
    for path in rel.SOURCES:assert rel.git(FREEZE,F/path)==BASE.encode()
    assert rel.git(FREEZE,F/'agent_v41.json')==(F/'agent_v41.json').read_bytes()
    assert rel.read('../../agent_v41.json')['build_commit']==BUILD and rel.git(BUILD,F/'agent.py')==BASE.encode()
    assert sha(trial(ARM).encode())==SELECTED and read('sizes.json')==check()
    d,text=map42.build()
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
def evaluate():
    saved=packed('reading.json.xz')
    capture=prior.expected()
    assert saved['B/turns']==capture['turns'] and saved['B/parsed']==capture['parsed']
    assert saved['X/parsed']==saved['B/parsed']
    extra=packed('fresh.json.xz')
    assert set(extra)==set(ARMS) and extra['X']==extra['B'] and len(extra['B'])==len(list(fresh42.designs()))==538
    orders=read('order.json')
    assert set(orders)=={'B','G','GW'} and orders['B']==orders['G']==orders['GW']
    spent=packed('cost.json.xz')
    assert len(spent['B'])==len(list(cost42.designs()))==252 and set(spent)=={'B','W','G','GW'}
    def view(table):return {a:rs for k,rs in saved.items() for a,p in [k.split('/')] if p==table}
    conflict=packed('conflict.json.xz')
    assert set(conflict)=={'B','G','W','GW','C'} and len(conflict['B'])==96
    panels={'conflict':conflict,'parsed':view('parsed'),'turns':view('turns'),'fresh':extra,'cost':spent}
    assert set(panels['parsed'])==set(ARMS) and set(panels['turns'])==set(spent)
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
                    if r['grade'] and r.get('score',1):assert r['amount']==(1200 if r.get('target')=='lowest' else 2200)
                label=x.get('target',x['panel'])
                mode=x.get('fault',x['reader'])
                wrong=lambda r:r['end']=='order' and not r['grade']
                enabled=x.get('score',1)
                diff=outcome(x)!=outcome(y)
                record=dict(n=1,scored=enabled,before=x['grade']*enabled,after=y['grade']*enabled,
                    won=int(x['grade']<y['grade'])*enabled,lost=int(x['grade']>y['grade'])*enabled,
                    new_wrong=int(wrong(y) and not wrong(x))*enabled,wrong_switch=int(wrong(y) and wrong(x) and diff)*enabled,
                    wrong=int(wrong(y))*enabled,open=int(y['end']=='open'),new_open=int(y['end']=='open' and x['end']!='open'),
                    different=int(diff),actions=int(x['actions']!=y['actions']),facts=int(active(x)!=active(y)),
                    contacts=y['contacts']-x['contacts'],calls=y['calls']-x['calls'],steps=y['steps']-x['steps'],micro=y['micro']-x['micro'])
                for key in [(label,mode),('all','all')]:
                    c=stats[key]
                    c.update(record)
                    for k in ('micro','steps','calls','contacts'):c['maximum_'+k]=max(c['maximum_'+k],y[k])
                if arm in ('GW','G','W') and x!=y:
                    n,l,h=first(x,y)
                    changes.append(dict(panel=panel,id=i,arm=arm,group=label,reader=mode,product=x['product'],style=x['style'],
                        cue=x.get('cue',x['policy']),first_model=n,old_stage=l,new_stage=h,old_contacts=x['contacts'],new_contacts=y['contacts'],
                        old_active=repr(active(x)),new_active=repr(active(y)),old_lines=x['lines'],new_lines=y['lines'],old_amount=x['amount'],new_amount=y['amount'],
                        **record))
                if arm==ARM:
                    assert not (record['lost'] or record['new_wrong'] or record['wrong_switch'] or record['new_open']),(panel,i,record)
                    assert not record['contacts'] and x['second']==y['second'] and x['answer2']==y['answer2']
                    if x['panel']=='answer' and mode not in ('other value','conflict'):
                        assert not any(active(y)),(i,mode,active(x),active(y))
                    if x['panel']=='answer' and mode=='conflict' and x['second']:
                        assert active(x)==active(y)
            for (p,q),c in sorted(stats.items()):
                if p=='all':totals.append(dict(panel=panel,arm=arm,**c))
                else:details.append(dict(panel=panel,arm=arm,group=p,reader=q,**c))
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
    assert counts['B']=={'correct / 2':79,'disclosed / 1':16,'disclosed / 2':8,'not disclosed / 0':8,
                          'not disclosed / 1':127,'not disclosed / 2':38}
    assert counts[ARM]==dict(counts['B'],**{'correct / 2':85,'disclosed / 2':2})
    assert {int(x['id']) for x in paths if x['arm']==ARM and x['group']=='disclosed / 2'}=={335,371}
    assert all(r['first_model']==10 and r['old_stage']==r['new_stage']=='loop' for r in changes if r['panel']=='parsed' and r['arm']==ARM)
    limits={'parsed':(79,85,6,0,24,170),'turns':(323,323,0,-6,24,-4940),
            'fresh':(56,106,50,0,176,1390),'cost':(144,180,36,0,64,760),'conflict':(42,48,6,0,16,180)}
    chosen={x['panel']:tuple(x[k] for k in ('before','after','won','calls','steps','micro')) for x in totals if x['arm']==ARM}
    assert chosen==limits,chosen
    assert {x['id'] for x in changes if x['arm']==ARM and x['panel']=='parsed'}=={'301','304','313','337','340','349'}
    emit('totals.csv',table(totals))
    emit('detail.csv',table(details))
    emit('changes.csv',table(changes))
    for k in ('G','W','GW'):
        diff=next(z for z in totals if z['panel']=='parsed' and z['arm']==k)
        assert diff['before']==79 and diff['after']==(93 if k=='GW' else 85)
    assert {z['arm']:z['lost'] for z in totals if z['panel']=='conflict'}==dict(B=0,C=0,G=0,W=18,GW=18)
    for r in changes:
        if r['arm']==ARM and r['different']:assert r['won'] or not r['scored'],r
    ids=lambda k:{int(r['id']) for r in changes if r['panel']=='parsed' and r['arm']==k and r['won']}
    assert not ids('G')&ids('W') and len(ids('GW')-(ids('G')|ids('W')))==2
    return dict(totals=totals,paths=counts,combined_only=sorted(ids('GW')-(ids('G')|ids('W'))),
                visits=sum(map(len,orders['B'].values())),changes=len(changes))


def signals():
    tabledata=rows('responses.csv')
    cases=list(answers42.variants())
    assert len(cases)==95 and len(tabledata)==95*len(ARMS)
    tests={a:[r for r in tabledata if r['arm']==a] for a in ARMS}
    result={}
    for a,data in tests.items():
        counts=Counter()
        for case,x,r in zip(cases,tests['B'],data,strict=True):
            assert tuple(r[k] for k in ('reply','envelope','parser','state'))==case
            style,env,mode,state=case
            changed=r['active']!=x['active']
            eligible=(style in ('standard','need','inverted','two words') and env in ('value','answer','reply','string') and
                      mode in ('empty','crowd first') and state=='clean')
            if changed:counts['recovered' if eligible or a=='GW' and state=='sequence' else 'unsupported']+=1
            if a==ARM:
                assert changed==eligible,(case,x,r)
                if eligible:assert r['active']==repr(['material: '+('combed cotton' if style=='two words' else 'cotton')])
                elif state!='sequence':assert {k:v for k,v in x.items() if k!='arm'}=={k:v for k,v in r.items() if k!='arm'},case
        result[a]=dict(recovered=counts['recovered'],unsupported=counts['unsupported'])
    assert all(result[a]['unsupported']>0 for a in ('E','N','C'))
    cues=rows('cues.csv')
    assert len(cues)==139
    texts=rows('public.csv')
    assert len(texts)==2998
    for x,y in zip(texts,rows('../v41-plan/vocabulary.csv'),strict=True):
        assert all(x[k]==y[k] for k in ('race','world','episode','step','category','digest'))
        assert int(x['B'])==int(y['Y']=='crowded')
    groups=[]
    for k in sorted({(x['race'],x['world']) for x in texts}):
        rr=[x for x in texts if (x['race'],x['world'])==k]
        related=[x for x in rr if x['after']=='1']
        groups.append(dict(race=k[0],world=k[1],replies=len(rr),split=sum(x['category']=='one_at_a_time' for x in rr),
             ordinary=sum(x['form']=='plain' for x in rr),shape=sum(int(x['shape']) for x in rr),
             following=len(related),disclosures=sum(x['category']=='disclosure' for x in related),
             following_shape=sum(int(x['shape']) for x in related),
             **{a:sum(int(x[a]) for x in rr) for a in ('B','GW')}))
    assert len(groups)==9 and sum(z['split'] for z in groups)==516
    emit('worlds.csv',table(groups))
    stats={}
    for a in ('B','G','W','GW'):
        positive=sum(int(x['positive']) for x in cues)
        good=sum(int(x[a]) for x in cues if x['positive']=='1')
        bad=sum(int(x[a]) for x in cues if x['positive']=='0')
        faulty=sum(int(x[a]) for x in texts if x['category']!='one_at_a_time')
        assert not bad and not faulty
        stats[a]=dict(positive=positive,good=good,bad=bad,public_false=faulty,public_recognized=sum(int(x[a]) for x in texts))
    forms=rows('forms.csv')
    assert len(forms)==351
    for r,x in zip(forms,[x for x in texts if x['category']=='disclosure'],strict=True):
        assert all(r[j]==x[j] for j in ('race','world','episode','step','digest','form','shape','after'))
    metrics={}
    for k,data in [('all',forms),('after',[r for r in forms if r['after']=='1'])]:
        metrics[k]={j:sum(int(r[j]) for r in data) for j in ('shape','literal_topic','digit','measure','bound','page','relation','negative_word')}
        metrics[k]['count']=len(data)
    assert metrics['after']==dict(shape=0,literal_topic=65,digit=44,measure=20,bound=24,page=13,relation=10,negative_word=24,count=68)
    assert metrics['all']['shape']==0 and sum(x['following'] for x in groups)==317
    return dict(transitions=result,cues=stats,worlds=groups,markers=metrics)

def action_paths():
    data=packed('paths.json.xz')
    other=packed('other-G.json.xz')
    refs={'margin':{'B':prior.expected()['margin'],'G':other['margin']},'conflict':packed('conflict.json.xz')}
    reading=packed('reading.json.xz')
    refs['parsed']={a:reading[a+'/parsed'] for a in ('B','G')}
    for k,v in data.items():
        a,p=k.split('/')
        for i,actions in v.items():
            r=refs[p][a][i if p=='parsed' else int(i)]
            assert r['actions']==sha(json.dumps(actions,sort_keys=True).encode())[:20]
    totals={}
    for p,expected in [('margin',288),('parsed',8),('conflict',3)]:
        before,after=data['B/'+p],data['G/'+p]
        assert before.keys()==after.keys() and len(before)==expected
        delta=Counter()
        for i,x in before.items():
            y=after[i]
            def purchases(arm,seq):
                # The final re-read must follow the actual new cart line, even when its ID changes.
                steps=[r for r in seq if r[0]!='ItemsSearch']
                if p!='parsed':return steps
                final=json.loads(refs[p][arm][i]['lines'])
                assert len(final)==1 and set(final.values())=={1}
                ident=next(iter(final))
                assert steps[-3:]==[['ItemStash',{'FullBasketLines':[{'id':ident,'item_count':1}]}],
                     ['DetailsExamine',{'ItemNumber':ident}],['SubmitOrder',{}]]
                return steps[:-3]
            assert purchases('B',x)==purchases('G',y),(p,i)
            assert all(sum(r[0]==tool for r in seq)==1 for tool in ('ItemStash','SubmitOrder') for seq in (x,y))
            if x!=y:
                n=sum(k=='ItemsSearch' for k,z in y)-sum(k=='ItemsSearch' for k,z in x)
                assert n==len(y)-len(x)
                delta[n]+=1
        totals[p]={str(k):v for k,v in delta.items()}
    assert totals=={'margin':{'2':10,'-1':4,'4':2,'3':2},'parsed':{'4':6},'conflict':{}}
    return totals


def preservation():
    before=prior.expected()
    want=prior.digests(before)
    assert want==rel.read('agent-panels.json')['groups']==rel.read('dist-panels.json')['groups']
    other=packed('other-'+ARM+'.json.xz')
    assert set(other)==set(want)-{'turns','parsed'}
    changed={}
    for k,v in other.items():
        if v==before[k]:continue
        assert k=='margin',k
        assert len(v)==len(before[k])
        changed[k]=[i for i,(l,r) in enumerate(zip(before[k],v)) if l!=r]
        if k=='margin':
            for j in changed[k]:
                x,y=before[k][j],v[j]
                assert outcome(x)==outcome(y) and x['grade']==y['grade'] and x['contacts']==y['contacts']
                assert y['steps']<=y['steps_allowed'] and y['micro']<=48855
    assert set(changed)=={'margin'} and len(changed['margin'])==66
    margin=other['margin']
    assert all(margin[i]['target']=='second' and margin[i]['reader']=='empty all' and margin[i]['grade'] for i in changed['margin'])
    assert [sum(y[k]-x[k] for x,y in zip(before['margin'],margin,strict=True)) for k in ('calls','steps','micro','contacts','grade')]==[-44,30,-36580,0,0]
    return dict(action_deltas=action_paths(),groups=len(other),unchanged=sum(want[k]['records']-len(changed.get(k,[])) for k in other),changed=changed)

def cart_paths():
    # The release and selected trial both match the original cart digests.
    # Join the earlier intervention labels by complete case identity.
    source=rows('../v39-plan/after-v38/purchase.csv')
    trials=packed('../v40-plan/cart.json.xz')
    assert len({(x['group'],x['case']) for x in source})==len(source)==1680
    groups=defaultdict(Counter)
    causes=defaultdict(Counter)
    names={(x['group'],x['tag']):x['intervention'] for x in rows('../v39-plan/after-v38/breakdown.csv')}
    for x in source:
        case=x['case']
        k=x['group']
        tag,answer,flip,limit,lines,policy=case.split('/')
        reference=trials['B/'+k][case]
        assert reference['after']==x['result'] and bool(reference['unproven'])==bool(int(x['incomplete']))
        s=causes[names[k,tag]]
        s['n']+=1
        s[x['result']]+=1
        s['incomplete']+=int(x['incomplete'])
        if x['result']!='wrong':continue
        assert x['terminal']=='pay' and x['ranked']=='0' and x['bad_edit']=='1' and x['cart_blocks']=='0'
        selection='price' if x['early_choice'] else 'proposal'
        evidence='both' if x['direct'] and x['nested'] else 'direct' if x['direct'] else 'nested' if x['nested'] else 'none'
        assert (evidence=='none')==bool(not x['early_conflicts'])
        bucket=groups[lines,selection,evidence]
        for c in (bucket,s):
            c['wrong_orders']+=1
            c['unknown']+=int(bool(x['unknown']))
            c['contact_flag']+=int(x['bad_contact'])
            c['unproven_wrong']+=int(x['incomplete'])
            for a in ('F','IEF','NIEF'):
                r=trials[a+'/'+k][case]
                c[a+'_won']+=int(r['after']=='correct')
                c[a+'_miss']+=int(r['after']=='miss')
                c[a+'_switch']+=int(r['after']=='wrong' and r['new']!=reference['new'])
    keys='wrong_orders unknown contact_flag unproven_wrong F_won F_miss F_switch IEF_won IEF_miss IEF_switch NIEF_won NIEF_miss NIEF_switch'.split()
    output=[dict(lines=l,choice=p,prior=e,**{j:c[j] for j in keys}) for (l,p,e),c in sorted(groups.items())]
    emit('conflicts.csv',table(output))
    fields='n correct held miss wrong incomplete'.split()+keys
    emit('conditions.csv',table([dict(family=g,**{j:c[j] for j in fields}) for g,c in sorted(causes.items())]))
    totals=sum(causes.values(),Counter())
    assert [totals[k] for k in ('n','correct','held','miss','wrong','incomplete','unproven_wrong','unknown','F_won','F_miss','NIEF_won','NIEF_switch')]==[1680,604,576,84,416,20,16,392,0,120,86,134]
    return {k:totals[k] for k in fields}


def verify():
    assert __debug__ and Path.cwd()==rel.ROOT
    info=dict(freeze=FREEZE,build=BUILD,control=rel.SHA,selected=ARM,sha256=SELECTED,mapping=static(),prior=groups(),
        comparisons=evaluate(),messages=signals(),other=preservation(),purchases=cart_paths())
    info['inputs']={str(f.relative_to(F)):sha(f.read_bytes()) for f in HERE.glob('*') if f.is_file() and f.name not in ('summary.json','README.md')}
    emit('summary.json',info)
    print('Verified',ARM,SELECTED,info['mapping'],info['other']['unchanged'])
if __name__=='__main__':verify()
